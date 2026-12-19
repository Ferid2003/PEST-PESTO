"""Compose the final valley backdrop from the Gaea build + guide, write masks and Nanite-ready GLB tiles.

Run with Blender's Python (numpy + OpenImageIO):
  python -I compose.py
Inputs : ../Guide/PP_Guide.npy (2048, guide.py), ../Build/Height.exr (Gaea 1K float, transposed on import)
Outputs: ../Out3/PP_Backdrop_Height.npy (2049x2049 m), ../Out3/T_V_BackdropMaskA.png (R rock, G moss, B scree, A snow),
         ../Out3/T_V_BackdropMaskB.png (R flow, G wear, B deposits, A altitude), ../Out3/Tiles/BD_r{row}_c{col}.glb
Grid: vertex (i,j) at x = -4000 + j*cell (east), y = 5200 - i*cell (north), cell = 8000/2048 m.
Inside the playable footprint (|x|<=300, -302<=y<=300) heights follow valley.H minus 0.6 m and quads are dropped.
"""
import numpy as np, OpenImageIO as oiio, pathlib, json, struct, sys
from math import pi
HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / 'Out3'; (OUT / 'Tiles').mkdir(parents=True, exist_ok=True)
N = 2048; CELL = 8000. / N; X0, Y1 = -4000., 5200.
ZMIN, ZRANGE = -200., 2000.
def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

# ---------- valley.H, vectorised (keep in step with Content/Python/valley.py) ----------
def shore(x):
    ax = np.abs(x)
    return -110 - np.minimum(170, np.maximum(ax - 25, 0) ** 1.29 * .35) + sm((ax - 20) / 28) * (8 * np.sin(x / 11) + 4 * np.cos(x / 5))
def vnoise(x, y):
    i = np.floor(x); j = np.floor(y); a = sm(x - i); b = sm(y - j)
    def rnd(p, q):
        n = np.sin(p * 43.53 + q * 127.1) * 43758.5453; return n - np.floor(n)
    return ((1 - a) * rnd(i, j) + a * rnd(i + 1, j)) * (1 - b) + ((1 - a) * rnd(i, j + 1) + a * rnd(i + 1, j + 1)) * b
def H(x, y):
    d = y - shore(x); ax = np.abs(x)
    start = 89+33*(1-sm((ax-12)/36))
    west, north = sm((ax - 136) / 103), sm((y - start) / (215-start))
    edge = west + north - west * north
    h = (1.25 * np.sin(x * .077) + 1.75 * np.cos(y * .095) + .5 * np.sin(.2 * x + .19 * y)) * sm(np.maximum.reduce([(ax - 80) / 49, (y - 37) / 57, (-y - 32) / 40])) * sm((ax - 4) / 43)
    h = h + 7 * sm((x - 22) / 40) * sm((y - 26) / 32)
    cliff = 24 + 34*vnoise(x/83,y/106) + 16*vnoise(x/38,y/35) + 5*vnoise(x/16,y/13) + 1.6*vnoise(x/6,y/7)
    gorge = (x-17*np.sin((y-110)/50))/(24+.16*np.maximum(0,y-100))
    h += edge*cliff*(1-.72*np.exp(-gorge*gorge)*sm((259-y)/96))
    h = h * (1 - sm((x + 136) / 10) * sm((127 - x) / 10) * sm((y + 40) / 12) * sm((32 - y) / 12))
    h = h * (1 - sm((-x - 2) / 10) * sm((130 + x) / 10) * sm((y - 9) / 11) * sm((85 - y) / 10))
    h = h + 1.28 * sm((-y - 8) / 18) * sm((-x - 56) / 8) * sm((x + 82) / 10) * sm((y + 53) / 13)
    h = h + (1.48 + 1.2 * sm((y - 47) / 4)) * sm((-x - 37) / 34) * sm((y - 16) / 12) * sm((124 + x) / 14) * sm((85 - y) / 12)
    headland = sm((ax-83)/35)*sm((289-ax)/51)*sm((281+y)/36)
    wave = .3*np.sin(.15*x+.19*y)
    rough = .48*(vnoise(x/53,y/42)-.5)+.22*(vnoise(x/19,y/21)-.5)
    h = h + sm(((-y) - 42) / 50) * np.minimum(26, np.maximum(0, ax - 48) * .27) * (1+wave*(1-headland)+rough*headland)
    h = h - 4.4 * sm((-y - 42) / 60)
    h = h * sm((d - 1) / 21)
    a = np.maximum(h, -3.95) - 4.4 * (1 - sm((d - 1) / 21)) - np.maximum(0, 4 - d) * .25
    b = np.maximum(-4.4, h - 4.4 * (1 - sm((d - 1) / 21))) - np.maximum(0, 4 - d) * .25
    return np.where(d < -9, -9., np.where(d > 25, a, b))

