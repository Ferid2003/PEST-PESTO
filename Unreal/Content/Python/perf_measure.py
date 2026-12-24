"""Measure frame rate from fixed viewpoints, and find out what costs the time.

Best way, with the editor closed (nothing else on the graphics card):
    UnrealEditor.exe <project>.uproject /Game/Valley/Maps/L_Valley -game -windowed -ResX=1920 -ResY=1080 -NoVSync
        -ExecCmds="py perf_measure.py" -PestPerf=before
It plays the tour (about 6 minutes a map, 8 in an arena, where it also fights a wave and adds enemies step by step), writes Saved/Perf/<map>_before/ and closes the game by itself (after 20 minutes at the latest).
In the editor: start Play, then  import perf_measure as pm; pm.start("before")   (Play stops when it is done; the numbers include the editor's own cost).

Options after -PestPerf=<name>:  -PestPerfCosts=0  only the tour, no cost finder
                                 -PestPerfEpic     keep the engine's quality settings; default is Medium, what the editor shows
Files: result.json (all numbers), summary.md (the table to read), one PNG per viewpoint. The log gets one ProfileGPU list per viewpoint.
Compare the pictures of two runs with  python tools/perf_compare.py <before> <after>.
"""
import csv
import glob
import json
import math
import os
import re
import time
import unreal

SYS = unreal.SystemLibrary
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
SETTLE, WATCH, STREAM = 1.5, 5.0, 4.0        # seconds: after a change, measuring, after moving to a viewpoint
LONGEST = 20 * 60
EYE = 65.0                                   # the camera sits about this far above the middle of the player

# map: {viewpoint: (x, y, z of the eye, pitch, yaw)}, Unreal centimetres
VIEWS = {
    "L_Valley": {"Piazza": (780, -680, 176, 5, -158), "TerraceNorth": (780, -680, 176, 13, -87), "Mill": (-2500, 740, 175, 7, 154),
                 "Bay": (-2040, 15, 400, -2, 121), "Verge": (-6300, 5470, 282, 8, -115), "Grove": (-13100, 5200, 497, 12, -164),
                 "Arrival": (5800, 9800, 6200, -25, -121), "DiningRoom": (-2900, -400, 175, 0, 0)},
    "FarmValley": {"Start": (-600, -160, 165, 0, 20), "Trattoria": (-1000, -100, 170, 3, 90), "Kitchen": (-1000, 700, 175, -5, 90),
                   "Pens": (-1000, -900, 170, -3, -90), "Fields": (2200, 0, 170, 0, 180), "Overview": (-600, -4500, 1800, -15, 80)},
    "L_Arena_Bastion": {"Start": (0, 3000, 170, 0, -90), "Yard": (0, 1500, 170, 3, -90), "Corner": (-1700, 1700, 170, 2, -45),
                        "WestHall": (-3000, 900, 170, 0, -90), "Rampart": (-2400, 1200, 570, -8, -35)},
    "L_Arena_Cellar": {"Start": (-600, 0, -100, 0, 0)},
}
ENEMY = "/Game/Combat/Blueprints/BP_EnemyBase.BP_EnemyBase_C"
COST_VIEW = {"L_Valley": "Mill", "FarmValley": "Start", "L_Arena_Bastion": "Yard", "L_Arena_Cellar": "Start"}

# What the editor shows (init_unreal.py and [SystemSettingsEditor]), so that a game outside the editor draws the same picture
GROUPS = ("ViewDistance", "AntiAliasing", "Shadow", "GlobalIllumination", "Reflection", "PostProcess", "Texture", "Effects", "Foliage", "Shading", "Landscape")
MEDIUM = [f"sg.{g}Quality 1" for g in GROUPS] + ["r.AntiAliasingMethod 2", "r.Lumen.DiffuseIndirect.Allow 0", "r.Lumen.Reflections.Allow 0", "sg.ResolutionQuality 100", "r.ScreenPercentage 100"]

