"""Soft Ink farm set: plots, beds, weeds, pests, hand tools, compost, watering gear and the six crops of the first build.
Ground pieces and plants stand on Z=0 with the pivot in the middle. Hand tools have the pivot at the right-hand grip, the handle along Z
(working end down) and the working face towards +X. Names, pivots and rough sizes match the assets they replace."""
import sys
import env
from env import plank, post, limb, leafy, nail, bucket
from arch import *

REG = {}
def asset(name):
    def d(fn): REG[name] = fn; return fn
    return d
def L(b, w, h, cell, m, mat="Crops", v=None, **k): b.add(leaf(w, h, cell, seed=b.r.uniform(0, 9), **k), mat, m, b=v)


# ------------------------------------------------------------------ ground
def clods(b, n, z, R=.44, s=(.012, .035), mat="Soil", h=lambda x, y: 0):
    for i in range(n): x, y = b.r.uniform(-R, R), b.r.uniform(-R, R); q = b.r.uniform(*s); b.add(rock(q, b.r.randint(0, 99), 3, (1, .85, .7), 45), mat, T(x, y, z + h(x, y) - q * .35) @ RZ(b.r.uniform(0, 360)))
def plotmesh(b, mat, hf, n=60, half=.53, edge=.13, v=.5):
    """Square of ground with rounded corners and a crumbling edge that dives under the grass, so no slab edge shows."""
    g = np.linspace(-half, half, n); P = np.array([[(x, y, 0) for x in g] for y in g]).reshape(-1, 3); m = np.abs(P[:, :2]).max(1); c = m / np.maximum((np.abs(P[:, 0]) ** 9 + np.abs(P[:, 1]) ** 9) ** (1 / 9), 1e-6); wob = 1 + (fbm(P, 11, 8) - .5) * .10 * (m / half) ** 6
    e = np.clip((half - m) / edge, 0, 1); e = np.sin(e * pi / 2) ** .8; P[:, :2] *= (c * wob)[:, None]; P[:, 2] = -.02 + (hf(P) + .02) * e; b.add(grid(P.reshape(n, n, 3), angle=75), mat, b=v)
@asset("SM_Farm_SoilPlot")
def soilplot(b):
    hf = lambda P: .062 + .030 * np.sin(P[:, 0] * 2 * pi / .25 + pi / 2 + (fbm(P, 3, 5) - .5) * 1.6) + (fbm(P, 9, 2) - .5) * .040; plotmesh(b, "Soil", hf); H = lambda x, y: float(hf(np.array([[x, y, 0.]]))[0]); clods(b, 80, 0, .42, (.007, .020), "Soil", H)
    for i in range(46): a = b.r.uniform(0, 6.28); q = b.r.uniform(.47, .535); c, s = math.cos(a), math.sin(a); k = q / (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7); z = b.r.uniform(.008, .022); b.add(rock(z, i, 3, (1, .85, .7), 45), "Soil", T(c * k, s * k, .001))
    for i in range(7): x, y = b.r.uniform(-.42, .42), b.r.uniform(-.42, .42); b.add(stone(.03, .022, .016, i, 2, .6), "FieldStone", T(x, y, H(x, y) - .004))
@asset("SM_Farm_UntilledPlot")
def untilled(b):
    """Dry cracked ground, before the hoe."""
    r = np.random.RandomState(8); C = r.uniform(-.55, .55, (46, 2))
    def hf(P): d = np.sort(np.hypot(P[:, None, 0] + (fbm(P, 9, 3) - .5)[:, None] * .05 - C[None, :, 0], P[:, None, 1] + (fbm(P, 9, 6) - .5)[:, None] * .05 - C[None, :, 1]), 1); g = np.clip((d[:, 1] - d[:, 0]) / .020, 0, 1); return .012 + .026 * g ** .5 + (fbm(P, 3, 1) - .5) * .022
    plotmesh(b, "SoilCrust", hf, 100); H = lambda x, y: float(hf(np.array([[x, y, 0.]]))[0])
    for i in range(9): x, y = b.r.uniform(-.42, .42), b.r.uniform(-.42, .42); q = b.r.uniform(.02, .05); b.add(stone(q, q * .8, q * .5, i, 3, .5), "FieldStone", T(x, y, H(x, y) - q * .15))
    for i in range(9):
        x, y = b.r.uniform(-.42, .42), b.r.uniform(-.42, .42)
        for k in range(3): h = b.r.uniform(.06, .12); leafy(b, leafcard(h * .8, h, 5 if i % 3 else 4, .2, 2, .05), T(x, y, H(x, y) - .005) @ RZ(k * 60 + i * 30), (x, y, -.05))
@asset("SM_Farm_RaisedBed")
def raisedbed(b):
    """1.12 x 4.12 m outside, 25 cm high. Holds four 1 x 1 m plots along Y; the soil inside stops 12 cm below the rim."""
    for s in (-1, 1):
        for z in (0, .125):
            plank(b, .055, 4.12, .122, "Chestnut", T(s * .5275, 0, z), .006, .010); plank(b, 1.0, .055, .122, "Chestnut", T(0, s * 2.0325, z), .004, .010)
        for y in (-2.0, -.67, .67, 2.0): plank(b, .065, .075, .29, "Oak", T(s * .59, y, -.02), .002, .010); [nail(b, T(s * .623, y, z) @ RY(90 * s)) for z in (.06, .19)]
    g = np.linspace(-1, 1, 26); P = np.array([[(x * .51, y * 2.01, 0) for x in g] for y in g]).reshape(-1, 3); P[:, 2] = .125 + (fbm(P, 4, 3) - .5) * .022; b.add(grid(P.reshape(26, 26, 3), angle=75), "Soil", b=.35); b.ground(.12, .7)
def dandelion(b, R, n=11, flower=True):
    for i in range(n): a = i * 137.5; h = R * b.r.uniform(.8, 1.15) * (1 - .4 * i / n); L(b, h * .75, h, 13, RZ(a) @ T(0, -.006, .004), droop=48 - 30 * i / n, lift=62 - 44 * i / n, cup=.25, wave=.05)
    if flower:
        for k in range(3):
            a, h = k * 125, b.r.uniform(.6, 1.0) * R * 1.15; P = [(0, 0, 0), (.02 * math.cos(a), .02 * math.sin(a), h * .6), (.045 * math.cos(a), .045 * math.sin(a), h)]; b.add(tube(P, .0028, 6), "Stem")
            for q in range(3): d = .055 - q * .014; [L(b, d * .36, d * .5, 14, T(*P[-1]) @ RZ(j * 32 + q * 9), droop=30, lift=80 - q * 24, nu=2, nv=2) for j in range(11)]
@asset("SM_Farm_Weed_A")
def weedA(b): [b.push(T(x, y, 0) @ RZ(a)) and (dandelion(b, R, 11, f), b.pop()) for x, y, a, R, f in ((.27, .20, 0, .22, True), (-.30, .12, 70, .19, True), (.05, -.32, 150, .24, True), (-.22, -.27, 200, .13, False), (.36, -.16, 30, .12, False))]
@asset("SM_Farm_Weed_B")
def weedB(b):
    r = b.r
    for x, y, k in ((-.26, .26, 1), (.31, .06, 1.1), (-.12, -.31, .9), (.24, -.30, .7), (-.37, -.08, .7), (.08, .34, .6)):
        for i in range(8): a = i * 137.5; h = r.uniform(.16, .26) * k; leafy(b, leafcard(h * .7, h, (7, 6, 4)[i % 3], r.uniform(.1, .5), 3, .06), T(x, y, -.004) @ RZ(a) @ T(0, .012, 0) @ RX(-r.uniform(5, 30)), (x, y, -.03))
        if k > .85: h = .27 * k; leafy(b, leafcard(h * .75, h, 11, .1, 3), T(x, y, 0) @ RZ(r.uniform(0, 90)), (x, y, 0))
