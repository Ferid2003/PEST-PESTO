"""Soft Ink farm animals: chicken, cow, sheep, goat, duck, turkey, bee and beehive. Names, pivots, stages and sizes match Art/Blender/Animals.
Animals face +X, Z up, pivot on the ground between the feet. Bodies are smooth unions of muscle shapes, meshed once, then dressed with
fur, wool or feather cards. Animals are never killed: products come from the living adult."""
import sys
from skimage.measure import marching_cubes
from env import plank, nail
from arch import *

REG = {}
def asset(name):
    def d(fn): REG[name] = fn; return fn
    return d


# ------------------------------------------------------------------ smooth bodies
def cap(a, b, ra, rb, sy=1.): return ("c", np.array(a, float), np.array(b, float), ra, rb, sy)
def ell(c, r, ry=0.): return ("e", np.array(c, float), np.array(r, float), ry)
def dist(P, s):
    if s[0] == "c":
        _, a, b, ra, rb, sy = s; q = np.array([1, 1 / sy, 1]); ab = (b - a) * q; pa = (P - a) * q; t = np.clip((pa @ ab) / max(ab @ ab, 1e-9), 0, 1); return np.linalg.norm(pa - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    _, c, r, ry = s; Q = P - c
    if ry: a = math.radians(ry); Q = Q @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    k0 = np.linalg.norm(Q / r, axis=-1); k1 = np.linalg.norm(Q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def field(P, shapes, k, cut=()):
    d = None
    for s in shapes: e = dist(P, s); d = e if d is None else smin(d, e, k)
    for s, kc in cut: d = -smin(-d, dist(P, s), kc)
    return d
def sculpt(shapes, h, k=.05, cut=(), disp=None):
    """Mesh the smooth union on a grid of step h. Returns vertices, faces and outward normals."""
    lo, hi = np.full(3, 9.), np.full(3, -9.)
    for s in shapes:
        if s[0] == "c": r = max(s[3], s[4]); lo = np.minimum(lo, np.minimum(s[1], s[2]) - r); hi = np.maximum(hi, np.maximum(s[1], s[2]) + r)
        else: r = s[2].max() if s[3] else s[2]; lo = np.minimum(lo, s[1] - r); hi = np.maximum(hi, s[1] + r)
    m = h * 3 + (disp[1] if disp else 0); lo -= m; hi += m; ax = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = field(P, shapes, k, cut)
    if disp: band = np.abs(D) < disp[1] * 2 + 2 * h; D = D.copy(); D[band] -= disp[0](P[band])
    V, F, _, _ = marching_cubes(D, 0, spacing=(h,) * 3); V = V + lo; g = np.gradient(D, h); ix = ((V - lo) / h).T; from scipy.ndimage import map_coordinates as mc
    N = np.stack([mc(q, ix, order=1) for q in g], 1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); a, b_, c = (V[F[:, i]] for i in range(3)); fn = np.cross(b_ - a, c - a)
    if ((fn * N[F[:, 0]]).sum(1)).mean() < 0: F = F[:, ::-1]
    return V, F, N
def skin(b, VFN, mat, light=None, dark=None, regions=(), leg_z=0., v=.5):
    """Add a sculpted body. light(P) and dark(P) paint coat markings, regions = [(test(P, N), material)] recolours patches of faces."""
    V, F, N = VFN; C = V[F].mean(1); Nf = N[F].mean(1); own = np.full(len(F), -1)
    for i, (t, _) in enumerate(regions): own[t(C, Nf) & (own < 0)] = i
    for i in range(-1, len(regions)):
        f = F[own == i]
        if not len(f): continue
        u, inv = np.unique(f, return_inverse=True); q = Prim(V[u], inv.reshape(-1, 3), N=N[f.ravel()]); P = V[f.ravel()]; n = np.abs(np.repeat(Nf[own == i], 3, 0)); side = n[:, 1] > n[:, 2]; low = np.repeat(C[own == i][:, 2], 3) < leg_z
        uv = np.stack([np.where(side, P[:, 2], P[:, 1]), -P[:, 0] + .25 * P[:, 2]], 1); uv2 = np.stack([np.where(n[:, 1] > n[:, 0], P[:, 0], P[:, 1]), P[:, 2]], 1); q.UV = np.where(low[:, None], uv2, uv); mt = mat if i < 0 else regions[i][1]
        q.W = np.clip(light(P), 0, 1) if light is not None else np.zeros(len(P)); q.G = 1 - np.clip(dark(P), 0, 1) if dark is not None else np.ones(len(P)); b.add(q, mt, b=v)
ramp = lambda x, a, c: np.clip((x - a) / (c - a), 0, 1)
def blob(P, c, r): return np.clip(1.4 - np.linalg.norm((P - np.array(c)) / np.array(r), axis=1), 0, 1)
def card(b, w, h, cell, m, mat, v=None, **k): from kit import leaf; b.add(leaf(w, h, cell, **k), mat, m, b=v)
def plume(b, p, t, n, w, h, cell, mat, v=None, soft=.88, **k):
    """A feather or tuft on a body: base at p, growing along t, facing out along n. Its shading follows the body, so overlaps stay soft."""
    from kit import leaf; t = np.asarray(t, float); n = np.asarray(n, float); t = t / max(np.linalg.norm(t), 1e-9); y = n - t * (n @ t); y /= max(np.linalg.norm(y), 1e-9); q = leaf(w, h, cell, **k); P = q.V[q.L]; gx = P[:, 0] / w * 1.1; N = np.stack([gx, np.ones(len(P)), np.zeros(len(P))], 1); nl = np.array([np.cross(y, t) @ n, y @ n, t @ n]) / max(np.linalg.norm(n), 1e-9); N = N * (1 - soft) + nl * soft; q.N = N / np.linalg.norm(N, axis=1, keepdims=True); b.add(q, mat, frame(p, np.cross(y, t), y, t), b=v)
def eye(b, p, r, out, lid="Skin", lidr=1.22, sleepy=.35):
    """Glossy eye with an upper and lower lid. out: outward direction."""
    M = look(p, out); b.add(stone(r * 2, r * 2, r * 2, 1, 6, 1, 0, 85), "Eye", M @ T(0, 0, -r)); b.add(stone(r * .34, r * .34, r * .12, 1, 3, 1, 0, 85), "CheeseWhite", M @ T(-r * .32, r * .42, r * .82)) 
    a = np.linspace(-.15, pi + .15, 15)
    for s, dr in ((1, 1 - sleepy), (-1, .95)): b.add(tube([(r * 1.12 * math.cos(q), s * r * dr * math.sin(q), r * .42 * (1 - .5 * abs(math.cos(q)))) for q in a], [r * (.10 + .20 * math.sin(max(0, min(pi, q)))) for q in a], 8, angle=80), lid, M, dirt=.45)
def ear(b, m, l, w, coat, inner="Skin", droop=.25, dirt=0):
    """Leaf-shaped ear with thickness, cupped forward (+X side open)."""
    n, k = 11, 9; A, B = [], []
    for j in range(n):
        t = j / (n - 1); q = w / 2 * math.sin(pi * min(1, .10 + t * .90) ** .85) ** .75; ra, rb = [], []
        for i in range(k): s = i / (k - 1) * 2 - 1; x = -.35 * w * (1 - s * s) * (1 - .4 * t) ; y = l * t; z = q * s - droop * l * t * t; ra.append((x, y, z)); rb.append((x - .010 * (1 - s * s) - .001, y, z))
        A.append(ra); B.append(rb)
    b.add(grid(np.array(A), angle=80), inner, m, dirt=dirt * .5); b.add(grid(np.array(B), angle=80, flip=True), coat, m, dirt=dirt)
def hoof(b, x, y, r, a=0, h=.055, mat="Hoof"):
    for s in (-1, 1): p = stone(r * 2.1, r * .98, h, 3, 5, .42, .02, 60); p.V[:, 0] += .35 * (h - p.V[:, 2]) * .9; p.V[:, 1] *= 1 - .18 * (p.V[:, 2] / h); b.add(p, mat, T(x + .008, y, 0) @ RZ(a) @ T(0, s * r * .50, 0))


# ------------------------------------------------------------------ cow and goat
def cow(b, s=1., leg=1., head=1., horns=0., udder=False, coat="CoatCow", fur="FurCow", calf=False, bell=False):
    """Dairy cow, 1.3 m at the withers for s=1. leg stretches the legs, head scales the head."""
    r = b.r; L0 = .60; up = (leg - 1) * L0 * s                                   # body lift for long-legged calves
    X = lambda x, y, z: (x * s * .93, y * s, z * s + up if z > .62 else (z * s) * (1 + (leg - 1) * L0 / .62)); body = .86 if calf else 1; H0 = np.array(X(.90, 0, 1.24)); hs = s * head
    def Hd(x, y, z): return tuple(H0 + np.array([x, y, z]) * hs)
    B = [cap(X(-.50, 0, .95), X(.34, 0, .94), .315 * s * body, .30 * s * body, .84), ell(X(-.06, 0, .82), (.50 * s, .27 * s * body, .25 * s * body)), ell(X(-.64, 0, 1.02), (.24 * s, .215 * s, .22 * s)), cap(X(-.56, 0, 1.235), X(-.44, 0, 1.225), .05 * s, .05 * s), cap(X(-.44, 0, 1.205), X(.20, 0, 1.185), .045 * s, .045 * s), cap(X(.22, 0, 1.20), X(.42, 0, 1.225), .055 * s, .065 * s), cap(X(-.86, 0, 1.15), X(-.60, 0, 1.21), .045 * s, .055 * s), ell(X(.55, 0, .80), (.17 * s, .075 * s, .17 * s)),
         cap(X(.42, 0, 1.06), tuple(H0 + [-.01, 0, -.02]), .205 * s, .118 * hs, .74), cap(X(.60, 0, .84), tuple(H0 + np.array([.02, 0, -.17]) * hs), .055 * s, .030 * s, .6)]
    for q in (-1, 1): B += [ell(X(.36, q * .165, .92), (.15 * s, .085 * s, .27 * s), -8), ell(X(-.62, q * .155, .84), (.19 * s, .10 * s, .25 * s), 14), cap(X(-.52, q * .17, 1.175), X(-.44, q * .17, 1.11), .045 * s, .06 * s), cap(X(-.82, q * .075, 1.09), X(-.76, q * .08, 1.04), .05 * s, .07 * s)]
    pose = {(1, 1): .05, (1, -1): -.05, (-1, 1): -.04, (-1, -1): .06}; feet = []
    for q in (-1, 1):
        o = pose[1, q]; B += [cap(X(.36, q * .165, .74), X(.33 + o * .3, q * .165, .58), .092 * s, .072 * s), cap(X(.33 + o * .3, q * .165, .58), X(.36 + o * .7, q * .150, .36), .066 * s, .042 * s), ell(X(.365 + o * .7, q * .15, .35), (.041 * s, .039 * s, .062 * s)), cap(X(.36 + o * .7, q * .15, .33), X(.36 + o, q * .15, .13), .034 * s, .032 * s), ell(X(.36 + o, q * .15, .115), (.037 * s, .036 * s, .042 * s)), cap(X(.365 + o, q * .15, .11), X(.39 + o, q * .15, .05), .036 * s, .038 * s)]; feet.append((.395 + o, q * .15))
        o = pose[-1, q]; B += [ell(X(-.52, q * .165, .67), (.10 * s, .07 * s, .11 * s)), cap(X(-.56, q * .160, .66), X(-.76 + o * .6, q * .145, .44), .092 * s, .046 * s), ell(X(-.785 + o * .6, q * .145, .435), (.046 * s, .037 * s, .066 * s)), cap(X(-.765 + o * .6, q * .145, .40), X(-.71 + o, q * .145, .14), .037 * s, .034 * s), ell(X(-.71 + o, q * .145, .118), (.039 * s, .037 * s, .044 * s)), cap(X(-.705 + o, q * .145, .11), X(-.675 + o, q * .145, .05), .037 * s, .039 * s)]; feet.append((-.67 + o, q * .145))
    HD = [cap(Hd(.03, 0, .05), Hd(.18, 0, -.055), .108 * hs, .088 * hs, .92), cap(Hd(.18, 0, -.055), Hd(.355, 0, -.225), .080 * hs, .068 * hs, .95), ell(Hd(.385, 0, -.245), (.062 * hs, .082 * hs, .062 * hs), 30), cap(Hd(.08, 0, -.115), Hd(.33, 0, -.285), .066 * hs, .044 * hs), ell(Hd(.02, 0, .115), (.06 * hs, .055 * hs, .045 * hs))]
    for q in (-1, 1): HD += [ell(Hd(.10, q * .062, -.07), (.085 * hs, .045 * hs, .075 * hs), 35), ell(Hd(.135, q * .078, .040), (.045 * hs, .028 * hs, .026 * hs), 30), ell(Hd(.415, q * .040, -.232), (.030 * hs, .028 * hs, .026 * hs))]
    cuts = [(ell(Hd(.452, q * .046, -.226), (.017 * hs, .015 * hs, .012 * hs)), .010 * hs) for q in (-1, 1)] + [(cap(Hd(.30, q * .075, -.262), Hd(.425, q * .050, -.292), .006 * hs, .006 * hs), .012 * hs) for q in (-1, 1)] + [(ell(Hd(.158, q * .097, .012), (.024 * hs, .014 * hs, .020 * hs)), .016 * hs) for q in (-1, 1)]
    if udder: B.append(ell(X(-.44, 0, .60), (.165 * s, .125 * s, .115 * s)))
    b1 = sculpt(B, .0125 * max(s, .55), .055 * s, disp=(lambda P: (fbm(P, 9 / s, 3) - .5) * .008 * s, .01)); h1 = sculpt(HD + [cap(X(.62, 0, 1.12), tuple(H0), .15 * s, .112 * hs, .76)], .0068 * max(hs, .55), .035 * hs, cuts)
    mz = np.array(Hd(.40, 0, -.25)); light = lambda P: np.maximum.reduce([ramp(P[:, 2] - up, .80 * s, .60 * s) * (np.abs(P[:, 1]) < .16 * s) * ramp(P[:, 2], .3 * s, .55 * s) * .9, blob(P, Hd(.32, 0, -.20), (.085 * hs, .13 * hs, .085 * hs)) * 1.0, blob(P, Hd(.15, .095, .012), (.055 * hs, .05 * hs, .05 * hs)) * .8, blob(P, Hd(.15, -.095, .012), (.055 * hs, .05 * hs, .05 * hs)) * .8, blob(P, X(-.72, 0, .82), (.15 * s, .10 * s, .22 * s)) * .8])
    dark = lambda P: np.maximum.reduce([ramp(P[:, 2], .50 * s, .12 * s) * .85, blob(P, Hd(.05, 0, .10), (.10 * hs, .09 * hs, .06 * hs)) * .7, blob(P, X(.60, 0, 1.0), (.26 * s, .4 * s, .30 * s)) * .5, ramp(P[:, 2] - up, 1.17 * s, 1.27 * s) * (P[:, 0] < .5 * s) * .4]) * (.75 + .5 * fbm(P, 5 / s, 9))
    nose = lambda C, N: np.linalg.norm((C - mz - np.array([.035, 0, .012]) * hs) / np.array([.066, .085, .062]) / hs, axis=1) < 1 + .10 * np.sin(C[:, 1] * 160 / hs)
    skin(b, b1, coat, light, dark, [(lambda C, N: (np.linalg.norm((C - np.array(X(-.44, 0, .57))) / np.array([.20, .15, .10]) / s, axis=1) < 1) & (C[:, 2] < .60 * s), "Skin")] if udder else (), .5 * s); skin(b, h1, coat, light, dark, [(nose, "Nose")], 0)
    if udder: [b.add(tube([X(-.44 + i * .075, q * .055, .520), X(-.44 + i * .078, q * .060, .468), X(-.44 + i * .078, q * .060, .445)], [.020 * s, .015 * s, .010 * s], 10, angle=80), "Skin") for i in (-1, 1) for q in (-1, 1)]
    for x, y in feet: hoof(b, x * s * .93, y * s, .042 * s, h=.058 * s)
    for q in (-1, 1):
        eye(b, Hd(.156, q * .090, .014), .0215 * hs, (.42, q, .10), coat); ear(b, T(*Hd(-.005, q * .080, .045)) @ RZ(-6 * q) @ S(1, q, 1) @ RX(6), .185 * hs, .100 * hs, coat, dirt=.25)
        for i in range(9): card(b, .05 * hs, .075 * hs, 0, T(*Hd(-.012, q * (.10 + .013 * i), .042 - .002 * i)) @ RZ(q * 40 + r.uniform(-20, 20)) @ RX(r.uniform(-10, 25)), "FurCream", lift=20, droop=30, nu=2, nv=2)
        if horns: P = [(0, 0, 0), (-.01, q * .045, .015), (.01, q * .085, .050), (.045, q * .095, .100)]; b.add(tube([Hd(.005 + x * horns, q * .062 + y * horns, .115 + z * horns) for x, y, z in P], [.022 * hs, .020 * hs, .014 * hs, .003 * hs], 11, angle=80), "Horn"); b.add(tube([Hd(.005 + x * horns, q * .062 + y * horns, .115 + z * horns) for x, y, z in ((.012, q * .088, .056), (.027, q * .0925, .078), (.0455, q * .0952, .101))], [.0142 * hs, .010 * hs, .002 * hs], 11, angle=80), "Hoof")
    for i in range(16 if not calf else 11): plume(b, Hd(-.01 + .05 * r.random(), r.uniform(-.045, .045), .145 - .012 * (i % 3)), (1, r.uniform(-.5, .5), .05), (.35, 0, 1), .070 * hs, .110 * hs, 0, fur, r.random(), lift=0, droop=62, nu=2, nv=4)
    z0 = 1.16; P = [X(-.86, 0, z0), X(-.925, 0, z0 - .02), X(-.955, .01, z0 - .16), X(-.945, .02, .72 if not calf else .80)]; e = np.array(P[-1]); b.add(tube([*P, tuple(e - [0, 0, .10 * s])], [.034 * s, .027 * s, .020 * s, .015 * s, .012 * s], 10, angle=80), coat, dirt=.15); [card(b, .10 * s, (.26 if not calf else .18) * s, 1, T(*(e - [0, 0, .03 * s * (i % 4)])) @ RX(180) @ RZ(i * 37), "FurDark" if not calf else fur, lift=4, droop=12, nu=2, nv=3) for i in range(9)]
    for i in range(26 if calf else 14): t = i / 25 if calf else i / 13; plume(b, X(.78 - 1.2 * t, r.uniform(-.02, .02), 1.29 - .06 * min(1, t * 4)), (-1, r.uniform(-.3, .3), .22), (0, 0, 1), .08 * s, .07 * s, 0, fur, r.random(), lift=0, droop=16, nu=2, nv=2)
    if bell:
        c = np.array(X(.70, 0, 1.06)); a = np.linspace(0, 2 * pi, 33); R = [(c[0] - .10 * s * math.cos(q), .152 * s * math.sin(q), c[2] + .215 * s * math.cos(q) + .015) for q in a]; b.add(grid(np.array([[np.array(p) + [w * .021, 0, w * .012] for w in (-1, 1)] for p in R]), angle=80), "PaintRed"); b.add(grid(np.array([[np.array(p) + [w * .021, 0, w * .012] for w in (1, -1)] for p in R]) * [1, .97, 1], angle=80), "PaintRed"); p = np.array(R[16]); b.add(lathe([(.044, -.105), (.047, -.103), (.040, -.075), (.030, -.030), (.022, -.012), (.001, -.008)], 18, 40), "Brass", T(p[0] + .02, 0, p[2] - .005)); b.add(stone(.018, .018, .022, 1, 3, 1), "Iron", T(p[0] + .02, 0, p[2] - .128)); b.add(tube([(p[0] + .02, -.016, p[2] - .012), (p[0] + .02, 0, p[2] + .014), (p[0] + .02, .016, p[2] - .012)], .005, 7), "Brass")
@asset("SM_Animal_Cow_Stage01_Calf")
def cow1(b): cow(b, .52, 1.2, 1.12, coat="CoatCalf", fur="FurCalf", calf=True)
@asset("SM_Animal_Cow_Stage02_Heifer")
def cow2(b): cow(b, .73, 1.04, 1.02, .55)
@asset("SM_Animal_Cow_Stage03_Adult")
def cow3(b): cow(b, .90, 1., 1.04, 1., True, bell=True)


# ------------------------------------------------------------------ sheep and goat share one frame
def ovine(b, s=1., leg=1., head=1., wool=1., coat="CoatSheep", kind="sheep", horns=0., udder=False, woolmat="Wool", bell=False, young=False, fur="FurCream"):
    """Sheep (wool > 0) or goat, about .75 m at the withers for s=1."""
    r = b.r; up = (leg - 1) * .36 * s; X = lambda x, y, z: (x * s, y * s, z * s + up if z > .36 else z * s * (1 + (leg - 1))); goat = kind == "goat"; H0 = np.array(X(.50, 0, .86 if goat else .80)); hs = s * head; Hd = lambda x, y, z: tuple(H0 + np.array([x, y, z]) * hs); bz = .54
    B = [cap(X(-.28, 0, bz), X(.22, 0, bz), .175 * s, .170 * s, .86), ell(X(-.02, 0, bz - .06), (.29 * s, .155 * s, .15 * s)), ell(X(-.34, 0, bz + .02), (.14 * s, .125 * s, .14 * s)), cap(X(-.32, 0, bz + .155), X(.22, 0, bz + .16), .035 * s, .045 * s), ell(X(.32, 0, bz - .06), (.09 * s, .08 * s, .11 * s)), cap(X(.24, 0, bz + .06), tuple(H0 + [-.01, 0, -.02]), .118 * s, .062 * hs, .80)]
    feet = []; pose = {(1, 1): .035, (1, -1): -.03, (-1, 1): -.03, (-1, -1): .035}
    for q in (-1, 1):
        o = pose[1, q]; B += [ell(X(.22, q * .10, .50), (.085 * s, .05 * s, .15 * s), -8), cap(X(.22, q * .10, .42), X(.205, q * .098, .33), .052 * s, .038 * s), cap(X(.205, q * .098, .33), X(.215 + o * .6, q * .09, .20), .036 * s, .024 * s), ell(X(.217 + o * .6, q * .09, .195), (.0245 * s, .0235 * s, .040 * s)), cap(X(.215 + o * .6, q * .09, .18), X(.215 + o, q * .09, .075), .0195 * s, .0185 * s), ell(X(.217 + o, q * .09, .068), (.0215 * s, .0205 * s, .026 * s)), cap(X(.219 + o, q * .09, .06), X(.232 + o, q * .09, .03), .020 * s, .021 * s)]; feet.append((.236 + o, q * .09))
        o = pose[-1, q]; B += [ell(X(-.35, q * .095, .47), (.11 * s, .055 * s, .14 * s), 14), cap(X(-.30, q * .10, .37), X(-.43 + o * .6, q * .088, .245), .054 * s, .027 * s), ell(X(-.442 + o * .6, q * .088, .24), (.027 * s, .0215 * s, .040 * s)), cap(X(-.432 + o * .6, q * .088, .22), X(-.402 + o, q * .088, .08), .0215 * s, .0195 * s), ell(X(-.402 + o, q * .088, .070), (.0225 * s, .0215 * s, .027 * s)), cap(X(-.400 + o, q * .088, .06), X(-.385 + o, q * .088, .03), .0205 * s, .0215 * s)]; feet.append((-.38 + o, q * .088))
    HD = [cap(Hd(.01, 0, .03), Hd(.085, 0, -.02), .064 * hs, .054 * hs, .90), cap(Hd(.085, 0, -.02), Hd(.190, 0, -.105), .048 * hs, .034 * hs, .88), ell(Hd(.198, 0, -.112), (.032 * hs, .036 * hs, .031 * hs), 30), cap(Hd(.035, 0, -.055), Hd(.175, 0, -.140), .040 * hs, .024 * hs)]
    for q in (-1, 1): HD += [ell(Hd(.05, q * .036, -.03), (.046 * hs, .026 * hs, .042 * hs), 35), ell(Hd(.066, q * .046, .024), (.026 * hs, .016 * hs, .014 * hs), 30)]
    cuts = [(ell(Hd(.226, q * .015, -.101), (.009 * hs, .006 * hs, .0065 * hs)), .006 * hs) for q in (-1, 1)] + [(cap(Hd(.160, q * .032, -.122), Hd(.214, q * .012, -.137), .003 * hs, .003 * hs), .006 * hs) for q in (-1, 1)] + [(ell(Hd(.082, q * .058, .008), (.015 * hs, .009 * hs, .012 * hs)), .009 * hs) for q in (-1, 1)]
    if udder: B.append(ell(X(-.24, 0, .335), (.075 * s, .062 * s, .065 * s)))
    b1 = sculpt(B, .0082 * max(s, .6), .034 * s); h1 = sculpt(HD + [cap(X(.36, 0, bz + .16), tuple(H0), .085 * s, .060 * hs, .8)], .0040 * max(hs, .6), .020 * hs, cuts)
    if goat: light = lambda P: np.maximum.reduce([ramp(P[:, 2] - up, .44 * s, .34 * s) * (np.abs(P[:, 1]) < .08 * s) * ramp(P[:, 2], .2 * s, .32 * s), *(np.clip(1.5 - np.maximum(dist(P, cap(Hd(.035, q * .044, .050), Hd(.185, q * .030, -.085), .004 * hs, .004 * hs)), 0) / (.011 * hs), 0, 1) for q in (-1, 1)), blob(P, Hd(.19, 0, -.11), (.03 * hs, .04 * hs, .03 * hs)) * .9]); dark = lambda P: np.maximum.reduce([ramp(P[:, 2], .27 * s, .08 * s) * .95, ramp(P[:, 2] - up, .68 * s, .73 * s) * (P[:, 0] < .3 * s) * .9, blob(P, Hd(.11, 0, .01), (.10 * hs, .025 * hs, .05 * hs)) * .8]) * (.8 + .4 * fbm(P, 8 / s, 9))
    else: light = lambda P: np.maximum(blob(P, Hd(.19, 0, -.11), (.05 * hs, .06 * hs, .05 * hs)) * .8, ramp(P[:, 2], .4 * s, .5 * s) * .4); dark = lambda P: np.maximum.reduce([ramp(P[:, 2], .16 * s, .04 * s) * .5, blob(P, Hd(.12, 0, .0), (.09 * hs, .04 * hs, .04 * hs)) * .35])
    nose = lambda C, N: np.linalg.norm((C - np.array(Hd(.222, 0, -.106))) / np.array([.020, .021, .017]) / hs, axis=1) < 1
    skin(b, b1, coat, light, dark, [(lambda C, N: (np.linalg.norm((C - np.array(X(-.24, 0, .315))) / np.array([.09, .075, .06]) / s, axis=1) < 1) & (C[:, 2] < .335 * s), "Skin")] if udder else (), .32 * s); skin(b, h1, coat, light, dark, [(nose, "Nose")], 0)
    if udder: [b.add(tube([X(-.235, q * .030, .285), X(-.232, q * .036, .245), X(-.232, q * .037, .232)], [.015 * s, .010 * s, .006 * s], 9, angle=80), "Skin") for q in (-1, 1)]
    for x, y in feet: hoof(b, x * s, y * s, .023 * s, h=.034 * s)
    if wool:                                                          # curly fleece: the body inflated, then broken into locks
        w = .062 * wool * s; W = [cap(X(-.30, 0, bz + .01), X(.22, 0, bz + .02), .175 * s + w, .172 * s + w, .90), ell(X(-.04, 0, bz - .04), (.33 * s + w * .5, .155 * s + w, .16 * s + w)), ell(X(-.36, 0, bz + .01), (.13 * s + w, .125 * s + w, .145 * s + w)), cap(X(.26, 0, bz + .05), tuple(H0 + np.array([-.055, 0, -.055]) * hs), .118 * s + w * .9, .070 * hs + w * .45, .86), ell(X(.30, 0, bz - .03), (.10 * s + w * .5, .095 * s + w * .6, .12 * s + w * .6))]
        for q in (-1, 1): W += [ell(X(-.33, q * .095, .43), (.10 * s + w * .3, .05 * s + w * .4, .13 * s)), ell(X(.21, q * .095, .46), (.08 * s + w * .3, .045 * s + w * .4, .11 * s)), cap(X(.22, q * .10, .42), X(.208, q * .098, .31), .054 * s + w * .30, .036 * s + w * .16), cap(X(-.31, q * .10, .39), X(-.40, q * .092, .285), .058 * s + w * .30, .030 * s + w * .18)]
        W.append(ell(Hd(-.030, 0, -.010), (.050 * hs + w * .2, .060 * hs + w * .25, .075 * hs + w * .2)))
        rs = np.random.RandomState(4); lo, hi = np.array([-.62, -.36, .20]) * s, np.array([.62, .36, 1.05]) * s; hi[2] += up; cs = (.062 if wool > .5 else .040) * s ** .7; vol = np.prod(hi - lo); g = np.stack(np.meshgrid(*[np.arange(lo[i], hi[i], cs * .92) for i in range(3)], indexing='ij'), -1).reshape(-1, 3); g[:, 0] += (np.round(g[:, 2] / cs) % 2) * cs * .45; pts = g + rs.uniform(-.27, .27, g.shape) * cs; from scipy.spatial import cKDTree; tr = cKDTree(pts); am = (.040 if wool > .5 else .020) * s ** .7 * min(1, wool + .25)
        def curl(P): d, i = tr.query(P + (np.stack([noise(P, 26 / s, k) for k in range(3)], 1) - .5) * .010 * s, k=2); t = np.clip(d[:, 0] / (cs * .78), 0, 1); return am * (np.sqrt(np.clip(1 - t * t, 0, 1)) - .45) + am * .10 * np.sin(d[:, 0] / cs * 20 + rs.rand(len(pts))[i[:, 0]] * 6)
        fl = sculpt(W, .0085 * max(s, .6), .05 * s, disp=(curl, am)); D = field(fl[0], W, .05 * s); amn = am * .55; dk = dict(zip(map(tuple, np.round(fl[0], 5)), np.clip(.55 - (D + amn) / (2 * amn), 0, 1))); skin(b, fl, woolmat, lambda P: ramp(P[:, 2] - up, .45 * s, .85 * s) * .5, lambda P: np.array([dk.get(tuple(q), 0) for q in np.round(P, 5)]) * .75 + ramp(P[:, 2] - up, .46 * s, .32 * s) * .35, v=.6)
        if wool > .5:                                                 # topknot and loose curls that break the outline
            t = [ell(Hd(-.005, 0, .062), (.055 * hs, .058 * hs, .042 * hs)), ell(Hd(.030, 0, .072), (.035 * hs, .042 * hs, .028 * hs))]; skin(b, sculpt(t, .0055 * s, .03 * s, disp=(lambda P: curl(P) * .55, am)), woolmat, v=.7)
            ix = r.sample(range(len(fl[0])), 150)
            for i in ix: p, n_ = fl[0][i], fl[2][i]; plume(b, p - n_ * .010 * s, (n_[0] * .5 + r.uniform(-.6, .6), n_[1] * .5, -.8), n_, .060 * s, .060 * s, 2, 'FurCream', soft=.9, lift=0, droop=40, nu=2, nv=3)
    for q in (-1, 1):
        eye(b, Hd(.080, q * .0535, .010), .0138 * hs, (.45, q, .10), coat); ear(b, T(*Hd(.0, q * .050, .018)) @ RZ(-16 * q) @ S(1, q, 1) @ RX(-8 if not goat else -26), (.115 if not goat else .135) * hs, .055 * hs, coat, dirt=.1)
        if horns: P = [(0, 0, 0), (-.012, q * .008, .045), (-.045, q * .022, .095), (-.095, q * .042, .135), (-.150, q * .062, .150)]; P = [Hd(.014 + x * horns, q * .024 + y * horns, .068 + z * horns) for x, y, z in P]; b.add(tube(P, [.0155 * hs, .0145 * hs, .012 * hs, .0085 * hs, .002 * hs], 11, angle=80, wob=.05), "Horn", dirt=.2); [b.add(tube([tuple(np.array(P[0]) * (1 - k) + np.array(P[2]) * k + np.array([math.cos(a) * 1, math.sin(a), 0]) * .0152 * hs * (1 - .25 * k) + [(-.0 if 0 else 0), 0, .006 * math.sin(k * pi)]) for a in np.linspace(0, 2 * pi, 12)], .0018, 5, False), "Horn", dirt=.5) for k in (.12, .25, .38)]
    if goat:
        [] if young else [plume(b, Hd(.135 + .016 * (i % 4), .007 * (i - 4) * .7, -.140 - .004 * (i % 3)), (-.25, .06 * (i - 4) * .3, -1), (1, .25 * (i - 4), .2), .030 * hs, (.085 - .012 * abs(i - 4)) * hs, 1, 'FurDark', .5, soft=.8, lift=0, droop=16, nu=2, nv=4) for i in range(9)]
    else: b.add(tube([X(-.47, 0, .60), X(-.53, 0, .56), X(-.545, 0, .44)], [.030 * s, .028 * s, .016 * s], 9, angle=80), woolmat if wool else coat); [card(b, .06 * s, .07 * s, 2, T(*X(-.535, 0, .56 - .03 * i)) @ RZ(i * 70) @ RX(150), "FurCream", lift=20, droop=20, nu=2, nv=2) for i in range(5)] if wool > .5 else None
    if bell:
        c = np.array(X(.385, 0, .70)); a = np.linspace(0, 2 * pi, 29); R = [(c[0] - .045 * s * math.cos(q), .083 * s * math.sin(q), c[2] + .105 * s * math.cos(q)) for q in a]; [b.add(grid(np.array([[np.array(p) * [1, k, 1] + [w * .011, 0, w * .008] for w in ((-1, 1) if k > .98 else (1, -1))] for p in R]), angle=80), "PaintRed") for k in (1, .96)]; p = np.array(R[14]); b.add(lathe([(.026, -.062), (.028, -.060), (.022, -.036), (.016, -.012), (.001, -.004)], 16, 40), "Brass", T(p[0] + .008, 0, p[2]))
@asset("SM_Animal_Sheep_Stage01_Lamb")
def sheep1(b): ovine(b, .60, 1.28, 1.18, .62, young=True)
@asset("SM_Animal_Sheep_Stage02_Juvenile")
def sheep2(b): ovine(b, .80, 1.08, 1.05, .75)
@asset("SM_Animal_Sheep_Stage03_Adult")
def sheep3(b): ovine(b, 1.0, 1., 1., 1.15)
@asset("SM_Animal_Sheep_Stage03_Shorn")
def sheep4(b): ovine(b, 1.0, 1., 1., .34, woolmat="Shorn")
@asset("SM_Animal_Goat_Stage01_Kid")
def goat1(b): ovine(b, .62, 1.22, 1.15, 0, "CoatGoat", "goat", young=True, fur="FurGoat")
@asset("SM_Animal_Goat_Stage02_Juvenile")
def goat2(b): ovine(b, .85, 1.05, 1.04, 0, "CoatGoat", "goat", .45, fur="FurGoat")
@asset("SM_Animal_Goat_Stage03_Adult")
def goat3(b): ovine(b, 1.12, 1., 1., 0, "CoatGoat", "goat", 1., True, bell=True, fur="FurGoat")


# ------------------------------------------------------------------ birds
def bird(b, s=1., kind="hen", chick=False):
    """Hen, duck or turkey, or their chick. s=1 is a .34 m tall hen."""
    r = b.r; duck, tur = kind == "duck", kind == "turkey"; X = lambda x, y, z: (x * s, y * s, z * s); body = dict(hen="FeatherHen", duck="FeatherWhite", turkey="FeatherBronze")[kind]; hack = dict(hen="FeatherHackle", duck="FeatherWhite", turkey="FeatherBronze")[kind]; tail = dict(hen="FeatherTail", duck="FeatherWhite", turkey="FeatherBronze")[kind]; wing = dict(hen="FeatherWing", duck="FeatherWhite", turkey="FeatherBronze")[kind]; legm = "Skin" if tur else "DuckBill" if duck else "BirdLeg"; lz = .115 if not duck else .070
    under = dict(hen="CoatCow", duck="FurSkinWhite", turkey="CoatGoat")[kind]; under = "CheeseWhite" if duck else under
    if chick:
        col = {"hen": "Down", "duck": "Down", "turkey": "DownBrown"}[kind]; sk = "DownSkin" if kind != "turkey" else "CoatCalf"; B = [ell(X(-.02, 0, .17), (.115 * s, .095 * s, .095 * s), -12), ell(X(.085, 0, .275), (.070 * s, .066 * s, .066 * s)), cap(X(.03, 0, .20), X(.08, 0, .26), .072 * s, .058 * s)]; V = sculpt(B, .008 * s, .05 * s); skin(b, V, sk); H = np.array(X(.085, 0, .275)); hr = .066 * s
        for i in r.sample(range(len(V[0])), min(len(V[0]), 420)): p, n_ = V[0][i], V[2][i]; d = np.array([-1, 0, -.35]); t = d - n_ * (d @ n_); plume(b, p - n_ * .003 * s, t + n_ * .55 + np.array([r.uniform(-.3, .3), r.uniform(-.3, .3), 0]), n_, .070 * s, .046 * s, 6, col, .75 + .25 * r.random(), soft=.95, lift=0, droop=30, cup=-.2, nu=2, nv=2)
        for q in (-1, 1): [plume(b, X(.035 - .010 * k, q * (.088 + .003 * k), .205 - .010 * k), (-1, 0, -.22), (0, q, .15), .055 * s, .080 * s, 5, col, lift=0, droop=14, cup=-.2, nu=2, nv=3) for k in range(4)]
    else:
        nk = dict(hen=(.205, .395, .052, .036), duck=(.205, .365, .036, .043), turkey=(.20, .43, .046, .030))[kind]; B = [ell(X(-.02 if not duck else -.05, 0, .245 if not duck else .165), ((.165 if not duck else .195) * s, .108 * s, (.108 if not duck else .096) * s), -14 if not duck else -5), ell(X(.075, 0, .235 if not duck else .160), (.10 * s, .092 * s, (.10 if not duck else .088) * s)), cap(X(-.12, 0, .285 if not duck else .185), X(-.20 if not duck else -.25, 0, .33 if not duck else .205), .070 * s, .036 * s), cap(X(.09 if not duck else .115, 0, .28 if not duck else .19), X(nk[0] - (.025 if not duck else .035), 0, nk[1] - (.02 if not duck else .10)), (.078 if not duck else .066) * s, nk[2] * s)] + ([cap(X(.170, 0, .265), X(.185, 0, .35), .037 * s, .034 * s)] if duck else [])
        if tur: B[1] = ell(X(.085, 0, .25), (.115 * s, .108 * s, .118 * s))
        V = sculpt(B, .0095 * s, .06 * s); skin(b, V, under); H = np.array(X(nk[0], 0, nk[1])); hr = nk[3] * s; order = np.argsort(V[0][:, 0] - V[0][:, 2] * .0)
        # contour feathers: evenly spread, tips towards the tail, tail rows first
        from scipy.spatial import cKDTree; P, NN = V[0], V[2]; rs = np.random.RandomState(6); pick = []; gap = .0165 * s; ok = np.ones(len(P), bool); tr = cKDTree(P)
        for i in rs.permutation(len(P)):
            if ok[i]: pick.append(i); ok[tr.query_ball_point(P[i], gap)] = False
        for i in pick:
            p, n_ = P[i], NN[i]; x = p[0] / s; up_ = p[2] / s; neck = up_ > (.315 if not duck else .24) and x > .05
            if neck: d = np.array([-.35, 0, -1.])
            else: d = np.array([-1., 0, .32 if x < -.05 else -.10])
            t = d - n_ * (d @ n_); t /= max(np.linalg.norm(t), 1e-6); l = (.046 if neck else .050 + .016 * max(0, -x * 4)) * s * r.uniform(.9, 1.1); laced = tur or (kind == "hen" and not neck and r.random() < .75)
            plume(b, p - t * .012 * s + n_ * .001 * s, t * .985 + n_ * .17, n_, l * (1.0 if neck else 1.05), l * (1.2 if neck else 1), 8 if neck else (7 if laced else 3), hack if neck else body, min(1, .42 + .22 * r.random() + .5 * max(0, up_ - .15)), soft=1., lift=0, droop=12, cup=-.22, nu=2, nv=3)
        zt = .335 if not duck else .205
        if kind == "hen":
            for q in (-1, 1):
                for k in range(9): t = k / 8; an = math.radians(74 - 58 * t); plume(b, X(-.180, q * (.006 + .026 * t), zt - .025 * t), (-math.cos(an), q * (.05 + .30 * t), math.sin(an)), (-.25, q, .1), .070 * s, (.155 + .040 * math.sin(pi * t)) * s, 4, tail, r.random(), lift=0, droop=16 + 20 * t, cup=-.2, nu=2, nv=5)
        elif duck:
            for k in range(11): q = k / 5 - 1; plume(b, X(-.215, q * .034, zt + .004 - .014 * abs(q)), (-1, q * .38, .34), (.3, q * .5, 1), .046 * s, .105 * s, 4, tail, r.random(), lift=0, droop=-10, cup=-.2, nu=2, nv=3)
            for q in (-1, 0, 1): plume(b, X(-.245, q * .012, zt + .014), (-1, q * .2, .5), (.4, 0, 1), .022 * s, .085 * s, 8, tail, .9, soft=.4, lift=0, droop=-230, nu=2, nv=9)
        else:                                                         # turkey fan, open, two rows
            for row, (n, R_, w, m_) in enumerate(((21, .345, .105, "FeatherCream"), (21, .322, .108, "FeatherTail"), (17, .215, .095, "FeatherBronze"))):
                for k in range(n): a = math.radians(-98 + 196 * k / (n - 1)); plume(b, X(-.175 + .014 * row, .02 * math.sin(a), zt - .015 + .02 * math.cos(a)), (-.16 - .05 * row, math.sin(a), math.cos(a)), (1, 0, .15), w * s, R_ * s, 7 if row == 2 else 5, m_, .3 + .5 * (k % 2), lift=0, droop=-12, cup=.10, nu=2, nv=5)
        body_v, body_n = V[0], V[2]
        def flank(x, q, z):
            """Point and normal of the body's side at (x, z)."""
            m = body_v[:, 1] * q > 0; d_ = np.hypot(body_v[m, 0] - x * s, body_v[m, 2] - z * s); i_ = np.where(m)[0][d_.argmin()]; return body_v[i_], body_n[i_]
        for q in (-1, 1):                                             # folded wing: coverts over long primaries
            z0 = .285 if not duck else .195; L0 = 1.15 if duck else 1.; wm = wing if kind != "duck" else body
            for k in range(8): p, n_ = flank(-.030 + .010 * k, q, z0 - .052 + .012 * k); plume(b, p + n_ * (.010 + .0016 * k) * s, (-1, -q * .06, -.02 + .030 * k), n_ * [.3, 1, .6], .056 * s, (.165 - .008 * k) * L0 * s, 5, wm, .35 + .05 * k, soft=.95, lift=0, droop=8, cup=-.12, nu=2, nv=4)
            for j in range(5):
                for k in range(8 - j % 2): p, n_ = flank(.082 - .023 * k - .0115 * (j % 2), q, z0 + .040 - .020 * j - .004 * k); plume(b, p + n_ * (.016 - .0012 * j) * s, (-1, -q * .05, -.14), n_, .040 * s, .050 * s, 3 if not tur else 7, wm, .45 + .3 * r.random(), soft=.97, lift=0, droop=10, cup=-.2, nu=2, nv=3)
        if tur: [card(b, .012 * s, .10 * s, 1, T(*X(.185, .003 * k, .235)) @ RX(180) @ RZ(k * 70), "FurDark", lift=5, droop=6, nu=2, nv=2) for k in range(5)]
    # head, beak, comb, eyes
    Hm = lambda x, y, z: tuple(H + np.array([x, y, z]) * hr); hd = [ell(Hm(.10, 0, .10), (1.02 * hr, .84 * hr, .90 * hr)), ell(Hm(.55, 0, -.08), (.58 * hr, .58 * hr, .52 * hr)), cap(Hm(-.55, 0, -1.0), Hm(0, 0, -.1), .95 * hr, .82 * hr)]; hv = sculpt(hd, .13 * hr, .5 * hr)
    if not chick: skin(b, hv, dict(hen="Comb", duck="CheeseWhite", turkey="Comb")[kind], dark=(lambda P: ramp(P[:, 2], H[2] + .0 * hr, H[2] + 1. * hr) * .0) if not tur else (lambda P: ramp(P[:, 2], H[2] - .5 * hr, H[2] + .8 * hr) * .4)); [plume(b, hv[0][i] - hv[2][i] * .10 * hr, np.array([-1, 0, -.5]) - hv[2][i] * (np.array([-1, 0, -.5]) @ hv[2][i]) + hv[2][i] * .18, hv[2][i], .50 * hr, .52 * hr, 8 if not duck else 3, hack, .75 + .2 * r.random(), soft=1., lift=0, droop=14, cup=-.2, nu=2, nv=2) for i in np.random.RandomState(3).permutation(len(hv[0]))[:520] if hv[0][i][0] < H[0] + ((.72 if duck else -.05) - .0 * abs(hv[0][i][2] - H[2]) / hr) * hr and not (duck and abs(hv[0][i][0] - H[0] - .42 * hr) < .30 * hr and abs(hv[0][i][2] - H[2] - .24 * hr) < .30 * hr)] if not tur else None; [plume(b, Hm(-.30 + .60 * math.cos(a) * k, .74 * math.sin(a) * k, z), (-.35 + .5 * math.cos(a), .55 * math.sin(a), -1), (math.cos(a), math.sin(a), .4), .62 * hr, 1.0 * hr, 8, hack, r.random(), lift=0, droop=8, cup=-.2, nu=2, nv=2) for z, k in ((-1.15, 1.12), (-.55, 1.05), (.10, .98)) for a in np.linspace(.75, 2 * pi - .75, 13)] if not tur else None
    if duck: 
        P = np.array([[(H[0] + hr * (.75 + 1.75 * t), H[1] + hr * w_ * (.56 + .22 * t ** 2) * (1 - max(0, t - .86) * 5), H[2] + hr * (z_ * (1 - w_ * w_ * .6) * (.62 - .46 * t) - .16 - .20 * t + .16 * t * t)) for w_, z_ in ((-1, 0), (-.8, .6), (-.35, 1), (0, 1.1), (.35, 1), (.8, .6), (1, 0), (.8, -.5), (.35, -.8), (0, -.85), (-.35, -.8), (-.8, -.5))] for t in np.linspace(0, 1, 9)]); b.add(grid(P, closed_u=True, angle=70), "DuckBill"); [b.add(stone(.12 * hr, .05 * hr, .05 * hr, 1, 3, 1), "Interior", T(*Hm(1.35, q * .22, .13))) for q in (-1, 1)]
    else: L_ = 1.25 if not chick else .85; b.add(tube([Hm(.80, 0, .02), Hm(1.15, 0, .0), Hm(1.0 + .55 * L_, 0, -.10), Hm(1.05 + .80 * L_, 0, -.26)], [.40 * hr, .30 * hr, .17 * hr, .02 * hr], 12, angle=80), "Beak"); b.add(tube([Hm(.80, 0, -.20), Hm(1.1, 0, -.22), Hm(1.0 + .55 * L_, 0, -.27)], [.28 * hr, .20 * hr, .02 * hr], 10, angle=80), "Beak", dirt=.3); [b.add(stone(.10 * hr, .04 * hr, .05 * hr, 1, 3, 1), "Interior", T(*Hm(1.18, q * .22, .12))) for q in (-1, 1)]
    for q in (-1, 1): eye(b, Hm(.42, q * .70, .24), (.235 if not chick else .30) * hr, (.45, q, .08), {"hen": "Comb", "duck": "CheeseWhite", "turkey": "Skin"}[kind] if not chick else "DownSkin", sleepy=.2)
    if not chick and kind == "hen":
        O = [(1.0, .62)]; pr = [(-.95, .62), (-1.15, 1.25), (-.75, 1.05), (-.62, 1.72), (-.28, 1.25), (-.05, 1.98), (.22, 1.30), (.50, 1.82), (.66, 1.12), (.98, 1.28), (1.0, .72), (.55, .60)]; from scipy.interpolate import splprep, splev; A = np.array(pr + [pr[0]]).T; tk, _ = splprep(A, s=.02, per=True); x_, z_ = splev(np.linspace(0, 1, 60, endpoint=False), tk); c = np.array([0, .85])
        rows = [[Hm(c[0] + (x - c[0]) * k, y, c[1] + (z - c[1]) * k) for x, z in zip(x_, z_)] for k, y in ((.02, -.15), (.6, -.16), (.92, -.10), (1, 0), (.92, .10), (.6, .16), (.02, .15))]; b.add(grid(np.array(rows), closed_u=True, angle=75, flip=True), "Comb")
        for q in (-1, 1): b.add(stone(.42 * hr, .16 * hr, 1.05 * hr, 2, 6, 1, .06, 85), "Comb", T(*Hm(.72, q * .24, -1.45)) @ RX(q * 6)); b.add(stone(.34 * hr, .10 * hr, .46 * hr, 2, 5, 1, .04, 85), "CheeseWhite", T(*Hm(-.18, q * .80, -.48)))
    if tur and not chick: b.add(tube([Hm(.75, 0, .35), Hm(1.15, .12, .42), Hm(1.35, .22, -.1), Hm(1.30, .28, -.9)], [.16 * hr, .18 * hr, .20 * hr, .14 * hr], 10, wob=.15, angle=80), "Comb"); [b.add(stone(.40 * hr, .34 * hr, .5 * hr, i, 5, 1, .08, 85), "Comb", T(*Hm(.35 - .28 * (i % 3), .2 * ((i % 2) * 2 - 1), -1.15 - .42 * i))) for i in range(7)]
    # legs
    k = 1. if not chick else .62; lz_ = lz * k if not chick else .085; y0 = (.052 if not chick else .036); x0 = .015 if not duck else .0; hip = (.20 if not duck else .13) if not chick else .13
    for q in (-1, 1):
        o = .012 * q; top = X(x0, q * y0, hip); ank = X(x0 - .010 + o, q * y0, .012); knee = X(x0 - .022 + o * .5, q * y0, lz_)
        if not chick: V2 = sculpt([cap(top, knee, .046 * s, .017 * s)], .008 * s, .02 * s); skin(b, V2, under); [plume(b, np.array(top) * (1 - t) + np.array(knee) * t + np.array([math.cos(a), math.sin(a), 0]) * (.044 - .027 * t) * s, (0, 0, -1), (math.cos(a), math.sin(a), .1), .042 * s, .050 * s, 3 if not tur else 7, body, r.random(), lift=0, droop=8, cup=-.25, nu=2, nv=2) for t in (.15, .42, .68, .86) for a in np.linspace(0, 2 * pi, 8)[:-1]]
        w = (.0085 if not chick else .0065) * s * (1.25 if tur else 1); b.add(tube([knee, ((knee[0] + ank[0]) / 2, knee[1], (knee[2] + ank[2]) / 2), ank], [w * 1.15, w * .92, w * 1.1], 9, angle=70), legm)
        tl = (.058 if not chick else .040) * s
        for a in (-26, 0, 26): e = (ank[0] + tl * math.cos(math.radians(a)), ank[1] + tl * math.sin(math.radians(a)), .0045 * s); m = tuple((np.array(ank) + e) / 2 + [0, 0, .004 * s]); b.add(tube([ank, m, e], [w * .85, w * .72, w * .55], 8, angle=70), legm); b.add(tube([e, (e[0] + .010 * s * math.cos(math.radians(a)), e[1] + .010 * s * math.sin(math.radians(a)), .001 * s)], [w * .42, .0004], 6, angle=70), "Hoof")
        if duck: Q = [(ank[0], ank[1], .007 * s)] + [(ank[0] + tl * (1.02 if j % 2 == 0 else .86) * math.cos(math.radians(a)), ank[1] + tl * (1.02 if j % 2 == 0 else .86) * math.sin(math.radians(a)), .003 * s) for j, a in enumerate((-26, -13, 0, 13, 26))]; b.add(Prim(Q, [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]], angle=80), legm); b.add(Prim(Q, [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 5, 4]], angle=80), legm)
        e = (ank[0] - tl * .45, ank[1], .006 * s); b.add(tube([ank, e, (e[0] - .009 * s, e[1], .001)], [w * .7, w * .45, .0005], 7, angle=70), legm)
