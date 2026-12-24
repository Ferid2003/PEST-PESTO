"""Soft Ink farm props. Same names, sizes and base pivots as the SM_Env_* drafts they replace (Unreal axes: length along Y)."""
import sys
from kit import *

REG = {}
def asset(fn): REG["SM_Env_" + fn.__name__] = fn; return fn


# ---------------------------------------------------------------- shared parts
def plank(b, w, d, h, mat, m, warp=.006, r=.008, n=5, wear=1.0, dirt=0):
    """A board with a slight bow and uneven thickness."""
    p = box(w, d, h, r, n); L = max(w, d, h); ax = int(np.argmax([w, d, h])); s = b.r.randint(0, 999); others = [i for i in range(3) if i != ax]
    def f(V):
        t = V[:, ax] / L
        for i, o in enumerate(others): V[:, o] += (noise(np.stack([t * 2.2, np.full(len(t), s + i * 9.), np.zeros(len(t))], 1)) - .5) * 2 * warp * (1 if L > .5 else .4)
        return V
    b.add(p.warp(f), mat, m, wear=wear, dirt=dirt); return b


def nail(b, m, r=.008, mat="Iron"): b.add(lathe([(r, 0), (r * .8, r * .4), (r * .3, r * .55)], 7), mat, m)


def post(b, x, y, h, s=.12, mat="Chestnut", z0=-.12):
    """Hand-cut fence post with a pointed, weathered top."""
    p = box(s, s, h - z0, .014, 5); sd = b.r.randint(0, 999)
    def f(V):
        t = (V[:, 2]) / (h - z0); k = 1 - .10 * t - .42 * np.clip((t - .955) / .045, 0, 1); V[:, 0] *= k; V[:, 1] *= k
        V[:, 0] += (noise(np.stack([t * 2, np.full(len(t), sd * 1.), t * 0], 1)) - .5) * .03 * t; V[:, 1] += (noise(np.stack([t * 2, np.full(len(t), sd + 50.), t * 0], 1)) - .5) * .03 * t; return V
    b.add(p.warp(f, 40), mat, T(x, y, z0) @ RZ(b.r.uniform(-6, 6)))


# ---------------------------------------------------------------- wood and stone
@asset
def Fence(b):
    for y in (-1.5, 0, 1.5): post(b, 0, y, 1.18 + b.r.uniform(-.03, .05))
    for z, tilt in ((.42, .6), (.86, -.5)):
        plank(b, .036, 3.06, .115, "Chestnut" if z > .6 else "WoodGrey", T(.078, 0, z) @ RX(tilt), .010)
        for y in (-1.5, 0, 1.5):
            for dz in (.03, .085): nail(b, T(.096, y + b.r.uniform(-.012, .012), z + dz) @ RY(90))
    b.ground(.35, .8)

@asset
def FenceBroken(b):
    post(b, 0, -1.5, 1.02); post(b, .02, 1.48, .74)
    with b.push(T(.05, -.02, 0) @ RY(16) @ RX(9)): post(b, 0, 0, .98)
    plank(b, .036, 1.5, .115, "WoodGrey", T(.08, -.78, .42) @ RX(-4), .02); plank(b, .036, 1.62, .115, "WoodGrey", T(.12, -.66, .62) @ RX(-17), .02)
    plank(b, .036, 1.7, .11, "WoodGrey", T(.42, .68, .03) @ RZ(24) @ RY(84), .02); plank(b, .036, .8, .11, "WoodGrey", T(-.36, .9, .02) @ RZ(-38) @ RY(88), .02)
    b.ground(.5, .95)

@asset
def Crate(b):
    L, W, H = .80, .60, .48
    for sx in (-1, 1):
        for sy in (-1, 1): plank(b, .045, .045, H - .01, "Oak", T(sx * (L / 2 - .045), sy * (W / 2 - .045), .01), .002)
    n = 4; hh = (H - .02) / n
    for i in range(n):
        z = .015 + i * hh
        for s in (-1, 1):
            plank(b, L, .018, hh - .014, "OakPale", T(b.r.uniform(-.004, .004), s * (W / 2 - .012), z) @ RY(b.r.uniform(-.4, .4)), .003, .005)
            plank(b, .018, W - .045, hh - .014, "OakPale", T(s * (L / 2 - .014), 0, z) @ RX(b.r.uniform(-.4, .4)), .003, .005)
            for sx in (-1, 1): nail(b, T(sx * (L / 2 - .045), s * (W / 2 - .002), z + hh * .45) @ RX(-90 * s), .006)
    for i in range(6): plank(b, L - .05, .082, .016, "Oak", T(0, -W / 2 + .075 + i * .09, .012), .002, .004)
    b.ground(.14, .7)