@asset("SM_Farm_PestCluster")
def pests(b):
    """Caterpillars and snails on a chewed leaf, 60 cm across, big enough to read from 3 m."""
    r = b.r
    for i in range(5): h = r.uniform(.24, .32); L(b, h * .9, h, 1, RZ(i * 72 + 10) @ T(0, -.01, .01), droop=30, lift=66, cup=.2, wave=.06)
    for x, y, a, s in ((.06, -.14, 30, 1.), (-.15, .02, 100, .85), (.11, .13, 200, .95)):
        with b.push(T(x, y, .075 + .02 * s) @ RZ(a) @ S(s)):
            for i in range(9): t = i / 8; z = .030 * abs(math.sin(t * pi * 1.5)) ; q = .021 * (.72 + .5 * math.sin(pi * (.12 + .8 * t))); b.add(stone(q * 1.7, q * 2.1, q * 2, i, 4, 1, .02, 80), "Caterpillar", T(-.085 + t * .17, 0, z - q + .01), b=.35 + .5 * (i % 2)); [b.add(tube([(-.085 + t * .17, s_ * q * .7, z - q * .3), (-.085 + t * .17, s_ * q * .95, z - q * 1.1)], .0035, 5), "Chestnut") for s_ in (-1, 1)]
            for s_ in (-1, 1): b.add(stone(.009, .009, .010, 1, 3, 1, 0, 80), "Interior", T(.099, s_ * .011, .042)); b.add(tube([(.092, s_ * .008, .050), (.104, s_ * .018, .078)], [.0022, .0012], 5), "Chestnut")
    for x, y, a, s in ((-.05, -.20, -70, 1.), (-.12, .17, 140, .85)):
        with b.push(T(x, y, .045) @ RZ(a) @ S(s)):
            b.add(tube([(-.07, 0, .004), (-.03, 0, .012), (.03, 0, .014), (.065, 0, .030), (.078, 0, .046)], [.004, .016, .019, .014, .010], 9, wob=.06), "OakPale", b=.7); P, R = [], []
            for i in range(44): t = i / 43; q = t * 2.5 * 2 * pi; rr = .040 * (1 - t) ** 1.1; P.append((-.012 + rr * math.cos(q), .014 * t - .004, .052 + rr * math.sin(q))); R.append(.024 * (1 - t) ** .8 + .003)
            b.add(tube(P, R, 10), "Shell", b=.6); [b.add(tube([(.076, s_ * .005, .050), (.090, s_ * .014, .078)], [.0025, .0015], 5), "OakPale") or b.add(stone(.008, .008, .008, 1, 2, 1, 0, 80), "Interior", T(.090, s_ * .014, .076)) for s_ in (-1, 1)]


# ------------------------------------------------------------------ hand tools: grip at the origin
def handle(b, z0, z1, r=.016, mat="Oak", bend=.012, n=11):
    z = np.linspace(z0, z1, n); t = (z - z0) / (z1 - z0); b.add(tube([(bend * math.sin(pi * 1.6 * k), bend * .5 * math.sin(pi * 2.3 * k), q) for k, q in zip(t, z)], [r * (1 + .10 * math.sin(k * 9) + .22 * max(0, k - .94) / .06) for k in t], 12), mat, wear=1)
def bladeplate(b, pts, th, m, mat="Iron", edge="Steel"):
    """Flat forged blade from an outline in the XZ plane, thickness along Y, with a bright sharpened lower rim."""
    P = np.array(pts, float); c = P.mean(0); V, F = [], []; n = len(P)
    for y, k in ((-th / 2, .94), (-th / 6, 1), (th / 6, 1), (th / 2, .94)): V += [((p - c) * k + c)[[0, 1]].tolist() for p in P]
    V = [(v[0], (-th / 2, -th / 6, th / 6, th / 2)[i // n], v[1]) for i, v in enumerate(V)]
    for j in range(3): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(3 * n, 4 * n))]; area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)); F = F if area < 0 else [f[::-1] for f in F]; W = np.concatenate([[1. if j < 3 * n else 0] * len(f) for j, f in enumerate(F)]); b.add(Prim(V, F, W=W, angle=30).boxuv(1), mat, m)
@asset("SM_Tool_Hoe")
def hoe(b):
    """1.4 m, head at the bottom, blade towards +X."""
    handle(b, -.90, .47, .0165); b.add(lathe([(.019, -.10), (.022, -.09), (.024, .02), (.020, .03)], 14), "Iron", T(0, 0, -.86)); b.add(tube([(0, 0, -.90), (.012, 0, -.935), (.05, 0, -.945), (.09, 0, -.925)], [.014, .013, .011, .009], 9), "Iron")
    with b.push(T(.085, 0, -.915) @ RZ(90) @ RX(12)): bladeplate(b, [(-.045, .02), (.045, .02), (.075, -.02), (.085, -.135), (-.085, -.135), (-.075, -.02)], .007, np.eye(4)); bladeplate(b, [(-.083, -.128), (.083, -.128), (.086, -.150), (-.086, -.150)], .005, np.eye(4), "Steel")
    b.ground(.35, .8, -1.07)
@asset("SM_Tool_WateringCan")
def can(b):
    """Zinc can, 40 cm long. The pivot is the top handle; the rose points to +X. Water level is a separate piece, see SM_Tool_WateringCan_Water."""
    with b.push(T(-.01, 0, -.285)):
        b.add(lathe([(.098, 0), (.104, .004), (.104, .014), (.100, .018), (.097, .10), (.101, .104), (.101, .112), (.096, .116), (.090, .19), (.094, .194), (.094, .204), (.088, .206), (.084, .200), (.084, .19), (.091, .11), (.094, .02), (.001, .016)], 30, 40), "Zinc"); a = np.linspace(-pi / 2, pi / 2, 13); P = np.array([[(.086 * math.cos(k) * q, .086 * math.sin(k) * q, .204 + .022 * (1 - q * q)) for k in a] for q in np.linspace(1, .001, 5)]); b.add(grid(P, angle=70), "Zinc"); b.add(grid(P - [0, 0, .004], angle=70, flip=True), "Zinc")
        b.add(tube([(.09, 0, .045), (.15, 0, .085), (.21, 0, .165), (.265, 0, .235)], [.024, .018, .0145, .0125], 14), "Zinc"); b.add(tube([(.088, 0, .150), (.150, 0, .158), (.205, 0, .160)], .005, 7), "Zinc")
        with b.push(look((.262, 0, .232), (.62, 0, .55))): b.add(lathe([(.013, 0), (.016, .010), (.040, .052), (.043, .056), (.043, .064), (.036, .072), (.001, .076)], 22, 40), "Copper"); [b.add(lathe([(.0022, 0), (.0018, .0012)], 6), "Interior", RZ(k * 60 / q + q * 13) @ T(.012 * q, 0, .0755 - q * .0012)) for q in (1, 2, 3) for k in range(6 * q) if q * .012 < .036]
        b.add(tube([(.055, 0, .205), (.048, 0, .262), (.02, 0, .285), (-.03, 0, .286), (-.085, 0, .262), (-.128, 0, .205), (-.135, 0, .140), (-.098, 0, .075)], .0085, 10), "Zinc"); b.add(tube([(.025, 0, .2852), (-.028, 0, .2862)], .0125, 12), "Oak")
    b.ground(.08, .6, -.285)
@asset("SM_Tool_WateringCan_Water")
def canwater(b): b.add(lathe([(.0835, -.002), (.0835, 0), (.001, .0005)], 28, cap=False), "Water", T(-.01, 0, -.285 + .185))
@asset("SM_Tool_HandFork")
def fork(b):
    b.add(lathe([(.010, -.075), (.0145, -.07), (.0165, -.045), (.0145, 0), (.0165, .035), (.0135, .058), (.004, .064)], 14, 60), "Oak"); b.add(lathe([(.0135, -.098), (.0135, -.070)], 14), "Brass"); b.add(tube([(0, 0, -.09), (0, 0, -.125), (.008, 0, -.15)], [.007, .006, .008], 9), "Steel")
    for s in (-1, 0, 1): b.add(tube([(.008, 0, -.148), (.012, s * .026, -.160), (.016, s * .030, -.19), (.014, s * .030, -.215), (.004, s * .028, -.24)], [.0065, .006, .0055, .0045, .0015], 8), "Steel")
    b.ground(.07, .7, -.24)