for _k, _n, _a in (("hen", "Chicken", (("Stage01_Chick", .27, True), ("Stage02_Pullet", .70, False), ("Stage03_Hen", 1., False))), ("duck", "Duck", (("Stage01_Duckling", .29, True), ("Stage02_Juvenile", .74, False), ("Stage03_Adult", 1.08, False))), ("turkey", "Turkey", (("Stage01_Poult", .37, True), ("Stage02_Juvenile", 1.0, False), ("Stage03_Adult", 1.62, False)))):
    for _s, _z, _c in _a: REG[f"SM_Animal_{_n}_{_s}"] = (lambda b, k=_k, z=_z, c=_c: bird(b, z, k, c))
REG["SM_Animal_Chicken_Stage02_Pullet"], REG["SM_Animal_Duck_Stage02_Juvenile"]


# ------------------------------------------------------------------ bees
def beep(b, m, s=1.):
    """Honey bee, s=1 is a 1.8 cm show bee facing +X."""
    with b.push(m @ S(s)):
        for i in range(6): t = i / 5; q = .0034 * math.sin(pi * (.22 + .68 * t)) + .0006; b.add(stone(.0030, q * 2, q * 1.9, i, 4, .9, .02, 80), "BeeBlack" if i % 2 else "BeeGold", T(-.0022 - i * .0019, 0, .0052 - q - .0004 * i))
        b.add(stone(.0062, .0062, .0060, 1, 5, 1, .03, 80), "BeeGold", T(.0012, 0, .0026)); b.add(stone(.0036, .0044, .0040, 1, 4, 1, .02, 80), "BeeBlack", T(.0056, 0, .0030)); [b.add(stone(.0018, .0014, .0026, 1, 3, 1, 0, 80), "Eye", T(.0062, q * .0018, .0040)) for q in (-1, 1)]
        for q in (-1, 1): b.add(tube([(.0070, q * .0006, .0062), (.0086, q * .0014, .0074), (.0098, q * .0022, .0066)], .00022, 4), "BeeBlack"); [b.add(tube([(.002 - .0022 * k, q * .0024, .0036), (.0022 - .0026 * k, q * .0052, .0030), (.0022 - .0030 * k, q * .0060, .0002)], .00032, 4), "BeeBlack") for k in range(3)]
        for q in (-1, 1):
            for l, w, a in ((.0120, .0046, 28), (.0082, .0036, 52)): P = np.array([[(-t * l, w * .5 * v_ * math.sin(pi * min(1, .12 + t * .86)) ** .7, 0) for v_ in (-1, 0, 1)] for t in np.linspace(0, 1, 6)]); M = T(.0014, q * .0012, .0084) @ RZ(-q * a) @ RY(16); b.add(grid(P, angle=80), "BeeWing", M); b.add(grid(P, angle=80, flip=True), "BeeWing", M)
