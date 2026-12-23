"""Soft Ink versions of the next eleven crops (basil, onion, garlic, lettuce, potato, eggplant, pepper, cucumber, beans, lemon and olive
trees) and the potted plants. Names, pivots and sizes match Art/Blender/Crops and Art/Blender/Plants."""
import sys
from env import pot, tree, leafy, limb, lemonfruit
from farm import *
from farm import L

REG = {}
def asset(name):
    def d(fn): REG[name] = fn; return fn
    return d
def each(b, n, sp, fn, j=.015):
    for x, y in rows(b, n, sp, j):
        with b.push(T(x, y, 0) @ RZ(b.r.uniform(0, 360))): fn()
def stem(b, P, r0, r1, mat="Stem", seg=7, v=.5): b.add(tube(P, np.linspace(r0, r1, len(P)), seg, angle=80), mat, b=v)
def flower(b, m, d, cell=15, mat="Crops", droop=0): b.add(leaf(d, d, cell, lift=78, droop=droop, nu=2, nv=2), mat, m @ T(0, d / 2, 0), b=.9)


# ------------------------------------------------------------------ bush crops: basil, potato, eggplant, pepper
def bush(b, H, W, n, cell, lw, mat="Crops", stems=1, leafmat=None, bare=.12, seed=0, fork=.35):
    """Branching herb: stems fork, leaves sit in a dome that is lighter at the top. Returns the branch ends for fruit and flowers."""
    r = b.r; tips = []
    for s in range(stems):
        a = s * 360 / stems + r.uniform(-20, 20); k = 0 if stems == 1 else .55; o = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]) * W * k; f = np.array([o[0] * .35 + r.uniform(-.01, .01), o[1] * .35 + r.uniform(-.01, .01), H * fork]); stem(b, [(0, 0, -.01), tuple(f * [.5, .5, .55]), tuple(f)], .010 * (H / .5) ** .5, .008 * (H / .5) ** .5, mat)
        for q in range(3 if stems < 3 else 2): aa = math.radians(a + q * (120 if stems < 3 else 90) - 40); e = f + np.array([math.cos(aa) * W * .55, math.sin(aa) * W * .55, H * (.50 + .12 * (q % 2))]); stem(b, [tuple(f), tuple((f + e) / 2 + [0, 0, -H * .05]), tuple(e)], .0065 * (H / .5) ** .5, .003, mat); tips.append(e)
    for i in range(n):
        t = (i + .5) / n; ph = i * 137.5 + r.uniform(-14, 14); z = H * (bare + (1 - bare) * t) - .02 * H; e = 1 - (max(0, t - .45) / .55) ** 2 * .72; rr = W * e * (.30 + .30 * r.random()); s = lw * (1.08 - .45 * t) * r.uniform(.85, 1.12); L(b, s * (.95 if cell in (6, 7, 10, 11) else .85), s, cell, T(rr * math.sin(math.radians(ph)), -rr * math.cos(math.radians(ph)), z) @ RZ(ph), leafmat or "Crops", min(1, .1 + .8 * t + r.uniform(-.1, .1)), lift=78 - 52 * max(0, t - .3), droop=34 + 20 * (1 - t), cup=.25, wave=.03, nu=4, nv=5)
    return tips
for _i, (_h, _w, _n, _l, _sp) in enumerate(((.07, .04, 6, .055, .32), (.13, .08, 16, .085, .33), (.20, .13, 34, .11, .34), (.36, .19, 62, .135, .36))):
    REG[f"SM_Farm_Basil_Stage0{_i + 1}"] = lambda b, h=_h, w=_w, n=_n, l=_l, sp=_sp, i=_i: each(b, 2, sp, lambda: bush(b, h, w, n, 6 if i else 9, l, stems=1 if i < 2 else 3, leafmat="CropsBasil" if i else "CropsYoung", bare=.25))
