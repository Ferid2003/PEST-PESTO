"""Surface pass: turns the plain sculpt into skin, torn muscle, bone, horn, iron and glow.

Every material adds its own relief (muscle strands, wrinkles, pores, cracks, growth rings, rust pits) as real
displacement on the dense mesh, then paints base colour, roughness, metalness and emission to match.
"""
import numpy as np
from numba import njit, prange
from scipy import sparse
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
from .noise import fbm, cells
from .volume import locate, unit, SWEEP
from .anatomy import HIDE, MUSCLE, BONE, HORN, TEETH, GORE, GLOW, IRON, CHITIN, SAC, CLAW, LEATHER, DIM


def lin(h):
    c = np.array([int(h[i:i+2], 16) for i in (1, 3, 5)])/255
    return np.where(c <= 0.04045, c/12.92, ((c + 0.055)/1.055)**2.4)


LOOK = dict(hide="#6E625C", hide2="#8E7A6B", hide_dark="#2E2628", muscle="#5E1512", muscle2="#93392A", fat="#C49A6C",
            bone="#B9A683", bone_dark="#5C4630", horn="#3A2E26", horn_tip="#A08A68", iron="#4A4644", rust="#4A2417",
            chitin="#2A2024", chitin2="#5A3A34", claw="#1E1816", teeth="#CDBB90", gore="#4A0D0C", glow="#7BFF2A", sac="#6E8A2A", leather="#33211A", leather2="#5E3E2A",
            wrinkle=1.0, folds=1.0, raw=0.0, pebble=1.0, fibre=1.0, veins=60, vein_col="#4A2A3C", blood=1.0, glow_power=1.0)


def sstep(a, b, x):
    t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)


@njit(cache=True)
def _normals(V, F):
    N = np.zeros_like(V)
    for t in range(len(F)):
        a, b, c = F[t]
        ux, uy, uz = V[b, 0] - V[a, 0], V[b, 1] - V[a, 1], V[b, 2] - V[a, 2]
        vx, vy, vz = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]
        x, y, z = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
        for i in (a, b, c):
            N[i, 0] += x; N[i, 1] += y; N[i, 2] += z
    for i in range(len(V)):
        L = (N[i, 0]**2 + N[i, 1]**2 + N[i, 2]**2)**0.5 + 1e-20
        N[i, 0] /= L; N[i, 1] /= L; N[i, 2] /= L
    return N


def axis_of(D, own):
    """Unit direction along the primitive that owns each vertex."""
    ax = np.array([D[7][int(p[0]) + int(p[1]) - 1, :3] - D[7][int(p[0]), :3] if k == SWEEP else (0.2, 0.1, -1.0) for k, p in zip(D[0], D[1])]) + 1e-5
    return (ax/np.linalg.norm(ax, axis=1)[:, None])[own]


def smoother(F, n):
    """Row-normalised neighbour average as a sparse matrix."""
    i = np.concatenate([F[:, 0], F[:, 1], F[:, 2]]); j = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    A = sparse.csr_matrix((np.ones(len(i), np.float32), (i, j)), shape=(n, n)); d = np.asarray(A.sum(1)).ravel()
    return sparse.diags(1/np.maximum(d, 1)).astype(np.float32) @ A


def drop_crumbs(V, F, keep=400):
    """Remove tiny floating specks left by cuts and noise."""
    n = len(V); A = sparse.csr_matrix((np.ones(len(F)*2, np.int8), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n))
    _, lab = sparse.csgraph.connected_components(A, directed=False)
    ok = np.bincount(lab)[lab] >= keep; new = np.cumsum(ok) - 1
    return V[ok], new[F[ok[F[:, 0]]]]


