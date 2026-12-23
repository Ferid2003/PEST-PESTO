"""Soft Ink kit: numpy geometry with real UVs, soft edges, wear and dirt masks, plus the Blender material.

A Prim is one closed or open shape. A Build collects prims into one mesh with material slots MI_SI_<Name>.
Units are metres, Z up. Vertex colour: R = 1 - edge wear, G = 1 - dirt, B = part variation.
"""
import json, math, random, sys
from pathlib import Path
import numpy as np
import bpy

HERE = Path(__file__).resolve().parent
TEX = HERE.parent.parent / "SoftInk" / "Textures"
MATS = {k: v for k, v in json.loads((HERE / "materials.json").read_text()).items() if not k.startswith("_")}
pi = math.pi


# ------------------------------------------------------------------ transforms
def T(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = (x, y, z); return m
def S(x=1, y=None, z=None): m = np.eye(4); m[0, 0] = x; m[1, 1] = x if y is None else y; m[2, 2] = x if z is None else z; return m
def _r(i, j, a): m = np.eye(4); a = math.radians(a); c, s = math.cos(a), math.sin(a); m[i, i] = c; m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def RX(a): return _r(1, 2, a)
def RY(a): return _r(2, 0, a)
def RZ(a): return _r(0, 1, a)
def frame(o, x, y, z): m = np.eye(4); m[:3, 0] = x; m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = o; return m


def look(o, d, up=(0, 0, 1)):
    """Frame at o with local Z along d."""
    z = np.asarray(d, float); z /= np.linalg.norm(z); u = np.asarray(up, float)
    if abs(z @ u) > 0.98: u = np.array([1.0, 0, 0])
    x = np.cross(u, z); x /= np.linalg.norm(x); return frame(o, x, np.cross(z, x), z)


# ------------------------------------------------------------------ noise
_P = np.random.RandomState(3).permutation(256); _P = np.concatenate([_P, _P, _P])
_V = np.random.RandomState(5).rand(256)


def noise(p, f=1.0, seed=0):
    """Smooth value noise in 0..1 for an (n,3) array."""
    p = np.asarray(p, float) * f + seed * 17.31; i = np.floor(p).astype(int); t = p - i; t = t * t * (3 - 2 * t); i &= 255; r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _V[_P[_P[_P[i[:, 0] + dx] + i[:, 1] + dy] + i[:, 2] + dz] % 256]
                r = r + h * (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
    return r


def fbm(p, f=1.0, seed=0, o=3): return sum(noise(p, f * 2 ** k, seed + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))


# ------------------------------------------------------------------ prims
class Prim:
    def __init__(s, V, F, UV=None, N=None, W=None, angle=40):
        s.V = np.asarray(V, float)
        s.tot = np.array([len(f) for f in F]); s.L = np.concatenate([np.asarray(f) for f in F]).astype(int)
        s.fl = np.repeat(np.arange(len(s.tot)), s.tot)
        s.UV = np.zeros((len(s.L), 2)) if UV is None else np.asarray(UV, float)
        s.W = np.zeros(len(s.L)) if W is None else np.asarray(W, float)
        s.G = np.ones(len(s.L))
        s.N = N if N is not None else s.normals(angle)

    def fnormals(s):
        st = np.concatenate([[0], np.cumsum(s.tot)[:-1]]); nx = np.arange(len(s.L)) + 1; nx[np.cumsum(s.tot) - 1] = st
        a, b = s.V[s.L], s.V[s.L[nx]]; n = np.zeros((len(s.tot), 3)); np.add.at(n, s.fl, np.cross(a, b)); return n

    def normals(s, angle=40):
        """Area-weighted normals, split where faces meet at more than `angle` degrees."""
        fn = s.fnormals(); ln = fn[s.fl]; u = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); lu = u[s.fl]
        out = np.zeros((len(s.L), 3)); o = np.argsort(s.L, kind="stable"); vs = s.L[o]
        st = np.concatenate([[0], np.flatnonzero(np.diff(vs)) + 1]); cnt = np.diff(np.concatenate([st, [len(vs)]])); ca = math.cos(math.radians(angle))
        for c in np.unique(cnt):
            g = o[st[cnt == c][:, None] + np.arange(c)]                     # groups of loops at one vertex
            A, U = ln[g], lu[g]; ok = np.einsum("gik,gjk->gij", U, U) >= ca
            out[g] = np.einsum("gij,gjk->gik", ok.astype(float), A)
        l = np.linalg.norm(out, axis=1, keepdims=True); return np.where(l > 1e-12, out / np.maximum(l, 1e-12), [0, 0, 1.0])

    def copy(s):
        q = object.__new__(Prim); q.__dict__ = {k: v.copy() for k, v in s.__dict__.items()}; return q

    def flip(s):
        """Same surface seen from the other side."""
        e = np.cumsum(s.tot); o = np.repeat(2 * e - s.tot - 1, s.tot) - np.arange(len(s.L)); q = s.copy()
        for k in ("L", "UV", "W", "G"): setattr(q, k, getattr(s, k)[o])
        q.N = -s.N[o]; return q

    def warp(s, fn, angle=None):
        """Move vertices with fn(V). Pass an angle to rebuild normals, else they are kept."""
        s.V = np.asarray(fn(s.V.copy()), float)
        if angle is not None: s.N = s.normals(angle)
        return s

    def boxuv(s, along=2):
        """Planar UVs in metres from the main normal axis, with the V direction along `along`."""
        n = np.abs(s.fnormals()); ax = n.argmax(1)[s.fl]; P = s.V[s.L]; uv = np.zeros((len(P), 2))
        for a in range(3):
            o = [i for i in range(3) if i != a]; v = along if along != a else o[1]; u = [i for i in o if i != v][0]; m = ax == a
            uv[m] = P[m][:, [u, v]]
        s.UV = uv; return s


def box(w, d, h, r=0.012, n=1, base=True):
    """Soft-edged box centred in X and Y, standing on Z=0. Lit faces stay flat, the bevel catches the light.
    n cuts the longest axis so the piece can bend."""
    r = min(r, w * .3, d * .3, h * .3); half = np.array([w, d, h]) / 2; ax = int(np.argmax(half)); V, F, N, W = [], [], [], []; idx = {}
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            cuts = {k: np.linspace(-1, 1, (n if k == ax else 1) + 1) for k in (b, c)}
            for i, u in enumerate(cuts[b]):
                for j, v in enumerate(cuts[c]):
                    p = np.zeros(3); p[a] = s * half[a]; p[b] = u * (half[b] - r); p[c] = v * (half[c] - r); idx[a, s, i, j] = len(V); V.append(p); e = np.zeros(3); e[a] = s; N.append(e)
            for i in range(len(cuts[b]) - 1):
                for j in range(len(cuts[c]) - 1):
                    q = [idx[a, s, i, j], idx[a, s, i + 1, j], idx[a, s, i + 1, j + 1], idx[a, s, i, j + 1]]; F.append(q if s > 0 else q[::-1]); W += [0] * 4
    lim = lambda k: n if k == ax else 1
    def vid(a, s, co):                       # vertex on face (a, s) at grid coordinates {axis: index}
        b, c = (a + 1) % 3, (a + 2) % 3; return idx[a, s, co[b], co[c]]
    for a in range(3):                       # edges parallel to axis a
        b, c = (a + 1) % 3, (a + 2) % 3
        for sb in (-1, 1):
            for sc in (-1, 1):
                for i in range(lim(a)):
                    eb, ec = (lim(b) if sb > 0 else 0), (lim(c) if sc > 0 else 0)
                    q = [vid(b, sb, {a: i, c: ec}), vid(b, sb, {a: i + 1, c: ec}), vid(c, sc, {a: i + 1, b: eb}), vid(c, sc, {a: i, b: eb})]
                    F.append(q[::-1] if sb * sc > 0 else q); W += [1] * 4
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                co = {0: lim(0) if sx > 0 else 0, 1: lim(1) if sy > 0 else 0, 2: lim(2) if sz > 0 else 0}
                q = [vid(0, sx, co), vid(1, sy, co), vid(2, sz, co)]; F.append(q if sx * sy * sz > 0 else q[::-1]); W += [1] * 3
    V = np.array(V); N = np.array(N); L = np.concatenate(F)
    p = Prim(V, F, N=N[L], W=W); p.boxuv(ax)
    if base: p.V[:, 2] += h / 2
    return p


def grid(P, uv=None, closed_u=False, angle=40, flip=False):
    """Surface from an (nv, nu, 3) array of points."""
    P = np.asarray(P, float); nv, nu = P.shape[:2]; F, UV = [], []
    if uv is None:
        du = np.linalg.norm(np.diff(np.concatenate([P, P[:, :1]], 1), axis=1), axis=2).mean(0); dv = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
        cu, cv = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
    else: cu, cv = uv
    for j in range(nv - 1):
        for i in range(nu if closed_u else nu - 1):
            k = (i + 1) % nu; q = [j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i]; t = [(cu[i], cv[j]), (cu[i + 1], cv[j]), (cu[i + 1], cv[j + 1]), (cu[i], cv[j + 1])]
            F.append(q[::-1] if flip else q); UV += t[::-1] if flip else t
    return Prim(P.reshape(-1, 3), F, UV, angle=angle)


def merge(ps):
    q = ps[0].copy()
    for p in ps[1:]:
        o, fo = len(q.V), len(q.tot); q.V = np.concatenate([q.V, p.V]); q.L = np.concatenate([q.L, p.L + o]); q.fl = np.concatenate([q.fl, p.fl + fo])
        for k in ("tot", "UV", "W", "G", "N"): setattr(q, k, np.concatenate([getattr(q, k), getattr(p, k)]))
    return q


def lathe(prof, seg=24, angle=40, cap=True):
    """Turned shape from (radius, z) points, listed from the bottom up along the outside."""
    a = np.arange(seg) * 2 * pi / seg; P = np.array([[(r * math.cos(t), r * math.sin(t), z) for t in a] for r, z in prof])
    ps = [grid(P, closed_u=True, angle=angle)]
    for j, up in ((0, False), (-1, True)):
        if cap and prof[j][0] > 1e-4:
            r, z = prof[j]; V = [(r * math.cos(t), r * math.sin(t), z) for t in a]; f = list(range(seg)); ps.append(Prim(V, [f if up else f[::-1]], [(v[0], v[1]) for v in (V if up else V[::-1])]))
    return merge(ps)


def tube(path, r, seg=8, cap=True, angle=60, wob=0, seed=0):
    """Round bar along a path. r may be a list."""
    path = np.asarray(path, float); n = len(path); r = np.full(n, r) if np.isscalar(r) else np.asarray(r, float)
    t = np.gradient(path, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    u = np.array([0, 0, 1.0]) if abs(t[0][2]) < .9 else np.array([1.0, 0, 0]); x = np.cross(u, t[0]); x /= np.linalg.norm(x); rings = []
    a = np.arange(seg) * 2 * pi / seg
    for i in range(n):
        x = x - t[i] * (x @ t[i]); x /= np.linalg.norm(x); y = np.cross(t[i], x); k = np.ones(seg)
        if wob: k = 1 + wob * (fbm(np.stack([np.cos(a) * 2, np.sin(a) * 2, np.full(seg, i * .6)], 1), 1, seed) - .5) * 2
        rings.append(path[i] + (np.cos(a) * r[i] * k)[:, None] * x + (np.sin(a) * r[i] * k)[:, None] * y)
    ps = [grid(np.array(rings), closed_u=True, angle=angle)]
    if cap:
        for j, up in ((0, False), (n - 1, True)):
            if r[j] > 1e-3: f = list(range(seg)); ps.append(Prim(rings[j], [f if up else f[::-1]], [(math.cos(v) * r[j], math.sin(v) * r[j]) for v in (a if up else a[::-1])]))
    return merge(ps)


def cubesphere(n=4):
    V, F, k = [], [], {}
    def vid(p):
        q = tuple(np.round(p, 6));
        if q not in k: k[q] = len(V); V.append(p)
        return k[q]
    g = np.linspace(-1, 1, n + 1)
    for a in range(3):
        for s in (-1, 1):
            for i in range(n):
                for j in range(n):
                    q = []
                    for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = np.zeros(3); p[a] = s; p[(a + 1) % 3] = g[u]; p[(a + 2) % 3] = g[v]; q.append(vid(p))
                    F.append(q if s > 0 else q[::-1])
    return np.array(V), F


def stone(w, d, h, seed=0, n=4, round_=.42, rough=.10, angle=50, flat=None):
    """A worn stone block: rounded box with uneven faces. round_ 0 = box, 1 = ball. Stands on Z=0."""
    V, F = cubesphere(n); s = V / np.linalg.norm(V, axis=1, keepdims=True); P = V * (1 - round_) + s * round_ * 1.12
    P = P + s * ((fbm(P + seed * 3.7, .9, seed, 2) - .5) * 2 * rough)[:, None]
    P *= np.array([w, d, h]) / 2 / np.abs(P).max(0)
    p = Prim(P, F, angle=angle).boxuv(0); e = np.abs(V).copy(); e.sort(1); p.W = np.clip((e[:, 1] - .8) * 4, 0, 1)[p.L] * .7; p.V[:, 2] += h / 2; return p


def rock(r, seed=0, n=7, squash=(1, .8, .62), angle=32):
    """Weathered boulder with planar breaks."""
    V, F = cubesphere(n); s = V / np.linalg.norm(V, axis=1, keepdims=True); R = np.random.RandomState(seed); rad = np.full(len(s), 1.0)
    for _ in range(13):
        d = R.normal(size=3); d /= np.linalg.norm(d); c = R.uniform(.66, .92); k = s @ d; rad = np.where(k > 1e-3, np.minimum(rad, c / np.maximum(k, 1e-3)), rad)
    rad *= 1 + (fbm(s * 2 + seed, 1.4, seed, 3) - .5) * .20; P = s * rad[:, None] * r * np.array(squash); p = Prim(P, F, angle=angle).boxuv(0)
    p.W = np.clip((rad[p.L] - .86) * 5, 0, 1) * .8; P[:, 2] += r * squash[2] * .72; p.V = P; return p


def leafcard(w, h, cell, bend=.25, nseg=3, cup=.0):
    """Atlas card standing on its base at the origin, facing -Y, leaning to +Y by `bend`."""
    cx, cy = cell % 4, cell // 4; m = .006; u0, u1 = cx / 4 + m, (cx + 1) / 4 - m; v1, v0 = 1 - cy / 4 - m * .5, 1 - (cy + 1) / 4 + m * .5; P, U = [], []
    for j in range(nseg + 1):
        t = j / nseg; a = bend * t * 1.6; P.append([(-w / 2, h * bend * t * t * .8 + cup * w, h * t * (1 - .25 * abs(bend) * t)), (0, h * bend * t * t * .8, h * t * (1 - .25 * abs(bend) * t)), (w / 2, h * bend * t * t * .8 + cup * w, h * t * (1 - .25 * abs(bend) * t))]); U.append([(u, v0 + (v1 - v0) * t) for u in (u0, (u0 + u1) / 2, u1)])
    P, U = np.array(P), np.array(U); p = grid(P, angle=180); uv = []
    for j in range(nseg):
        for i in range(2): uv += [U[j][i], U[j][i + 1], U[j + 1][i + 1], U[j + 1][i]]
    p.UV = np.array(uv); return p


def leaf(w, h, cell, droop=60, lift=10, cup=.15, wave=0., nu=4, nv=6, seed=0):
    """A curved crop leaf from the atlas: grows from the origin towards -Y, starts `lift` degrees off vertical and droops by `droop`
    degrees over its length. cup folds it along the midrib, wave ruffles the rim."""
    cx, cy = cell % 4, cell // 4; m = .004; u0, u1 = cx / 4 + m, (cx + 1) / 4 - m; v0, v1 = 1 - (cy + 1) / 4 + m * .3, 1 - cy / 4 - m * .3; a = math.radians(lift); y = z = 0.; P = []; U = []
    for j in range(nv + 1):
        t = j / nv; row = []
        for i in range(nu + 1):
            s = 1 - i / nu * 2; c = cup * w * abs(s) ** 1.5 * .5 + (wave * w * math.sin(t * 13 + s * 4 + seed) * abs(s) ** 2 * t if wave else 0); row.append((s * w / 2 * (1 - .25 * cup * abs(s)), -y + c * math.cos(a), z + c * math.sin(a)))
        P.append(row); U.append([(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * t) for i in range(nu + 1)]); a += math.radians(droop) / nv; y += math.sin(a) * h / nv; z += math.cos(a) * h / nv
    p = grid(np.array(P), angle=180); p.UV = np.array([U[j + b][i + d] for j in range(nv) for i in range(nu) for d, b in ((0, 0), (1, 0), (1, 1), (0, 1))]); return p


_GLB = {}
def glb(path):
    """Read an older asset as [(material, Prim)], in metres, Z up."""
    if path not in _GLB:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path)); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); out = []
        for o in new:
            if o.type != "MESH": continue
            me = o.data; M = np.array(o.matrix_world); V = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]; Nn = np.array([c.vector for c in me.corner_normals]) @ np.linalg.inv(M[:3, :3]); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); uv = np.array([d.uv for d in me.uv_layers[0].data]) if me.uv_layers else np.zeros((len(me.loops), 2)); flip = np.linalg.det(M[:3, :3]) < 0
            for mi, mt in enumerate(me.materials):
                F, U, Q = [], [], []
                for p in me.polygons:
                    if p.material_index == mi: ix = list(p.loop_indices)[::-1 if flip else 1]; F.append([me.loops[i].vertex_index for i in ix]); U += [uv[i] for i in ix]; Q += [Nn[i] for i in ix]
                if F: out.append((mt.name.split(".")[0], Prim(V, F, U, np.array(Q))))
        for o in new: bpy.data.objects.remove(o)
        _GLB[path] = out
    return [(m, p.copy()) for m, p in _GLB[path]]