@asset
def SignPost(b):
    with b.push(np.eye(4)):
        for y in (-.42, .42): post(b, 0, y, 1.98, .085)
        for i in range(3): plank(b, .032, 1.28 - .03 * (i == 1), .205, "OakPale", T(.055, 0, 1.20 + i * .212) @ RX(b.r.uniform(-.5, .5)), .006)
        plank(b, .05, 1.36, .05, "Chestnut", T(.045, 0, 1.86), .004)
        for y in (-.42, .42):
            for i in range(3): nail(b, T(.072, y, 1.30 + i * .212) @ RY(90), .011)
    b.ground(.3, .8)

def wallstones(b, L, H, D, seed, mat="FieldStone", z0=-.06, cope=True, big=.34):
    """Dry-stone courses along Y: stones on both faces, rubble core, flat coping."""
    r = random.Random(seed); b.add(box(D * .62, L - .06, H - .10, .04), "Mortar", T(0, 0, 0), dirt=.7); z = z0; top = H - (.10 if cope else 0)
    while z < top - .03:
        h = min(r.uniform(.12, .20), top - z + .01); y = -L / 2 + r.uniform(-.0, .04)
        while y < L / 2 - .04:
            l = min(r.uniform(.16, big), L / 2 - y + .02)
            if L / 2 - (y + l) < .09: l = L / 2 - y
            for s in (-1, 1):
                d = D * .5 * r.uniform(.72, .95) * (1 - .10 * z / H); b.add(stone(d, l * 1.02, h * 1.04, r.randint(0, 9999), 3, .34, .12), mat, T(s * (D / 2 - d / 2 - .03 * z / H + r.uniform(-.012, .012)), y + l / 2, z) @ RX(r.uniform(-2, 2)) @ RZ(r.uniform(-3, 3)))
            y += l
        z += h
    if cope:
        y = -L / 2
        while y < L / 2 - .02:
            l = min(r.uniform(.28, .52), L / 2 - y)
            if L / 2 - (y + l) < .12: l = L / 2 - y
            b.add(stone(D * 1.03, l * 1.01, .115, r.randint(0, 9999), 4, .26, .08), mat, T(r.uniform(-.01, .01), y + l / 2, H - .115) @ RX(r.uniform(-1.4, 1.4))); y += l

@asset
def StoneWall(b): wallstones(b, 4.04, .92, .54, 11); b.ground(.4, .9)

@asset
def Well(b):
    r0 = random.Random(3); R = .98
    for k in range(5):
        n = 14; z = -.05 + k * .165
        for i in range(n): a = (i + .5 * (k % 2)) * 360 / n + r0.uniform(-1.5, 1.5); b.add(stone(.26, 2 * pi * R / n * 1.03, .175, r0.randint(0, 9999), 4, .30, .10), "Limestone", RZ(a) @ T(R - .13, 0, z))
    for i in range(12): b.add(stone(.36, 2 * pi * 1.0 / 12 * 1.02, .11, r0.randint(0, 9999), 4, .24, .06), "Limestone", RZ(i * 30 + 4) @ T(R - .12, 0, .76), wear=1)
    b.add(lathe([(.80, 0), (.80, .80)], 28, cap=False).warp(lambda V: V * [-1, 1, 1]), "Interior"); b.add(lathe([(.80, .28), (.01, .28)], 28, cap=False).flip(), "Water")
    for s in (-1, 1):
        plank(b, .13, .13, 1.62, "Chestnut", T(0, s * .92, .80), .008, .014)
        plank(b, .07, .07, .62, "Chestnut", T(0, s * .92, 1.80) @ RX(s * 0) @ T(.0, 0, 0) @ RY(38), .004); plank(b, .07, .07, .62, "Chestnut", T(0, s * .92, 1.80) @ RY(-38), .004)
    b.add(tube([(0, -1.02, 1.62), (0, 1.02, 1.62)], .075, 12, wob=.05), "Oak"); b.add(tube([(0, 1.02, 1.62), (0, 1.12, 1.62), (0, 1.13, 1.60), (.2, 1.13, 1.44), (.2, 1.16, 1.44), (.2, 1.19, 1.44)], .014, 8), "Iron")
    for i in range(7): b.add(tube([(.092 * math.cos(a), -.17 + i * .045 + a * .007, 1.62 + .092 * math.sin(a)) for a in np.linspace(0, 2 * pi, 15)], .014, 6, False), "Rope")
    b.add(tube([(.09, .05, 1.62), (.095, .05, 1.35), (.09, .05, 1.17)], .013, 6), "Rope"); bucket(b, T(.09, .05, .86))
    plank(b, .10, 2.10, .10, "Chestnut", T(0, 0, 2.40), .008)
    tiles(b, 2.36, 1.12, 31, T(0, 0, 2.50), .17); b.ground(.35, .85)