@asset("SM_Tool_PruningSnips")
def snips(b):
    for s in (-1, 1):
        b.add(tube([(0, s * .003, -.045), (0, s * .016, -.02), (0, s * .026, .025), (0, s * .024, .062), (0, s * .014, .082)], [.006, .0075, .0085, .0085, .005], 10), "ClothRed"); b.add(tube([(0, s * .003, -.046), (0, s * .013, -.028)], .0068, 10), "Steel")
        with b.push(T(s * .0022, 0, -.045) @ RZ(90)): bladeplate(b, [(-s * .012, .010), (s * .010, .012), (s * .016, -.02), (s * .009, -.052), (-s * .001, -.074), (-s * .004, -.05)], .0032, RY(s * -7), "Steel")
    b.add(lathe([(.009, -.006), (.009, .006), (.005, .008)], 12), "Brass", T(0, 0, -.045) @ RY(90)); b.add(tube([(.0, -.012 + .024 * t, -.008 + .004 * math.sin(t * 50)) for t in np.linspace(0, 1, 30)], .0016, 5), "Brass")
@asset("SM_Tool_Scythe")
def scythe(b):
    """1.5 m snath with two grips. The blade sweeps to the left (+Y) and faces +X."""
    z = np.linspace(-.92, .60, 15); b.add(tube([(.05 * math.sin((q + .9) * 2.1), 0, q) for q in z], [.017 + .002 * math.sin(q * 11) for q in z], 12), "Oak"); b.add(tube([(.05 * math.sin(.9 * 2.1), 0, 0), (.11, 0, .012), (.135, 0, .06)], [.012, .013, .014], 10), "Oak"); x = .05 * math.sin(1.45 * 2.1); b.add(tube([(x, 0, .55), (x - .06, 0, .56), (x - .08, 0, .61)], [.012, .013, .014], 10), "Oak")
    for q in (-.90, -.86): b.add(lathe([(.0205, -.008), (.0215, 0), (.0205, .008)], 14), "Iron", T(.05 * math.sin((q + .9) * 2.1), 0, q))
    t = np.linspace(0, 1, 19); mid = np.array([(.03 + .30 * math.sin(k * 1.25) ** 2 * .55, .02 + .74 * k, -.945 + .02 * k) for k in t]); w = .066 * (1 - t ** 2.6) + .003; V = []
    for k in range(19): c = mid[k]; o = np.array([-1, .28 * t[k], 0]); o /= np.linalg.norm(o); V.append([c + o * w[k] * -.5, c + o * w[k] * .30 + [0, 0, .004], c + o * w[k] * .5 + [0, 0, .011], c + o * w[k] * .5 + [0, 0, .001], c + o * w[k] * .3 - [0, 0, .001], c + o * w[k] * -.5 - [0, 0, .0006]])
    p = grid(np.array(V).transpose(0, 1, 2), closed_u=True, angle=30, flip=True); b.add(p, "Steel"); b.ground(.2, .3, -.96)


# ------------------------------------------------------------------ compost and yard pieces
def compostbin(b, full):
    """3 x 3 m slatted bin, open on +X with a low board, 1.25 m high."""
    r = b.r
    for x in (-1.42, 0, 1.42):
        for y in (-1.42, 1.42): post(b, x, y, 1.36, .12)
    post(b, -1.42, 0, 1.36, .12)
    for i in range(6):
        z = .06 + i * .20
        for y in (-1.36, 1.36): plank(b, 2.98, .032, .145, r.choice(["Chestnut", "WoodGrey", "Chestnut"]), T(0, y, z + r.uniform(-.01, .01)) @ RY(r.uniform(-.5, .5)), .012)
        plank(b, .032, 2.70, .145, r.choice(["Chestnut", "WoodGrey"]), T(-1.36, 0, z + r.uniform(-.01, .01)), .012)
        if i < 2: plank(b, .032, 2.70, .145, "Chestnut", T(1.36, 0, z), .010)
    n = 44; g = np.linspace(-1, 1, n); P = np.array([[(x * 1.33, y * 1.33, 0) for x in g] for y in g]).reshape(-1, 3); q = np.hypot(P[:, 0] + .25, P[:, 1]); P[:, 2] = (np.clip(1.02 - .26 * np.clip(P[:, 0] + .9, 0, 9) ** 1.35 - .10 * np.abs(P[:, 1]) ** 2, .16, 2) if full else .05) + (fbm(P, 2.2, 3) - .5) * (.24 if full else .05); hz = P[:, 2].reshape(n, n); b.add(grid(P.reshape(n, n, 3), angle=75), "Compost", b=.5)
    H = lambda x, y: hz[int((y / 1.33 + 1) / 2 * (n - 1)), int((x / 1.33 + 1) / 2 * (n - 1))]
    for i in range(260 if full else 45):
        x, y = r.uniform(-1.25, 1.25), r.uniform(-1.25, 1.25); z = H(x, y); k = r.random(); M = T(x, y, z + .01) @ RZ(r.uniform(0, 360)); s = r.uniform(.10, .22)
        if k < .34: L(b, s * .8, s, r.choice([1, 4, 9, 12]), M, r.choice(["Crops", "CropsYoung", "Crops"]), droop=r.uniform(-20, 50), lift=r.uniform(65, 95), cup=.4, wave=.1, nu=3, nv=3)
        elif k < .56: b.add(tube([(0, 0, 0), (r.uniform(.05, .10), .01, .015), (r.uniform(.14, .26), r.uniform(-.04, .04), 0)], .0045, 5), "Straw", M)
        elif k < .74: b.add(rock(r.uniform(.03, .07), i, 3, (1, .8, .7), 45), "Compost", M)
        elif k < .82: q = r.uniform(.022, .038); b.add(stone(q * 2, q * 2, q * 1.7, i, 4, 1, .05, 80), r.choice(["Tomato", "Pumpkin", "Lemon"]), M @ T(0, 0, -.01), dirt=.5)
        elif k < .90: b.add(tube([(.05 * math.cos(t), .05 * math.sin(t), .01 + .02 * math.sin(t * 2)) for t in np.linspace(0, 3.6, 9)], [.004, .009, .011, .012, .012, .012, .011, .009, .004], 6), "Carrot", M @ RX(r.uniform(-20, 20)), dirt=.4)
        else: b.add(cupshell(.026), "Ceramic", M @ RX(r.uniform(90, 180)))
    b.ground(.35, .7)
def cupshell(R): a = np.linspace(.15, 1.75, 6); return lathe([(R * math.sin(t), R * 1.2 * (1 - math.cos(t))) for t in a] + [(R * .94 * math.sin(t), R * 1.2 * (1 - math.cos(t) * .94)) for t in a[::-1]], 10, 60, cap=False)
@asset("SM_Farm_CompostBin_Empty")
def cbe(b): compostbin(b, False)
@asset("SM_Farm_CompostBin_Full")
def cbf(b): compostbin(b, True)
def sack(b, w, d, h, mat="Burlap", seed=1):
    """Filled sack, tied at the neck."""
    n, m = 26, 22; P = []
    for j in range(m):
        t = j / (m - 1); z = h * t; k = (.80 + .22 * math.sin(pi * min(1, t * 1.25 + .1))) if t < .74 else np.interp(t, [.74, .84, .88, 1], [.86, .30, .22, .46]); q = min(1, .55 + t * 9) if t < .06 else 1; row = []
        for i in range(n): a = 2 * pi * i / n; e = 1 + (fbm(np.array([[math.cos(a) * 1.5 + seed, math.sin(a) * 1.5, t * 3]]), 1.5, seed)[0] - .5) * .22 + .09 * math.sin(a * 9) * max(0, t - .55) * 2; ex = .62 if t < .7 else 1; c, s = math.cos(a), math.sin(a); row.append((w / 2 * k * q * e * np.sign(c) * abs(c) ** ex, d / 2 * k * q * e * np.sign(s) * abs(s) ** ex, z))
        P.append(row)
    b.add(grid(np.array(P), closed_u=True, angle=80), mat); b.add(lathe([(w * .2, 0), (.001, .01)], 12, cap=False), mat, T(0, 0, h * .97)); [b.add(tube([(w * .125 * math.cos(a), d * .125 * math.sin(a), h * (.86 + .012 * k)) for a in np.linspace(0, 2 * pi, 15)], .006, 6, False), "Rope") for k in range(3)]; b.add(tube([(w * .12, 0, h * .87), (w * .22, .01, h * .84), (w * .26, .02, h * .74)], .005, 6), "Rope")