# ------------------------------------------------------------------ build
class Build:
    def __init__(s, name, seed=1): s.name = name; s.r = random.Random(seed); s.items = []; s.stack = [np.eye(4)]

    def push(s, m): s.stack.append(s.stack[-1] @ m); return s
    def pop(s): s.stack.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def at(s, x=0, y=0, z=0, rz=0): return s.push(T(x, y, z) @ RZ(rz))

    def add(s, p, mat, m=None, b=None, dirt=0.0, wear=1.0, uvrand=True):
        """dirt adds an even layer; use ground() for dirt that climbs from the floor."""
        M = s.stack[-1] if m is None else s.stack[-1] @ m; A = M[:3, :3]; V = p.V @ A.T + M[:3, 3]; I = np.linalg.inv(A); N = p.N @ I
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); L, UV, W, G = p.L, p.UV, p.W, p.G; tot = p.tot
        if np.linalg.det(A) < 0:
            e = np.cumsum(tot); st = e - tot; o = np.concatenate([np.arange(b_ - 1, a_ - 1, -1) for a_, b_ in zip(st, e)]); L, UV, N, W, G = L[o], UV[o], N[o], W[o], G[o]
        if uvrand and not MATS[mat].get("atlas") and not MATS[mat].get("tex"): UV = UV + [s.r.random() * 3, s.r.random() * 3]
        b = s.r.random() if b is None else b
        s.items.append((mat, V, L, tot, UV, N, np.stack([1 - np.clip(W * wear, 0, 1), np.clip(G - dirt, 0, 1), np.full(len(L), b)], 1))); return s

    def ground(s, h=.35, amt=.8, z=0):
        """Dirt that fades out h metres above z, broken up by noise."""
        for mat, V, L, tot, UV, N, C in s.items:
            P = V[L]; k = np.clip(1 - (P[:, 2] - z) / h - (fbm(P, 2.3, 4, 2) - .5) * .8, 0, 1); C[:, 1] = np.minimum(C[:, 1], 1 - k * amt)
        return s

    def tris(s): return int(sum((i[3] - 2).sum() for i in s.items))

    def bounds(s): V = np.concatenate([i[1] for i in s.items]); return V.min(0), V.max(0)

    def object(s, link=True):
        names = sorted({i[0] for i in s.items}); me = bpy.data.meshes.new(s.name); o = 0; Vs, Ls = [], []
        for i in s.items: Vs.append(i[1]); Ls.append(i[2] + o); o += len(i[1])
        V = np.concatenate(Vs); L = np.concatenate(Ls); tot = np.concatenate([i[3] for i in s.items]); mi = np.concatenate([np.full(len(i[3]), names.index(i[0])) for i in s.items])
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set("vertex_index", L.astype(np.int32))
        me.polygons.add(len(tot)); me.polygons.foreach_set("loop_start", (np.cumsum(tot) - tot).astype(np.int32)); me.polygons.foreach_set("material_index", mi.astype(np.int32))
        me.update(calc_edges=True); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.concatenate([i[4] for i in s.items]).astype(np.float32).ravel())
        C = np.concatenate([i[6] for i in s.items]); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color_srgb" if hasattr(ca.data[0], "color_srgb") else "color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
        for n in names: me.materials.append(material(n))
        me.polygons.foreach_set("use_smooth", np.ones(len(tot), bool)); me.normals_split_custom_set(np.concatenate([i[5] for i in s.items]).astype(np.float32).tolist()); ob = bpy.data.objects.new(s.name, me)
        if link: bpy.context.scene.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ material