@asset("SM_Farm_Basil_Harvest")
def basilh(b):
    r = b.r
    for i in range(9): a = i * 137.5; q = .030 * math.sqrt((i + .5) / 9); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); stem(b, [tuple(d * q * .8 + [0, 0, -.055]), tuple(d * q * .45), tuple(d * q * 1.6 + [0, 0, .05])], .0032, .0025); [L(b, .085, .095 * (1 - .1 * k), 6, T(*(d * q * 1.1 + [0, 0, .008 + .022 * k])) @ RZ(a + 90 + r.uniform(-30, 30) + 90 * k), "CropsBasil", .4 + .3 * k, lift=30 - 6 * k + q * 900, droop=36, cup=.25, nu=4, nv=5) for k in range(2)]
    b.add(tube([(.0225 * math.cos(a), .0225 * math.sin(a), -.012 + .0035 * a / 6.3) for a in np.linspace(0, 19, 60)], .0018, 5), "Rope")
def tuber(b, m, l=.105, d=.072, seed=1, dirt=.25):
    p = stone(l, d, d * .92, seed, 9, .92, .24, 85); b.add(p, "Potato", m, dirt=dirt); [b.add(stone(.006, .004, .002, i, 3, 1), "PotatoEye", m @ T(l * .34 * math.cos(i * 1.7), d * .30 * math.sin(i * 2.3), d * .80)) for i in range(4)]
@asset("SM_Farm_Potato_Stage01")
def pot1(b): bush(b, .095, .05, 6, 7, .085, stems=2, leafmat="CropsYoung")
@asset("SM_Farm_Potato_Stage02")
def pot2(b): bush(b, .19, .13, 16, 7, .15, stems=3, bare=.2)
@asset("SM_Farm_Potato_Stage03")
def pot3(b):
    tips = bush(b, .46, .25, 52, 7, .22, stems=4, bare=.10)
    for e in tips[::2]: stem(b, [tuple(e), tuple(e + [0, 0, .05])], .003, .002); [flower(b, T(*(e + [r_ * .018, (r_ % 2) * .02 - .01, .055])) @ RZ(r_ * 80) @ RX(20), .032, 15, "FlowerLilac") for r_ in range(-1, 2)]
@asset("SM_Farm_Potato_Stage04")
def pot4(b):
    r = b.r; [L(b, .20, .23, 7, T(.05 * math.sin(math.radians(i * 137.5)), -.05 * math.cos(math.radians(i * 137.5)), .03 + .003 * i) @ RZ(i * 137.5), "CropsDry" if i % 3 else "CropsGold", r.random(), lift=56 + r.uniform(-14, 14), droop=62, nu=4, nv=6) for i in range(24)]; [stem(b, [(0, 0, 0), (.09 * math.cos(a), .09 * math.sin(a), .11), (.22 * math.cos(a), .22 * math.sin(a), .03)], .008, .004, "StemGold") for a in np.linspace(.4, 5.7, 6)]
    for i, (x, y, l) in enumerate(((.25, -.16, .115), (.12, -.29, .10), (-.22, -.20, .12), (-.30, .10, .10), (.02, .30, .12), (.30, .13, .095), (-.12, .27, .085), (.36, -.03, .08))): tuber(b, T(x, y, -.012) @ RZ(i * 63), l, l * .70, i)
    clods(b, 26, -.004, .40, (.02, .05))
@asset("SM_Farm_Potato_Harvest")
def poth(b): tuber(b, np.eye(4), .112, .086, 4, .12)
def calyxfruit(b, prof, mat, m, sc=1., calyx="Stem", ncal=5, lob=0, cr=.4, bend=0., dirt=0):
    """Hanging fruit: profile (r, z) from the stem end down, optional lobes, curved by bend. Stem end at the origin, hanging along -Z."""
    Q = np.array(prof) * sc; small = Q[:, 0].max() < .02; n = 12 if small else 24; A = np.arange(n) * 2 * pi / n; from scipy.interpolate import PchipInterpolator as Pi; t = np.linspace(0, 1, len(Q)); tt = np.linspace(0, 1, 9 if small else 15); rr, zz = Pi(t, Q[:, 0])(tt), Pi(t, Q[:, 1])(tt); P = np.array([[(q * (1 + lob * (np.abs(np.cos(a * 2)) ** .6 - .7)) * math.cos(a) + bend * z * z / sc, q * (1 + lob * (np.abs(np.cos(a * 2)) ** .6 - .7)) * math.sin(a), z) for a in A] for q, z in zip(rr, zz)]); b.add(grid(P, closed_u=True, angle=85, flip=True), mat, m, dirt=dirt)
    if calyx: R = Q[:, 0].max(); [b.add(leaf(R * .62, R * 1.0, 9, lift=88, droop=48, nu=2, nv=3), "Crops", m @ T(0, 0, sc * .002) @ RZ(k * 360 / ncal), b=.2) for k in range(ncal)]; b.add(tube([(0, 0, -.002 * sc), (0, .001, .012 * sc), (.004 * sc, .002, .028 * sc)], [R * .24, R * .13, R * .15], 8), calyx, m)
