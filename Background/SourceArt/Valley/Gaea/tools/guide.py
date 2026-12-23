"""Macro shape guide for the Pest & Pesto valley backdrop (feeds Gaea's File node).

Run with Blender's bundled Python (numpy + OpenImageIO):
  "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" -I guide.py
Writes ../Guide/PP_Guide.png (16-bit, 2048 px) covering plan x -4000..4000 m (east),
y -2800..5200 m (north). Pixel value v maps to elevation z = ZMIN + v * ZRANGE metres.
The playable valley (|x|<300, -305<y<300) is a low flat hole; Unreal keeps its own ground there.
"""
import numpy as np, OpenImageIO as oiio, pathlib, sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
X0, X1, Y0, Y1 = -4000., 4000., -2800., 5200.
ZMIN, ZRANGE = -200., 2000.
OUT = pathlib.Path(__file__).resolve().parent.parent / 'Guide'

def grid():
    s = (X1 - X0) / N
    x = X0 + (np.arange(N) + .5) * s
    y = Y1 - (np.arange(N) + .5) * s          # row 0 = north
    return np.meshgrid(x, y)

def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

rng = np.random.default_rng(7)
def vnoise(x, y, f, seed):
    """Smooth value noise sampled at world coords with frequency f (1/m)."""
    r = np.random.default_rng(seed)
    G = 257
    tab = r.random((G, G))
    u, v = x * f + seed * 13.1, y * f + seed * 7.7
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = sm(u - i), sm(v - j)
    i0, j0, i1, j1 = i % G, j % G, (i + 1) % G, (j + 1) % G
    return (tab[i0, j0] * (1 - a) + tab[i1, j0] * a) * (1 - b) + (tab[i0, j1] * (1 - a) + tab[i1, j1] * a) * b

def fbm(x, y, f, oct=6, seed=1, ridged=False):
    tot, amp, norm = 0., 1., 0.
    for o in range(oct):
        n = vnoise(x, y, f * 2 ** o, seed + o * 31)
        if ridged: n = 1 - np.abs(2 * n - 1); n = n * n
        tot = tot + amp * n; norm += amp; amp *= .5
    return tot / norm

def coast(x):
    """Plan y of the shoreline: matches valley.shore near the lane, opens into a bay of headlands."""
    ax = np.abs(x)
    near = -110 - np.minimum(170, np.maximum(ax - 25, 0) ** 1.29 * .35)
    far = -150 - .00042 * np.maximum(ax - 300, 0) ** 2
    wig = 120 * (np.sin(x / 310) + .6 * np.sin(x / 113 + 1.3) + .4 * np.sin(x / 47))
    far = far + wig * np.clip((ax - 300) / 300, 0, 1)
    return np.where(ax < 300, near, np.maximum(far, -1900 + .5 * wig))