@asset("SM_Farm_CompostSack")
def csack(b):
    sack(b, .30, .22, .40); P = np.array([[(x, -.117 - .006 * math.cos(x * 12), z) for x in np.linspace(-.07, .07, 5)] for z in np.linspace(.10, .24, 5)]); b.add(grid(P, angle=80), "ClothGreen"); L(b, .085, .11, 9, T(0, -.128, .115), "CropsYoung", droop=0, lift=0, cup=0); b.ground(.10, .8)
@asset("SM_Farm_HarvestBasket")
def basket(b):
    """50 cm oval willow basket, open and empty."""
    r = b.r; W, D, H = .25, .18, .20; n = 30; f = lambda t: .80 + .20 * t ** .8
    for i in range(n): a = 2 * pi * i / n; b.add(tube([(W * f(t) * math.cos(a), D * f(t) * math.sin(a), H * t) for t in np.linspace(0, 1, 5)], .0048, 6), "Wicker")
    for j in range(15):
        t = (j + .5) / 15; s = j % 2; P = [(W * (f(t) + (.022 if (i + s) % 2 else -.022)) * math.cos(2 * pi * i / n), D * (f(t) + (.03 if (i + s) % 2 else -.03)) * math.sin(2 * pi * i / n), H * t) for i in range(n + 1)]; b.add(tube(P, .0075, 6, False), "Wicker", b=r.random())
    for k in range(2): b.add(tube([(W * 1.02 * math.cos(a), D * 1.02 * math.sin(a), H + .004 + .007 * math.sin(a * 16 + k * pi)) for a in np.linspace(0, 2 * pi, 97)], .009, 7, False), "Wicker", b=.3 + .5 * k)
    b.add(lathe([(.79, 0), (.79, .02), (.001, .02)], 30), "Wicker", S(W, D, 1), dirt=.4)
    for k in range(3): b.add(tube([((W * 1.02) * math.cos(a) , .010 * math.sin(a * 14 + k * 2.1), H - .02 + .23 * math.sin(a) + .010 * math.cos(a * 14 + k * 2.1)) for a in np.linspace(0, pi, 60)], .0075, 6), "Wicker", b=.2 + .3 * k)
@asset("SM_Farm_Crate_Harvest")
def crate(b):
    """80 x 60 x 40 cm slatted harvest crate, open top."""
    for x in (-.37, .37):
        for y in (-.27, .27): plank(b, .045, .045, .39, "Oak", T(x, y, .005), .001)
    for i in range(3):
        z = .035 + i * .125
        for y in (-.29, .29): plank(b, .80, .018, .105, "Oak", T(0, y, z), .003); [nail(b, T(x, y * 1.032, z + .05) @ RX(90 if y < 0 else -90), .005) for x in (-.37, .37)]
        for x in (-.391, .391): i < 2 and plank(b, .018, .56, .105, "Oak", T(x, 0, z), .003)
    for s in (-1, 1): plank(b, .018, .56, .045, "Oak", T(s * .391, 0, .35), .002)
    for i in range(5): plank(b, .78, .105, .014, "OakPale", T(0, -.224 + i * .112, .02), .002)
    b.ground(.12, .5)
@asset("SM_Farm_Sprinkler")
def sprinkler(b):
    for k in range(3): b.add(tube([(0, 0, .20), (.06, 0, .17), (.17, 0, .02), (.19, 0, .0)], [.010, .010, .009, .010], 9), "Iron", RZ(k * 120)); b.add(stone(.06, .045, .012, k, 3, .4, .02), "Iron", RZ(k * 120) @ T(.20, 0, 0))
    b.add(lathe([(.018, .15), (.020, .17), (.016, .20), (.014, .46), (.020, .465), (.022, .49), (.018, .50), (.018, .52), (.012, .53)], 16, 35), "Copper"); b.add(tube([(0, 0, .19), (-.06, .02, .13), (-.14, .03, .03), (-.24, .03, .018)], .011, 9), "ClothGreen"); b.add(lathe([(.014, 0), (.017, .004), (.017, .03), (.014, .034)], 12), "Brass", T(-.24, .03, .018) @ RY(-90))
    for s in (-1, 1): b.add(tube([(0, 0, .535), (s * .07, 0, .545), (s * .13, s * .012, .575)], [.009, .008, .007], 9), "Brass"); b.add(lathe([(.009, 0), (.011, .006), (.006, .022)], 10), "Brass", look((s * .13, s * .012, .572), (s * .7, s * .5, .6)))
    b.add(lathe([(.016, .52), (.020, .53), (.020, .555), (.010, .575), (.006, .59), (.001, .60)], 14, 35), "Brass"); b.ground(.12, .5)
@asset("SM_Farm_StandpipeTap")
def standpipe(b):
    """90 cm yard tap with a stone catch basin, spout towards +X."""
    plank(b, .11, .11, .86, "Chestnut", T(-.09, 0, 0), .004, .014); b.add(tube([(0, 0, 0), (0, 0, .80), (.012, 0, .83), (.04, 0, .84)], .016, 10), "Copper"); [b.add(lathe([(.020, -.012), (.022, 0), (.020, .012)], 12), "Iron", T(0, 0, z)) for z in (.2, .62)]
    b.add(lathe([(.017, 0), (.026, .006), (.026, .035), (.019, .045), (.019, .07), (.017, .075)], 14, 35), "Brass", T(.03, 0, .84) @ RY(90)); b.add(tube([(.10, 0, .84), (.135, 0, .838), (.150, 0, .815), (.150, 0, .775)], [.013, .014, .014, .016], 11), "Brass"); b.add(lathe([(.007, 0), (.007, .045)], 8), "Brass", T(.068, 0, .86)); [b.add(tube([(.068, 0, .905), (.068 + .035 * math.cos(a), .035 * math.sin(a), .905)], .005, 6), "Iron") for a in (0, pi / 2, pi, 3 * pi / 2)]; b.add(tube([(.068 + .037 * math.cos(a), .037 * math.sin(a), .905) for a in np.linspace(0, 2 * pi, 17)], .006, 7, False), "ClothRed")
    for i in range(12): a = i * 30; b.add(stone(.10, .135, .14, i, 4, .25, .07), "FieldStone", T(.15, 0, 0) @ RZ(a) @ T(.24, 0, -.02))
    b.add(lathe([(.20, .06), (.001, .055)], 20, cap=False), "Water", T(.15, 0, 0)); b.ground(.2, .7)