EGG = [(.004, 0), (.018, -.003), (.026, -.018), (.029, -.045), (.036, -.085), (.041, -.125), (.038, -.155), (.024, -.174), (.002, -.180)]
BELL = [(.010, -.006), (.024, -.001), (.036, -.008), (.0415, -.025), (.041, -.050), (.036, -.074), (.026, -.088), (.014, -.090), (.002, -.084)]
FRIG = [(.004, 0), (.012, -.003), (.0145, -.018), (.0135, -.045), (.0105, -.075), (.0055, -.096), (.0008, -.104)]
CHIL = [(.002, 0), (.0062, -.002), (.0066, -.012), (.0054, -.030), (.0030, -.046), (.0004, -.054)]
def nightshade(b, H, W, n, cell, lw, fruits=(), blooms=0, fcell=15, fmat="Crops", stemm="Stem"):
    r = b.r; tips = bush(b, H, W, n, cell, lw, stemm, 2 if H > .3 else 1, bare=.20)
    for i, (prof, mat, sc, lob, bend) in enumerate(fruits):
        a = i * 137.5 + 30; z = H * (.62 + .18 * (i % 3) / 2); q = W * (.62 + .1 * (i % 2)); p = np.array([math.cos(math.radians(a)) * q, math.sin(math.radians(a)) * q, z]); stem(b, [tuple(p * [.35, .35, 1.05]), tuple(p * [.75, .75, 1.10]), tuple(p + [0, 0, .02])], .004, .0035, stemm); calyxfruit(b, prof, mat, T(*p) @ RZ(r.uniform(0, 360)) @ RX(r.uniform(-8, 8)), sc, "Stem", lob=lob, bend=bend)
    for i in range(blooms): a = i * 137.5 + 100; e = tips[i % len(tips)]; flower(b, T(*(e + [.03 * math.cos(a), .03 * math.sin(a), -.01])) @ RZ(a * 57) @ RX(-40), .036, fcell, fmat, 20)
