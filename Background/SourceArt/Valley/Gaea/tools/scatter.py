"""Offline scatter of the Fab meshes on the composed backdrop (Blender Python: numpy + OpenImageIO).

Reads ../Out3/PP_Backdrop_Height.npy, ../Out3/T_V_BackdropMask{A,B}.png and ../../Fab/sizes.json (from valley_fab.sizes()).
Writes ../Out3/scatter.json for valley_ridge.scatter(): {mesh: {'inst': [[x,y,z,yaw,pitch,roll,scale]...], 'cull': [a,b], 'shadow': b}}.
"""
import numpy as np, OpenImageIO as oiio, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / 'Out3'
N = 2048; CELL = 8000. / N; X0, Y1 = -4000., 5200.
rng = np.random.default_rng(1977)
z = np.load(OUT / 'PP_Backdrop_Height.npy')
def png(name):
    s = oiio.ImageSpec(); s.attribute('oiio:UnassociatedAlpha', 1)
    i = oiio.ImageInput.open(str(OUT / name), s); a = i.read_image('float'); i.close(); return a
mA = png('T_V_BackdropMaskA.png'); mB = png('T_V_BackdropMaskB.png')
gy, gx = np.gradient(z, CELL)
sizes = json.loads((HERE.parent / 'Fab' / 'sizes.json').read_text())
by_set = {}
for path, d in sizes.items():
    if max(b - a for a, b in zip(d['min'], d['max'])) < .05: continue
    by_set.setdefault(d['set'], []).append((path, d))

def sample(a, x, y):
    j = (x - X0) / CELL; i = (Y1 - y) / CELL
    i0 = np.clip(np.floor(i).astype(int), 0, a.shape[0] - 2); j0 = np.clip(np.floor(j).astype(int), 0, a.shape[1] - 2)
    fi = np.clip(i - i0, 0, 1); fj = np.clip(j - j0, 0, 1)
    if a.ndim == 3: fi = fi[:, None]; fj = fj[:, None]
    return (a[i0, j0] * (1 - fi) * (1 - fj) + a[i0 + 1, j0] * fi * (1 - fj) + a[i0, j0 + 1] * (1 - fi) * fj + a[i0 + 1, j0 + 1] * fi * fj)

def dout(x, y):
    return np.maximum.reduce([np.abs(x) - 300, y - 300, -302 - y, np.zeros_like(x)])

def candidates(n, rmax, rmin=0.):
    """Uniform points in a box around the valley, kept by distance from the playable footprint."""
    x = rng.uniform(-rmax, rmax, n); y = rng.uniform(-min(rmax, 2600), rmax + 300, n)
    d = dout(x, y); keep = (d > rmin + 6) & (d < rmax)
    return x[keep], y[keep], d[keep]

out = {}
def emit(set_name, x, y, target, sink=.15, tilt=12., cull=None, shadow=True, align=0.):
    """target = desired largest dimension (m) per instance; meshes of the set chosen at random."""
    meshes = by_set.get(set_name)
    if not meshes or len(x) == 0: return 0
    zz = sample(z, x, y); nx = -sample(gx, x, y); ny = sample(gy, x, y)
    pick = rng.integers(0, len(meshes), len(x))
    for k, (path, d) in enumerate(meshes):
        sel = pick == k
        if not sel.any(): continue
        ext = np.array(d['max']) - np.array(d['min'])
        size = max(ext[0], ext[1], ext[2]); h = ext[2]
        s = target[sel] / size
        # yaw: random, or facing downslope (align = 1) for cliff faces
        down = np.degrees(np.arctan2(-ny[sel], nx[sel]))       # UE yaw for plan vector (nx east, ny north) -> (X, -Y)
        yaw = np.where(rng.random(sel.sum()) < align, down + rng.normal(0, 18, sel.sum()), rng.uniform(0, 360, sel.sum()))
        pitch = np.clip(np.degrees(np.arctan(np.hypot(nx[sel], ny[sel]))) * .5, 0, tilt) * rng.choice([-1, 1], sel.sum())
        roll = rng.normal(0, tilt / 3, sel.sum())
        # rest on the lowest ground under the footprint so nothing hangs off the downhill side
        rad = .38 * max(ext[0], ext[1]) * s; xs, ys = x[sel], y[sel]
        zlow = np.minimum.reduce([zz[sel]] + [sample(z, xs + rad * c, ys + rad * sn) for c, sn in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, -.7), (.7, -.7), (-.7, .7))])
        zc = zlow - (d['min'][2] * s) - sink * h * s
        rec = out.setdefault(path, {'inst': [], 'cull': cull, 'shadow': shadow})
        rec['inst'] += np.round(np.stack([x[sel], y[sel], zc, yaw, pitch, roll, s], 1), 3).tolist()
    return int(len(x))