@asset("SM_Farm_Scarecrow")
def scarecrow(b):
    r = b.r; post(b, 0, 0, 1.62, .07, "WoodGrey"); b.add(tube([(0, -.68, 1.34), (0, 0, 1.37), (0, .68, 1.33)], [.022, .026, .022], 9, wob=.1), "WoodGrey")
    def cloth(rows, mat, n=30, seed=2, rag=.05):
        P = [[(cx + a_ * math.cos(2 * pi * i / n) * (1 + .10 * math.sin(i * 1.9 + z * 7)), cy + b_ * math.sin(2 * pi * i / n) * (1 + .08 * math.sin(i * 2.7 + z * 5)), z - (rag * r.random() if j == 0 else 0)) for i in range(n)] for j, (cx, cy, a_, b_, z) in enumerate(rows)]; g = grid(np.array(P), closed_u=True, angle=80); b.add(g, mat); b.add(grid(np.array(P) * [.97, .97, 1], closed_u=True, angle=80, flip=True), mat)
    def fold(P, k=.012): a = np.arctan2(P[..., 1], P[..., 0]); z = P[..., 2]; g = 1 + k / .15 * (np.sin(a * 5 + z * 9 + 2 * np.sin(z * 6)) + .6 * np.sin(a * 9 - z * 14)); return P * np.stack([g, g, np.ones_like(g)], -1)
    rows = [(.012, 0, .175, .25, .66), (.012, 0, .165, .235, .76), (.008, 0, .135, .185, .86), (.004, 0, .118, .165, .905), (.006, 0, .150, .205, .97), (.004, 0, .150, .215, 1.10), (0, 0, .135, .215, 1.24), (0, 0, .110, .215, 1.355), (0, 0, .075, .13, 1.42), (0, 0, .055, .07, 1.455)]; n = 48
    P = fold(np.array([[(cx + a_ * math.cos(2 * pi * i / n), cy + b_ * math.sin(2 * pi * i / n), z - (.05 * r.random() if j == 0 else 0)) for i in range(n)] for j, (cx, cy, a_, b_, z) in enumerate(rows)])); b.add(grid(P, closed_u=True, angle=85), "ClothCheck"); b.add(grid(P * [.97, .97, 1], closed_u=True, angle=85, flip=True), "ClothCheck")
    for s in (-1, 1):                                                   # trousers stuffed with straw, one leg shorter
        zs = np.linspace(.20 if s > 0 else .27, .82, 9); P = fold(np.array([[(.010 + (.082 + .018 * math.sin(z * 11)) * math.cos(q), s * (.085 - .02 * (z - .5)) + (.080 + .016 * math.sin(z * 11)) * math.sin(q), z - (.035 * r.random() if j == 0 else 0)) for q in np.linspace(0, 2 * pi, 30, endpoint=False)] for j, z in enumerate(zs)]) - [0, s * .085, 0], .010) + [0, s * .085, 0]; b.add(grid(P, closed_u=True, angle=85), "Denim"); b.add(grid((P - [0, s * .085, 0]) * [.95, .95, 1] + [0, s * .085, 0], closed_u=True, angle=85, flip=True), "Denim")
        b.add(box(.012, .095, .10, .004), "ClothRed", T(.098, s * .085, .47) @ RX(8 * s)); [b.add(tube([(0, 0, 0), (0, .01, -l * .6), (0, .03, -l)], [.004, .0035, .002], 4), "Straw", T(.045 * math.cos(q), s * .085 + .045 * math.sin(q), zs[0] + .05) @ RZ(math.degrees(q))) for q, l in [(r.uniform(0, 6.28), r.uniform(.11, .19)) for _ in range(26)]]
    b.add(tube([(.012 + .126 * math.cos(q), .173 * math.sin(q), .905 + .006 * math.sin(3 * q)) for q in np.linspace(0, 2 * pi, 40)], .010, 7), "Rope"); [b.add(tube([(.135, .02, .905), (.150, .02 + k * .03, .86), (.140, .02 + k * .05, .79)], .008, 6), "Rope") for k in (-1, 1)]
    b.add(tube([(.070 * math.cos(q), .078 * math.sin(q), 1.462) for q in np.linspace(0, 2 * pi, 26)], .010, 7), "Rope"); [b.add(tube([(0, 0, 0), (.03, 0, .01 - l * .3), (.05, 0, -l)], [.004, .0035, .002], 4), "Straw", T(.05 * math.cos(q), .07 * math.sin(q), 1.455) @ RZ(math.degrees(q))) for q, l in [(r.uniform(0, 6.28), r.uniform(.04, .09)) for _ in range(28)]]
    for s in (-1, 1):
        rows = [(.60, .095), (.42, .085), (.24, .090), (.12, .11)]; P = np.array([[(q * math.cos(a) * (1 + .1 * math.sin(a * 5 + y * 20)), s * (y + (.05 * r.random() if j == 0 else 0)), 1.345 + q * math.sin(a) * 1.1 - .03 * math.sin(y * 5)) for a in np.linspace(0, 2 * pi, 18, endpoint=False)] for j, (y, q) in enumerate(rows)]); b.add(grid(P, closed_u=True, angle=80, flip=s < 0), "ClothCheck"); b.add(grid(P * [.96, 1, 1], closed_u=True, angle=80, flip=s > 0), "ClothCheck")
        for i in range(26): a, l = r.uniform(0, 360), r.uniform(.10, .20); b.add(tube([(0, 0, 0), (0, .02, l * .6), (0, .05 * r.random(), l)], [.004, .0035, .002], 4), "Straw", T(0, s * .60, 1.34) @ RX(-90 * s) @ RZ(a) @ RX(r.uniform(5, 32)))
    pass
    with b.push(T(0, 0, 1.43)): sack(b, .24, .25, .34, seed=4, mat='SackFace')
    for s in (-1, 1): b.add(lathe([(.020, 0), (.021, .005), (.014, .008), (.001, .006)], 16), "Interior" if s > 0 else "PaintGreen", T(.114, s * .047, 1.60) @ RY(90)); [b.add(tube([(.125, s * .047 - .010 * c, 1.60 - .010 * d_), (.125, s * .047 + .010 * c, 1.60 + .010 * d_)], .0022, 4), "Rope") for c, d_ in ((1, 1), (1, -1))]; b.add(tube([(.122, 0, 1.532), (.120, s * .03, 1.536), (.112, s * .058, 1.556)], .0035, 5), "Interior"); [b.add(tube([(.123 - .004 * k, s * (.012 + .018 * k), 1.520 + .003 * k * k), (.123 - .004 * k, s * (.012 + .018 * k), 1.547 + .003 * k * k)], .0026, 4), "Interior") for k in range(3)]
    b.add(grid(np.array([[(.118 + .012 * (1 - abs(q)) * (1 - t), q * .014 * (1 - t), 1.585 - .030 * t) for q in (-1, 0, 1)] for t in (0, 1)]), angle=60, flip=True), "Pumpkin"); b.add(stone(.030, .024, .030, 3, 5, 1, .05, 85), "Pumpkin", T(.122, 0, 1.556))
    b.add(lathe([(.001, 0), (.25, -.012), (.262, 0), (.25, .008), (.135, .020), (.125, .055), (.110, .13), (.085, .16), (.03, .17), (.001, .165)], 30, 50, cap=False).warp(lambda V: V + np.stack([0 * V[:, 0], 0 * V[:, 0], .10 * V[:, 0] ** 2 - .35 * V[:, 1] ** 2 + (fbm(V * 5, 1, 3) - .5) * .02], 1), 50), "Straw", T(0, 0, 1.69) @ RY(-7)); b.add(lathe([(.133, .024), (.137, .03), (.130, .055), (.126, .055)], 28, cap=False), "ClothRed", T(0, 0, 1.69) @ RY(-7)); b.ground(.2, .6)
@asset("SM_Farm_CropStake")
def stake(b): plank(b, .024, .022, 1.33, "Chestnut", T(.07, 0, -.13), .006, .005, 7); [b.add(tube([(.07 + .017 * math.cos(a), .017 * math.sin(a), z + .004 * math.sin(a)) for a in np.linspace(0, 2 * pi, 11)], .0035, 5, False), "Rope") for z in (.42, .80, 1.08)]


# ------------------------------------------------------------------ the six crops
def seedling(b, h=.10, cell=9, s=1.):
    b.add(tube([(0, 0, -.01), (.004, 0, h * .5), (0, 0, h * .8)], [.004 * s, .0032 * s, .0025 * s], 6), "Stem", b=.8)
    for k in range(2): L(b, .028 * s, .045 * s, 9, T(0, 0, h * .62) @ RZ(k * 180 + 20), "CropsYoung", lift=55, droop=30, nu=2, nv=3)
    for k in range(3): L(b, .055 * s, .075 * s, cell, T(0, 0, h * .78) @ RZ(k * 120 + 70), "CropsYoung", lift=28 + 12 * k, droop=40, nu=2, nv=4)