def trace_veins(V, N, tree, start, axis, rng, count, step=0.011, length=(18, 60)):
    """Random walks over the skin that follow the limbs and fork. Returns points and radii."""
    pts, rad = [], []; stack = []
    if not len(start):
        return np.zeros((0, 3)), np.zeros(0)
    for _ in range(count):
        i = start[rng.integers(len(start))]; stack.append((V[i], axis[i]*rng.choice([-1, 1]), rng.uniform(0.8, 1.25), int(rng.integers(*length))))
    while stack:
        p, d, r, n = stack.pop(); turn = rng.normal(0, 0.3, 3)
        for s in range(n):
            j = tree.query(p)[1]; nn = N[j]
            turn = turn*0.75 + rng.normal(0, 0.32, 3); d = d + turn*0.55 + axis[j]*np.sign(np.dot(axis[j], d) + 1e-9)*0.15
            d = unit(d - nn*np.dot(d, nn)); q = V[tree.query(p + d*step)[1]]
            for t in (0, 0.25, 0.5, 0.75):
                pts.append(p*(1 - t) + q*t); rad.append(r*(1 - 0.75*(s + t)/n))
            p = q
            if rng.random() < 0.07 and n - s > 8:
                stack.append((p, d + np.cross(nn, d)*rng.choice([-1, 1])*0.9, r*0.7, (n - s)*2//3))
    return np.array(pts), np.array(rad)


def finish(S, V, F, vol, lo, voxel, look=None, seed=3, log=print):
    """Displace and paint. Returns dict(v, f, n, color, rough, metal, emit, mat)."""
    L = {**LOOK, **(look or {})}; rng = np.random.default_rng(seed)
    V, F = drop_crumbs(V, F); D = S.pack()
    V = V.astype(np.float64); W = smoother(F, len(V))
    N = _normals(V, F)
    if np.mean(np.einsum('ij,ij->i', N, V - V.mean(0))) < 0:
        F = F[:, ::-1].copy(); N = -N
    own, second, gap, loc, flay = locate(V, *D)
    mat = D[2][own]; mat2 = D[2][second]; w2 = 0.5*(1 - sstep(0, 0.004, gap)); w2[mat == mat2] = 0
    P = V.astype(np.float64); n = len(P); log(f"  {n} verts")
    # shared noise fields
    big = fbm(P, 5.0, 4, 11); mid = fbm(P, 16.0, 4, 21); fine = fbm(P, 70.0, 3, 31)
    T = flay*1.15 + L["raw"] + 0.42*big + 0.20*mid + 0.07*fine; torn = sstep(0.50, 0.53, T); lip = np.exp(-((T - 0.485)/0.022)**2)
    size = np.clip(loc[:, 3], 0.012, 0.12); scale = np.clip(size/0.05, 0.35, 1.5)
    freq = 70.0/np.sqrt(np.clip(size/0.05, 0.3, 2.0))
    # large folds that wrap across the limbs, and a few long gashes
    along = loc[:, 2]
    wrap = fbm(np.column_stack([P[:, 0]*0.45, P[:, 1]*0.45, P[:, 2]*0.45]) + axis_of(D, own)*along[:, None]*0.8, 15.0, 3, 101, 0.45, True)
    gz = P + 0.05*np.column_stack([big, mid, big*mid]); g = fbm(gz*np.array([1.0, 1.0, 0.33]), 4.2, 2, 111, 0.3, True)
    gash = sstep(0.93, 0.985, g)*sstep(0.05, 0.35, fbm(P, 3.3, 2, 113)); welt = sstep(0.82, 0.93, g)*(1 - gash)*sstep(0.05, 0.35, fbm(P, 3.3, 2, 113))
    fc = np.column_stack([loc[:, 0]*freq, loc[:, 1]*freq, loc[:, 2]*freq*0.07 + own*3.7]).astype(np.float64)
    fibre = fbm(fc, 1.0, 3, 41, 0.55, True); fib_fine = fbm(fc, 2.7, 2, 43, 0.5, True)
    axis = axis_of(D, own)
    vein = np.zeros(n)
    if L["veins"]:
        tree = cKDTree(V); s = np.flatnonzero(((mat == HIDE) & (torn < 0.1) & (loc[:, 3] > 0.022)) | (mat == SAC))
        vp, vr = trace_veins(V, N, tree, s, axis, rng, L["veins"])
        if len(vp):
            dd, ii = cKDTree(vp).query(V, distance_upper_bound=0.02, workers=-1); ok = np.isfinite(dd); r = vr[np.minimum(ii, len(vr) - 1)]
            vein = np.where(ok, np.exp(-(dd/(0.0042*np.maximum(r, 0.35)))**2)*np.maximum(r, 0.3), 0)*(1 - torn)
    disp = np.zeros(n, np.float32); col = np.zeros((n, 3), np.float32); rough = np.zeros(n, np.float32)
    metal = np.zeros(n, np.float32); emit = np.zeros(n, np.float32); C = {k: lin(v) for k, v in L.items() if isinstance(v, str)}
    mix = lambda a, b, t: a*(1 - t[:, None]) + b*t[:, None]
    memo = {}

    def relief(m, i):
        """(displacement, cache) for the vertices i as material m."""
        p = P[i]
        if m in (HIDE, MUSCLE):
            t = torn[i] if m == HIDE else np.ones(len(i), np.float32)
            mus = (fibre[i]*0.0062 + fib_fine[i]*0.0018)*scale[i]*L["fibre"] - 0.002
            warp = p + 0.012*np.column_stack([mid[i], fine[i], big[i]])
            wr = fbm(warp, 24.0, 4, 51, 0.55, True); peb = cells(warp, 115.0, 5)
            pe = sstep(0.05, 0.4, peb[:, 1] - peb[:, 0])
            wart = cells(p, 26.0, 8); wa = (wart[:, 2] > 0.8)*sstep(0.34, 0.1, wart[:, 0])
            sk = 0.0045 - wr*0.0058*L["wrinkle"] + pe*0.0011*L["pebble"] + 0.003*wa + fibre[i]*0.0038*scale[i]*L["fibre"] \
                + 0.0056*vein[i] + 0.0060*lip[i] + 0.004*mid[i] - 0.0085*wrap[i]*np.clip(scale[i], 0.35, 1.2)*L["folds"] - 0.011*gash[i] + 0.0035*welt[i]
            return mus*t + sk*(1 - t), dict(t=t, wr=wr, pe=pe, wa=wa)
        if m in (BONE, TEETH):
            q = 0.35 if m == TEETH else 1.0
            pit = cells(p, 190.0, 9); crack = cells(p*np.array([1.0, 1.0, 0.6]) + 0.03*np.column_stack([mid[i], big[i], fine[i]]), 17.0, 10)
            cr = sstep(0.035, 0.0, crack[:, 1] - crack[:, 0])*sstep(-0.2, 0.3, big[i] + mid[i]); po = sstep(0.45, 0.2, pit[:, 0])*sstep(0.05, 0.5, mid[i])
            big_cr = cells(p*np.array([1.0, 1.0, 0.5]) + 0.06*np.column_stack([mid[i], big[i], fine[i]]), 7.0, 19)      # long splits, only on heavy bone
            split = sstep(0.045, 0.0, big_cr[:, 1] - big_cr[:, 0])*sstep(0.03, 0.06, size[i]); cr = np.maximum(cr, split)
            stain = fbm(p + 0.03*np.column_stack([mid[i], big[i], fine[i]]), 9.0, 5, 81)
            return q*(0.0030*mid[i] + 0.0032*fibre[i] + 0.0012*fib_fine[i] - 0.0038*cr - 0.0045*split - 0.0016*po - 0.0022*sstep(0.0, 0.3, stain)), dict(cr=cr, po=po, st=stain)
        if m in (HORN, CLAW):
            a = loc[i, 2]; r = size[i]; f = 1/np.clip(r*0.42, 0.007, 0.03)
            ph = a*f + 0.9*mid[i]; saw = ph - np.floor(ph); ring = sstep(0, 0.75, saw)*(1 - sstep(0.82, 1.0, saw))
            g = 1.0 if m == HORN else 0.25
            return g*ring*np.clip(r*0.16, 0.001, 0.009) + 0.0022*fibre[i]*scale[i] + 0.0015*mid[i], dict(ring=ring)
        if m == LEATHER:
            fold = fbm(p*np.array([1.0, 1.0, 0.22]), 34.0, 3, 71, 0.5, True); crease = fbm(p, 45.0, 3, 73, 0.5, True)
            return 0.0045*fold - 0.0018*crease + 0.002*mid[i], dict(fold=fold, cr=crease)
        if m == IRON:
            pit = cells(p, 55.0, 12); po = sstep(0.5, 0.15, pit[:, 0])*sstep(-0.1, 0.5, mid[i]); dent = fbm(p, 11.0, 2, 61)
            flake = sstep(0.05, 0.2, fbm(p, 20.0, 4, 63))
            return 0.0035*dent - 0.0026*po + 0.0012*flake + 0.0007*fine[i], dict(po=po, fl=flake)
        if m == CHITIN:
            e = cells(p + 0.015*np.column_stack([mid[i], big[i], fine[i]]), 20.0, 14); gr = sstep(0.16, 0.0, e[:, 1] - e[:, 0])
            pit = cells(p, 80.0, 15); po = sstep(0.4, 0.15, pit[:, 0])
            return 0.0055*fibre[i] - 0.0045*gr - 0.002*po + 0.004*mid[i], dict(gr=gr, po=po)
        if m == SAC:                                                        # stretched membrane: branching vessels and pinched folds
            q = p + 0.05*np.column_stack([mid[i], big[i], fine[i]]); net = sstep(0.80, 0.97, fbm(q, 7.5, 2, 91, 0.35, True)); fold = fbm(q*np.array([1.0, 1.0, 0.35]), 26.0, 3, 93, 0.5, True)
            return 0.0065*net - 0.0035*fold + 0.006*mid[i] + 0.0045*vein[i], dict(net=np.clip(net + vein[i], 0, 1), fold=fold)
        e = cells(p + 0.02*np.column_stack([mid[i], big[i], fine[i]]), 21.0 if m != GORE else 30.0, 17); net = sstep(0.17, 0.0, e[:, 1] - e[:, 0])
        s = 1.0 if m != GORE else -0.8
        return s*0.0045*net + 0.004*mid[i] + 0.0015*fine[i], dict(net=net)

    def each(fn):
        for m in np.unique(np.r_[mat, mat2[w2 > 0]]):
            a = np.flatnonzero(mat == m); b = np.flatnonzero((mat2 == m) & (w2 > 0)); i = np.r_[a, b]; w = np.r_[1 - w2[a], w2[b]].astype(np.float32)
            if len(i):
                fn(int(m), i, w)

    def do_relief(m, i, w):
        d, c = relief(m, i); memo[m] = c; np.add.at(disp, i, (d*w).astype(np.float32))
    each(do_relief)
    # thin parts (teeth, claw tips) must not be eaten by relief
    disp *= np.clip(loc[:, 3]/0.016, 0.15, 1)
    V2 = V + N*disp[:, None]; N2 = _normals(V2, F)
    # curvature at two scales, and ambient occlusion measured in the volume
    def curv(it):
        q = V2.astype(np.float32)
        for _ in range(it):
            q = W @ q
        return np.einsum('ij,ij->i', V2 - q, N2)
    c1 = np.clip(curv(2)/(voxel*0.35), -1, 1); c2 = np.clip(curv(14)/(voxel*1.6), -1, 1)
    for _ in range(1):
        c1 = W @ c1
    half = vol[::2, ::2, ::2] > 0; edt = distance_transform_edt(half).astype(np.float32)*voxel*2; occ = np.zeros(n)
    for h, w in ((0.012, .2), (0.03, .25), (0.07, .3), (0.15, .25)):
        q = (V2 + N2*h - lo)/(2*voxel); occ += w*np.clip(1 - map_coordinates(edt, q.T, order=1, mode='nearest', cval=1)/h, 0, 1)
    ao = np.clip(1 - 1.05*occ, 0.04, 1)
    cav = np.clip(-c1*0.75 - c2*0.6, 0, 1); edge = np.clip(c1*0.7 + c2*0.45, 0, 1)

    def paint(m, i, w):
        c = memo[m]; K = len(i); b01 = 0.5 + 0.5*big[i]; m01 = 0.5 + 0.5*mid[i]; r = np.full(K, 0.6); me = np.zeros(K); em = np.zeros(K)
        if m in (HIDE, MUSCLE):
            t = c["t"]; lowz = sstep(0.9, 0.1, P[i, 2]/P[:, 2].max())
            sk = mix(np.broadcast_to(C["hide"], (K, 3)), C["hide2"], sstep(0.30, 0.80, b01*0.8 + m01*0.2))
            sk = mix(sk, C["hide_dark"], np.clip(0.75*sstep(0.45, 0.8, 1 - b01) + 0.25*lowz, 0, 0.85)); sk = mix(sk, C["hide_dark"], 0.38*c["wr"])
            sk = mix(sk, C["vein_col"], 0.78*np.clip(vein[i], 0, 1)); sk = mix(sk, C["muscle"], 0.5*c["wa"])
            sk = mix(sk, C["muscle"], np.clip(L["blood"]*(0.9*sstep(0.36, 0.5, T[i]) + 0.35*sstep(0.45, 0.8, m01)*sstep(0.2, 0.5, T[i])), 0, 1))
            mu = mix(np.broadcast_to(C["muscle"], (K, 3)), C["muscle2"], sstep(0.3, 0.9, fibre[i])*0.8)
            mu = mix(mu, C["fat"], 0.55*sstep(0.62, 0.95, fib_fine[i])*sstep(0.45, 0.7, m01)); mu = mix(mu, C["gore"], 0.75*sstep(0.45, 0.05, fibre[i]))
            sk = mix(sk, C["hide_dark"], 0.6*sstep(0.5, 0.95, wrap[i])); sk = mix(sk, C["gore"], 0.9*gash[i]); sk = mix(sk, C["muscle2"], 0.30*welt[i])
            mu = mix(mu, C["hide_dark"], 0.55*sstep(0.45, 0.75, 1 - b01))                          # dried, scabbed meat
            q = mix(sk, mu, t); r = (0.80 - 0.14*c["pe"] + 0.08*c["wr"] - 0.45*gash[i])*(1 - t) + np.clip(0.30 + 0.45*sstep(0.35, 0.75, 1 - m01), 0, 0.75)*t
        elif m in (BONE, TEETH):
            base = C["bone"] if m == BONE else C["teeth"]
            q = mix(np.broadcast_to(base, (K, 3)), C["bone_dark"], np.clip(0.8*c["cr"] + 0.35*c["po"] + 0.62*sstep(-0.12, 0.45, c["st"]) + 0.38*(1 - fibre[i]), 0, 0.92))
            if m == TEETH:
                q = mix(q, C["bone_dark"], 0.7*sstep(0.45, 0.0, loc[i, 2]/0.05)); r[:] = 0.35
            else:
                q = mix(q, C["gore"], 0.7*L["blood"]*sstep(0.0, 0.4, -c["st"])*sstep(0.45, 0.7, m01)); r = 0.70 + 0.2*c["cr"] + 0.1*m01
        elif m in (HORN, CLAW):
            tip = sstep(0.02, 0.0, size[i] - 0.012) if m == HORN else sstep(0.012, 0.003, size[i])
            q = mix(np.broadcast_to(C["horn" if m == HORN else "claw"], (K, 3)), C["horn_tip"], np.clip(0.35*c["ring"]*m01 + 0.45*tip*(m == HORN) + 0.25*(fibre[i] - 0.4), 0, 0.8))
            r = 0.5 - 0.15*tip
        elif m == IRON:
            ru = np.clip(sstep(0.35, 0.7, 0.55*b01 + 0.45*m01) + 0.7*c["po"], 0, 1)
            q = mix(np.broadcast_to(C["iron"], (K, 3)), C["rust"], ru*0.85); me = 0.95*(1 - 0.85*ru); r = 0.42 + 0.42*ru
            bare = np.clip(edge[i]*1.6 - 0.25, 0, 1); q = mix(q, lin("#A9A49C"), bare*0.85); me = np.maximum(me, bare); r = r*(1 - bare) + 0.3*bare
            q = mix(q, C["gore"], 0.6*L["blood"]*sstep(0.6, 0.85, 1 - b01))
        elif m == LEATHER:
            q = mix(np.broadcast_to(C["leather"], (K, 3)), C["leather2"], np.clip(0.6*c["fold"]*m01 + 0.3*c["cr"], 0, 1)); r = 0.55 + 0.25*c["cr"]
            q = mix(q, C["gore"], 0.75*L["blood"]*sstep(0.5, 0.75, b01))
        elif m == CHITIN:
            q = mix(np.broadcast_to(C["chitin"], (K, 3)), C["chitin2"], np.clip(0.7*sstep(0.4, 0.8, fibre[i]*0.6 + 0.4*m01), 0, 1)); q = mix(q, C["gore"], 0.7*c["gr"]); r = 0.36 + 0.3*c["gr"] + 0.12*m01
        elif m == GORE:
            q = mix(np.broadcast_to(C["gore"], (K, 3)), C["muscle"], 0.4*m01 + 0.3*c["net"])*(0.25 + 0.75*ao[i][:, None]**1.5); r[:] = 0.26
        elif m == SAC:
            thin = sstep(0.35, 0.8, 0.5*m01 + 0.5*b01)*(1 - 0.6*c["fold"])
            q = mix(np.broadcast_to(C["sac"], (K, 3)), C["hide2"], 0.6*sstep(0.3, 0.7, m01)); q = mix(q, C["hide_dark"], 0.7*c["fold"]*(1 - thin)); q = mix(q, C["muscle"]*0.45, 0.88*c["net"])
            q = mix(q, C["glow"]*0.35, 0.55*thin*(1 - c["net"])); r = 0.30 + 0.2*c["fold"]; em = 0.20*thin**2*(1 - c["net"])
        else:
            base = C["glow"]
            q = mix(np.broadcast_to(base*0.55, (K, 3)), C["muscle"]*0.5, 0.92*c["net"]); r[:] = 0.28
            em = (1 - 0.88*c["net"])*(0.55 + 0.9*m01**2)*(0.22 if m == DIM else 1.0)
        dirt = np.clip(0.85*cav[i] + 0.55*(1 - ao[i]), 0, 0.93)
        if m not in (GLOW, SAC, DIM):
            q = q*(1 - dirt[:, None]*np.array([0.82, 0.95, 0.97])); q = q*(1 + 0.75*edge[i][:, None]) + 0.02*edge[i][:, None]
        q = q*(0.9 + 0.2*(0.5 + 0.5*fine[i]))[:, None]
        for dst, src in ((col, q*w[:, None]), (rough, r*w), (metal, me*w), (emit, em*w)):
            np.add.at(dst, i, src.astype(np.float32))
    each(paint)
    return dict(v=V2.astype(np.float32), f=F.astype(np.int32), n=N2.astype(np.float32), color=np.clip(col, 0, 1), rough=np.clip(rough, 0.05, 1),
                metal=np.clip(metal, 0, 1), emit=emit*L["glow_power"], ao=ao.astype(np.float32), mat=mat, glow=C["glow"],
                torn=torn.astype(np.float32), axis=axis.astype(np.float32))