for _k, _st, _dims in (("Eggplant", "StemPurple", ((.07, .04, 5, .06), (.25, .12, 14, .17), (.50, .22, 34, .235), (.72, .27, 50, .26))), ("Pepper", "Stem", ((.07, .04, 5, .055), (.225, .11, 18, .115), (.43, .18, 46, .145), (.60, .22, 74, .15)))):
    _c, _y = (8, "CropsYoung") if _k == "Eggplant" else (9, "CropsYoung")
    REG[f"SM_Farm_{_k}_Stage01"] = lambda b, d=_dims[0], c=_c: each(b, 2, .32, lambda: bush(b, *d[:2], d[2], c, d[3], leafmat="CropsYoung", bare=.35))
    REG[f"SM_Farm_{_k}_Stage02"] = lambda b, d=_dims[1], c=_c, s=_st: each(b, 2, .34, lambda: nightshade(b, *d[:2], d[2], c, d[3], stemm=s))
    if _k == "Eggplant":
        REG["SM_Farm_Eggplant_Stage03"] = lambda b, d=_dims[2]: each(b, 2, .36, lambda: nightshade(b, *d[:2], d[2], 8, d[3], [(EGG, "Eggplant", .45, 0, .8)], 3, 15, "FlowerPurple", "StemPurple"))
        REG["SM_Farm_Eggplant_Stage04"] = lambda b, d=_dims[3]: each(b, 2, .38, lambda: nightshade(b, *d[:2], d[2], 8, d[3], [(EGG, "Eggplant", s, 0, .6) for s in (1.0, .85, 1.05, .7)], 2, 15, "FlowerPurple", "StemPurple"))
    else:
        REG["SM_Farm_Pepper_Stage03"] = lambda b, d=_dims[2]: each(b, 2, .36, lambda: nightshade(b, *d[:2], d[2], 9, d[3], (), 5))
        for _v, _F in (("Bell", [(BELL, m, s, .13, 0) for m, s in (("PepperRed", 1), ("PepperGreen", .8), ("PepperRed", .95), ("PepperGreen", .7), ("PepperRed", .9))]), ("Friggitello", [(FRIG, "PepperLime", s, .05, 1.2) for s in (1, .9, 1.05, .8, .95, .85, 1, .7)]), ("Peperoncino", [(CHIL, m, 1.1, 0, 2.5) for m in ("PepperRed", "PepperRed", "PepperGreen", "PepperRed") * 4])): REG["SM_Farm_Pepper_Stage04_" + _v] = lambda b, d=_dims[3], F=_F: each(b, 2, .36, lambda: nightshade(b, *d[:2], d[2], 9, d[3], F, 2))
lay = lambda r, l: T(l / 2, 0, r) @ RY(90)
@asset("SM_Farm_Eggplant_Harvest")
def eggh(b): calyxfruit(b, EGG, "Eggplant", T(-.090, 0, .040) @ RY(-88), 1.02, bend=.35)
for _c, _m in (("Red", "PepperRed"), ("Yellow", "PepperYellow"), ("Green", "PepperGreen")): REG[f"SM_Farm_Pepper_Bell_{_c}_Harvest"] = lambda b, m=_m: calyxfruit(b, BELL, m, T(0, 0, .0895), 1., lob=.13)
@asset("SM_Farm_Pepper_Friggitello_Harvest")
def frih(b): calyxfruit(b, FRIG, "PepperLime", T(-.048, 0, .0145) @ RY(-90), 1., lob=.05, bend=.6)
@asset("SM_Farm_Pepper_Peperoncino_Harvest")
def peph(b): calyxfruit(b, CHIL, "PepperRed", T(-.026, 0, .0068) @ RY(-90), 1., bend=1.6)


# ------------------------------------------------------------------ onion, garlic, lettuce
def tubeleaf(b, a, H, r, flop, mat, v, z=0): d = np.array([math.cos(a), math.sin(a), 0]); P = [tuple(d * H * (flop * t ** 1.8) + [0, 0, z + H * (t - .5 * flop * t ** 2.6)]) for t in np.linspace(0, 1, 7)]; b.add(tube(P, [r, r * 1.15, r * 1.2, r * 1.05, r * .8, r * .45, .0008], 8, angle=80), mat, b=v)
def bulb(b, m, d, h, mat, neck=.35, streak=0, dirt=.15, cloves=0):
    n = 28; p = lathe([(d * .10, 0), (d * .30, h * .02), (d * .46, h * .16), (d * .50, h * .32), (d * .45, h * .52), (d * .30, h * .70), (d * .13, h * .86), (d * .085, h)], n, 80, cap=False)
    if cloves: p.warp(lambda V: V * np.stack([1 + .07 * np.cos(np.arctan2(V[:, 1], V[:, 0]) * cloves) * np.clip(1 - V[:, 2] / h * 1.3, 0, 1)] * 2 + [np.ones(len(V))], 1), 85)
    b.add(p, mat, m, dirt=dirt); [b.add(tube([(d * .06 * math.cos(a), d * .06 * math.sin(a), .002), (d * .22 * math.cos(a), d * .22 * math.sin(a), -.006)], .0009, 4), "RootFine", m) for a in np.linspace(0, 6, 11)]