# Cost finder: switch one thing off and see how much time comes back. These are questions, not fixes: most of them change the picture.
COSTS = [
    ("half resolution (is it pixels?)", {"r.ScreenPercentage": "50"}),
    ("all shadows", "DynamicShadows"),
    ("sun shadows beyond 100 m", {"r.Shadow.DistanceScale": "0.35"}),
    ("leaves with holes (masked)", {"r.Nanite.AllowMaskedMaterials": "0"}),
    ("instanced plants and rocks", "InstancedStaticMeshes"),
    ("all static meshes", "StaticMeshes"),
    ("characters and animals with bones", "SkeletalMeshes"),
    ("ink line and other post materials", "PostProcessMaterial"),
    ("volumetric clouds", {"r.VolumetricCloud": "0"}),
    ("sky", "Atmosphere"),
    ("live sky capture", {"r.SkyLight.RealTimeReflectionCapture": "0"}),
    ("fog", "Fog"),
    ("ambient occlusion", "AmbientOcclusion"),
    ("lamps", "PointLights"),
    ("decals", "Decals"),
    ("see-through surfaces", "Translucency"),
    ("bloom", "Bloom"),
    ("anti-aliasing", {"r.AntiAliasingMethod": "0"}),
]
# Arenas: the same questions with a crowd of enemies standing in the picture
CROWD, CROWD_COSTS = (0, 8, 16, 24, 32), ("all shadows", "all static meshes", "characters and animals with bones", "half resolution (is it pixels?)")
SPIKE = 25.0                                 # a frame this long is noted with its time and the number of enemies

NOTE = ("r.DynamicGlobalIlluminationMethod", "r.ReflectionMethod", "r.Shadow.Virtual.Enable", "r.Nanite", "r.AntiAliasingMethod", "r.ScreenPercentage", "r.Shadow.CSM.MaxCascades",
        "r.Shadow.MaxCSMResolution", "r.Shadow.DistanceScale", "r.Shadow.RadiusThreshold", "r.Streaming.PoolSize", "r.VolumetricCloud", "r.SkyLight.RealTimeReflectionCapture",
        "r.Lumen.DiffuseIndirect.Allow", "r.Lumen.Reflections.Allow", "r.MaxAnisotropy", "r.ViewDistanceScale", "foliage.DensityScale", "r.VSync", "t.MaxFPS",
        "r.PSOPrecaching", "r.AmbientOcclusionLevels", "r.VolumetricFog", "r.DistanceFieldAO", "r.GenerateMeshDistanceFields") + tuple(f"sg.{g}Quality" for g in GROUPS)

_run = None


# ------------------------------------------------------------------ small helpers
def _player():
    """The local player controller of the running game, or None while it is still loading."""
    for pc in unreal.ObjectIterator(unreal.PlayerController):
        try:
            if pc.get_world() and pc.is_local_controller() and pc.get_controlled_pawn():
                return pc
        except Exception:                                    # class defaults have no world
            continue
    return None


def _get(name):
    try:
        return SYS.get_console_variable_string_value(name)
    except Exception:
        return ""


def _mean(v): return sum(v) / len(v) if v else 0.0


def _slowest(v, share):
    """The frame time that `share` of the frames stay under."""
    s = sorted(v)
    return s[min(len(s) - 1, int(len(s) * share))] if s else 0.0


def read_csv(path):
    """Column averages of one CSV profiler capture. The complete header is the last one: columns are added while it records."""
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        rows = [r for r in csv.reader(f) if r]
    heads = [r for r in rows if r[0].strip().upper() == "EVENTS"]
    if not heads:
        return {}
    head, sums = heads[-1], {}
    for r in rows:
        if r in heads or r[0].startswith("["):
            continue
        for name, v in zip(head[1:], r[1:]):
            try:
                sums.setdefault(name, []).append(float(v))
            except ValueError:
                pass
    return {k: round(_mean(v), 4) for k, v in sums.items() if any(v)}


