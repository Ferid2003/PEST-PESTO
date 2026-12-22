"""Texel-scale detail: pores, creases, capillaries, muscle strands, bone grain and metal scratches.

The sculpt's voxels are a few millimetres wide, too coarse for skin. This pass works on the baked maps instead: it finds
the 3D position of every texel, evaluates fine relief there, tilts the normal map by its slope and tints colour and
roughness to match. Working in 3D means there are no seams between UV charts.
"""
import bpy
import numpy as np
from numba import njit, prange
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from .noise import fbm, cells
from .anatomy import HIDE, MUSCLE, BONE, HORN, TEETH, GORE, GLOW, IRON, CHITIN, SAC, CLAW, LEATHER, DIM

GROUPS = [(HIDE, LEATHER), (MUSCLE, GORE), (BONE, TEETH), (HORN, CLAW, CHITIN), (IRON,), (SAC,), (GLOW, DIM)]


@njit(cache=True)
def _raster(uv, P, size, tri):
    """Triangle index per texel (-1 where empty). uv in texels, (n,3,2)."""
    for t in range(len(uv)):
        ax, ay, bx, by, cx, cy = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]
        det = (bx - ax)*(cy - ay) - (cx - ax)*(by - ay)
        if abs(det) < 1e-9:
            continue
        for y in range(max(0, int(min(ay, by, cy) - 1)), min(size - 1, int(max(ay, by, cy) + 1)) + 1):
            for x in range(max(0, int(min(ax, bx, cx) - 1)), min(size - 1, int(max(ax, bx, cx) + 1)) + 1):
                px, py = x + 0.5 - ax, y + 0.5 - ay
                b = (px*(cy - ay) - (cx - ax)*py)/det; c = ((bx - ax)*py - px*(by - ay))/det
                if b >= -1e-4 and c >= -1e-4 and b + c <= 1.0001:
                    tri[y, x] = t


def _texels(o, size):
    """Position and unit steps along U and V for every covered texel."""
    me = o.data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(np.float64)
    f = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", f); uv = np.empty(len(me.loops)*2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2).astype(np.float64)*size; P = v[f].reshape(-1, 3, 3)
    tri = np.full((size, size), -1, np.int32); _raster(uv, P, size, tri); at = np.flatnonzero(tri.ravel() >= 0); t = tri.ravel()[at]
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; det = e1[:, 0]*e2[:, 1] - e2[:, 0]*e1[:, 1]; det[np.abs(det) < 1e-9] = 1e-9
    d1, d2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    Pu = (d1*e2[:, 1:] - d2*e1[:, 1:])/det[:, None]; Pv = (d2*e1[:, :1] - d1*e2[:, :1])/det[:, None]
    x = at % size + 0.5 - uv[t, 0, 0]; y = at//size + 0.5 - uv[t, 0, 1]
    step = float(np.median(np.linalg.norm(Pu, axis=1))); unit = lambda a: a/(np.linalg.norm(a, axis=1)[:, None] + 1e-12)
    return at, P[t, 0] + Pu[t]*x[:, None] + Pv[t]*y[:, None], unit(Pu)[t].astype(np.float32), unit(Pv)[t].astype(np.float32), step


def sstep(a, b, x):
    t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)


def _relief(g, p, ax, s, tint=False):
    """Height in metres for group g at points p. s = size of the finest feature. tint=True also returns (dark, red, gloss)."""
    al = np.einsum('ij,ij->i', p, ax)[:, None]*ax                                          # part along the limb: squashing it draws strands
    if g == 0:                                                                             # hide: creased plates, pores, capillaries
        w = p + 0.006*np.column_stack([fbm(p, 60.0, 2, 201), fbm(p, 60.0, 2, 202), fbm(p, 60.0, 2, 203)])
        c = cells(w - 0.45*al, 0.11/s, 211); crease = sstep(0.16, 0.0, c[:, 1] - c[:, 0]); q = cells(w, 0.26/s, 212); fine = sstep(0.22, 0.0, q[:, 1] - q[:, 0])
        por = cells(p, 0.17/s, 213); pore = sstep(0.30, 0.12, por[:, 0])*(por[:, 2] > 0.45); area = sstep(-0.25, 0.35, fbm(p, 9.0, 2, 214))
        h = s*(-0.62*crease*(0.35 + 0.65*area) - 0.30*fine - 0.55*pore*(1 - 0.5*area))
        if tint:
            cap = sstep(0.90, 0.985, fbm(w, 0.028/s, 2, 215, 0.4, True))*sstep(-0.1, 0.35, fbm(p, 6.0, 2, 216))
            return h, 0.42*crease*(0.35 + 0.65*area) + 0.20*fine + 0.45*pore, 0.55*cap, 0.13*(1 - crease)*(c[:, 2] - 0.3)
        return h
    if g == 1:                                                                             # flesh: fine strands with wet highlights
        k = p - 0.94*al; a = fbm(k, 0.16/s, 2, 221, 0.6, True); h = 0.85*s*a
        return (h, 0.42*(1 - a), 0*a, 0.10*a) if tint else h
    if g == 2:                                                                             # bone: grain, hairline cracks, pits
        k = p - 0.88*al; a = fbm(k, 0.12/s, 2, 231, 0.5, True); w = p + 0.01*np.column_stack([fbm(p, 40.0, 3, 232), fbm(p, 40.0, 3, 233), fbm(p, 40.0, 3, 234)])
        c = cells(w - 0.5*al, 0.035/s, 235); cr = sstep(0.05, 0.0, c[:, 1] - c[:, 0])*sstep(-0.1, 0.3, fbm(p, 11.0, 2, 236)); q = cells(p, 0.2/s, 237)
        pit = sstep(0.34, 0.12, q[:, 0])*sstep(0.0, 0.4, fbm(p, 14.0, 2, 238)); h = s*(0.30*a - 0.9*cr - 0.55*pit)
        return (h, 0.16*(1 - a) + 0.65*cr + 0.45*pit, 0*a, 0.05*a) if tint else h
    if g == 3:                                                                             # horn, claw, shell: long fibres and chips
        k = p - 0.92*al; a = fbm(k, 0.14/s, 3, 241, 0.55, True); q = cells(p, 0.09/s, 242); chip = sstep(0.30, 0.1, q[:, 0])*(q[:, 2] > 0.7); h = s*(0.6*a - 0.6*chip)
        return (h, 0.34*(1 - a) + 0.2*chip, 0*a, 0.08*a) if tint else h
    if g == 4:                                                                             # iron: pitting and scratches
        q = cells(p, 0.15/s, 251); pit = sstep(0.36, 0.1, q[:, 0])*sstep(-0.1, 0.3, fbm(p, 22.0, 3, 252)); d = np.array([0.55, 0.62, 0.56]); k = p - 0.97*(p @ d)[:, None]*d
        sc = sstep(0.93, 0.99, fbm(k, 0.07/s, 2, 253, 0.4, True)); h = s*(-0.6*pit - 0.3*sc + 0.2*fbm(p, 0.12/s, 2, 254))
        return (h, 0.45*pit - 0.35*sc, 0*sc, 0.12*sc - 0.1*pit) if tint else h
    if g == 5:                                                                             # sack: thin vessels under a stretched skin
        w = p + 0.012*np.column_stack([fbm(p, 30.0, 2, 261), fbm(p, 30.0, 2, 262), fbm(p, 30.0, 2, 263)]); n = sstep(0.86, 0.98, fbm(w, 0.022/s, 3, 264, 0.45, True))
        q = cells(p, 0.2/s, 265); h = s*(0.6*n - 0.25*sstep(0.25, 0.0, q[:, 1] - q[:, 0]))
        return (h, 0.45*n, 0.3*n, 0.06*(1 - n)) if tint else h
    z = np.zeros(len(p), np.float32); return (z, z, z, z) if tint else z