def pick_by(mask_fn, n, rmax, rmin=0., oversample=12):
    x, y, d = candidates(n * oversample, rmax, rmin)
    p = mask_fn(x, y, d)
    keep = rng.random(len(x)) < p
    x, y, d = x[keep][:n], y[keep][:n], d[keep][:n]
    return x, y, d

A = lambda x, y: sample(mA, x, y); B = lambda x, y: sample(mB, x, y)
Z = lambda x, y: sample(z, x, y)
stats = {}
# 1. cliff faces on steep rock and the sea cliffs (big, few, facing out)
x, y, d = pick_by(lambda x, y, d: A(x, y)[:, 0] ** 2 * (Z(x, y) > -2) * np.exp(-d / 1800), 170, 3200, 40)
t = rng.uniform(18, 54, len(x)) * (1 + .25 * (d > 900))
for k, setn in enumerate(['MassiveNordicCliff', 'HugeNordicCliff', 'DoleriteCliff', 'GraniteCliff', 'BeachCliff']):
    sel = (np.arange(len(x)) % 5) == k
    stats[setn] = emit(setn, x[sel], y[sel], t[sel], sink=.46, tilt=5, align=.85)
# 2. rock formations on scree and moss slopes
x, y, d = pick_by(lambda x, y, d: (A(x, y)[:, 2] * .8 + A(x, y)[:, 0] * .5) * (Z(x, y) > 2) * np.exp(-d / 1400), 420, 2600, 20)
t = rng.uniform(10, 32, len(x)) * (1 + (d > 700))
for k, setn in enumerate(['MossyRockFormation', 'VolcanicLedge11', 'VolcanicCluster03', 'VolcanicCluster06']):
    sel = (np.arange(len(x)) % 4) == k
    stats[setn] = emit(setn, x[sel], y[sel], t[sel], sink=.35, tilt=8, cull=[3500, 5200])
# 3. boulder fields: mossy boulders on moss, volcanic boulders on scree
x, y, d = pick_by(lambda x, y, d: np.clip(A(x, y)[:, 1] * .7 + A(x, y)[:, 2], 0, 1) * (Z(x, y) > 1.5) * np.exp(-d / 600), 2600, 1500, 8)
t = rng.lognormal(np.log(3.2), .45, len(x))
sets = ['IcelandicBoulder', 'TundraMossyBoulder', 'MossyVolcanicRock05', 'VolcanicBoulderSmall58']
for k, setn in enumerate(sets):
    sel = (np.arange(len(x)) % 4) == k
    stats[setn] = emit(setn, x[sel], y[sel], t[sel], sink=.35, tilt=10, cull=[900, 1500])
# 4. tundra grass and grass clumps on moss close to the valley
x, y, d = pick_by(lambda x, y, d: A(x, y)[:, 1] * (1 - A(x, y)[:, 0]) * (Z(x, y) > 1.2), 16000, 260, 4, 6)
t = rng.uniform(.7, 1.3, len(x))
half = rng.random(len(x)) < .6
stats['TundraGrass'] = emit('TundraGrass', x[half], y[half], t[half], sink=.05, tilt=8, cull=[180, 260], shadow=False)
stats['GrassClumps'] = emit('GrassClumps', x[~half], y[~half], t[~half], sink=.05, tilt=8, cull=[180, 260], shadow=False)
print(json.dumps(stats), sum(len(v['inst']) for v in out.values()))