# ------------------------------------------------------------------ the run
class Run:
    """The steps are a generator that yields how many seconds to wait. One step runs per frame, so the game keeps playing."""

    def __init__(self, name, costs=True, medium=True):
        self.name, self.costs, self.medium = name, costs, medium
        self.began = self.last = time.perf_counter()
        self.wait, self.frames, self.watching = 0.0, [], False
        self.alive, self.log = 0, []                         # enemies alive now; (seconds, milliseconds, enemies) of every measured frame
        self.steps = self.plan()
        self.out = dict(name=name, views={}, costs=[], settings={})
        self.handle = unreal.register_slate_post_tick_callback(self.tick)

    def tick(self, _dt):
        now = time.perf_counter()
        frame, self.last = now - self.last, now
        if self.watching:
            self.frames.append(frame * 1000)
            self.log.append((now - self.began, frame * 1000, self.alive))
        if now - self.began > LONGEST:
            unreal.log_error("Perf: stopped, it took too long")
            return self.finish()
        self.wait -= frame
        if self.wait > 0:
            return
        try:
            self.wait = next(self.steps)
        except StopIteration:
            self.finish()
        except Exception as e:                               # never leave the game running on someone's PC
            unreal.log_error(f"Perf: {e!r}")
            self.out["error"] = repr(e)
            self.finish()

    def do(self, command): SYS.execute_console_command(self.pc, command)

    def look(self, view):
        x, y, z, pitch, yaw = view
        pawn = self.pc.get_controlled_pawn()
        move = pawn.get_component_by_class(unreal.CharacterMovementComponent)
        if move:
            move.disable_movement()
        pawn.set_actor_location(unreal.Vector(x, y, z - EYE), False, True)
        self.pc.set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))

    def actors(self, cls):
        return unreal.GameplayStatics.get_all_actors_of_class(self.pc, cls)

    def enemies(self):
        cls = unreal.load_class(None, ENEMY)
        return [a for a in self.actors(cls) if not a.get_editor_property("bDead")] if cls else []

    def waves(self, run):
        """Arenas: hold the enemy waves back while the empty arena is measured."""
        found = [a for a in self.actors(unreal.Actor) if a.get_class().get_name() == "BP_WaveDirector_C"]
        for a in found:
            a.set_actor_tick_enabled(run)
        return found

    def guarded(self, steps):
        """Run steps that yield seconds while the player stands still and is kept alive."""
        for wait in steps:
            while wait > 0:
                pawn = self.pc.get_controlled_pawn()
                try:
                    pawn.set_editor_property("Health", pawn.get_editor_property("MaxHealth"))
                except Exception:
                    pass
                self.alive = len(self.enemies())
                yield min(wait, 0.25)
                wait -= 0.25

    def fight(self):
        """45 seconds of waves, all of it recorded: enemies keep arriving, so the long frames of spawning are in here."""
        self.waves(True)
        row = self.out["views"]["Fight"] = {}
        self.log = []
        yield from self.guarded(self.measure(row, 45.0))
        row["spikes"] = [dict(at=round(t - self.log[0][0], 1), ms=round(ms, 1), enemies=n) for t, ms, n in self.log if ms > SPIKE]
        by_count = {}
        for _, ms, n in self.log:
            by_count.setdefault(n // 4 * 4, []).append(ms)
        row["by_enemies"] = {n: dict(ms=round(_mean(v), 2), p95=round(_slowest(v, 0.95), 2), frames=len(v)) for n, v in sorted(by_count.items())}
        self.do(f'HighResShot 1920x1080 filename="{self.folder}/Fight.png"')
        yield 1.0
        self.save()

    def crowd(self, director, view):
        """More and more enemies in front of the player, then what they cost. SpawnAdds is what the boss uses to call for help."""
        self.waves(False)
        for e in self.enemies():
            e.destroy_actor()
        yield 1.0
        self.look(view)
        yaw = math.radians(view[4])
        place = unreal.Vector(view[0] + 900 * math.cos(yaw), view[1] + 900 * math.sin(yaw), view[2])
        rows = self.out["crowd"] = []
        for want in CROWD:
            for _ in range(20):                              # a few at a time, as the game does it
                missing = want - len(self.enemies())
                if missing <= 0:
                    break
                director.call_method("SpawnAdds", (place, min(4, missing)))
                yield from self.guarded([0.5])
            yield from self.guarded([2.0])
            row = dict(enemies=len(self.enemies()))
            yield from self.guarded(self.measure(row, 6.0))
            rows.append(row)
            self.save()
        full = rows[-1]
        self.do(f'HighResShot 1920x1080 filename="{self.folder}/Crowd.png"')
        yield 1.0
        still = [("enemies stop thinking and moving", None, None)]
        for label, off, on in still + [t for t in self.toggles() if t[0] in CROWD_COSTS]:
            row = dict(off=f"crowd: {label}")
            group = self.enemies()
            if off is None:
                self.freeze(group, True)
            else:
                for c in off:
                    self.do(c)
            yield from self.guarded(self.measure(row))
            if off is None:
                self.freeze(group, False)
            else:
                for c in on:
                    self.do(c)
            row["enemies"] = len(self.enemies())
            row["saves_ms"] = round(full["ms"] - row["ms"], 2)
            if "gpu" in row and "gpu" in full:
                row["saves_gpu_ms"] = round(full["gpu"] - row["gpu"], 2)
            self.out.setdefault("crowd_costs", []).append(row)
            self.save()

    @staticmethod
    def freeze(group, on):
        for a in group:
            a.set_actor_tick_enabled(not on)
            for c in a.get_components_by_class(unreal.ActorComponent):
                c.set_component_tick_enabled(not on)

    def measure(self, into, watch=WATCH):
        """Frame times by our own clock, plus the engine's CSV capture for the split between processor and graphics card."""
        yield SETTLE
        before = set(glob.glob(f"{SAVED}/Profiling/CSV/*.csv"))
        self.do("csvprofile start")
        self.frames, self.watching = [], True
        yield watch
        self.watching = False
        self.do("csvprofile stop")
        ms = self.frames[1:]
        into.update(fps=round(1000 / _mean(ms), 1) if ms else 0, ms=round(_mean(ms), 2), p95=round(_slowest(ms, 0.95), 2), worst=round(max(ms or [0]), 1), frames=len(ms))
        yield 0.7                                            # the capture is written in the background
        new = sorted(set(glob.glob(f"{SAVED}/Profiling/CSV/*.csv")) - before, key=os.path.getmtime)
        if new:
            parts = read_csv(new[-1])
            into.update({k: parts[c] for k, c in (("gpu", "GPUTime"), ("game", "GameThreadTime"), ("render", "RenderThreadTime"), ("rhi", "RHIThreadTime")) if c in parts})
            into["passes"] = {k[4:]: v for k, v in sorted(parts.items(), key=lambda x: -x[1]) if k.startswith("GPU/") and v >= 0.05}
            into["threads"] = {k[10:]: v for k, v in sorted(parts.items(), key=lambda x: -x[1]) if re.match(r"Exclusive/(GameThread|RenderThread)/", k) and v >= 0.05}
            into["counts"] = {k: v for k, v in parts.items() if re.search(r"DrawCall|Primitives|TextureStreaming|MemoryFree|PhysicalUsed|LocalUsedMB|VRAM", k)}

    def toggles(self):
        """(label, [commands that switch it off], [commands that put it back]). Skips settings this engine doesn't have."""
        for label, what in COSTS:
            if isinstance(what, str):
                yield label, [f"ShowFlag.{what} 0"], [f"ShowFlag.{what} 2"]
            elif all(_get(k) != "" for k in what):
                yield label, [f"{k} {v}" for k, v in what.items()], [f"{k} {_get(k)}" for k in what]

    def plan(self):
        self.pc = None
        while not self.pc:
            self.pc = _player()
            yield 0.5
        level = unreal.GameplayStatics.get_current_level_name(self.pc, True)
        views = VIEWS.get(level)
        if not views:
            raise RuntimeError(f"No viewpoints for {level}. Add them to VIEWS")
        self.out["map"] = level
        self.folder = f"{SAVED}/Perf/{level}_{self.name}"
        os.makedirs(self.folder, exist_ok=True)
        for c in ["t.MaxFPS 0", "r.VSync 0", "t.IdleWhenNotForeground 0", "r.GPUStatsEnabled 1", "r.GPUCsvStatsEnabled 1", "r.ProfileGPU.ShowUI 0", "DisableAllScreenMessages"] + (MEDIUM if self.medium else []):
            self.do(c)
        yield 5.0
        arena = self.waves(False)
        # Everything once without measuring: shaders, streaming and textures load now, not in the numbers
        for view in views.values():
            self.look(view)
            yield STREAM
        self.out["settings"] = {k: _get(k) for k in NOTE}

        for label, view in views.items():
            self.look(view)
            yield STREAM
            row = self.out["views"][label] = {}
            yield from self.measure(row)
            at = self.pc.player_camera_manager.get_camera_location()
            row["off_by_cm"] = round(at.distance(unreal.Vector(*view[:3])), 1)
            self.do("ProfileGPU")
            yield 0.5
            self.do(f'HighResShot 1920x1080 filename="{self.folder}/{label}.png"')
            yield 1.0
            self.save()

        if self.costs:
            self.look(views[COST_VIEW[level]])
            yield STREAM
            base, last = [], None
            for i, (label, off, on) in enumerate(list(self.toggles())):
                if i % 4 == 0:                               # laptops slow down as they get warm, so the starting point is measured again
                    last = {}
                    yield from self.measure(last)
                    base.append(last)
                row = dict(off=label)
                for c in off:
                    self.do(c)
                yield from self.measure(row)
                for c in on:
                    self.do(c)
                row["saves_ms"] = round(last["ms"] - row["ms"], 2)
                if "gpu" in row and "gpu" in last:
                    row["saves_gpu_ms"] = round(last["gpu"] - row["gpu"], 2)
                self.out["costs"].append(row)
                self.save()
            last = {}
            yield from self.measure(last)
            self.out["cost_base"] = base + [last]
        if arena:
            self.look(views[COST_VIEW[level]])
            yield from self.fight()
            if self.costs:
                yield from self.crowd(arena[0], views[COST_VIEW[level]])
        for c in ("dumpticks grouped", "rhi.DumpMemory", "stat none"):
            self.do(c)
        yield 0.5

    def save(self):
        with open(f"{self.folder}/result.json", "w", encoding="utf-8") as f:
            json.dump(self.out, f, indent=1)
        with open(f"{self.folder}/summary.md", "w", encoding="utf-8") as f:
            f.write(summary(self.out))

    def finish(self):
        unreal.unregister_slate_post_tick_callback(self.handle)
        if getattr(self, "folder", None):
            self.save()
            unreal.log(f"Perf: done, {self.folder}/summary.md")
        if unreal.SystemLibrary.parse_param(SYS.get_command_line(), "game"):
            self.do("quit") if self.pc else SYS.quit_editor()
        else:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()


def summary(out):
    cell = lambda r, k: str(r.get(k, "-"))
    lines = [f"# {out.get('map')}: {out['name']}", "", "Times in milliseconds per frame. 8.3 ms is 120 FPS, 16.7 ms is 60 FPS.", "",
             "| View | FPS | Mean | 95% under | Worst | Graphics card | Game thread | Render thread |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for v, r in out["views"].items():
        lines.append(f"| {v} | " + " | ".join(cell(r, k) for k in ("fps", "ms", "p95", "worst", "gpu", "game", "render")) + " |")
    if out["costs"]:
        lines += ["", f"What it saves to switch things off, seen from {COST_VIEW.get(out.get('map'))}. Differences under about 0.3 ms are noise.", "", "| Off | Saves | On the graphics card |", "| --- | --- | --- |"]
        for r in sorted(out["costs"], key=lambda r: -r.get("saves_ms", 0)):
            lines.append(f"| {r['off']} | {cell(r, 'saves_ms')} | {cell(r, 'saves_gpu_ms')} |")
        if out.get("cost_base"):
            lines += ["", "The same view with everything on, over the run: " + ", ".join(f"{b.get('ms')} ms" for b in out["cost_base"])]
    fight = out["views"].get("Fight", {})
    if "spikes" in fight:
        lines += ["", f"Fight: {len(fight['spikes'])} frames longer than {SPIKE:.0f} ms. " + ", ".join(f"{x['ms']} ms at {x['at']} s with {x['enemies']} enemies" for x in fight["spikes"][:15]),
                  "", "| Enemies alive in the fight | Mean | 95% under |", "| --- | --- | --- |"]
        lines += [f"| {n} to {int(n) + 3} | {r['ms']} | {r['p95']} |" for n, r in fight["by_enemies"].items()]
    if out.get("crowd"):
        lines += ["", "| Enemies in front of the player | FPS | Mean | 95% under | Graphics card | Game thread | Render thread |", "| --- | --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {r['enemies']} | " + " | ".join(cell(r, k) for k in ("fps", "ms", "p95", "gpu", "game", "render")) + " |" for r in out["crowd"]]
        lines += ["", "| Off, with the full crowd | Saves | On the graphics card |", "| --- | --- | --- |"]
        lines += [f"| {r['off'][7:]} | {cell(r, 'saves_ms')} | {cell(r, 'saves_gpu_ms')} |" for r in out.get("crowd_costs", [])]
    for v, r in list(out["views"].items()) + [(f"{r['enemies']} enemies", r) for r in out.get("crowd", [])[-1:]]:
        if r.get("threads"):
            lines += ["", f"**{v}**, where the processor's time goes: " + ", ".join(f"{k} {t:.2f}" for k, t in list(r["threads"].items())[:14])]
        if r.get("passes"):
            lines += ["", f"**{v}**, slowest passes: " + ", ".join(f"{k} {t:.2f}" for k, t in list(r["passes"].items())[:12])]
    if out.get("error"):
        lines += ["", f"Stopped early: {out['error']}"]
    return "\n".join(lines) + "\n"


def start(name="run", costs=True, medium=True):
    global _run
    _run = Run(name, costs, medium)


def _from_command_line():
    line = SYS.get_command_line()
    name = re.search(r"-PestPerf=(\w+)", line)
    if name:
        start(name.group(1), "-PestPerfCosts=0" not in line, "-PestPerfEpic" not in line)


if __name__ == "__main__":
    _from_command_line()