def allium(b, H, n, r, bul=0, mat="CropsOnion", garlic=False, dry=False):
    if bul: bulb(b, T(0, 0, bul * (.34 if dry else .05)), bul, bul * (.95 if not garlic else .8), "Garlic" if garlic else "OnionSkin", cloves=9 if garlic else 0, dirt=.2)
    for i in range(n):
        a = i * 2.4 + b.r.uniform(-.2, .2); h = H * b.r.uniform(.75, 1.05); m = ("CropsGold" if dry and i % 2 else "Crops")
        if garlic: L(b, r * 5, h * 1.15, 3, T(0, 0, bul * (1.0 if dry else .6) + .012 * i) @ RZ(math.degrees(a)), m, .2 + .6 * b.r.random(), lift=12 + 7 * (n - i) / n * 4, droop=62 if not dry else 95, cup=.5, nu=2, nv=8)
        else: tubeleaf(b, a, h, r, b.r.uniform(.18, .45) if not dry else .95, ("StemGold" if dry and i % 2 else "OnionLeaf"), b.r.random(), bul * .7)
for _i, (_H, _n, _r, _bl) in enumerate(((.115, 3, .0028, 0), (.29, 5, .0055, .022), (.49, 7, .0085, .050), (.40, 7, .0085, .088))): REG[f"SM_Farm_Onion_Stage0{_i + 1}"] = lambda b, H=_H, n=_n, r=_r, bl=_bl, i=_i: each(b, 3, .20, lambda: allium(b, H, n, r, bl, dry=i == 3))
for _i, (_H, _n, _r, _bl) in enumerate(((.10, 3, .0030, 0), (.24, 5, .0045, 0), (.44, 8, .0055, .035), (.32, 7, .0055, .066))): REG[f"SM_Farm_Garlic_Stage0{_i + 1}"] = lambda b, H=_H, n=_n, r=_r, bl=_bl, i=_i: each(b, 3, .25, lambda: allium(b, H, n, r, bl, garlic=True, dry=i == 3))
@asset("SM_Farm_Onion_Harvest")
def onih(b): bulb(b, np.eye(4), .088, .098, "OnionSkin", dirt=.05); [tubeleaf(b, a, .062, .006, .4, "StemGold", .5) if 0 else b.add(tube([(0, 0, .085), (.004 * math.cos(a), .004 * math.sin(a), .112), (.016 * math.cos(a), .016 * math.sin(a), .144)], [.006, .004, .001], 6, wob=.3), "StemGold") for a in (0, 1.8, 3.9, 5)]
@asset("SM_Farm_Garlic_Harvest")
def garh(b): bulb(b, np.eye(4), .068, .058, "Garlic", cloves=9, dirt=.05); b.add(tube([(0, 0, .05), (.001, 0, .064), (.004, .001, .075)], [.006, .005, .0045], 8), "StemGold")
def lettuce(b, R, n, heart=0):
    rosette(b, n, R, 12, (6, 74), (-8, 44), 1.0, .085, "CropsLettuce" if R > .05 else "CropsYoung", cup=.42)
    if heart:
        for i in range(12): t = i / 11; L(b, R * (.80 - .25 * t), R * (1.05 - .15 * t), 12, T(0, 0, .02) @ RZ(i * 137.5) @ T(0, -R * .14 * (1 - t), 0), "CropsLettuce", .8 + .2 * t, lift=16 * (1 - t), droop=-20 + 10 * t, cup=.7, wave=.08, nu=5, nv=7)
for _i, (_R, _n, _s, _hh) in enumerate(((.045, 5, .32, 0), (.085, 9, .33, 0), (.145, 15, .34, 1), (.215, 18, .34, 1))): REG[f"SM_Farm_Lettuce_Stage0{_i + 1}"] = lambda b, R=_R, n=_n, s=_s, h=_hh: each(b, 2, s, lambda: lettuce(b, R, n, h))
@asset("SM_Farm_Lettuce_Harvest")
def leth(b): [L(b, .185, .255 * b.r.uniform(.92, 1.03), 12, T(0, 0, .008) @ RZ(i * 137.5) @ T(0, -.030 * (1 - i / 15), 0), "CropsLettuce", .35 + .042 * i, lift=(30 if i < 4 else 20) * (1 - i / 15) + 2, droop=(24 if i < 4 else -34) * (1 - i / 15) - 6, cup=.75, wave=.07, nu=6, nv=9) for i in range(16)]; b.add(lathe([(.020, 0), (.024, .012), (.030, .035)], 12), "Garlic")