def bucket(b, m, r=.15, h=.24):
    with b.push(m):
        for i in range(11): a = i * 360 / 11; b.add(box(.016, 2 * pi * r / 11 * .98, h, .004, 2).warp(lambda V: V * [1, 1, 1] * np.where(V[:, 2:3] >= 0, 1, 1)), "OakPale", RZ(a) @ T(r - .01, 0, 0) @ RY(5))
        b.add(lathe([(.01, .02), (r - .012, .02)], 16), "Oak")
        for z in (.05, .18): b.add(lathe([(r + .002 + z * .09, z), (r + .006 + z * .09, z), (r + .008 + z * .09, z + .024), (r + .004 + z * .09, z + .024)], 22, cap=False), "Iron")
        b.add(tube([(0, (r + .02) * math.cos(a), h - .02 + .13 * math.sin(a)) for a in np.linspace(0, pi, 13)], .006, 6), "Iron")

def barrel(L=.42, w=.17, t=.013, taper=.86, seg=7, lip_=True):
    """Coppo roof tile: a tapered half pipe with real thickness, lying along +X (down the slope), open side down."""
    a = np.linspace(0, pi, seg + 1); P = []
    for k, x in ((1, 0.), (taper, -L)):          # wide end down the slope
        P.append([(x, -w / 2 * k * math.cos(t_), w * .43 * k * math.sin(t_)) for t_ in a])
    o = grid(np.array(P[::-1]), angle=60); e = np.array([[(0, -w / 2 * math.cos(q), w * .43 * math.sin(q)) for q in a], [(0, -(w / 2 - t) * math.cos(q), (w * .43 - t) * math.sin(q)) for q in a]]); lip = grid(e, angle=60); lip.W[:] = .8; q = merge([o, lip])
    if not lip_: q = o
    if (q.fnormals()[:seg, 2].sum()) < 0: q = o.copy(); q = merge([Prim(o.V, [f[::-1] for f in o.L.reshape(-1, 4)], o.UV.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2), angle=60)] + ([lip] if lip_ else []))
    return q

def tiles(b, ly, slope, ang, m, w=.18, both=True, L=.40, ridge=True, wood=True):
    """Pan-and-cover tiled slopes. m sits on the ridge, ridge along Y, slopes fall to +X and -X."""
    r = b.r; step = L * .82; nr = max(1, int(round(slope / step))); step = slope / nr; ny = max(2, int(round(ly / (w * 1.12)))); wy = ly / ny; tl = [barrel(step * 1.22, wy * .80, taper=k) for k in (.80, .84, .88)]; pans = [barrel(step * 1.22, wy * .80, taper=k, lip_=False).flip() for k in (.80, .84, .88)]
    with b.push(m):
        for s in ((1, -1) if both else (1,)):
            with b.push(RZ(0 if s > 0 else 180) @ RY(ang)):
                if wood: plank(b, slope, ly - .02, .035, "Chestnut", T(slope / 2 - .01, 0, -.055), .003, .006)
                b.add(box(slope - .03, ly - .05, .012, .003), "RoofTile", T(slope / 2, 0, -.018), b=.05, dirt=.8)
                for j in range(nr):
                    for i in range(ny + 1):
                        y = -ly / 2 + i * wy; x = (j + 1) * step + r.uniform(-.014, .014)
                        if i < ny: b.add(r.choice(pans), "RoofTile", T(x - .012, y + wy / 2, .040) @ RX(180) @ RY(-2.0) @ RZ(r.uniform(-1.2, 1.2)), dirt=.35 + r.uniform(0, .2))
                        b.add(r.choice(tl), "RoofTile", T(x, y, .030) @ RY(2.6) @ RX(r.uniform(-3, 3)) @ RZ(r.uniform(-1.6, 1.6)), dirt=r.uniform(0, .25))
        if ridge:
            n = max(2, round(ly / .36)); rt = barrel(ly / n * 1.18, .23)
            for i in range(n): b.add(rt, "RoofTile", T(0, -ly / 2 + (i + 1) * ly / n, .012) @ RZ(90) @ RY(2.5) @ RZ(r.uniform(-1.5, 1.5)))

