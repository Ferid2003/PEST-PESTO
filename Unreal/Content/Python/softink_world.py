"""Put the Soft Ink buildings and dining rooms into L_Valley, and switch the ink line on.

Open L_Valley, stop Play, then (after softink_materials and softink_import):
    import softink_world as sw
    sw.swap()        # places the new pieces and sets the old ones aside
    sw.restore()     # undo: removes the new pieces and brings the old ones back
Nothing is deleted by swap(): old actors move to the folder Valley/_Before Soft Ink, hidden, without collision and left out of the game.
Then run setup_restaurant.py, which stands the kitchen stations in place.
Placement comes from SourceArt/SoftInk/FBX/Buildings/<mesh>.json (`replaces`, `place`) and dressing.json, in plan metres with north as +y.
"""
import glob
import json
import os
import unreal
import softink_import as si

MAP = "/Game/Valley/Maps/L_Valley"
TAG, OLD = "SoftInk", "SoftInkOld"
FOLDER, ASIDE = "Valley/Soft Ink", "Valley/_Before Soft Ink"
RETIRE = ("B03  Kitchen and serving pass",)            # its counters become SM_Station pieces, its tables are in dressing.json
SAME_SPOT = {"SM_Env_Farmhouse": "SM_SI_Farmhouse", "SM_Env_Shed": "SM_SI_Shed", "SM_Env_SellStand": "SM_SI_SellStand", "SM_Env_Pergola": "SM_SI_Pergola"}
NO_TOUCH = ("SM_SI_TableCenter", "SM_SI_Curtains", "SM_SI_Picture", "SM_SI_WallPlates", "SM_SI_GarlicBraid", "SM_SI_PendantLamp")


def _actors(): return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _guard():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(MAP + "."):
        raise RuntimeError(f"Open {MAP} first")


def _data():
    out = {}
    for f in sorted(glob.glob(f"{si.FBX}/Buildings/SM_SI_*.json")):
        with open(f, encoding="utf-8") as s:
            out[os.path.splitext(os.path.basename(f))[0]] = json.load(s)
    with open(f"{si.FBX}/Buildings/dressing.json", encoding="utf-8") as s:
        return out, json.load(s)


def _tagged(tag): return [a for a in _actors().get_all_level_actors() if a.actor_has_tag(tag)]


def _spawn(mesh, label, folder, x, y, z, yaw=0, pitch=0, solid=True):
    """Plan metres to Unreal: y and yaw flip."""
    a = _actors().spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * 100, -y * 100, z * 100), unreal.Rotator(roll=0, pitch=pitch, yaw=-yaw))
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_mobility(unreal.ComponentMobility.MOVABLE if "MillSails" in label else unreal.ComponentMobility.STATIC)
    if not solid:
        c.set_collision_profile_name("NoCollision")
    a.set_actor_label(label)
    a.set_folder_path(f"{FOLDER}/{folder}")
    a.set_editor_property("tags", [unreal.Name(TAG)])
    return a


def _set_aside(a):
    a.set_editor_property("tags", list(a.get_editor_property("tags")) + [unreal.Name(OLD), unreal.Name(f"{OLD}:folder:{a.get_folder_path()}"), unreal.Name(f"{OLD}:collision:{int(a.get_actor_enable_collision())}")])
    a.set_folder_path(ASIDE)
    a.set_actor_enable_collision(False)
    a.set_actor_hidden_in_game(True)
    a.set_is_temporarily_hidden_in_editor(True)
    a.set_editor_property("is_editor_only_actor", True)


def _bring_back(a):
    tags = [str(t) for t in a.get_editor_property("tags")]
    keep = {t.split(":", 2)[1]: t.split(":", 2)[2] for t in tags if t.startswith(OLD + ":")}
    a.set_editor_property("is_editor_only_actor", False)
    a.set_is_temporarily_hidden_in_editor(False)
    a.set_actor_hidden_in_game(False)
    a.set_actor_enable_collision(keep.get("collision", "1") == "1")
    a.set_folder_path(keep.get("folder", "Valley"))
    a.set_editor_property("tags", [unreal.Name(t) for t in tags if not t.startswith(OLD)])


def check():
    """Everything swap() needs. Returns a list of problems, changes nothing."""
    _guard()
    data, dressing = _data()
    have = si.meshes_by_name()
    labels = {a.get_actor_label() for a in _actors().get_all_level_actors()}
    need = {n for n, j in data.items()} | {d[0] for d in dressing}
    out = [f"mesh {n} is not imported" for n in sorted(need) if n not in have]
    out += [f"old actor '{r}' is not in the level" for j in data.values() for r in j["replaces"] if r not in labels]
    if not unreal.EditorAssetLibrary.does_asset_exist(f"{si.MATERIALS}/M_PP_SoftInk"):
        out.append("M_PP_SoftInk is not built")
    return out