# ------------------------------------------------------------------ climbers on the crop stake
def climber(b, H, n, cell, lw, fruit=None, nf=0, fl=None, nfl=0, X=.045):
    """A vine winding up the crop stake that stands beside the pivot at x = .07."""
    r = b.r; turns = H * 3.2; ts = np.linspace(0, 1, max(8, int(H * 40))); P = np.array([(.07 - .07 * (1 - min(1, t * 8)) + min(1, t * 8) * .026 * math.cos(t * turns * 6.28 + pi), min(1, t * 8) * .026 * math.sin(t * turns * 6.28 + pi), t * H) for t in ts]); stem(b, [tuple(p) for p in P], .007, .003)
    at = lambda t: np.array([np.interp(t, ts, P[:, i]) for i in range(3)])
    for i in range(n): t = .06 + .94 * i / max(1, n - 1); a = i * 137.5 + r.uniform(-20, 20); p = at(t); d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0]); s = lw * (1.08 - .5 * max(0, t - .5)) * r.uniform(.85, 1.1); k = s * .42; q = p + d * k + [0, 0, k * .45]; stem(b, [tuple(p), tuple(p + d * k * .5 + [0, 0, k * .35]), tuple(q)], .0032, .0026); L(b, s, s, cell, T(*q) @ RZ(a) @ T(0, s * (.36 if cell == 10 else .05), 0), "Crops", .2 + .7 * t, lift=62, droop=48, cup=.25, wave=.04, nu=5, nv=5)
    for i in range(nf): t = .22 + .62 * i / max(1, nf - 1); a = i * 137.5 + 60; p = at(t); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); q = p + d * .055 + [0, 0, .008]; stem(b, [tuple(p), tuple((p + q) / 2 + [0, 0, .012]), tuple(q)], .003, .0028); fruit(b, T(*q) @ RZ(a), i)
    for i in range(nfl): t = .30 + .66 * i / nfl; a = i * 137.5 + 200; p = at(t); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); [flower(b, T(*(p + d * (.05 + .012 * k) + [0, 0, .015 * k])) @ RZ(a + 90) @ RX(35), fl[1], fl[0], fl[2]) for k in range(fl[3])]
def cuke(b, m, i, l=.155, mat="Cucumber"):
    P = [(.004, 0), (.013, -.004), (.0185, -l * .15), (.0205, -l * .45), (.0205, -l * .75), (.016, -l * .93), (.006, -l * .995), (.0008, -l)]; calyxfruit(b, P, mat, m, 1., None, bend=.35)
    for k in range(18): t = .08 + .84 * ((k * .618) % 1); a = k * 2.4; q = .0200; b.add(stone(.0030, .0030, .0022, k, 3, 1), mat, m @ T(q * math.cos(a) + .35 * (t * l) ** 2, q * math.sin(a), -t * l), b=.9)
    b.add(tube([(0, 0, -.002), (.001, 0, .010), (.003, 0, .022)], [.0045, .0032, .0038], 7), "Stem", m)
def beanpods(b, m, i):
    for k in range(2 + i % 2): l = .115 + .02 * (k % 2); M = m @ RZ(k * 100) @ RX(8 * k - 6); P = np.array([[(.006 * math.cos(a) * w + .16 * z * z, .0038 * math.sin(a) * w * (1 + .16 * math.cos(z * 310)), -z) for a in np.arange(10) * 2 * pi / 10] for z, w in [(t * l, max(.08, math.sin(pi * min(1, .06 + t * .95)) ** .35)) for t in np.linspace(0, 1, 24)]]); b.add(grid(P, closed_u=True, angle=80, flip=True), "BeanPod", M)