@asset
def PotGeranium(b): pot(b, .17, .30); geranium(b, .27, .16)

def pot(b, r, h, mat="Terracotta", soil=True):
    k = r / .17; b.add(lathe([(r * .66, 0), (r * .70, .012), (r * .93, h * .74), (r * .94, h * .76), (r * 1.06, h * .78), (r * 1.08, h * .80), (r * 1.10, h * .96), (r * 1.08, h), (r * .96, h), (r * .93, h * .97), (r * .90, h * .86)], 28, 35, cap=False), mat)
    b.add(lathe([(.001, 0), (r * .66, 0)], 28, cap=False), mat)
    if soil: b.add(lathe([(r * .92, h * .86), (r * .5, h * .90), (.001, h * .91)], 20, cap=False), "Soil")
    for s in b.items[-3:]: s[6][:, 1] = np.minimum(s[6][:, 1], .55 + .45 * np.clip(s[1][s[2]][:, 2] / (h * .5) , 0, 1))

def geranium(b, z, R):
    r = b.r
    for i in range(46):
        a = r.uniform(0, 360); t = math.sqrt(r.random()); rr = R * 1.35 * t; zz = z + .02 + (1 - t * t) * .22 * r.uniform(.5, 1.1); s = r.uniform(.085, .125)
        b.add(leafcard(s, s, 8, r.uniform(-.1, .5), 2, .10), "Foliage", RZ(a) @ T(0, rr * .72, zz) @ RX(-r.uniform(25, 75) * (.4 + t)), b=min(1, max(0, (zz - z) * 3.4 + r.uniform(0, .3))))
    for i in range(9):
        a = i * 137.5; rr = R * .95 * math.sqrt((i + .5) / 9); zz = z + .17 + .10 * (1 - rr / R) + r.uniform(0, .04)
        for k in range(3): b.add(leafcard(.15, .17, 9, .05, 2), "Foliage", RZ(a) @ T(0, rr, zz) @ RX(-rr / R * 34) @ RZ(k * 60), b=r.uniform(.6, 1))


# ---------------------------------------------------------------- plants
def leafy(b, p, m, c, lift=.35, blend=.8, var=None):
    """Add a card whose normals point away from the crown centre c, so the crown shades as one soft mass."""
    b.add(p, "Foliage", m, b=var); it = b.items[-1]; V, L, N = it[1], it[2], it[5]; c = (b.stack[-1] @ np.array([*c, 1.]))[:3]
    d = V[L] - c; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); d[:, 2] += lift; n = N * (1 - blend) * np.sign((N * d).sum(1, keepdims=True)) + d * blend; it[5][:] = n / np.linalg.norm(n, axis=1, keepdims=True)

def limb(b, p0, p1, r0, r1, mat, sag=.0, k=6, seg=9, wob=.18):
    p0, p1 = np.array(p0, float), np.array(p1, float); t = np.linspace(0, 1, k)[:, None]; P = p0 + (p1 - p0) * t; L = np.linalg.norm(p1 - p0); s = b.r.randint(0, 999)
    P += (np.stack([noise(np.stack([t[:, 0] * 2.5, np.full(k, s + i * 7.), t[:, 0] * 0], 1)) - .5 for i in range(3)], 1)) * L * .30 * np.sin(t * pi) + np.array([0, 0, sag]) * np.sin(t * pi) * L
    b.add(tube(P, np.linspace(r0, r1, k), seg, wob=wob, seed=s, angle=75), mat); return P