@asset("SM_Animal_Bee")
def beeA(b): beep(b, np.eye(4), 1.)
def hive(b, boxes, bees):
    """Painted wooden hive on a stand. boxes: (height, colour)."""
    r = b.r; W, D = .50, .42
    for sx in (-1, 1): plank(b, .06, D + .10, .07, "Chestnut", T(sx * .19, 0, .09), .002); [plank(b, .055, .055, .10, "Chestnut", T(sx * .19, sy * .18, 0), .001) for sy in (-1, 1)]
    plank(b, W + .10, D + .05, .022, "Oak", T(.035, 0, .16), .002); z = .182
    for i, (h, c) in enumerate(boxes):
        for sy in (-1, 1): plank(b, W, .024, h - .004, c, T(0, sy * (D / 2 - .012), z), .001, .004)
        for sx in (-1, 1): plank(b, .024, D - .05, h - .004, c, T(sx * (W / 2 - .012), 0, z), .001, .004)
        for sx in (-1, 1):
            for sy in (-1, 1): [b.add(box(.030, .030, h / 4 - .004, .003), c if k % 2 else "Oak", T(sx * (W / 2 - .0145), sy * (D / 2 - .0145), z + k * h / 4), b=r.random()) for k in range(4)]
        for sx in (-1, 1): b.add(box(.006, .11, .024, .003), "Interior", T(sx * (W / 2 + .001), 0, z + h * .62)); b.add(box(.016, .13, .014, .003), "Chestnut", T(sx * (W / 2 + .006), 0, z + h * .62 + .024))
        i == 0 and (b.add(box(.006, .26, .018, .002), "Interior", T(W / 2 + .001, 0, z + .004))); z += h
    plank(b, W + .05, D + .05, .030, "OakPale", T(0, 0, z), .001); b.add(box(W + .075, D + .075, .040, .006), "Zinc", T(0, 0, z + .026)); b.add(stone(.17, .13, .06, 3, 6, .55, .08), "FieldStone", T(-.05, .05, z + .064))
    for i in range(bees): p = (W / 2 + r.uniform(.01, .07), r.uniform(-.14, .14), .184) if i % 3 else (W / 2 + .008, r.uniform(-.15, .15), r.uniform(.22, .34)); M = T(*p) @ RZ(r.uniform(0, 360)) if i % 3 else T(*p) @ RY(90) @ RZ(r.uniform(0, 360)); beep(b, M, 1.3)
    for i in range(bees // 3): a = r.uniform(-1.1, 1.1); q = r.uniform(.35, .55); beep(b, T(q * math.cos(a), q * math.sin(a), r.uniform(.25, .62)) @ RZ(r.uniform(0, 360)) @ RY(-15), 1.4)
    b.ground(.12, .7)
@asset("SM_Animal_Beehive_Stage01_Nucleus")
def hive1(b): hive(b, [(.24, "PaintSage")], 6)
@asset("SM_Animal_Beehive_Stage02_Colony")
def hive2(b): hive(b, [(.24, "PaintGreen")], 14)
@asset("SM_Animal_Beehive_Stage03_Full")
def hive3(b): hive(b, [(.24, "PaintGreen"), (.17, "PaintCream"), (.17, "PaintSage")], 24)


@asset("SM_Food_SheepWool")
def woolroll(b):
    with b.push(T(0, 0, .020)): _woolroll(b)
def _woolroll(b):
    """A shorn fleece rolled up and tied, with the roll showing at both ends."""
    from scipy.spatial import cKDTree; r = b.r; rs = np.random.RandomState(6); cs = .042; am = .020
    g = np.stack(np.meshgrid(np.arange(-.24, .24, cs * .9), np.arange(-.14, .14, cs * .9), np.arange(-.02, .24, cs * .9), indexing="ij"), -1).reshape(-1, 3); pts = g + rs.uniform(-.3, .3, g.shape) * cs; tr = cKDTree(pts); ph = rs.rand(len(pts)) * 6
    def curl(P): d, i = tr.query(P + (np.stack([noise(P, 60, k) for k in range(3)], 1) - .5) * .008, k=1); t = np.clip(d / (cs * .78), 0, 1); return am * (np.sqrt(np.clip(1 - t * t, 0, 1)) - .45) + am * .12 * np.sin(d / cs * 20 + ph[i])
    ties = [((x, 0, .092), x) for x in (-.075, .075)]; W = [cap((-.125, 0, .090), (.125, 0, .090), .078, .078), ell((0, 0, .090), (.055, .086, .086)), ell((-.125, 0, .092), (.055, .088, .086)), ell((.125, 0, .092), (.055, .088, .086))]
    fl = sculpt(W, .0042, .02, disp=(curl, am)); D = field(fl[0], W, .02); dk = dict(zip(map(tuple, np.round(fl[0], 5)), np.clip(.55 - (D + am * .55) / (1.1 * am), 0, 1))); skin(b, fl, "Wool", lambda P: ramp(P[:, 2], .06, .17) * .5, lambda P: np.array([dk.get(tuple(q), 0) for q in np.round(P, 5)]) * .7 + ramp(P[:, 2], .05, .0) * .3, v=.6)
    for s in (-1, 1): a = np.linspace(0, 4.6 * pi, 60); b.add(tube([(s * (.176 + .010 * math.cos(q * .11)), (.012 + .0042 * q) * math.cos(q), .092 + (.012 + .0042 * q) * math.sin(q)) for q in a], [.0135 + .0025 * math.sin(q * 9) for q in a], 9, angle=80, wob=.2), "Wool", dirt=.12)
    for (_, _, _), x in ties: b.add(tube([(x + .003 * math.sin(3 * q), .087 * math.cos(q), .091 + .087 * math.sin(q)) for q in np.linspace(0, 2 * pi, 40)], .0048, 7), "Rope"); [b.add(tube([(x, 0, .178), (x + .010, k * .022, .192), (x + .004, k * .040, .182), (x + .016, k * .050, .166)], [.0042, .004, .0036, .002], 6), "Rope") for k in (-1, 1)]
    for i in r.sample(range(len(fl[0])), 90): p, n_ = fl[0][i], fl[2][i]; plume(b, p - n_ * .006, (n_[0] * .5 + r.uniform(-.6, .6), n_[1] * .5, -.4), n_, .032, .034, 2, "FurCream", soft=.9, lift=0, droop=40, nu=2, nv=3)


def build(name): b = Build(name, seed=sum(map(ord, name))); REG[name](b); return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]
    for name in REG:
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); st = export(build(name), out); (out / (name + ".json")).write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
