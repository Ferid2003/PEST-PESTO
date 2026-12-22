"""Quick look at the dense sculpt, before any game mesh: python preview.py husk [voxel scale] [az,el,dist scale,x,y,z ...]"""
import importlib, sys, time
import numpy as np
from sculpt import surface, studio

name = sys.argv[1]; k = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; out = f"/tmp/prev/{name}"
m = importlib.import_module(name); t = time.time(); S = m.build(); vx = m.VOXEL*k
v, f, vol, lo = S.mesh(vx); print("volume", vol.shape, round(time.time() - t, 1))
d = surface.finish(S, v, f, vol, lo, vx, m.LOOK); print("surface", round(time.time() - t, 1), d["v"].min(0), d["v"].max(0))
np.savez(out + ".npz", **d); studio.reset(); o = studio.to_object(name, d); studio.vertex_material(o); studio.stage(d["v"][:, 2].max())
V = m.VIEW
views = [tuple(map(float, a.split(","))) for a in sys.argv[3:]] or [(32, 6, 1), (90, 4, 1), (200, 14, 1)]
for i, w in enumerate(views):
    tg = w[3:6] if len(w) > 3 else V["target"]
    studio.shoot(f"{out}_{i}.jpg", tg, V["dist"]*w[2], w[0], w[1], (640, 640), 12); print("shot", i, round(time.time() - t, 1))