# 6. island and stack walls: Nordic/dolerite cliff plates overlapping the rims, facing out to sea
import sys; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from compose import ISLANDS, STACKS
from guide import coast
xs, ys = [], []
for cx, cy, w, dd, h, ang, lean in ISLANDS:
    n = int(10 + w / 9)
    px = cx + rng.uniform(-1.5 * w, 1.5 * w, n * 60); py = cy + rng.uniform(-1.5 * w, 1.5 * w, n * 60)
    zz_ = sample(z, px, py); sl_ = np.hypot(sample(gx, px, py), sample(gy, px, py))
    ok = (zz_ > 8) & (sl_ > .9) & (py - coast(px) < -40)
    xs += list(px[ok][:n]); ys += list(py[ok][:n])
for cx, cy, r, h in STACKS:
    for a in rng.uniform(0, 2 * np.pi, 3 if r > 30 else 2):
        xs.append(cx + .85 * r * np.cos(a)); ys.append(cy + .85 * r * np.sin(a))
xs, ys = np.array(xs), np.array(ys)
top = np.maximum.reduce([sample(z, xs + 25 * c, ys + 25 * sn) for c, sn in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0))])
nx_ = -sample(gx, xs, ys); ny_ = sample(gy, xs, ys)
cliffs = ['MassiveNordicCliff', 'HugeNordicCliff', 'DoleriteCliff', 'BeachCliff']
pick = rng.integers(0, len(cliffs), len(xs)); n6 = 0
for k, setn in enumerate(cliffs):
    for path, d in by_set.get(setn, [])[:3]:
        sel = (pick == k) & (rng.random(len(xs)) < .5)
        if not sel.any(): continue
        ext = np.array(d['max']) - np.array(d['min'])
        sc = np.clip((top[sel] + 22) / ext[2] * rng.uniform(.95, 1.12, sel.sum()), .3, 30)
        yaw = np.degrees(np.arctan2(-ny_[sel], nx_[sel])) + rng.normal(0, 25, sel.sum())
        zc = -18 - d['min'][2] * sc
        rec = out.setdefault(path, {'inst': [], 'cull': None, 'shadow': True})
        rec['inst'] += np.round(np.stack([xs[sel], ys[sel], zc, yaw, rng.normal(0, 4, sel.sum()), rng.normal(0, 4, sel.sum()), sc], 1), 3).tolist()
        n6 += int(sel.sum())
# 7. island tops: mossy rock formations and boulder groups on the flats
xs, ys = [], []
for cx, cy, w, dd, h, ang, lean in ISLANDS:
    n = int(6 + w / 12)
    px = cx + rng.uniform(-w, w, n * 40); py = cy + rng.uniform(-w, w, n * 40)
    zz_ = sample(z, px, py); sl_ = np.hypot(sample(gx, px, py), sample(gy, px, py))
    ok = (zz_ > 15) & (sl_ < .5) & (py - coast(px) < -40)
    xs += list(px[ok][:n]); ys += list(py[ok][:n])
xs, ys = np.array(xs), np.array(ys)
t = rng.uniform(8, 20, len(xs))
for k, setn in enumerate(['MossyRockFormation', 'TundraMossyBoulder', 'VolcanicCluster03']):
    sel = (np.arange(len(xs)) % 3) == k
    stats['top_' + setn] = emit(setn, xs[sel], ys[sel], t[sel], sink=.35, tilt=6, cull=[4000, 6000])
print('island walls', n6, 'island tops', len(xs))
(OUT / 'scatter.json').write_text(json.dumps(out))