def tomato(b, m, d=.075, mat="Tomato", calyx=True, dirt=0):
    n = 24; P = np.array([[(d / 2 * math.sin(t) ** .92 * (1 + .035 * math.cos(6 * a) * math.sin(t * .5 + 1.2) ** 2) * math.cos(a), d / 2 * math.sin(t) ** .92 * (1 + .035 * math.cos(6 * a) * math.sin(t * .5 + 1.2) ** 2) * math.sin(a), d * .43 * (1 - math.cos(t)) - d * .06 * math.exp(-((pi - t) / .35) ** 2)) for a in np.arange(n) * 2 * pi / n] for t in np.linspace(.02, pi - .02, 13)])
    with b.push(m):
        b.add(grid(P, closed_u=True, angle=85), mat, dirt=dirt)
        if calyx: [L(b, d * .20, d * .46, 9, T(0, 0, d * .80) @ RZ(k * 72 + 9), lift=72, droop=46, nu=2, nv=3) for k in range(5)]; b.add(tube([(0, 0, d * .79), (.002, 0, d * .92), (.007, 0, d * 1.02)], [d * .04, d * .032, d * .04], 7), "Stem")
def tomplant(b, H, nleaf, lw, fruit=0, green=0, flowers=0):
    r = b.r; z = np.linspace(0, H, 9); P = [(.018 * math.sin(k * 5), .018 * math.cos(k * 4) - .018, k) for k in z]; b.add(tube(P, np.linspace(.011, .005, 9) * min(1, H), 9), "Stem", b=.5); at = lambda t: np.array([np.interp(t * H, z, [p[i] for p in P]) for i in range(3)])
    for i in range(nleaf): t = .10 + .90 * i / (nleaf - 1); h = lw * (1.05 - .55 * abs(t - .35) ** 1.2 * 1.4) * r.uniform(.88, 1.1); L(b, h * .82, h, 0, T(*at(t)) @ RZ(i * 137.5 + r.uniform(-15, 15)), lift=42 + 26 * (1 - t) - 26 * max(0, t - .8) * 4, droop=60, cup=.2, wave=.03, nv=7)
    for i in range(fruit):
        t = .24 + .56 * i / max(1, fruit - 1); a = i * 137.5 + 40; p = at(t); d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); Q = [p, p + d * .06 + [0, 0, .015], p + d * .11 - [0, 0, .02], p + d * .125 - [0, 0, .10]]; b.add(tube(Q, [.0045, .004, .0035, .003], 6), "Stem")
        for k in range(3 if i % 2 else 2): s = r.uniform(.060, .078); g = k == 2 or i >= fruit - green; q = Q[2] + (Q[3] - Q[2]) * (.35 * k + .1) + np.array([d[1], -d[0], 0]) * (.034 if k % 2 else -.034) + d * .012 * k; tomato(b, T(*q) @ T(0, 0, -s * .86) @ RZ(r.uniform(0, 99)), s * (.8 if g else 1), "TomatoGreen" if g else "Tomato")
    for i in range(flowers): t = .5 + .45 * i / flowers; p = at(t); a = i * 137.5 + 90; M = T(*p) @ RZ(a); b.add(tube([(0, 0, 0), (0, -.05, .02), (0, -.09, .005)], .0025, 5), "Stem", M); [L(b, .032, .032, 14, M @ T(-.012 + .02 * k, -.085 - .01 * k, .004 - .014 * k), lift=30 + 40 * k, droop=0, nu=2, nv=2) for k in range(3)]
@asset("SM_Farm_Tomato_Stage01")
def tom1(b): seedling(b, .12, 0, 1.3)
@asset("SM_Farm_Tomato_Stage02")
def tom2(b): tomplant(b, .42, 16, .30)
@asset("SM_Farm_Tomato_Stage03")
def tom3(b): tomplant(b, .88, 34, .38, 4, 4, 5)
@asset("SM_Farm_Tomato_Stage04")
def tom4(b): tomplant(b, 1.12, 40, .39, 8, 1, 3)
@asset("SM_Farm_Tomato_Harvest")
def tomh(b): tomato(b, np.eye(4), .078)


def wrapleaf(b, R, a, half, t0, t1, off, flare, m, mat="Crops", cell=1, n=9, sq=.92, v=None):
    """A cabbage leaf wrapped on the head: half width in degrees, t0..t1 latitude from the base, rim lifting off by flare."""
    p = leaf(1, 1, cell, nu=n, nv=n); V = []
    for j in range(n + 1):
        t = j / n
        for i in range(n + 1): s = i / n * 2 - 1; la = math.radians(t0 + (t1 - t0) * t); lo = math.radians(a + s * half); e = max(abs(s), t) ** 4; q = R + off + flare * e + .006 * math.sin(s * 9 + t * 7 + a) * e; V.append((q * math.cos(la) * math.sin(lo), -q * math.cos(la) * math.cos(lo), q * sq * (math.sin(la) + 1)))
    p.V = np.array(V); p.N = p.normals(180); b.add(p, mat, m, b=v)
def head(b, R, m, outer=True):
    with b.push(m):
        b.add(stone(R * 1.94, R * 1.94, R * 1.80, 3, 7, 1, .02, 85), "LeafCabbage", T(0, 0, .004), b=.8, wear=0)
        for i in range(9): wrapleaf(b, R, i * 137.5, 74, -62, 98 - 5 * (i % 3), .002 + .0025 * (9 - i), .006, np.eye(4), v=.55 + .4 * (i % 2))
@asset("SM_Farm_Cabbage_Stage01")
def cab1(b): seedling(b, .09, 1, 1.2)
def rosette(b, n, R, cell=1, lift=(28, 74), droop=(20, 52), w=.95, wave=.05, mat="Crops", z=.0, cup=.35, r0=.012):
    for i in range(n): t = i / max(1, n - 1); h = R * (1.0 - .45 * t) * b.r.uniform(.92, 1.08); L(b, h * w, h, cell, T(0, 0, z + .02 * t) @ RZ(i * 137.5 + b.r.uniform(-9, 9)) @ T(0, -r0 * (1 - t), 0), mat, lift=lift[1] + (lift[0] - lift[1]) * t, droop=droop[1] + (droop[0] - droop[1]) * t, cup=cup, wave=wave, nu=6, nv=8)
@asset("SM_Farm_Cabbage_Stage02")
def cab2(b): rosette(b, 10, .22, w=1.0)
@asset("SM_Farm_Cabbage_Stage03")
def cab3(b): rosette(b, 17, .33, lift=(8, 76), droop=(-34, 34), w=1.05); head(b, .055, T(0, 0, .02))
@asset("SM_Farm_Cabbage_Stage04")
def cab4(b): rosette(b, 18, .38, lift=(30, 80), droop=(-34, 28), w=1.08, cup=.4, wave=.06); head(b, .118, T(0, 0, .015))
@asset("SM_Farm_Cabbage_Harvest")
def cabh(b): head(b, .108, np.eye(4)); [wrapleaf(b, .108, a, 58, -66, 34, .012, .030, np.eye(4), v=.3) for a in (20, 145, 262)]; b.add(lathe([(.022, -.004), (.024, .012), (.03, .03)], 12), "OakPale")


def carrotroot(b, m, l=.16, d=.034, dirt=.2):
    t = np.linspace(0, 1, 15); q = d / 2 * np.concatenate([[.45, .82, .98], (1 - t[3:] ** 1.7) * .97 + .03]); q[-1] = .0008; P = [(.006 * math.sin(k * 5), .004 * math.sin(k * 7), -l * k) for k in t]; b.add(tube(P, [v * (1 + .035 * math.sin(i * 3.1)) for i, v in enumerate(q)], 14, angle=80), "Carrot", m, dirt=dirt)