def swap(force=False):
    problems = check()
    for p in problems:
        unreal.log_warning(p)
    if problems and not force:
        raise RuntimeError(f"{len(problems)} problems, nothing changed. Fix them, or use swap(force=True) to skip those pieces")
    if _tagged(TAG):
        raise RuntimeError("Soft Ink is already in this level. Run restore() first to redo it")
    data, dressing = _data()
    have = si.meshes_by_name()
    mesh = lambda n: unreal.load_asset(have[n][0]) if n in have else None
    with unreal.ScopedEditorTransaction("Soft Ink valley"):
        by_label = {}
        for a in _actors().get_all_level_actors():
            by_label.setdefault(a.get_actor_label(), []).append(a)
        gone = set(RETIRE)
        for name, j in data.items():
            m = mesh(name)
            if not m:
                continue
            gone |= set(j["replaces"])
            for i, (x, y, z, yaw, pitch) in enumerate(j["place"]):
                _spawn(m, f"{name[6:]} {i + 1:02d}" if len(j["place"]) > 1 else name[6:], "Vines" if "VineBay" in name else "Buildings", x, y, z, yaw, pitch)
        for i, (name, x, y, z, yaw) in enumerate(dressing):
            m = mesh(name)
            if m:
                _spawn(m, f"{name.split('_', 2)[-1]} {i + 1:03d}", "Dining rooms", x, y, z, yaw, solid=not name.startswith(NO_TOUCH))
                if name == "SM_SI_PendantLamp":
                    _lamp(i, x, y, z)
        for label in gone:
            for a in by_label.get(label, []):
                _set_aside(a)
        n = _same_spot(mesh)
        _ink_volume()
    unreal.log(f"Soft Ink: {len(_tagged(TAG))} pieces placed, {len(_tagged(OLD))} old actors set aside, {n} farm buildings swapped. Look around, then save the level")


def _same_spot(mesh, back=False):
    """Farmhouse, shed, stand and pergola keep their actor and only change mesh."""
    pairs = {v: k for k, v in SAME_SPOT.items()} if back else SAME_SPOT
    n = 0
    for a in _actors().get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            cur = c.static_mesh
            new = mesh(pairs[cur.get_name()]) if cur and cur.get_name() in pairs else None
            if new:
                a.modify()                                     # without these two the change is lost when the level is saved
                c.modify()
                c.set_editor_property("override_materials", [])
                c.set_static_mesh(new)
                n += 1
    return n


def _lamp(i, x, y, z):
    """Warm bulb 1.32 m under the ceiling hook. No shadows: twelve of them would be costly."""
    a = _actors().spawn_actor_from_class(unreal.PointLight, unreal.Vector(x * 100, -y * 100, (z - 1.40) * 100))
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(14)
    c.set_light_color(unreal.LinearColor(1, 0.72, 0.42, 1))
    c.set_attenuation_radius(650)
    c.set_cast_shadows(False)
    a.set_actor_label(f"Lamp light {i + 1:03d}")
    a.set_folder_path(f"{FOLDER}/Dining rooms")
    a.set_editor_property("tags", [unreal.Name(TAG)])


def _ink_volume():
    """The ink line for this map only. Arenas are separate maps, so combat never gets it."""
    a = _actors().spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    a.set_editor_property("unbound", True)
    a.set_editor_property("priority", 1.0)
    s = a.get_editor_property("settings")
    arr = unreal.WeightedBlendables()
    arr.set_editor_property("array", [unreal.WeightedBlendable(1.0, unreal.load_asset(f"{si.MATERIALS}/M_PP_SoftInk"))])
    s.set_editor_property("weighted_blendables", arr)
    a.set_editor_property("settings", s)
    a.set_actor_label("Soft Ink line")
    a.set_folder_path(FOLDER)
    a.set_editor_property("tags", [unreal.Name(TAG)])


def restore():
    """Undo swap()."""
    _guard()
    have = si.meshes_by_name()
    with unreal.ScopedEditorTransaction("Undo Soft Ink valley"):
        new, old = _tagged(TAG), _tagged(OLD)
        for a in old:
            _bring_back(a)
        for a in new:
            _actors().destroy_actor(a)
        _same_spot(lambda n: unreal.load_asset(have[n][0]) if n in have else None, back=True)
    unreal.log(f"Removed {len(new)} Soft Ink pieces, brought back {len(old)} old actors")