# 5. mossy boulder groups on the valley's own outer slopes (valley.H), partly buried, away from routes
import sys; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from compose import H as valleyH
cx = rng.uniform(-300, 300, 2400); cy = rng.uniform(-60, 300, 2400)
ax = np.abs(cx)
outer = (ax > 145) | (cy > 100)
e = 1.5
hz = valleyH(cx, cy); sl = np.hypot(valleyH(cx + e, cy) - valleyH(cx - e, cy), valleyH(cx, cy + e) - valleyH(cx, cy - e)) / (2 * e)
ok = outer & (hz > 4) & (sl > .12) & (sl < 1.4)
cx, cy = cx[ok][:320], cy[ok][:320]
gx_, gy_, gt = [], [], []
for x0, y0 in zip(cx, cy):
    k = rng.integers(3, 9); r = rng.uniform(2, 7)
    gx_ += list(x0 + rng.normal(0, r, k)); gy_ += list(y0 + rng.normal(0, r, k))
    gt += list(rng.lognormal(np.log(2.2), .55, k) * np.where(np.arange(k) == 0, 2.2, 1.))
gx_, gy_, gt = np.array(gx_), np.array(gy_), np.array(gt)
keep = (np.abs(gx_) < 300) & (gy_ < 300) & (gy_ > -60)
gx_, gy_, gt = gx_[keep], gy_[keep], gt[keep]
hz = valleyH(gx_, gy_)
sets = ['TundraMossyBoulder', 'MossyVolcanicRock05', 'IcelandicBoulder', 'VolcanicCluster03', 'MossyRockFormation']
pick = rng.integers(0, len(sets), len(gx_))
n5 = 0
for k, setn in enumerate(sets):
    sel = pick == k
    for path, d in by_set.get(setn, []):
        ext = np.array(d['max']) - np.array(d['min']); size = max(ext)
        if size < .05: continue
        s = gt[sel] / size
        rad = .38 * max(ext[0], ext[1]) * s; xs_, ys_ = gx_[sel], gy_[sel]
        zlow = np.minimum.reduce([hz[sel]] + [valleyH(xs_ + rad * c, ys_ + rad * sn) for c, sn in ((1, 0), (-1, 0), (0, 1), (0, -1))])
        zc = zlow - d['min'][2] * s - .3 * ext[2] * s
        rec = out.setdefault(path, {'inst': [], 'cull': [900, 1500], 'shadow': True})
        rec['inst'] += np.round(np.stack([gx_[sel], gy_[sel], zc, rng.uniform(0, 360, sel.sum()), rng.normal(0, 6, sel.sum()), rng.normal(0, 6, sel.sum()), s], 1), 3).tolist()
        n5 += int(sel.sum())
        break
# 8. tundra grass and clumps on the same outer slopes, for the eye-level views
cx = rng.uniform(-300, 300, 40000); cy = rng.uniform(-60, 300, 40000)
ax = np.abs(cx); hz = valleyH(cx, cy)
sl = np.hypot(valleyH(cx + e, cy) - valleyH(cx - e, cy), valleyH(cx, cy + e) - valleyH(cx, cy - e)) / (2 * e)
ok = ((ax > 140) | (cy > 105)) & (hz > 5) & (sl < 1.)
cx, cy, hz = cx[ok][:9000], cy[ok][:9000], hz[ok][:9000]
n8 = 0
for k, setn in enumerate(['TundraGrass', 'GrassClumps']):
    sel = (np.arange(len(cx)) % 2) == k
    for path, d in by_set.get(setn, [])[:4]:
        sub = sel & (rng.random(len(cx)) < .3)
        ext = np.array(d['max']) - np.array(d['min']); s = rng.uniform(.8, 1.4, sub.sum()) / max(ext)
        zc = hz[sub] - d['min'][2] * s - .08 * ext[2] * s
        rec = out.setdefault(path, {'inst': [], 'cull': [200, 300], 'shadow': False})
        rec['inst'] += np.round(np.stack([cx[sub], cy[sub], zc, rng.uniform(0, 360, sub.sum()), rng.normal(0, 4, sub.sum()), rng.normal(0, 4, sub.sum()), s], 1), 3).tolist()
        n8 += int(sub.sum())
(OUT / 'scatter.json').write_text(json.dumps(out))
print('valley slope boulders', n5, 'slope grass', n8, 'total', sum(len(v['inst']) for v in out.values()))