def carrottop(b, m, h, n, spread=1.):
    with b.push(m): [L(b, h * .62, h * b.r.uniform(.8, 1.12), 2, RZ(i * 137.5) @ T(0, -.004, 0), 'CropsYoung' if i % 4 == 0 else 'Crops', lift=(4 + 40 * ((i * .618) % 1)) * spread, droop=30 + 42 * ((i * .618) % 1), cup=.12, v=b.r.random(), nv=6) for i in range(round(n * 1.9))]
def rows(b, n, sp, j=.02): return [((i - (n - 1) / 2) * sp + b.r.uniform(-j, j), (k - (n - 1) / 2) * sp + b.r.uniform(-j, j)) for i in range(n) for k in range(n)]
@asset("SM_Farm_Carrot_Stage01")
def car1(b): [carrottop(b, T(x, y, 0), .07, 4) for x, y in rows(b, 3, .21)]
@asset("SM_Farm_Carrot_Stage02")
def car2(b): [(carrotroot(b, T(x, y, .004), .08, .014, .3), carrottop(b, T(x, y, 0), .14, 6)) for x, y in rows(b, 3, .24)]
@asset("SM_Farm_Carrot_Stage03")
def car3(b): [(carrotroot(b, T(x, y, .012), .12, .028, .2), carrottop(b, T(x, y, .008), .22, 8)) for x, y in rows(b, 3, .25)]
@asset("SM_Farm_Carrot_Stage04")
def car4(b): [(carrotroot(b, T(x, y, .035) @ RX(b.r.uniform(-8, 8)), .15, .042, .1), carrottop(b, T(x, y, .030), .29, 10)) for x, y in rows(b, 3, .26)]
@asset("SM_Farm_Carrot_Harvest")
def carh(b):
    with b.push(T(.0, 0, .018) @ RZ(180) @ RY(90)): carrotroot(b, np.eye(4), .17, .040, .12)
    for i in range(6): b.add(tube([(.004, 0, .018), (-.03, .006 * (i - 2.5), .020 + .003 * (i % 3)), (-.06, .012 * (i - 2.5), .022 + .005 * (i % 3))], [.0032, .0026, .002], 6), "Stem")
    for i in range(9): L(b, .055, .15, 2, T(-.030 if i % 2 else -.012, .006 * (i - 4) * .6, .021) @ RZ(-90) @ RZ(b.r.uniform(-24, 24)), lift=78 + b.r.uniform(-14, 8), droop=18, cup=.3)


def cornplant(b, m, H, n, ear=0, tassel=False, lw=.072, ll=.62, ripe=False):
    r = b.r
    with b.push(m):
        z = np.linspace(-.01, H, 10); b.add(tube([(.012 * math.sin(k * 3), .012 * math.sin(k * 2.2 + 1), k) for k in z], np.linspace(.017, .008, 10) * min(1, .4 + H * .5), 10), "Stem", b=.6)
        for i in range(n): t = .06 + .86 * i / max(1, n - 1); h = ll * (.72 + .5 * math.sin(pi * (.15 + .75 * t))) * r.uniform(.9, 1.1); b.add(lathe([(.019, 0), (.0205, .01), (.0175, .10)], 9, cap=False), "Stem", T(.012 * math.sin(t * H * 3), .012 * math.sin(t * H * 2.2 + 1), t * H - .05) @ S(min(1, .4 + H * .5), None, min(1, H))) if H > .6 else None; L(b, lw * (.8 + .4 * math.sin(pi * t)), h, 3, T(0, 0, t * H) @ RZ(i * 180 + r.uniform(-28, 28)), lift=26 - 8 * t, droop=112 - 40 * t, cup=.55, wave=.12, nu=4, nv=10)
        for i in range(ear):
            with b.push(T(0, 0, H * (.44 + .13 * i)) @ RZ(i * 180 + 60) @ RX(24) @ T(0, -.026, 0)): (cob(b, .20, .054, False, True, KLOW) if ripe else cob(b, .19, .050, True))
        if tassel:
            for k in range(11):
                q = 0 if k == 0 else .5 + .5 * (k % 3) / 2; l = .20 if k == 0 else .15 + .02 * (k % 3); P = [(0, -.13 * q * t ** 1.3, l * (t - .55 * q * t ** 2.4)) for t in np.linspace(0, 1, 7)]; b.add(tube(P, [.0022, .0035, .0045, .0045, .004, .003, .001], 6, angle=80, wob=.3), "TasselGold", T(0, 0, H - .03 + .012 * (k % 4)) @ RZ(k * 137.5), b=r.random())
def cob(b, l, d, wrapped, peeled=False, kern=None):
    """Corn ear along +Z."""
    q = lambda t: d / 2 * math.sin(pi * (.16 + .80 * t)) ** .55
    if not wrapped:
        b.add(lathe([(q(t) * .86, l * t) for t in np.linspace(0, 1, 9)], 14, 80), "CornKernel", b=.2); nr = 24
        for j in range(nr):
            t = (j + .5) / nr; R_ = q(t) * .93; m = 14; kn = kern or KERN; s = l / nr
            for i in range(m if t > .30 or not kern else 0): b.add(kn, "CornKernel", RZ((i + .0 * (j % 2)) * 360 / m) @ T(R_, 0, l * t) @ S(R_ * .30, 2 * pi * R_ / m * .54, s * .56), b=b.r.uniform(.35, .75))
    if wrapped or peeled:
        for i in range(7 if wrapped else 6):
            if wrapped: p = leaf(1, 1, 3, nu=6, nv=8); V = [((q(j / 8 * .98) * 1.04 + .0012 * (7 - i)) * math.sin((k / 6 * 2 - 1) * 1.15), -(q(j / 8 * .98) * 1.04 + .0012 * (7 - i)) * math.cos((k / 6 * 2 - 1) * 1.15), l * 1.06 * j / 8 - .004) for j in range(9) for k in range(7)]; p.V = np.array(V); p.N = p.normals(180); b.add(p, "CropsYoung" if i % 2 else "Crops", RZ(i * 137.5), b=.5 + .06 * i)
            else: p = leaf(1, 1, 3, nu=6, nv=8); fl = .004 + .010 * (i % 3); V = [((q(j / 8 * .60) * 1.06 + fl * (j / 8) ** 3) * math.sin((k / 6 * 2 - 1) * (1.0 - .45 * j / 8)), -(q(j / 8 * .60) * 1.06 + fl * 2.2 * (j / 8) ** 3) * math.cos((k / 6 * 2 - 1) * (1.0 - .45 * j / 8)), l * (.62 + .10 * (i % 2)) * j / 8 - .006) for j in range(9) for k in range(7)]; p.V = np.array(V); p.N = p.normals(180); b.add(p, "CropsYoung" if i % 2 else "Crops", RZ(i * 60), b=.5 + .06 * i)
        for i in range(16 if wrapped else 8): a = i * 137.5; b.add(tube([(0, 0, l * .97), (.006 * math.cos(a), .006 * math.sin(a), l * 1.06), (.022 * math.cos(a), .022 * math.sin(a), l * 1.10), (.034 * math.cos(a), .034 * math.sin(a), l * (1.02 + .06 * b.r.random()))], [.0022, .002, .0018, .001], 4), "Silk")
    b.add(lathe([(d * .20, -.03), (d * .22, -.01), (d * .34, .008)], 10), "Stem")
KERN = stone(2, 2, 2, 1, 2, .62, .02, 80).warp(lambda V: V - [0, 0, 1]); KLOW = stone(2, 2, 2, 1, 1, .9, .0, 90).warp(lambda V: V - [0, 0, 1], 95)
@asset("SM_Farm_Corn_Stage01")
def corn1(b): [cornplant(b, T(x, y, 0) @ RZ(b.r.uniform(0, 180)), .05, 4, lw=.024, ll=.13) for x, y in rows(b, 2, .40)]
@asset("SM_Farm_Corn_Stage02")
def corn2(b): [cornplant(b, T(x, y, 0) @ RZ(b.r.uniform(0, 180)), .20, 7, lw=.042, ll=.30) for x, y in rows(b, 2, .40)]
@asset("SM_Farm_Corn_Stage03")
def corn3(b): [cornplant(b, T(x, y, 0) @ RZ(b.r.uniform(-25, 25)), 1.42, 11, 0, True, .078, .50) for x, y in rows(b, 2, .40)]
@asset("SM_Farm_Corn_Stage04")
def corn4(b): [cornplant(b, T(x, y, 0) @ RZ(b.r.uniform(-25, 25)), 1.62, 12, 2, True, .080, .52, True) for x, y in rows(b, 2, .40)]
@asset("SM_Farm_Corn_Harvest")
def cornh(b):
    with b.push(T(-.10, 0, .074) @ RY(90)): cob(b, .20, .056, False, True)