def build():
    x, y = grid()
    # domain warp for organic forms
    wx = x + 260 * (fbm(x, y, 1 / 1400, 4, 3) - .5)
    wy = y + 260 * (fbm(x, y, 1 / 1400, 4, 9) - .5)
    ridged = fbm(wx, wy, 1 / 900, 7, 21, True)
    soft = fbm(wx, wy, 1 / 2200, 5, 41)
    d = y - coast(x)                                      # metres inland from the shoreline
    ax = np.abs(x)
    # --- land body: coastal terraces rising into flanking ridges
    flank = sm((ax - 380) / 700)                          # 0 in the valley, 1 well outside
    rise = sm((y + 100) / 3000)                           # northward rise
    ridges = flank * (140 + 420 * rise) * (.55 + .75 * ridged) * (.8 + .4 * soft)
    # near country: rolling moss downs and low benches, rising gently away from the valley
    plateau = sm((y - 200) / 900) * (1 - sm((y - 2200) / 600)) * (70 + 90 * soft + 50 * ridged) * sm((ax + 200) / 400)
    plateau = plateau + sm((y - 700) / 700) * 90 * sm((1600 - y) / 500)
    # east/west long ridges parallel to the valley
    ew = np.exp(-((ax - 1150 - 250 * np.sin(y / 700)) / 520) ** 2) * sm((y + 500) / 700) * 380
    # north limestone range
    north = sm((y - 1100) / 1500) * (640 + 420 * ridged + 180 * soft)
    north *= 1 - .35 * sm((y - 3800) / 1200)              # falls off toward the far edge
    # Split Crown: tall massif north of the valley, cleft by a deep gorge
    px, py = 120., 2650.
    r = np.hypot((x - px) / 1.1, y - py)
    crown = 1750 * np.exp(-(r / 620) ** 1.3) * (.9 + .2 * ridged)
    ang = np.radians(14)                                   # gorge axis, NNE
    dist_line = np.abs((x - px) * np.cos(ang) - (y - py) * np.sin(ang))
    gorge = 1 - .78 * np.exp(-(dist_line / 55) ** 2) * sm((1300 - r) / 500)
    land = np.maximum.reduce([ridges + ew, north, crown, plateau]) * gorge
    land += 18 * fbm(wx, wy, 1 / 180, 4, 77)               # small-scale relief
    # coastal cliffs: steep step up from the shore outside the valley mouth
    cliff = sm(d / 70) * flank * (70 + 90 * fbm(x, y, 1 / 500, 4, 55))
    land = land + cliff
    # --- sea floor and islands
    sea = -25 - 70 * sm(-d / 900) - 10 * fbm(x, y, 1 / 300, 3, 61)
    isl = np.full_like(x, -999.)
    for cx, cy, w, dd, h in [(-291, -635, 145, 89, 94), (228, -549, 85, 48, 58), (-602, -796, 158, 86, 155),
                             (536, -825, 236, 123, 160), (-93, -476, 36, 21, 28), (-1350, -1250, 380, 210, 230),
                             (1450, -1500, 300, 260, 260)]:
        # cliff-sided mesa: warped outline, sheer walls, tilted top with ridged relief
        q = 1 - ((wx - cx) / w) ** 2 - ((wy - cy) / dd) ** 2
        top = h * (.62 + .38 * sm(q / .7)) * (.8 + .35 * ridged) * (1 + .12 * (x - cx) / w)
        isl = np.maximum(isl, -35 + (top + 35) * sm(q / .06))
    # SE sea stack (the arch itself is a separate mesh in Unreal)
    q = 1 - np.hypot(x - 860, y + 560) / 70
    isl = np.where(q > 0, np.maximum(isl, 175 * np.clip(q, 0, 1) ** .35), isl)
    z = np.where(d > 0, sm(d / 25) * land + (1 - sm(d / 25)) * 2, sea)
    z = np.maximum(z, isl)
    # --- playable hole: flat, a little below the Unreal ground, blended out to 600 m
    hole = np.maximum(np.maximum(ax - 290, (y - 290)), -(y + 300))
    z = np.where(d > 0, z * sm((hole + 20) / 480) - 3 * (1 - sm((hole + 20) / 480)), z)
    return np.clip((z - ZMIN) / ZRANGE, 0, 1).astype(np.float32)

def write(path, a):
    path.parent.mkdir(parents=True, exist_ok=True)
    o = oiio.ImageOutput.create(str(path))
    o.open(str(path), oiio.ImageSpec(a.shape[1], a.shape[0], 1, 'uint16'))
    o.write_image((a * 65535 + .5).astype(np.uint16)); o.close()

if __name__ == '__main__':
    g = build()
    write(OUT / 'PP_Guide.png', g)
    np.save(OUT / 'PP_Guide.npy', g)
    print('guide', g.shape, float(g.min()), float(g.max()), 'z range m', ZMIN + g.min() * ZRANGE, ZMIN + g.max() * ZRANGE)