def _get(im):
    a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)


def add(o, d, imgs, size, strength=1.3):
    """Write the detail into the baked images `imgs` (BC, N, ORM) of object `o`. `d` is the finished sculpt."""
    at, P, U, V, step = _texels(o, size); s = float(np.clip(step*1.5, 0.0010, 0.0028)); print(f"  detail: texel {step*1000:.2f} mm, {len(at)/size**2:.0%} of the map used")
    dist, near = cKDTree(d["v"]).query(P.astype(np.float32), k=3, workers=-1); w = 1/(dist + 1e-5); w = (w/w.sum(1)[:, None]).astype(np.float32); del dist
    torn = (d["torn"][near]*w).sum(1); mat = d["mat"][near]; ax = d["axis"][near[:, 0]].astype(np.float64)
    gu = np.zeros(len(at), np.float32); gv = gu.copy(); dark = gu.copy(); red = gu.copy(); gloss = gu.copy(); eps = step*0.75
    for g, mats in enumerate(GROUPS):
        k = (np.isin(mat, mats)*w).sum(1); hide = k*0 if g != 1 else (np.isin(mat, (HIDE,))*w).sum(1)
        k = k*(1 - torn*(np.isin(mat, (HIDE,))*w).sum(1)) if g == 0 else k + hide*torn                     # torn hide shows flesh
        i = np.flatnonzero(k > 0.02)
        for i in np.array_split(i, max(1, len(i)//1500000)):
            if not len(i):
                continue
            p, a = P[i], ax[i]; h, dk, rd, gl = _relief(g, p, a, s, True); kk = k[i]
            gu[i] += kk*(_relief(g, p + U[i]*eps, a, s) - h)/eps; gv[i] += kk*(_relief(g, p + V[i]*eps, a, s) - h)/eps
            dark[i] += kk*dk; red[i] += kk*rd; gloss[i] += kk*gl
    fill = None
    for key in ("N", "BC", "ORM"):
        a = _get(imgs[key])
        if key == "N":
            n = a[at, :3]*2 - 1; z = np.maximum(n[:, 2], 0.15); lim = 1.3
            n = np.column_stack([n[:, 0]/z - np.clip(gu*strength, -lim, lim), n[:, 1]/z - np.clip(gv*strength, -lim, lim), np.ones(len(at), np.float32)])
            a[at, :3] = n/np.linalg.norm(n, axis=1)[:, None]*0.5 + 0.5
        elif key == "BC":
            c = a[at, :3]*(1 - 0.55*np.clip(dark, -0.6, 1))[:, None]; r = np.clip(red, 0, 1)[:, None]*0.6; a[at, :3] = np.clip(c*(1 - r) + np.array([0.36, 0.10, 0.11], np.float32)*r, 0, 1)
        else:
            a[at, 0] *= 1 - 0.35*np.clip(dark, 0, 1); a[at, 1] = np.clip(a[at, 1] - gloss + 0.12*np.clip(dark, 0, 1), 0.08, 1)
        if fill is None:                                                                   # spread the edge texels outward so mip-maps don't bleed
            free = np.ones(size*size, bool); free[at] = False; dd, ix = distance_transform_edt(free.reshape(size, size), return_indices=True)
            to = np.flatnonzero(((dd > 0) & (dd <= 8)).ravel()); src = (ix[0].ravel()[to]*size + ix[1].ravel()[to]); fill = (to, src); del dd, ix
        a[fill[0]] = a[fill[1]]; imgs[key].pixels.foreach_set(a.ravel()); imgs[key].update()