def pumpkin(b, m, d=.30, h=.205, mat="Pumpkin"):
    n, k = 60, 17; P = np.array([[((d / 2) * math.sin(t) ** .72 * (1 - .085 * abs(math.cos(5 * a)) ** 5) * math.cos(a), (d / 2) * math.sin(t) ** .72 * (1 - .085 * abs(math.cos(5 * a)) ** 5) * math.sin(a), h / 2 * (1 - math.cos(t)) - h * .13 * math.exp(-((pi - t) / .42) ** 2)) for a in np.arange(n) * 2 * pi / n] for t in np.linspace(.02, pi - .02, k)])
    with b.push(m): b.add(grid(P, closed_u=True, angle=85), mat); b.add(tube([(0, 0, h * .84), (.003, 0, h * 1.0), (.018, 0, h * 1.13), (.045, .01, h * 1.18)], [d * .085, d * .050, d * .045, d * .055], 9, wob=.3, angle=40), "Stem", b=.35)
def pumpvine(b, n, R, lw, fruit=(), flowers=0):
    r = b.r
    for k in range(3 if n > 7 else 2):
        a0 = k * (120 if n > 7 else 180) + 20; P = [(0, 0, .0)]; a = a0; st = R / 5
        for i in range(6): a += r.uniform(10, 34); P.append((P[-1][0] + st * math.cos(math.radians(a)), P[-1][1] + st * math.sin(math.radians(a)), .018))
        b.add(tube(P, np.linspace(.009, .004, 7), 8), "Stem"); m = n // (3 if n > 7 else 2)
        for i in range(m):
            t = (i + .6) / m * 5.9; j = int(t); p = np.array(P[j]) + (np.array(P[min(6, j + 1)]) - P[j]) * (t - j); h = r.uniform(.07, .15) * (lw / .2) * (1.5 if i % 2 else .9); q = p + [r.uniform(-.05, .05), r.uniform(-.05, .05), h]; b.add(tube([p, (p + q) / 2 + [0, 0, h * .15], q], [.005, .0045, .004], 6), "Stem"); s = lw * r.uniform(.8, 1.12); az = r.uniform(0, 360); L(b, s, s, 4, T(*q) @ RZ(az) @ T(0, s * .40, 0), lift=82, droop=22, cup=.35, wave=.05, nu=6, nv=6)
    for i in range(flowers): a = i * 100 + 40; q = R * .5; M = T(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), .10) ; [L(b, .038, .062, 9, M @ RZ(j * 60), "Blossom", lift=34, droop=40, nu=2, nv=4) for j in range(6)]; b.add(tube([(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), 0), (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), .105)], .004, 6), "Stem")
    for x, y, d, mat, rz, tl in fruit: pumpkin(b, T(x, y, .004) @ RZ(rz) @ RX(tl), d, d * .70, mat)
@asset("SM_Farm_Pumpkin_Stage01")
def pum1(b): seedling(b, .08, 4, 1.3)
@asset("SM_Farm_Pumpkin_Stage02")
def pum2(b): pumpvine(b, 10, .20, .17)
@asset("SM_Farm_Pumpkin_Stage03")
def pum3(b): pumpvine(b, 27, .37, .23, [(.22, -.16, .11, "PumpkinGreen", 0, 0), (-.20, .18, .085, "PumpkinGreen", 50, 8)], 3)
@asset("SM_Farm_Pumpkin_Stage04")
def pum4(b): pumpvine(b, 30, .42, .24, [(.20, -.20, .29, "Pumpkin", 20, 6), (-.24, .14, .235, "Pumpkin", 80, -7), (.17, .27, .13, "PumpkinGreen", 10, 0)], 1)
@asset("SM_Farm_Pumpkin_Harvest")
def pumh(b): pumpkin(b, np.eye(4))


def wheat(b, n, H, ears=False, mat="Crops", stemm="Stem", R=.46, blades=3, bw=.016):
    r = b.r; k = round(math.sqrt(n))
    for i in range(k):
        for j in range(k):
            x, y = ((i + .5) / k - .5) * 2 * R + r.uniform(-.03, .03), ((j + .5) / k - .5) * 2 * R + r.uniform(-.03, .03); h = H * r.uniform(.86, 1.06); a = r.uniform(0, 360); q = r.uniform(.02, .10) * H; dx, dy = q * math.cos(math.radians(a)), q * math.sin(math.radians(a)); v = r.random()
            if ears:
                b.add(tube([(x, y, 0), (x + dx * .2, y + dy * .2, h * .5), (x + dx, y + dy, h * .84)], [.0032, .0028, .0022], 4, False), stemm, b=v)
                for c in range(2): L(b, .052, .165 * r.uniform(.88, 1.1), 5, T(x + dx, y + dy, h * .835) @ RZ(a + 90 + 90 * c), mat, v, lift=8, droop=26, cup=0, nu=2, nv=4)
            for c in range(blades): t = .02 + .5 * c / blades if ears else .0; l = h * (r.uniform(.30, .48) if ears else r.uniform(.7, 1.1)); blade(b, bw, l, T(x + dx * t, y + dy * t, h * t) @ RZ(a + c * 137), mat, v, lift=r.uniform(8, 24), droop=r.uniform(50, 110) if ears else 50)
def blade(b, w, l, m, mat, v, **k):
    p = leaf(w, l, 3, cup=.4, nu=2, nv=6, **k)
    if mat == "CropsGold": p.V[:, 0] *= np.repeat(np.linspace(1, .08, 7) ** .7, 3); mat = "LeafDry"
    b.add(p, mat, m, b=v)
@asset("SM_Farm_Wheat_Stage01")
def whe1(b): wheat(b, 49, .085, R=.33, bw=.010)
@asset("SM_Farm_Wheat_Stage02")
def whe2(b): wheat(b, 81, .24, blades=4)
@asset("SM_Farm_Wheat_Stage03")
def whe3(b): wheat(b, 121, .92, True, "CropsGreenEar")
@asset("SM_Farm_Wheat_Stage04")
def whe4(b): wheat(b, 144, .98, True, "CropsGold", "StemGold", blades=2)
@asset("SM_Farm_Wheat_Harvest")
def wheh(b):
    r = b.r
    for i in range(74):
        a = i * 137.5; q = math.sqrt((i + .5) / 74); f = lambda z: q * (.045 + .55 * abs(z - .19) ** 1.35); h = r.uniform(.36, .41); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); b.add(tube([(f(z) * c, f(z) * s, z) for z in (0, .10, .19, .28, h)], .0028, 4), "StemGold")
        for k in range(2): L(b, .046, .15, 5, T(f(h) * c, f(h) * s, h - .015) @ RZ(a + 90) @ RX(0) @ RZ(90 * k), "CropsGold", lift=10 + 16 * q, droop=30 * q, cup=0, nu=2, nv=3)
    for k in range(4): b.add(tube([(.050 * math.cos(a), .050 * math.sin(a), .175 + k * .010) for a in np.linspace(0, 2 * pi, 19)], .0062, 6, False), "Rope")
    b.add(tube([(.05, 0, .19), (.075, .02, .20), (.08, .05, .17), (.055, .035, .18)], .005, 6), "Rope"); b.add(tube([(.05, 0, .19), (.07, -.02, .15), (.085, -.03, .09)], .005, 6), "Rope")


def build(name): b = Build(name, seed=sum(map(ord, name))); REG[name](b); return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]
    for name in REG:
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); st = export(build(name), out); (out / (name + ".json")).write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