@asset("SM_Farm_Cucumber_Stage01")
def cu1(b): seedling(b, .07, 10, 1.0)
@asset("SM_Farm_Cucumber_Stage02")
def cu2(b): bush(b, .15, .10, 8, 10, .11, bare=.3)
@asset("SM_Farm_Cucumber_Stage03")
def cu3(b): climber(b, .87, 30, 10, .205, lambda b, m, i: cuke(b, m, i, .06, "PepperLime"), 4, (14, .042, "Crops", 1), 7)
@asset("SM_Farm_Cucumber_Stage04")
def cu4(b): climber(b, 1.14, 40, 10, .21, lambda b, m, i: cuke(b, m, i, (.165, .15, .10)[i % 3], "Cucumber" if i % 3 < 2 else "PepperLime"), 8, (14, .040, "Crops", 1), 4)
@asset("SM_Farm_Cucumber_Harvest")
def cuh(b): cuke(b, T(0, 0, .0212) @ RY(-90), 0, .172)
@asset("SM_Farm_Beans_Stage01")
def be1(b): seedling(b, .08, 11, 1.05)
@asset("SM_Farm_Beans_Stage02")
def be2(b): climber(b, .41, 16, 11, .16)
@asset("SM_Farm_Beans_Stage03")
def be3(b): climber(b, .93, 42, 11, .19, None, 0, (15, .024, "FlowerLilac", 3), 6)
@asset("SM_Farm_Beans_Stage04")
def be4(b): climber(b, 1.08, 48, 11, .195, beanpods, 9, (15, .024, "FlowerLilac", 2), 3)
@asset("SM_Farm_Beans_Harvest")
def beh(b): [beanpods(b, T(.004 + .012 * k, -.018 + .012 * k, .005 + .004 * (k % 2)) @ RZ(-6 + 5 * k) @ RY(-90), 0) if 0 else b.add(tube([(t * .135 + .004 * k, -.022 + .013 * k + .010 * math.sin(t * 2.6 + k), .0055 + .004 * (k % 2)) for t in np.linspace(0, 1, 14)], [max(.0008, .0052 * math.sin(pi * min(1, .08 + t * .92)) ** .4 * (1 + .10 * math.cos(t * 40))) for t in np.linspace(0, 1, 14)], 9, angle=80), "BeanPod", b=k / 4) for k in range(4)]


# ------------------------------------------------------------------ orchard trees in planting-plot scale, and potted ones
def smalltree(b, H, W, cell, size, n, bark, r0, lobes=5, th=.45, fr=None, blooms=0, z0=0.):
    with b.push(T(0, 0, z0)): tree(b, H, (W, W * .96, (H * (1 - th)) * .54), H * th * .86, r0, bark, cell, size, n, lobes, fr, 1.2 if "Olive" in bark else .7, 1.0)
    for i in range(blooms): a, u = b.r.uniform(0, 6.28), b.r.uniform(-.5, 1); s = math.sqrt(max(0, 1 - u * u)) * W * .92; flower(b, T(s * math.cos(a), s * math.sin(a), z0 + H * (1 + th) / 2 + u * H * (1 - th) * .48) @ RZ(math.degrees(a) + 90) @ RX(20 - 40 * u), .034)