def read_exr(p):
    i = oiio.ImageInput.open(str(p)); a = i.read_image('float'); i.close(); return a[..., 0]
def resample(a, n):
    """Bilinear resample of a square grid onto n x n vertices spanning the same extent (pixel centres)."""
    m = a.shape[0]
    t = (np.arange(n) * (m / (n - 1))) - .5
    t = np.clip(t, 0, m - 1.001); i0 = np.floor(t).astype(int); f = t - i0
    r = a[i0] * (1 - f)[:, None] + a[i0 + 1] * f[:, None]
    return r[:, i0] * (1 - f)[None, :] + r[:, i0 + 1] * f[None, :]
def blur(a, r):
    k = np.exp(-.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2); k /= k.sum()
    p = np.pad(a, 3 * r, mode='edge')
    p = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, p)
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guide import fbm, coast

# ---------- islands (pass 2c): replace the guide's mesas seaward of the coast ----------
# cx, cy, half-length, half-width, height, axis angle (deg), lean direction (deg)
ISLANDS = [(-291, -635, 150, 92, 98, 20, 200), (228, -549, 88, 52, 64, -30, 60), (-602, -796, 165, 90, 160, 75, 330),
           (536, -825, 240, 126, 168, -15, 150), (-93, -476, 38, 22, 34, 40, 10), (-1350, -1250, 390, 215, 240, 10, 250),
           (1450, -1500, 310, 260, 270, -40, 100)]
STACKS = [(860, -560, 62, 178), (1060, -675, 50, 150), (790, -470, 18, 70), (-470, -560, 16, 58), (-190, -760, 22, 80),
          (380, -700, 15, 52), (700, -960, 26, 96), (-820, -700, 20, 66)]
ARCH = ((882, -573, 120.), (1040, -664, 110.), 150., 40., 30.)   # leg A, leg B (x, y, z of spring), apex z, width, thickness

def island_field(X, Y):
    isl = np.full_like(X, -999.)
    for k, (cx, cy, w, dd, h, ang, lean) in enumerate(ISLANDS):
        a = np.radians(ang); lx = (X - cx) * np.cos(a) + (Y - cy) * np.sin(a); ly = -(X - cx) * np.sin(a) + (Y - cy) * np.cos(a)
        box = (np.abs(lx) < 1.6 * w) & (np.abs(ly) < 1.8 * dd)
        if not box.any(): continue
        x, y, LX, LY = X[box], Y[box], lx[box], ly[box]
        wu = LX + .5 * w * (fbm(x, y, 1 / (.9 * w), 4, 300 + k) - .5); wv = LY + .5 * dd * (fbm(x, y, 1 / (.9 * w), 4, 340 + k) - .5)
        q = 1 - (wu / w) ** 2 - (wv / dd) ** 2
        bl = np.radians(lean - ang); ox, oy = .32 * np.cos(bl), .32 * np.sin(bl)
        q2 = 1 - (wu / w - ox) ** 2 / .8 - (wv / dd - oy) ** 2 / .8      # upper tiers drift toward the lean
        b = np.radians(lean); s = ((x - cx) * np.cos(b) + (y - cy) * np.sin(b)) / w      # -1..1 along the lean
        tilt = 1 + .42 * np.clip(s, -1, 1)
        n1 = .12 * (fbm(x, y, 1 / 90, 3, 400 + k) - .5); n2 = .12 * (fbm(x, y, 1 / 70, 3, 420 + k) - .5)
        # stepped: a low bench, a mid terrace and the crown, each with its own cliff band
        lvl = .38 + .3 * sm((q - .2 + n1) / .045) + .32 * sm((q2 - .45 + n2) / .045)
        top = h * tilt * lvl * (.9 + .22 * fbm(x, y, 1 / 60, 4, 460 + k, True))
        wall = sm((q + .03 * (fbm(x, y, 1 / 40, 3, 480 + k) - .5)) / .05)
        apron = 6 * sm((q + .14) / .14)                                    # talus shelf at the waterline
        z = np.maximum(-35 + (top + 35) * wall, -35 + 35 * sm((q + .14) / .1) + apron)
        z = np.where(q > -.24, z, -999.)
        isl[box] = np.maximum(isl[box], z)
    for k, (cx, cy, r, h) in enumerate(STACKS):
        d = np.hypot(X - cx, Y - cy); box = d < 2.5 * r
        if not box.any(): continue
        x, y = X[box], Y[box]
        rr = r * (1 + .25 * (fbm(x, y, 1 / (.8 * r), 3, 500 + k) - .5))
        q = 1 - d[box] / rr
        z = -35 + (h * (.85 + .2 * fbm(x, y, 1 / 25, 3, 520 + k, True)) + 35) * sm(q / .12) - 18 * sm(q / .5) * (fbm(x, y, 1 / 30, 2, 540 + k) - .5)
        z = np.where(q > -.1, z, -999.)
        isl[box] = np.maximum(isl[box], z)
    return isl