def srgb(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)


def img(f, data=True):
    i = bpy.data.images.get(f) or bpy.data.images.load(str(TEX / f)); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i


def material(name):
    """The Blender twin of M_SoftInk_Master / M_SoftInk_Foliage. Keep the maths in step with softink_materials.py."""
    full = "MI_SI_" + name
    if full in bpy.data.materials: return bpy.data.materials[full]
    P = MATS[name]; m = bpy.data.materials.new(full); m.use_nodes = True; nt = m.node_tree; nd = nt.nodes; ln = nt.links; bs = nd["Principled BSDF"]
    def N(t, **k):
        n = nd.new("ShaderNode" + t)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def M(op, a, b=0., c=None, clamp=False):
        n = N("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: ln.new(v, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, b, mode="MIX"):
        n = N("Mix", data_type="RGBA", blend_type=mode); i = [n.inputs[0], n.inputs[6], n.inputs[7]]
        for s_, v in zip(i, (f, a, b)):
            if isinstance(v, (int, float)): s_.default_value = v
            elif isinstance(v, tuple): s_.default_value = v
            else: ln.new(v, s_)
        return n.outputs[2]
    if P.get("glass"):                               # clear glass and drinks (Unreal: M_SoftInk_Glass)
        bs.inputs["Base Color"].default_value = srgb(P["tint"]); bs.inputs["Roughness"].default_value = P["rough"][0]; bs.inputs["Transmission Weight"].default_value = P["glass"]; bs.inputs["IOR"].default_value = P.get("ior", 1.2); return m
    if P.get("tex"):                                 # the hand-painted trattoria set keeps its own texture
        im = bpy.data.images.load(str(HERE.parents[1] / P["tex"]), check_existing=True); t = N("TexImage", image=im); ln.new(t.outputs[0], bs.inputs["Base Color"]); r = bpy.data.images.load(str(HERE.parents[1] / P["orm"]), check_existing=True); r.colorspace_settings.name = "Non-Color"; o = N("TexImage", image=r); s_ = N("SeparateColor"); ln.new(o.outputs[0], s_.inputs[0]); ln.new(s_.outputs[1], bs.inputs["Roughness"]); ln.new(s_.outputs[2], bs.inputs["Metallic"]); return m
    vc = N("Vertex Color".replace(" ", ""), layer_name="Col") if hasattr(bpy.types, "ShaderNodeVertexColor") else N("Attribute", attribute_name="Col")
    sep = N("SeparateColor"); ln.new(vc.outputs[0], sep.inputs[0]); wearv, dirtv, partv = (M("POWER", sep.outputs[i], 1 / 2.2) for i in range(3))   # byte colours are read back as linear
    geo = N("NewGeometry"); ns = N("TexNoise"); ns.inputs["Scale"].default_value = .45; ns.inputs["Detail"].default_value = 3; ln.new(geo.outputs["Position"], ns.inputs["Vector"]); nz = ns.outputs[0]
    uv = N("TexCoord").outputs["UV"]; g = lambda v: (v, v, v, 1.)
    if P.get("atlas"):
        t = N("TexImage", image=img(P["atlas"], False)); base = t.outputs[0]; ln.new(uv, t.inputs[0]); h = .5; rough = P["rough"][0]; a = M("GREATER_THAN", t.outputs[1], .42)
        gn = P.get("gain", 1); base = mix(1., base, tuple(c * gn for c in srgb(P["tint"])[:3]) + (1.,), "MULTIPLY")
    else:
        mp = N("Mapping"); mp.inputs["Scale"].default_value = (1 / P["uv"],) * 3; ln.new(uv, mp.inputs[0]); t = N("TexImage", image=img(f"T_SI_{P['detail']}_D.png")); ln.new(mp.outputs[0], t.inputs[0])
        ds = N("SeparateColor"); ln.new(t.outputs[0], ds.inputs[0]); d, dr, h = ds.outputs; base = srgb(P["tint"])
        if P.get("check"):
            ck = N("TexChecker"); ck.inputs["Scale"].default_value = 1 / P["check"]; ck.inputs["Color1"].default_value = srgb(P["tint"]); ck.inputs["Color2"].default_value = srgb(P["tint2"]); ln.new(uv, ck.inputs[0]); base = ck.outputs[0]
        k = M("ADD", 1 - P["amt"], M("MULTIPLY", d, 2 * P["amt"])); cc = N("CombineColor"); [ln.new(k, cc.inputs[i]) for i in range(3)]; base = mix(1., base, cc.outputs[0], "MULTIPLY")
        rough = M("ADD", P["rough"][0], M("MULTIPLY", dr, P["rough"][1] - P["rough"][0]))
        nm = N("NormalMap"); nm.inputs[0].default_value = P["nrm"]; ti = N("TexImage", image=img(f"T_SI_{P['detail']}_N.png")); ln.new(mp.outputs[0], ti.inputs[0])
        sx = N("SeparateColor"); cx = N("CombineColor"); ln.new(ti.outputs[0], sx.inputs[0]); ln.new(sx.outputs[0], cx.inputs[0]); ln.new(M("SUBTRACT", 1., sx.outputs[1]), cx.inputs[1]); ln.new(sx.outputs[2], cx.inputs[2]); ln.new(cx.outputs[0], nm.inputs[1])
        if P["nrm"]: ln.new(nm.outputs[0], bs.inputs["Normal"])
    # part variation, drift, wear, dirt
    pv = M("ADD", 1 - P["part"], M("MULTIPLY", partv, 1.5 * P["part"])); dv = M("ADD", 1 - P["drift"], M("MULTIPLY", nz, 2 * P["drift"])); k = M("MULTIPLY", pv, dv); cc = N("CombineColor"); ln.new(k, cc.inputs[0]); ln.new(M("POWER", k, 1.12), cc.inputs[1]); ln.new(M("POWER", k, 1.35), cc.inputs[2]); base = mix(1., base, cc.outputs[0], "MULTIPLY")
    if P.get("wear_amt"):
        w = M("SUBTRACT", M("MULTIPLY", M("SUBTRACT", 1., wearv), .55 + .5 * P["wear_amt"]), M("MULTIPLY", h, .62)); w = M("MULTIPLY", w, 3.2 * P["wear_amt"], clamp=True); base = mix(w, base, srgb(P["wear"]))
    if P.get("grime_amt"):
        gm = M("MULTIPLY", M("MULTIPLY", M("SUBTRACT", 1., dirtv), M("SUBTRACT", 1.45, h)), P["grime_amt"], clamp=True); base = mix(gm, base, srgb(P["grime"]))
    ln.new(base, bs.inputs["Base Color"])
    if isinstance(rough, float): bs.inputs["Roughness"].default_value = rough
    else: ln.new(rough, bs.inputs["Roughness"])
    bs.inputs["Metallic"].default_value = P.get("metal", 0); bs.inputs["Coat Weight"].default_value = P.get("coat", 0) * .6; bs.inputs["Coat Roughness"].default_value = .15; bs.inputs["Sheen Weight"].default_value = P.get("sheen", 0) * .5
    if P.get("glow"): ln.new(base, bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = P["glow"]
    if P.get("sss") and not P.get("two"): bs.inputs["Subsurface Weight"].default_value = P["sss"] * .5; bs.inputs["Subsurface Radius"].default_value = (.02, .008, .004); bs.inputs["Subsurface Scale"].default_value = 1
    if P.get("two"):
        tr = N("BsdfTranslucent"); ln.new(mix(1., base, tuple(P.get("trans_tint", (1.25, 1.35, .55))) + (1.,), "MULTIPLY"), tr.inputs[0]); ms = N("MixShader"); ms.inputs[0].default_value = P.get("trans", .34); ln.new(bs.outputs[0], ms.inputs[1]); ln.new(tr.outputs[0], ms.inputs[2]); out = ms.outputs[0]
        if P.get("atlas"):                       # keep the soft crown normals on both sides of a card (Unreal: multiply by TwoSidedSign)
            ge = N("NewGeometry"); vm = N("VectorMath", operation="SCALE"); ln.new(ge.outputs["Normal"], vm.inputs[0]); ln.new(M("SUBTRACT", 1., M("MULTIPLY", ge.outputs["Backfacing"], 2.)), vm.inputs["Scale"]); ln.new(vm.outputs[0], bs.inputs["Normal"]); ln.new(vm.outputs[0], tr.inputs["Normal"]); m.pass_index = 2
        if P.get("atlas"): tp = N("BsdfTransparent"); m2 = N("MixShader"); ln.new(a, m2.inputs[0]); ln.new(tp.outputs[0], m2.inputs[1]); ln.new(out, m2.inputs[2]); out = m2.outputs[0]
        ln.new(out, nd["Material Output"].inputs[0])
    if P.get("ink") == 0: m.pass_index = 3        # floors, paving and cords: no crease lines (Unreal: InkTag 0.20)
    return m


def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)


def export(b, folder):
    """Write <folder>/<name>.fbx (Unreal) and return stats."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); o = b.object(); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=str(folder / f"{b.name}.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="OFF", use_tspace=False, colors_type="SRGB", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
    lo, hi = b.bounds(); return dict(tris=b.tris(), min=lo.round(3).tolist(), max=hi.round(3).tolist(), slots=[m.name for m in o.data.materials])