def olive(s=.011): return lathe([(.0008, -1.35 * s), (.55 * s, -1.1 * s), (.95 * s, -.4 * s), (s, .1 * s), (.75 * s, .85 * s), (.0008, 1.2 * s)], 12, 80)
lem = lambda s=.030: lemonfruit(s)
def sapling(b, H, bark, cell, size, n): P = limb(b, (0, 0, -.03), (.02, .01, H * .92), .011, .004, bark, k=7); [leafy(b, leafcard(size * .8, size, cell, .1, 2, .08), look(P[2 + i % 5] + np.array([math.cos(i * 2.4), math.sin(i * 2.4), .2]) * .06, (math.cos(i * 2.4), math.sin(i * 2.4), .55)) @ RZ(b.r.uniform(0, 360)), (0, 0, H * .55), var=b.r.random()) for i in range(n)]; plank_ = tube([(.045, .01, -.05), (.045, .01, H * .62)], .009, 7); b.add(plank_, "Chestnut"); b.add(tube([(.045 + .012 * math.cos(a), .01 + .012 * math.sin(a), H * .5 + .002 * a) for a in np.linspace(0, 14, 40)], .0022, 5), "Rope")
@asset("SM_Farm_LemonTree_Stage01")
def le1(b): sapling(b, .82, "Bark", 1, .15, 34)
@asset("SM_Farm_LemonTree_Stage02")
def le2(b): smalltree(b, 1.30, .45, 1, .155, 420, "Bark", .034, blooms=26)
@asset("SM_Farm_LemonTree_Stage03")
def le3(b): smalltree(b, 1.29, .45, 1, .155, 420, "Bark", .036, fr=(lem(), 17, "Lemon"))
@asset("SM_Farm_OliveTree_Stage01")
def ol1(b): sapling(b, .83, "BarkOlive", 0, .22, 20)
@asset("SM_Farm_OliveTree_Stage02")
def ol2(b): smalltree(b, 1.30, .46, 0, .22, 230, "BarkOlive", .040, blooms=20)
@asset("SM_Farm_OliveTree_Stage03")
def ol3(b): smalltree(b, 1.30, .46, 0, .22, 230, "BarkOlive", .042, fr=(olive(.016), 4, "OliveFruit"))
def twig(b, P, r, bark, cell, size, n): b.add(tube(P, np.linspace(r, r * .5, len(P)), 7, wob=.15), bark); [b.add(leafcard(size * .85, size, cell, .25, 2, .1), "Foliage", T(*P[-1 - i % 2]) @ RZ(i * 137 + 40) @ RX(-62), b=.6) for i in range(n)]
@asset("SM_Farm_Lemon_Harvest")
def leh(b): b.add(lem(.034), "Lemon", T(.0, 0, .034) @ RY(90)); twig(b, [(-.040, 0, .036), (-.055, .006, .044), (-.072, .012, .042)], .0030, "Bark", 1, .085, 3)
@asset("SM_Farm_Olive_Harvest")
def olh(b): r = b.r; [b.add(olive(.011), "OliveFruit" if i % 3 else "OliveGreen", T(.045 * math.cos(i * 2.4) * math.sqrt((i + .5) / 13) + .02, .045 * math.sin(i * 2.4) * math.sqrt((i + .5) / 13), .0105) @ RZ(i * 50) @ RY(86)) for i in range(13)]; twig(b, [(-.09, -.03, .006), (-.03, -.045, .012), (.05, -.05, .010)], .0026, "BarkOlive", 0, .11, 5)
def potted(b, r, h, mat="Terracotta"): pot(b, r, h, mat); b.add(lathe([(r * 1.10, h * .60), (r * 1.115, h * .625), (r * 1.10, h * .65)], 28, 60, cap=False), mat); b.add(lathe([(.001, .0), (r * 1.0, 0), (r * 1.12, .018), (r * 1.09, .020), (r * .95, .008), (.001, .007)], 28, 40), mat)
@asset("SM_Restaurant_LemonTree_Potted")
def lpot(b): potted(b, .215, .40); smalltree(b, 1.32, .45, 1, .155, 420, "Bark", .030, th=.36, fr=(lem(.032), 18, "Lemon"), z0=.38); b.ground(.12, .5)
@asset("SM_Restaurant_OliveTree_Potted")
def opot(b): potted(b, .185, .34); smalltree(b, .90, .37, 0, .19, 190, "BarkOlive", .030, th=.36, fr=(olive(.012), 6, "OliveFruit"), z0=.32); b.ground(.12, .5)
@asset("SM_Farm_Basil_Potted")
def bpot(b):
    potted(b, .062, .115)
    with b.push(T(0, 0, .105)): bush(b, .245, .115, 58, 6, .092, stems=3, leafmat="CropsBasil", bare=.12)


def build(name): b = Build(name, seed=sum(map(ord, name))); REG[name](b); return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]
    for name in REG:
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); st = export(build(name), out); (out / (name + ".json")).write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