def main():
    g = np.load(HERE / 'Guide' / 'PP_Guide.npy')                      # 2048 pixel centres
    e = read_exr(HERE / 'Build' / 'Height.exr').T                     # Gaea reads the PNG transposed
    gs = g[::2, ::2]; Afit = np.vstack([gs.ravel(), np.ones(gs.size)]).T
    k, c0 = np.linalg.lstsq(Afit, e.ravel(), rcond=None)[0]
    print('gaea fit', k, c0, 'corr', np.corrcoef(gs.ravel(), e.ravel())[0, 1])
    e = (e - c0) / k                                                   # regression back onto the guide's 0..1 scale
    M = N + 1
    zg = ZMIN + resample(g, M) * ZRANGE
    ze = ZMIN + resample(e, M) * ZRANGE
    x = X0 + np.arange(M) * CELL; y = Y1 - np.arange(M) * CELL
    X, Y = np.meshgrid(x, y)
    # Gaea for the high country, guide for sea/islands/coast so the bay stays open
    w = sm((zg - 25) / 140) * sm((Y - coast(X)) / 60)   # islands and sea stay on the guide
    # Gaea supplies the erosion detail (ravines, strata, talus) as a high-pass on top of the guide's forms,
    # so the large-scale layout and heights stay where the guide put them.
    # Separate Gaea erosion from the guide. A high pass on the entire eroded
    # surface counted the guide slopes twice. Limit the amplitude of narrow cuts.
    diff = ze - zg
    residual = blur(diff, 2) - blur(diff, 16)
    detail = 30*np.tanh(residual/43)
    z = zg + w * (blur(zg, 5) - zg + detail)
    # re-cut the Split Crown gorge (Gaea's 8 m cells soften it)
    px, py, ang = 120., 2650., np.radians(14)
    r = np.hypot((X - px) / 1.1, Y - py)
    along = (X - px) * np.sin(ang) + (Y - py) * np.cos(ang)
    wander = 55 * np.sin(along / 260) + 25 * np.sin(along / 97 + 1.7) + 40 * (fbm(X, Y, 1 / 400, 3, 211) - .5)
    dl = np.abs((X - px) * np.cos(ang) - (Y - py) * np.sin(ang) - wander)
    # Rebuild the two shoulders around a stepped saddle. Preserve the crown
    # as an asymmetric landmark, with a recessed basin between the peaks.
    cut = r < 1510
    x,y = X[cut],Y[cut]
    wx = x + 105*(fbm(x,y,1/460,3,201)-.5)
    wy = y + 110*(fbm(x,y,1/490,3,202)-.5)
    def shoulder(cx,cy,h,sx,sy,skew):
        u,v = (wx-cx+skew*(wy-cy))/sx,(wy-cy)/sy
        return h*np.exp(-np.hypot(u,v)**1.13)
    base = 430 + 435*sm((y-1500)/1450)
    peak = np.maximum.reduce([shoulder(-126,2680,838,535,670,-.4),
                               shoulder(334,2490,771,460,610,.17),
                               shoulder(705,2390,545,480,700,-.3),
                               shoulder(-505,2300,536,540,580,.21)])
    saddle = 170*np.exp(-(dl[cut]/121)**1.5)*sm((3200-y)/500)
    blend = sm((1500-r[cut])/635)
    z[cut] += blend*(base+peak-saddle+detail[cut]-z[cut])
    # Split Crown couloirs: vertical gullies around the massif, sampled in (angle, height)
    th = np.arctan2(Y - py, X - px); rc = np.hypot(X - px, Y - py)
    slope0 = np.degrees(np.arctan(np.hypot(*np.gradient(z, CELL))))
    zw = 40 * fbm(X, Y, 1 / 300, 2, 231) + .06 * z
    Rr = .5 * rc + 350
    coul = fbm(Rr * np.cos(th) + zw, Rr * np.sin(th) + zw, 1 / 70, 4, 233, True)
    rib = fbm(Rr * np.cos(th) - 3 * zw, Rr * np.sin(th) + 3 * zw, 1 / 160, 3, 237, True)
    ribs = (14*coul + (24+.042*np.maximum(z,0))*rib) * sm((z-260)/470)
    z -= blur(ribs, 2)*sm((1900-rc)/650)
    # limestone strata: ledges on steep high rock
    band = z / 31 + 1.4 * fbm(X, Y, 1 / 500, 3, 251)
    z += 1.75*np.sin(2*pi*band)*sm((slope0-32)/15)*sm((z-300)/250)
    # islands and stacks, seaward of the coast
    dcoast = Y - coast(X)
    sea = np.where(dcoast < -30, np.minimum(z, -25 - 70 * sm(-dcoast / 900)), z)
    isl = island_field(X, Y)
    z = np.where(dcoast < -30, np.maximum(sea, isl), z)
    # fine relief so bilinear cells never read as facets
    rough = fbm(X, Y, 1 / 60, 4, 101, True) - .45
    slope0 = np.degrees(np.arctan(np.hypot(*np.gradient(z, CELL))))
    z = z + rough * (2 + 7 * sm((slope0 - 20) / 25)) * sm((z - 5) / 30)
    # playable footprint: follow valley.H, blend out over 160 m
    dout = np.maximum.reduce([np.abs(X) - 300, Y - 300, -302 - Y, np.zeros_like(X)])
    near = dout < 170
    hv = np.zeros_like(z); hv[near] = H(X[near], Y[near])
    t = sm(dout / 160)
    z = np.where(near, (1 - t) * (hv - .6) + t * z, z)
    np.save(OUT / 'PP_Backdrop_Height.npy', z.astype(np.float32))

    # ---------- masks ----------
    gy, gx = np.gradient(z, CELL)
    s = np.degrees(np.arctan(np.hypot(gx, gy)))
    lap = blur(z, 3); lap = (np.roll(lap, 1, 0) + np.roll(lap, -1, 0) + np.roll(lap, 1, 1) + np.roll(lap, -1, 1) - 4 * lap) / CELL ** 2
    diff = ze - zg
    wear = sm((-diff - 4) / 40) * (zg > 10)
    deposits = sm((diff - 2) / 25) * (zg > 0)
    concave = sm(lap * 40)
    flow = np.clip(.65 * blur(wear, 1) + .6 * concave * sm((s - 4) / 10), 0, 1)
    rock = sm((s - 31) / 13)
    rock = np.maximum(rock, .6 * sm((s - 24) / 10) * (fbm(X, Y, 1 / 90, 3, 7) > .5))
    snow = sm((z - 985 + 125*(fbm(X,Y,1/300,3,173)-.5)) / 285) * sm((52 + 14 * sm((z - 1120) / 220) - s) / 21) * (.75 + .5 * fbm(X, Y, 1 / 220, 3, 17))
    snow = np.clip(snow, 0, 1)
    below_cliff = blur(rock, 4)
    scree = np.clip(np.maximum(deposits * sm((s - 10) / 8), below_cliff * (1 - rock) * sm((s - 14) / 8)), 0, 1)
    moss = (1 - rock) * sm((34 - s) / 14) * sm((1150 - z) / 300) * (1 - snow) * sm((z - 1) / 6)
    moss = np.clip(moss * (.65 + .35 * fbm(X, Y, 1 / 140, 4, 23)) + .3 * flow * (1 - rock), 0, 1)
    alt = np.clip((z - ZMIN) / ZRANGE, 0, 1)
    def png(name, chans):
        a = np.dstack(chans)[:N, :N]
        spec = oiio.ImageSpec(N, N, 4, 'uint8'); spec.attribute('oiio:UnassociatedAlpha', 1)
        o = oiio.ImageOutput.create(str(OUT / name)); o.open(str(OUT / name), spec)
        o.write_image((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); o.close()
    png('T_V_BackdropMaskA.png', [rock, moss, scree, snow])
    png('T_V_BackdropMaskB.png', [flow, wear, deposits, alt])

    # ---------- GLB tiles ----------
    nrm = np.dstack([-gx, gy, np.ones_like(z)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)  # plan (east, north, up)
    inside = (np.abs(X) < 296) & (Y < 296) & (Y > -298)
    T = 8; Q = N // T
    manifest = []
    for ti in range(T):
        for tj in range(T):
            sl = (slice(ti * Q, ti * Q + Q + 1), slice(tj * Q, tj * Q + Q + 1))
            tx, ty, tz = X[sl], Y[sl], z[sl]
            cx, cy = float(tx.mean()), float(ty.mean())
            q_in = inside[sl]
            keep = ~(q_in[:-1, :-1] & q_in[1:, :-1] & q_in[:-1, 1:] & q_in[1:, 1:])
            if not keep.any(): continue
            # glTF: +Y up, right-handed. Plan east -> +X, north -> -Z, up -> +Y.
            pos = np.stack([tx - cx, tz, -(ty - cy)], -1).reshape(-1, 3).astype(np.float32)
            nn = nrm[sl]; nor = np.stack([nn[..., 0], nn[..., 2], -nn[..., 1]], -1).reshape(-1, 3).astype(np.float32)
            uv = np.stack([(tx - X0) / 8000., (Y1 - ty) / 8000.], -1).reshape(-1, 2).astype(np.float32)
            W = Q + 1; ii, jj = np.nonzero(keep); a = ii * W + jj
            tri = np.concatenate([np.stack([a, a + W, a + 1], 1), np.stack([a + 1, a + W, a + W + 1], 1)]).astype(np.uint32)
            name = f'BD_r{ti}_c{tj}'
            write_glb(OUT / 'Tiles' / f'{name}.glb', pos, nor, uv, tri.ravel())
            manifest.append({'name': name, 'cx': cx, 'cy': cy, 'tris': int(len(tri)), 'zmin': float(tz.min()), 'zmax': float(tz.max())})
    (OUT / 'tiles.json').write_text(json.dumps(manifest, indent=1))
    print('tiles', len(manifest), 'tris', sum(m['tris'] for m in manifest), 'z', float(z.min()), float(z.max()))

def arch():
    """The SE sea arch as its own mesh (plan metres about its centre): a noisy rounded band sprung between two stacks."""
    (ax_, ay_, az), (bx, by, bz), apex, wid, thk = ARCH
    A_ = np.array([ax_, ay_, az]); B_ = np.array([bx, by, bz]); C = (A_ + B_) / 2
    n, m = 96, 28
    t = np.linspace(-.08, 1.08, n)
    span = B_ - A_; dirh = np.array([span[0], span[1], 0]); dirh /= np.linalg.norm(dirh)
    side = np.array([-dirh[1], dirh[0], 0.])
    rise = apex - (az + bz) / 2
    P = A_[None] + t[:, None] * span[None]; P[:, 2] += rise * np.sin(np.pi * np.clip(t, 0, 1)) ** .8
    P[:, 2] -= 60 * (np.clip(-t, 0, None) + np.clip(t - 1, 0, None)) / .08     # feet sink into the stacks
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nv = np.cross(side, T); Nv /= np.linalg.norm(Nv, axis=1, keepdims=True)
    fat = 1 + 1.1 * (1 - np.sin(np.pi * np.clip(t, 0, 1))) ** 2
    ph = np.linspace(0, 2 * np.pi, m, endpoint=False)
    cu, cv = np.cos(ph), np.sin(ph)
    se = lambda c: np.sign(c) * np.abs(c) ** .6
    rng_ = np.random.default_rng(5)
    pos = []
    for i in range(n):
        noise = 1 + .22 * (fbm(np.full(m, i * 9.), ph * 40, 1 / 30, 4, 600, True) - .4)
        w_ = wid / 2 * fat[i] * noise; h_ = thk / 2 * fat[i] * noise
        pos.append(P[i][None] + se(cu)[:, None] * w_[:, None] * side[None] + se(cv)[:, None] * h_[:, None] * Nv[i][None])
    pos = np.array(pos).reshape(-1, 3) - C
    idx = []
    for i in range(n - 1):
        for j in range(m):
            a = i * m + j; b = i * m + (j + 1) % m
            idx += [a, a + m, b, b, a + m, b + m]
    idx = np.array(idx, np.uint32)
    # caps are buried in the stacks; vertex normals from faces
    tri = idx.reshape(-1, 3); fn = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    vn = np.zeros_like(pos)
    for k in range(3): np.add.at(vn, tri[:, k], fn)
    # outward check: flip winding if normals point inward
    cen = np.repeat(P - C, m, 0)
    if (np.sum(vn * (pos - cen), 1) < 0).mean() > .5: tri = tri[:, [0, 2, 1]]; vn = -vn
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    to_gl = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype(np.float32)
    uv = np.stack([np.repeat(t, m) * 15, np.tile(ph / (2 * np.pi), n) * 4], 1).astype(np.float32)
    (OUT / 'Arch').mkdir(exist_ok=True)
    write_glb(OUT / 'Arch' / 'BD_SeaArch.glb', to_gl(pos), to_gl(vn), uv, tri.ravel().astype(np.uint32))
    (OUT / 'Arch' / 'arch.json').write_text(json.dumps({'cx': float(C[0]), 'cy': float(C[1]), 'cz': float(C[2]), 'tris': int(len(tri))}))
    print('arch', len(tri), 'centre', C)

def write_glb(path, pos, nor, uv, idx):
    blobs = [pos.tobytes(), nor.tobytes(), uv.tobytes(), idx.tobytes()]
    offs = np.cumsum([0] + [len(b) for b in blobs]).tolist()
    bin_ = b''.join(blobs)
    gl = {'asset': {'version': '2.0', 'generator': 'PestPesto compose.py'},
          'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': path.stem}],
          'meshes': [{'name': path.stem, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
          'materials': [{'name': 'M_V_Backdrop'}],
          'buffers': [{'byteLength': len(bin_)}],
          'bufferViews': [{'buffer': 0, 'byteOffset': offs[k], 'byteLength': offs[k + 1] - offs[k]} for k in range(4)],
          'accessors': [
              {'bufferView': 0, 'componentType': 5126, 'count': len(pos), 'type': 'VEC3', 'min': pos.min(0).tolist(), 'max': pos.max(0).tolist()},
              {'bufferView': 1, 'componentType': 5126, 'count': len(nor), 'type': 'VEC3'},
              {'bufferView': 2, 'componentType': 5126, 'count': len(uv), 'type': 'VEC2'},
              {'bufferView': 3, 'componentType': 5125, 'count': len(idx), 'type': 'SCALAR'}]}
    j = json.dumps(gl).encode(); j += b' ' * (-len(j) % 4); bin_ += b'\0' * (-len(bin_) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(bin_)))
        f.write(struct.pack('<II', len(j), 0x4E4F534A)); f.write(j)
        f.write(struct.pack('<II', len(bin_), 0x004E4942)); f.write(bin_)

if __name__ == '__main__':
    main(); arch()
