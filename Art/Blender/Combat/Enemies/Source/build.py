"""Build the night-arena monsters end to end: sculpt, game mesh, baked textures, exports and previews.

  python build.py                    all four, then the line-up
  python build.py husk               one monster
  python build.py --lineup           only the line-up, from the built files
"""
import importlib, json, os, sys, time
from pathlib import Path
import bpy
from sculpt import surface, studio, game

ROOT = Path(__file__).resolve().parent.parent
QUICK = "QUICK" in os.environ                       # QUICK=1: small previews of two angles, into /tmp/prev
#        module         asset name      triangles  texture  label
KIT = {"gnawling": ("Gnawling", 50000, 4096), "husk": ("Husk", 90000, 4096),
       "sporemaw": ("Sporemaw", 80000, 4096), "broodtyrant": ("BroodTyrant", 150000, 4096)}


def one(key):
    m = importlib.import_module(key); name, tris, size = KIT[key]; t = time.time(); out = ROOT/name; out.mkdir(exist_ok=True)
    S = m.build(); v, f, vol, lo = S.mesh(m.VOXEL); d = surface.finish(S, v, f, vol, lo, m.VOXEL, m.LOOK); del vol
    print(f"{name}: sculpt {len(d['v'])} verts, {time.time() - t:.0f} s"); studio.reset()
    print(f"  surface {time.time() - t:.0f} s"); o = game.light_mesh(f"SM_Enemy_{name}", d, tris, size); game.bake(o, d, str(out/"Textures"), size, m.VOXEL*4); print(f"  baked, {time.time() - t:.0f} s")
    game.export(o, str(out/f"SM_Enemy_{name}")); h = float(d["v"][:, 2].max()); studio.stage(h); V = m.VIEW
    for shot, (az, el, k, tg) in m.SHOTS.items():
        if QUICK and shot in ("Front", "Back"):
            continue
        dst = Path("/tmp/prev")/f"{name}_{shot}.jpg" if QUICK else out/f"{shot}.jpg"
        studio.shoot(dst, tg or V["target"], V["dist"]*k, az, el, (800, 800) if QUICK else (1100, 1100), 14 if QUICK else 28)
    print(f"  done, {time.time() - t:.0f} s")
    rep = ROOT/"report.json"; r = json.loads(rep.read_text()) if rep.exists() else {}; r = r if isinstance(r, dict) else {}
    r[f"SM_Enemy_{name}"] = dict(tris=len(o.data.polygons), dims_m=[round(x, 3) for x in o.dimensions], texture=size, sculpt_verts=len(d["v"]))
    rep.write_text(json.dumps(r, indent=1, sort_keys=True))


def lineup():
    studio.reset(); y = 0.0; objs = []
    for key, dy in (("gnawling", 0.0), ("sporemaw", 1.7), ("husk", 2.15), ("broodtyrant", 2.65)):
        name = KIT[key][0]
        with bpy.data.libraries.load(str(ROOT/name/f"SM_Enemy_{name}.blend")) as (src, dst):
            dst.objects = [f"SM_Enemy_{name}"]
        o = dst.objects[0]; bpy.context.collection.objects.link(o); y += dy; o.location = (0, y, 0); o.rotation_euler = (0, 0, 0.35); objs.append(o)
    for o in objs:
        o.location.y -= y/2
    studio.stage(3.4); studio.shoot(ROOT/"Lineup.png", (0.4, 0.35, 1.42), 16.5, 0, 4, (2400, 1000), 40, lens=62)


if __name__ == "__main__":
    a = sys.argv[1:]
    for k in ([x for x in a if x in KIT] or ([] if "--lineup" in a else list(KIT))):
        one(k)
    if not a or "--lineup" in a:
        lineup()