def tree(b, H, crown, trunk_h, trunk_r, bark, cell, size, n, lobes, fruit=None, gnarl=1, aspect=.8):
    """Trunk, limbs to each crown lobe, then sprays over the lobes. crown = (rx, ry, rz)."""
    r = b.r; cz = H - crown[2]; fork = np.array([r.uniform(-.1, .1) * gnarl, r.uniform(-.1, .1) * gnarl, trunk_h]); P = limb(b, (0, 0, -.15), fork, trunk_r * 1.25, trunk_r * .85, bark, k=7, seg=12, wob=.45 * gnarl)
    low = 1 if trunk_r >= .09 else trunk_r * 5                       # small and potted trees need low roots, not posts
    for i in range(5): a = i * 72 + r.uniform(-15, 15); b.add(tube([(math.cos(math.radians(a)) * trunk_r * q, math.sin(math.radians(a)) * trunk_r * q, z * low) for q, z in ((.5, .34), (1.1, .12), (1.9, .0), (2.5, -.08))], [trunk_r * .5, trunk_r * .45, trunk_r * .3, trunk_r * .1], 7, wob=.2, seed=i), bark)
    L = []
    for i in range(lobes):
        a = i * 2 * pi / lobes * (1 if i < lobes - 1 else 0) + r.uniform(-.35, .35); k = r.uniform(.42, .60) if i < lobes - 1 else .08; z = cz + (r.uniform(-.30, .22) if i < lobes - 1 else .50) * crown[2]
        c = np.array([math.cos(a) * crown[0] * k, math.sin(a) * crown[1] * k, z]); R = np.array(crown) * r.uniform(.50, .62); R[2] *= aspect * 1.15; L.append((c, R)); mid = fork + (c - fork) * .55 + [0, 0, -.10 * crown[2]]; limb(b, fork - [0, 0, .06], mid, trunk_r * .62, trunk_r * .34, bark, seg=8); limb(b, mid, c + [0, 0, R[2] * .3], trunk_r * .34, trunk_r * .10, bark, seg=6)
        for q in range(3): d = r.uniform(0, 6.28); limb(b, mid, c + R * [math.cos(d) * .7, math.sin(d) * .7, r.uniform(-.2, .5)], trunk_r * .24, trunk_r * .05, bark, k=4, seg=5)
    ctr = (0, 0, cz - crown[2] * .25)
    for i in range(n):
        c, R = L[i % lobes]; ph = i * 2.39996 + r.uniform(-.3, .3); u = 1 - 1.62 * ((i // lobes + .5) / (n / lobes)); s = math.sqrt(max(0, 1 - u * u)); d = np.array([math.cos(ph) * s, math.sin(ph) * s, u]); q = c + R * d * r.uniform(.70, .98)
        out = d * [1, 1, .55] + [0, 0, .28] + np.array([r.uniform(-.35, .35) for _ in range(3)]); sz = size * r.uniform(.8, 1.2); hgt = (q[2] - (cz - crown[2])) / (2 * crown[2]); card = leafcard(sz * .82, sz, cell, r.uniform(-.1, .35), 2, .08); m = look(q - out / np.linalg.norm(out) * sz * .45, out) @ RZ(r.uniform(0, 360))
        leafy(b, card, m, ctr, var=min(1, max(0, .15 + .75 * hgt + r.uniform(-.15, .15))))
        if fruit and i % fruit[1] == 0: b.add(fruit[0], fruit[2], T(*(q + d * size * .12 - [0, 0, .06])) @ RX(r.uniform(-25, 25)) @ RZ(r.uniform(0, 360)), dirt=r.choice([0, 0, .1, .45]))

def lemonfruit(s=.048): return lathe([(.001, -1.25 * s), (.22 * s, -1.2 * s), (.55 * s, -.95 * s), (.88 * s, -.5 * s), (s, 0), (.88 * s, .5 * s), (.5 * s, .95 * s), (.16 * s, 1.18 * s), (.001, 1.32 * s)], 12, 80, cap=False)

@asset
def OliveTree_A(b): tree(b, 4.94, (2.0, 2.15, 1.55), 1.35, .21, "BarkOlive", 0, .54, 640, 7, gnarl=1.6)
@asset
def OliveTree_B(b): tree(b, 5.07, (2.4, 2.1, 1.60), 1.15, .24, "BarkOlive", 0, .55, 680, 7, gnarl=1.9)
@asset
def LemonTree(b): tree(b, 3.81, (1.45, 1.28, 1.18), 1.05, .095, "Bark", 1, .27, 860, 6, (lemonfruit(), 20, "Lemon"), .7)

def cypress(b, H, R):
    r = b.r; limb(b, (0, 0, -.15), (0, 0, H * .5), .14, .07, "Bark", k=5); n = int(H * 62)
    for i in range(n):
        t = ((i + .5) / n) ** .92; z = .28 + t * (H - .95); rr = R * (math.sin(pi * min(1, .13 + .87 * t ** .82)) ** .62 + .03) * r.uniform(.72, 1.0); a = i * 137.508 + r.uniform(-14, 14); s = r.uniform(.72, 1.0) * (1 - .42 * t); m = RZ(a) @ T(0, rr * .80, z - .22) @ RX(-r.uniform(2, 15)) @ RZ(180 + r.uniform(-34, 34)) @ RY(r.uniform(-12, 12))
        leafy(b, leafcard(s * .84, s, 2, r.uniform(-.15, .05), 2, .14), m, (0, 0, z - .25), .25, .85, min(1, max(0, .28 + .45 * t + r.uniform(-.26, .26))))
@asset
def Cypress_A(b): cypress(b, 9.53, .98)
@asset
def Cypress_B(b): cypress(b, 7.42, .98)

def shrub(b, rx, ry, h, cell, size, n, stems=5):
    r = b.r
    for i in range(stems): a = i * 6.28 / stems; limb(b, (0, 0, -.05), (math.cos(a) * rx * .45, math.sin(a) * ry * .45, h * .55), .025, .010, "Bark", k=4, seg=5)
    for i in range(n):
        t = (i + .5) / n; u = 1 - t * 1.02; ph = i * 2.39996; s = math.sqrt(max(0, 1 - u * u)); k = .80 + .30 * noise(np.array([[math.cos(ph) * s * 2 + 9, math.sin(ph) * s * 2, u * 2]]), 1, b.r.randint(0, 0) + len(b.name))[0]; d = np.array([math.cos(ph) * s, math.sin(ph) * s, max(u, 0)]); q = d * [rx * .80 * k, ry * .80 * k, h * .74 * k]; out = d + [0, 0, .5] + np.array([r.uniform(-.3, .3) for _ in range(3)]); sz = size * r.uniform(.8, 1.2)
        leafy(b, leafcard(sz * .85, sz, cell, r.uniform(-.1, .4), 2, .08), look(q - out / np.linalg.norm(out) * sz * .35, out) @ RZ(r.uniform(0, 360)), (0, 0, -.1), .3, .8, min(1, max(0, .12 + .72 * u + r.uniform(-.15, .2))))
@asset
def Bush_A(b): shrub(b, 1.0, .88, 1.20, 3, .36, 250)
@asset
def Bush_B(b): shrub(b, .89, .96, 1.27, 1, .34, 240)
@asset
def Bramble(b):
    shrub(b, .98, 1.05, .98, 14, .44, 120); r = b.r
    for i in range(11): a = i * .571; q = r.uniform(.8, 1.05); b.add(tube([(math.cos(a) * q * t * 1.05, math.sin(a) * q * t * 1.1, 1.25 * math.sin(t * 2.7) * r.uniform(.85, 1)) for t in np.linspace(0, 1, 8)], np.linspace(.012, .004, 8), 5), "Bark")

def tuft(b, cells, R, n, hs, w=.9, lean=22):
    r = b.r
    for i in range(n):
        a = i * 137.5 + r.uniform(-20, 20); q = R * math.sqrt((i + .3) / n); h = r.uniform(*hs); c = cells[i % len(cells)]; p = leafcard(h * w, h, c, r.uniform(-.1, .4), 3, .05); b.add(p, "Foliage", RZ(a) @ T(0, q, -.01) @ RX(-lean * q / max(R, .01) * r.uniform(.6, 1.2)) @ RZ(r.uniform(-60, 60)), b=r.uniform(.25, 1)); N = b.items[-1][5]; N[:] = N * .35 + [0, 0, .9]; N /= np.linalg.norm(N, axis=1, keepdims=True)
@asset
def GrassTuft(b): tuft(b, [4], .11, 9, (.28, .42))
@asset
def TallGrassDry(b): tuft(b, [5, 5, 6], .22, 14, (.7, 1.1), .72)
@asset
def WeedTuft(b): tuft(b, [7, 4, 7], .18, 13, (.42, .76), .8, 30)
@asset
def Wildflowers(b): tuft(b, [4], .62, 26, (.18, .32), 1.1); tuft(b, [11, 12, 13, 11], .60, 30, (.30, .47), .62, 14)
@asset
def Lavender(b): tuft(b, [4], .20, 12, (.30, .42), 1.0, 40); tuft(b, [10], .30, 26, (.60, .83), .70, 38)
@asset
def Thistle(b): tuft(b, [7], .16, 9, (.4, .62), .8, 40); tuft(b, [13], .12, 6, (.75, 1.03), .55, 16)

@asset
def HayBale(b):
    R, L = .70, 1.50; n = 40; a = np.arange(n) * 2 * pi / n; xs = np.linspace(-L / 2, L / 2, 9); P = np.array([[((R + .035 * (noise(np.array([[math.cos(t) * 4, math.sin(t) * 4, x * 5]]))[0] - .5) - .05 * (abs(x) > L / 2 - .02)) * math.cos(t), x, (R - .05 * (abs(x) > L / 2 - .02)) * math.sin(t) + R) for t in a] for x in xs]); b.add(grid(P[::-1], closed_u=True), "Straw")
    for s in (-1, 1):                                     # rolled end: a spiral ridge
        t = np.linspace(0, 1, 20); G = [[(q * (R - .05) * math.cos(v), s * (L / 2 + .010 * math.sin((q * 7 + v / 6.283) * 6.283)), q * (R - .05) * math.sin(v) + R) for v in a] for q in np.maximum(t, .002)]; b.add(grid(np.array(G), closed_u=True, flip=s < 0), "Straw", b=.35)
    for y in (-.42, 0, .42): b.add(tube([((R + .02) * math.cos(v), y, (R + .02) * math.sin(v) + R) for v in np.linspace(0, 2 * pi, 40)], .011, 5, False), "Rope")
    for i in range(46): v = b.r.uniform(0, 6.28); y = b.r.choice([-1, 1]) * L / 2 * b.r.uniform(.1, 1); s = b.r.uniform(.12, .22); b.add(leafcard(s, s, 5, .3, 2), "Foliage", look((R * math.cos(v) * .98, y, R * math.sin(v) * .98 + R), (math.cos(v), b.r.uniform(-.8, .8), math.sin(v))), b=.9)

def logwood(b, L, r0, r1, m):
    s = b.r.randint(0, 99); P = [(x, .06 * math.sin(x * 1.7 + s), 0) for x in np.linspace(-L / 2, L / 2, 11)]
    with b.push(m):
        b.add(tube(P, np.linspace(r0, r1, 11), 16, cap=False, wob=.10, seed=s), "Bark")
        for x, y, r, sg in ((-L / 2, P[0][1], r0, -1), (L / 2, P[-1][1], r1, 1)):
            for k in range(5): q0, q1 = r * (1 - k * .2), r * (1 - (k + 1) * .2 + .001); b.add(lathe([(q0, 0), (q0 * .96, .008), (max(q1, .001), .006)], 16, 25, cap=False), "WoodCut", T(x, y, 0) @ RY(90 * sg), b=.4 + .4 * (k % 2))
@asset
def FallenLog(b):
    logwood(b, 2.84, .22, .17, T(0, 0, .20)); limb(b, (.4, 0, .3), (.75, .34, .46), .06, .03, "Bark"); limb(b, (-.5, 0, .3), (-.72, -.30, .44), .05, .02, "Bark")
    for i in range(9): x = b.r.uniform(-1.2, 1.2); s = b.r.uniform(.2, .34); b.add(leafcard(s, s, 4, .2, 2), "Foliage", T(x, b.r.choice([-1, 1]) * .22, -.02) @ RZ(b.r.uniform(0, 360)))
    b.ground(.2, .9)
@asset
def Stump(b):
    a = np.arange(26) * 2 * pi / 26; P = []
    for z, k in ((-.08, 1.32), (.03, 1.14), (.12, .98), (.25, .90), (.42, .88), (.52, .87), (.535, .84)): P.append([(.38 * k * (1 + .16 * math.sin(t * 5 + 1) * (1.4 - z * 2) * .6 + .04 * math.sin(t * 11)) * math.cos(t), .38 * k * (1 + .16 * math.sin(t * 5 + 1) * (1.4 - z * 2) * .6 + .04 * math.sin(t * 11)) * math.sin(t), z) for t in a])
    b.add(grid(np.array(P), closed_u=True), "Bark")
    for k in range(6): q0, q1 = .325 * (1 - k / 6), .325 * (1 - (k + 1) / 6) + .001; b.add(lathe([(q0, .528), (q0 * .97, .538), (q1, .535)], 26, 25, cap=False), "WoodCut", b=.35 + .5 * (k % 2))
    b.ground(.18, .9)

def boulder(b, r, sq, seed):
    b.add(rock(r, seed, 9, sq), "FieldStone", b=.6)
    for i in range(4): a = i * 1.7 + seed; q = r * .92; b.add(rock(r * b.r.uniform(.14, .24), seed + i + 1, 4, sq), "FieldStone", T(math.cos(a) * q * sq[0], math.sin(a) * q * sq[1], -.03))
    b.ground(r * .5, .9)
@asset
def Rock_A(b): boulder(b, .84, (1, .80, .78), 4)
@asset
def Rock_B(b): boulder(b, .46, (1, .88, .86), 9)
@asset
def Rock_C(b): boulder(b, 1.42, (1, .77, .78), 14)

def patch(b, R, seed, mat, h, furrow=0, n=34):
    g = np.linspace(-1, 1, n); P = np.array([[(x, y, 0) for x in g] for y in g]).reshape(-1, 3); e = np.maximum(np.abs(P[:, 0]), np.abs(P[:, 1])); f = np.clip((1 - e) / .10, 0, 1); f = f * f * (3 - 2 * f); z = h * (.35 + .5 * fbm(P * 3 + seed, 1.6, seed)) * f - .035 * (1 - f)
    if furrow: z += .030 * np.sin(P[:, 0] * R * 2 * pi / .62) * f
    W = P * R; W[:, :2] *= (1 + (fbm(P * 2 + seed, 1.2, seed + 3) - .5) * .06 * (e > .97))[:, None]; W[:, 2] = z; b.add(grid(W.reshape(n, n, 3), angle=70), mat, b=.6)
@asset
def TilledGround(b):
    patch(b, 3.51, 2, "Soil", .06, 1, 60)
    for i in range(120): s = b.r.uniform(.02, .06); b.add(rock(s, i % 9, 3), "Soil", T(b.r.uniform(-3.3, 3.3), b.r.uniform(-3.3, 3.3), .03))
@asset
def WildGround(b):
    patch(b, 3.6, 5, "SoilDry", .09)
    for i in range(70): a, q = b.r.uniform(0, 6.28), 3.2 * math.sqrt(b.r.random()); s = b.r.uniform(.22, .45); b.add(leafcard(s, s, b.r.choice([4, 5, 7]), .2, 2), "Foliage", T(math.cos(a) * q, math.sin(a) * q, .02) @ RZ(b.r.uniform(0, 360)), b=b.r.random())


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]; stats = {}
    for name, fn in REG.items():
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); bpy.context.scene  # one asset per file
        bpy.data.materials.clear() if hasattr(bpy.data.materials, "clear") else None
        b = Build(name, seed=sum(map(ord, name))); fn(b); stats[name] = export(b, out / name.replace("SM_Env_", "")); print(name, stats[name]["tris"], stats[name]["min"], stats[name]["max"], flush=True)
    f = out / "report.json"; old = json.loads(f.read_text()) if f.exists() else {}; old.update(stats); f.write_text(json.dumps(old, indent=1, sort_keys=True))
