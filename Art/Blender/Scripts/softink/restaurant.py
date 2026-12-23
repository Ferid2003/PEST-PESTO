"""Soft Ink restaurant and kitchen: furniture, stations, drinks, props and the dishes that had no model.
Pivot at the bottom centre, metres. Stations have their back on +Y and are worked from -Y. Drinks keep the liquid in its own slot (MI_SI_Liquid)."""
import sys
import env
from env import plank, nail, limb, leafy
from arch import *
from arch import table as _table, chair as _chair
from farm import tomato, blade, cob, carrotroot, L, cupshell

ART = HERE.parents[1]
REG = {}
def asset(name):
    def d(fn): REG[name] = fn; return fn
    return d
def old(b, name, m=np.eye(4), sub="Restaurant/Ceramics", **k):
    for mt, p in glb(ART / sub / name / (name + ".glb")): b.add(p, "Trattoria", m, **k)
def ball(d, h=None, seed=1, n=5, rough=.03): return stone(d, d, h or d, seed, n, 1, rough, 85)
def wobble(p, a=.004, f=20, seed=1): return p.warp(lambda V: V + (np.stack([noise(V, f, seed + i) for i in range(3)], 1) - .5) * 2 * a, 80)


# ------------------------------------------------------------------ furniture
@asset("SM_Trat_Table")
def ttable(b): _table(b, np.eye(4), .47)
@asset("SM_Trat_Chair")
def tchair(b): _chair(b, np.eye(4))
@asset("SM_SI_DiningTable")
def dtable(b): _table(b, np.eye(4), .52, setting=False)
def board(b, w, h, frame=.07, m=np.eye(4), t=.045):
    with b.push(m):
        b.add(box(w - frame, .018, h - frame, .003), "Slate", T(0, 0, frame / 2), b=.4)
        for x in (-1, 1): plank(b, frame, t, h, "Oak", T(x * (w - frame) / 2, 0, 0), .002)
        for z in (0, h - frame): plank(b, w - 2 * frame + .01, t * .92, frame, "Oak", T(0, 0, z), .002)
        for x in (-1, 1):
            for z in (frame / 2, h - frame / 2): b.add(lathe([(.008, 0), (.007, .004), (.001, .006)], 9), "Brass", T(x * (w - frame) / 2, -t / 2, z) @ RX(90))
@asset("SM_Board_Menu")
def menu(b):
    """Blank face: the game writes on it."""
    board(b, 1.20, 1.60, .085, t=.055); plank(b, 1.0, .05, .028, "Oak", T(0, -.040, .085), .002); [b.add(tube([(x, -.045, .121), (x + l, -.045, .121)], .006, 7), "Chalk") for x, l in ((-.30, .07), (.12, .05))]; b.add(box(.12, .045, .035, .008), "Chestnut", T(.32, -.045, .113))
@asset("SM_Trat_Board")
def tboard(b):
    from buildings import menuboard
    with b.push(RZ(90)): menuboard(b)                                   # panels face +X and -X, as on the old board
@asset("SM_Sign_OpenClosed")
def openclosed(b):
    from buildings import letters
    with b.push(T(0, 0, -.25)):
        b.add(box(.40, .022, .165, .010), "Oak"); 
        for s, tx, c in ((0, "Aperto", "PaintGreen"), (180, "Chiuso", "PaintRed")):
            with b.push(RZ(s)): b.add(box(.365, .006, .130, .004), c, T(0, -.012, .0175)); letters(b, tx, T(0, -.0155, .083), .085, "PaintCream", .004)
    for s in (-1, 1): b.add(tube([(s * .165, 0, -.088), (s * .08, 0, -.045), (0, 0, 0)], .0035, 6), "Rope"); b.add(lathe([(.008, 0), (.007, .004), (.001, .006)], 8), "Brass", T(s * .165, -.011, -.10) @ RX(90))


# ------------------------------------------------------------------ stations
def cabinet(b, w, d, h, mat="PaintGreen", doors=2, drawers=True, open_=False, top="Marble", over=.03, tt=.045, back=True):
    """Kitchen base unit with framed doors, brass pulls and a stone or wood top. h includes the top."""
    H = h - tt; b.add(box(w - .06, d - .10, .09, .004), "Interior", T(0, .02, 0)); z0 = .08; hb = H - z0
    if not open_: b.add(box(w - .02, d - .05, hb, .004), mat, T(0, .02, z0), wear=.3)
    else:
        for s in (-1, 1): b.add(box(.035, d - .03, hb, .005), mat, T(s * (w / 2 - .0175), .01, z0))
        b.add(box(w - .04, .02, hb, .003), mat, T(0, d / 2 - .02, z0)); [b.add(box(w - .06, d - .06, .028, .005), "Oak", T(0, .0, z)) for z in (z0 + .01, z0 + hb * .52)]
    f = -d / 2 + .02
    for x in np.linspace(-w / 2 + .02, w / 2 - .02, doors + 1): b.add(box(.045, .025, hb, .004), mat, T(x, f - .004, z0))
    for z in (z0, H - .05): b.add(box(w - .01, .022, .05, .004), mat, T(0, f - .001, z))
    if not open_:
        cw = (w - .04) / doors; dh = .15 if drawers else 0
        for i in range(doors):
            x = -w / 2 + .02 + cw * (i + .5); zt = H - .055
            if drawers: b.add(box(cw - .055, .022, dh - .012, .006), mat, T(x, f - .012, zt - dh)); b.add(tube([(x - .045, f - .024, zt - dh / 2), (x - .035, f - .044, zt - dh / 2), (x + .035, f - .044, zt - dh / 2), (x + .045, f - .024, zt - dh / 2)], .005, 7), "Brass")
            z1 = zt - dh - .008; zz = z0 + .056; hh = z1 - zz
            for sx in (-1, 1): b.add(box(.058, .022, hh, .005), mat, T(x + sx * (cw - .055 - .058) / 2, f - .012, zz))
            for z in (zz, z1 - .058): b.add(box(cw - .17, .022, .058, .005), mat, T(x, f - .012, z))
            b.add(box(cw - .165, .010, hh - .10, .003), mat, T(x, f - .004, zz + .05), b=.2)
            if cw > .3: n = max(2, int((cw - .165) / .07)); [b.add(box(.006, .012, hh - .12, .002), mat, T(x + (k / n - .5) * (cw - .165), f - .008, zz + .06), b=0) for k in range(1, n)]
            s = 1 if i % 2 == 0 else -1; b.add(lathe([(.006, 0), (.006, .012), (.014, .018), (.015, .026), (.008, .032), (.001, .033)], 12), "Brass", T(x + s * (cw / 2 - .06), f - .022, z1 - .10) @ RX(90))
    if top:
        p = box(w + over * 2, d + over, tt, .012); b.add(p, top, T(0, -over / 2 + .0, H), b=.6)
def plate(b, m, name="SM_Restaurant_DinnerPlate"): old(b, name, m)
def bottle(b, m, h=.28, r=.035, mat="OilGold", cork="OakPale", fill=.7):
    with b.push(m):
        P = [(r * .9, 0), (r, .008), (r, h * .55), (r * .85, h * .64), (r * .38, h * .76), (r * .34, h * .93), (r * .42, h * .94), (r * .42, h * .97), (r * .34, h * .98)]; b.add(lathe(P, 18, 50), "GlassClear" if mat != "GreenGlass" else "GreenGlass"); b.add(lathe([(q * .90, max(.006, z)) for q, z in P if z < h * fill] + [(r * .80 if fill < .6 else r * .34, h * fill), (.001, h * fill)], 16, 50), mat); b.add(lathe([(r * .28, h * .95), (r * .32, h * 1.03), (r * .26, h * 1.05)], 10), cork)
def jar(b, m, h=.16, r=.05, fill="Pasta", lid="Oak"):
    with b.push(m): b.add(lathe([(r * .92, 0), (r, .008), (r, h * .84), (r * .86, h * .92), (r * .86, h)], 20, 50, cap=False), "GlassClear"); b.add(lathe([(r * .88, .006), (r * .93, .012), (r * .93, h * .74), (.001, h * .77)], 16, 50), fill); b.add(lathe([(r * .84, h * .96), (r * .92, h * .98), (r * .92, h * 1.06), (r * .3, h * 1.08), (r * .2, h * 1.16), (.001, h * 1.18)], 18), lid)
def herbpot(b, m, cell=6, s=1., mat="Crops"):
    with b.push(m @ S(s)): pot(b, .062, .105); [L(b, h * .75, h, cell, T(0, 0, .092) @ RZ(i * 137.5) @ T(0, -.012, 0), mat, lift=8 + 44 * (i / 11), droop=26, cup=.25, nv=4) for i, h in enumerate(b.r.uniform(.11, .17) for _ in range(12))]
def towel(b, m, w=.24, l=.34, mat="ClothCheck"):
    with b.push(m): P = np.array([[(x, -.012 - .010 * math.sin(x * 40 + z * 4) * (z / l), -z) for x in np.linspace(-w / 2, w / 2, 15)] for z in np.linspace(0, l, 7)]); b.add(grid(P, angle=80, flip=True), mat); b.add(grid(P + [0, .004, 0], angle=80), mat); b.add(tube([(-w / 2 - .02, 0, 0), (w / 2 + .02, 0, 0)], .007, 8), "Brass")
def tap(b, m, s=1.):
    with b.push(m @ S(s)): b.add(lathe([(.028, 0), (.028, .010), (.016, .018), (.014, .06)], 16, 35), "Brass"); b.add(tube([(0, 0, .05)] + [(0, -.09 + .09 * math.cos(a), .24 + .09 * math.sin(a)) for a in np.linspace(0, pi, 11)] + [(0, -.18, .20)], .0125, 12), "Brass"); b.add(lathe([(.016, 0), (.016, .02)], 12), "Brass", T(0, -.18, .185)); [(b.add(tube([(0, 0, .035), (sx * .075, 0, .035), (sx * .09, 0, .05)], .009, 9), "Brass"), [b.add(tube([(sx * .09, 0, .066), (sx * .09 + .030 * math.cos(a), .030 * math.sin(a), .066)], .0055, 7), "Brass") for a in np.arange(4) * pi / 2 + .4], b.add(ball(.017), "Ceramic", T(sx * .09, 0, .062))) for sx in (-1, 1)]


@asset("SM_Station_Counter")
def counter(b): cabinet(b, 1.49, 1.0, .90, doors=3)
@asset("SM_Station_CounterOak")
def counteroak(b): cabinet(b, 1.49, 1.0, .90, doors=3, top="Oak"); towel(b, T(.42, -.535, .84))
@asset("SM_Station_Plating")
def plating(b):
    cabinet(b, 1.60, .70, .90, doors=3, open_=True)
    for i in range(7): plate(b, T(-.56, .08, .90 + i * .012))
    for i in range(5): plate(b, T(-.27, .16, .90 + i * .012), "SM_Restaurant_SidePlate")
    for k, x in enumerate((-.45, -.10, .25, .55)): [plate(b, T(x, .02, .53 + i * .012), ("SM_Restaurant_DinnerPlate", "SM_Restaurant_PastaBowl")[k % 2]) for i in range(5)]
    for x in (-.5, -.12, .28): [plate(b, T(x, .02, .12 + i * .030), "SM_Restaurant_SoupBowl") for i in range(3)]
    old(b, "SM_Restaurant_OliveBowl", T(.10, .20, .90)); b.add(lathe([(.045, 0), (.042, .010), (.001, .022)], 18, 70, cap=False), "SaltGrain", T(.10, .20, .922)); bottle(b, T(.30, .23, .90)); bottle(b, T(.39, .20, .90), .22, .03, "SoupBroth"); herbpot(b, T(.55, .20, .90)); herbpot(b, T(.70, .17, .90), 9, .8); towel(b, T(.62, -.375, .84), .22, .30); b.add(box(.36, .22, .022, .008), "Oak", T(.42, -.13, .90)); old(b, "SM_Kitchen_CookingSpoon", T(.02, -.12, .912) @ RZ(70), "Restaurant/Kitchen")
@asset("SM_Station_Pass")
def passs(b):
    """Pass shelf with ticket rail and heat lamps. The shelf top is at 95 cm."""
    cabinet(b, 2.20, .45, .95, doors=4, drawers=False, top="Marble", over=.02)
    for s in (-1, 1): b.add(tube([(s * 1.05, .16, .95), (s * 1.05, .16, 1.55), (s * 1.05, .10, 1.60)], .016, 10), "Brass"); b.add(lathe([(.030, 0), (.030, .008), (.018, .016)], 14), "Brass", T(s * 1.05, .16, .95))
    b.add(tube([(-1.09, .10, 1.585), (1.09, .10, 1.585)], .016, 10), "Brass"); b.add(box(2.04, .018, .048, .004), "Steel", T(0, .16, 1.36)); b.add(tube([(-1.02, .148, 1.36), (1.02, .148, 1.36)], .007, 7), "Brass")
    for i in range(4):
        x = -.78 + i * .52; b.add(tube([(x, .10, 1.585), (x, .06, 1.53), (x, .0, 1.50)], .008, 8), "Brass"); b.add(lathe([(.105, 1.31), (.108, 1.315), (.100, 1.36), (.060, 1.43), (.026, 1.47), (.020, 1.51), (.001, 1.515)], 26, 40, cap=False), "Copper", T(x, 0, 0)); b.add(lathe([(.020, 1.468), (.054, 1.43), (.094, 1.36), (.102, 1.318)], 26, 60, cap=False).warp(lambda V: V), "Enamel", T(x, 0, 0)); b.add(ball(.052, .06), "LampGlow", T(x, 0, 1.335))
    for i, x in enumerate((-.86, -.62, .30, .52)): P = np.array([[(x + u, .142 - .02 * v * v, 1.375 - v * (.17 + .02 * (i % 2))) for u in (-.045, 0, .045)] for v in np.linspace(0, 1, 5)]); b.add(grid(P, angle=80, flip=True), "Paper"); b.add(grid(P + [0, .001, 0], angle=80), "Paper"); [b.add(box(.05, .001, .003, .0004), "Interior", T(x - .008, .1405 - .02 * v * v, 1.375 - v * .17) @ RX(-6)) for v in (.25, .4, .55, .7)]
@asset("SM_Station_Sink")
def sink(b):
    w, d = 1.40, .65; cabinet(b, w, d, .72, doors=3, drawers=False, top=None, back=True)
    for s in (-1, 1): b.add(box(.05, d + .02, .24, .015), "Limestone", T(s * (w / 2 + .0), 0, .70))
    for y, t in ((-d / 2 - .005, .06), (d / 2 - .02, .05)): b.add(box(w + .05, t, .24, .015), "Limestone", T(0, y, .70))
    b.add(box(.05, d, .22, .012), "Limestone", T(-.06, 0, .70)); b.add(box(.52, d, .235, .012), "Limestone", T(.44, 0, .70)) if False else None
    for x, l in ((-.37, .58), (.32, .72)): b.add(box(l, d - .06, .04, .01), "Limestone", T(x, 0, .70)); b.add(lathe([(.024, 0), (.022, .004), (.001, .003)], 14), "Brass", T(x, 0, .74))
    b.add(box(.56, d - .08, .006, .001), "WaterLiquid", T(-.37, 0, .86)); r = b.r
    for i in range(16): b.add(ball(r.uniform(.02, .05), None, i, 4), "GlassClear", T(-.37 + r.uniform(-.2, .15), r.uniform(-.2, .2), .848))
    with b.push(T(0, d / 2 - .01, .70)): b.add(box(w + .05, .03, .52, .008), "Enamel", T(0, .0, .0)); [b.add(box(.120, .008, .120, .004), "Ceramic" if (i + j) % 2 else "PaintGreen", T(-w / 2 + .06 + i * .1255, -.018, .25 + j * .1255), b=r.random()) for i in range(12) for j in range(2)]
    tap(b, T(-.06, d / 2 - .05, .94), .95)
    for k in range(9): x = .06 + k * .068; b.add(tube([(x, -.20, .955), (x, -.20, 1.09), (x, .20, 1.09), (x, .20, .955)], .004, 6), "Steel")
    for y in (-.20, .20): b.add(tube([(.04, y, .955), (.64, y, .955)], .006, 7), "Steel")
    for k in range(5): plate(b, T(.13 + k * .068 + .02, 0, 1.085) @ RY(80))
    plate(b, T(.56, .02, 1.02) @ RY(140), "SM_Restaurant_SoupBowl"); towel(b, T(-.38, -d / 2 - .045, .90), .26, .30, "Linen"); b.add(box(.09, .06, .035, .012), "PepperYellow", T(-.12, -.20, .94)); b.ground(.10, .4)
@asset("SM_Station_Bar")
def bar(b):
    w, d, h = 1.80, .60, 1.10; r = b.r; H = 1.05; b.add(box(w - .08, d - .16, .10, .004), "Interior", T(0, 0, 0))
    b.add(box(w - .02, .04, H - .10, .004), "PaintGreen", T(0, -d / 2 + .06, .10)); [b.add(box(.04, d - .06, H - .10, .004), "PaintGreen", T(s * (w / 2 - .03), .02, .10)) for s in (-1, 1)]; [b.add(box(w - .1, d - .14, .03, .005), "Oak", T(0, .05, z)) for z in (.14, .56)]
    n = 6; cw = (w - .02) / n
    for i in range(n + 1): b.add(box(.055, .03, H - .14, .005), "PaintGreen", T(-w / 2 + .01 + i * cw, -d / 2 + .032, .10))
    for z, q in ((.10, .13), (.60, .05), (H - .09, .09)): b.add(box(w - .01, .026, q, .005), "PaintGreen", T(0, -d / 2 + .034, z))
    b.add(tube([(-w / 2 + .05, -d / 2 - .07, .17), (w / 2 - .05, -d / 2 - .07, .17)], .017, 11), "Brass"); [b.add(tube([(x, -d / 2 + .02, .17), (x, -d / 2 - .07, .17)], .011, 9), "Brass") for x in (-.75, 0, .75)]
    b.add(box(w + .06, d + .04, .055, .016), "Marble", T(0, 0, H), b=.7)
    glass = lathe([(.028, 0), (.032, .004), (.036, .10), (.034, .10), (.030, .010), (.001, .008)], 14, 50, cap=False); [b.add(glass, "GlassClear", T(-.72 + i * .085, .02 + j * .10, .59)) for i in range(9) for j in range(2)]
    for i in range(5): bottle(b, T(.22 + i * .13, .08, .59), .30, .037, ("OilGold", "SauceRed", "Liquid", "SoupBroth", "Cream")[i])
    tap(b, T(-.62, .14, h - .0), 1.0); b.add(box(.34, .26, .012, .004), "Steel", T(-.62, -.02, h)); [b.add(box(.30, .008, .006, .002), "Iron", T(-.62, -.12 + i * .028, h + .012)) for i in range(8)]
    with b.push(T(.05, .02, h)):                                       # citrus press
        b.add(lathe([(.085, 0), (.085, .012), (.03, .022), (.022, .05)], 22, 40), "Iron"); b.add(tube([(0, .08, .01), (0, .085, .30), (0, .06, .36)], .014, 10), "Iron"); b.add(lathe([(.02, .16), (.065, .18), (.075, .21), (.070, .21), (.060, .185), (.001, .18)], 22, 40), "Steel"); b.add(lathe([(.045, .20), (.030, .235), (.001, .26)], 12, 60, cap=False), "Steel"); b.add(lathe([(.001, .30), (.05, .305), (.058, .33), (.02, .35), (.001, .352)], 18), "Steel"); b.add(tube([(0, .07, .355), (0, -.04, .40), (0, -.20, .42)], [.011, .010, .012], 10), "Iron"); b.add(tube([(0, -.16, .415), (0, -.22, .422)], .016, 10), "Oak"); b.add(tube([(0, 0, .18), (0, 0, .14)], [.008, .006], 8), "Steel")
    with b.push(T(.38, .04, h)): b.add(lathe([(.062, 0), (.068, .006), (.074, .09), (.060, .17), (.052, .21), (.058, .235), (.054, .235), (.048, .21), (.056, .17), (.068, .09), (.060, .012), (.001, .010)], 26, 50, cap=False), "GlassClear"); b.add(lathe([(.058, .012), (.067, .09), (.057, .165), (.001, .165)], 22, 50), "Liquid"); b.add(tube([(.056, 0, .205), (.115, 0, .19), (.125, 0, .12), (.075, 0, .07)], .008, 8), "GlassClear"); [lemonslice(b, T(.02 * (i - 1), .01 * i, .11 + .02 * i) @ RX(70) @ RY(i * 40), .028) for i in range(3)]
    with b.push(T(.68, .03, h)): b.add(lathe([(.09, 0), (.095, .006), (.13, .075), (.126, .078), (.090, .012), (.001, .010)], 26, 50, cap=False), "PaintSage"); [b.add(ball(.062, .072, i), "Lemon", T(.055 * math.cos(i * 1.26), .055 * math.sin(i * 1.26), .045) @ RX(70 + i * 20)) for i in range(5)]; b.add(ball(.062, .072, 7), "Lemon", T(0, 0, .095) @ RX(80)); [L(b, .035, .06, 9, T(.03, .0, .13) @ RZ(q), lift=50, droop=30, nu=2, nv=3) for q in (0, 130)]
    b.ground(.12, .4)
def lemonslice(b, m, r=.028, mat="Lemon"):
    with b.push(m):
        b.add(lathe([(r, 0), (r, .005)], 22), mat); [b.add(lathe([(r * .88, z), (.001, z + e)], 22, cap=False) if z > 0 else Prim([(r * .88 * math.cos(-k * pi / 11), r * .88 * math.sin(-k * pi / 11), z) for k in range(22)], [list(range(22))]), "Crumb") for z, e in ((.0054, .0), (-.0004, 0))]
        for z, s in ((.0058, 1), (-.0009, -1)):
            for k in range(8):
                a0, a1 = k * pi / 4 + .09, (k + 1) * pi / 4 - .09; P = [(r * .12 * math.cos((a0 + a1) / 2), r * .12 * math.sin((a0 + a1) / 2), z)] + [(r * .80 * math.cos(a), r * .80 * math.sin(a), z) for a in np.linspace(a0, a1, 5)]; b.add(Prim(P, [list(range(6))[::s]]), mat, b=.9)
@asset("SM_Station_Mortar")
def mortar(b):
    b.add(stone(.40, .40, .035, 3, 7, .10, .01), "Slate"); P = [(.075, .035), (.085, .040), (.080, .060), (.105, .085), (.140, .13), (.155, .19), (.158, .222), (.150, .230), (.132, .226), (.122, .19), (.098, .13), (.05, .095), (.001, .090)]; b.add(lathe(P, 40, 50, cap=False), "Marble", b=.7)
    for k in range(4): b.add(stone(.055, .060, .060, k, 4, .5, .04), "Marble", RZ(k * 90 + 45) @ T(.160, 0, .165), b=.7)
    b.add(wobble(lathe([(.001, .132), (.06, .130), (.098, .136), (.108, .150)][::-1], 30, 80, cap=False).warp(lambda V: V), .004, 40), "SauceGreen") if False else None
    b.add(wobble(lathe([(.106, .146), (.07, .136), (.001, .130)], 30, 80, cap=False), .004, 40), "SauceGreen"); [L(b, .05, .065, 9, T(.05 * math.cos(q), .05 * math.sin(q), .142) @ RZ(q * 60), lift=70, droop=20, cup=.4, nu=2, nv=3) for q in (0, 1.6, 3.3, 4.6)]; [b.add(stone(.012, .008, .007, i, 3, .8), "Garlic", T(.06 * math.cos(i * 2.4) * (i % 3) / 2, .06 * math.sin(i * 2.4) * (i % 3) / 2, .139)) for i in range(9)]
@asset("SM_Station_Mortar_Pestle")
def pestle(b): b.add(lathe([(.001, 0), (.022, .004), (.033, .020), (.035, .045), (.026, .075), (.017, .11), (.0155, .18), (.020, .22), (.0225, .245), (.016, .262), (.001, .266)], 20, 80, cap=False), "Oak")
@asset("SM_Station_Bench")
def pbench(b):
    r = b.r; w, d, h = 1.60, .75, .88
    for sx in (-1, 1):
        for sy in (-1, 1): plank(b, .085, .085, h - .05, "Oak", T(sx * (w / 2 - .07), sy * (d / 2 - .07), 0), .002, .010)
        plank(b, .03, d - .2, .10, "Oak", T(sx * (w / 2 - .07), 0, h - .16), .001)
    for sy in (-1, 1): plank(b, w - .2, .03, .10, "Oak", T(0, sy * (d / 2 - .07), h - .16), .002)
    for i in range(5): plank(b, w - .10, .118, .028, "OakPale", T(0, -.26 + i * .13, .20), .002)
    b.add(box(w, d, .05, .014), "Marble", T(0, 0, h - .05), b=.6); P = []
    for j in range(7): q = j / 6; P.append([((.40 * q * (1 + .22 * math.sin(a * 3 + 1) + .12 * math.sin(a * 7))) * math.cos(a) - .1, (.20 * q * (1 + .2 * math.sin(a * 2))) * math.sin(a) - .08, h + .0025 * (1 - q) + .0003) for a in np.linspace(0, 2 * pi, 40, endpoint=False)])
    b.add(grid(np.array(P[::-1]), closed_u=True, angle=80), "Flour")
    b.add(wobble(stone(.20, .19, .085, 3, 7, .9, .05, 85), .004, 10), "Crumb", T(-.18, -.08, h + .001)); b.add(tube([(-.26, 0, 0), (-.20, 0, 0), (-.19, 0, 0), (.19, 0, 0), (.20, 0, 0), (.26, 0, 0)], [.011, .014, .027, .027, .014, .011], 16, angle=30), "Oak", T(.20, -.18, h + .027) @ RZ(18))
    b.add(lathe([(.07, 0), (.075, .005), (.115, .085), (.111, .088), (.070, .012), (.001, .010)], 26, 50, cap=False), "Enamel", T(.55, .12, h)); b.add(wobble(lathe([(.104, .070), (.05, .085), (.001, .092)], 24, 80, cap=False), .004, 30), "Flour", T(.55, .12, h))
    env.REG["SM_Env_Crate"] and b.push(T(-.38, 0, .23) @ S(.62)); env.REG["SM_Env_Crate"](b); b.pop(); from_sack(b, T(.35, .02, .23), .30, .24, .42); b.ground(.12, .5)
def from_sack(b, m, w, d, h):
    from farm import sack
    with b.push(m): sack(b, w, d, h)
def wheel(b, m, r=.13, h=.09, mat="Cheese", cut=False):
    with b.push(m):
        if not cut: b.add(lathe([(r * .93, 0), (r, .012), (r * 1.01, h / 2), (r, h - .012), (r * .93, h), (.001, h)], 28, 50), mat)
        else: a = np.linspace(.6, 2 * pi, 26); P = np.array([[(q * r * math.cos(k), q * r * math.sin(k), z) for k in a] for q, z in ((.93, 0), (1, .012), (1.01, h / 2), (1, h - .012), (.93, h), (.001, h))]); b.add(grid(P, angle=50), mat); [b.add(Prim([(0, 0, 0), (r * math.cos(k), r * math.sin(k), 0), (r * math.cos(k), r * math.sin(k), h), (0, 0, h)], [[0, 1, 2, 3][::s]]), "CheeseWhite") for k, s in ((.6, 1), (0, -1))]
@asset("SM_Station_Dairy")
def dairy(b):
    w, d = 1.50, .65; 
    for sx in (-1, 0, 1):
        for sy in (-1, 1): plank(b, .07, .07, 1.20 if sy > 0 else .62, "Oak", T(sx * (w / 2 - .04), sy * (d / 2 - .04), 0), .002, .008)
    for i in range(5): plank(b, w, .122, .035, "Oak", T(0, -.26 + i * .130, .585), .002)
    for i in range(2): plank(b, w, .13, .03, "Oak", T(0, d / 2 - .20 + i * .135, .985), .002)
    plank(b, w - .1, .5, .03, "OakPale", T(0, 0, .16), .002)
    with b.push(T(-.42, -.03, .62)): b.add(lathe([(.20, 0), (.225, .012), (.262, .16), (.27, .24), (.288, .25), (.288, .262), (.262, .258), (.252, .16), (.215, .02), (.001, .015)], 40, 45, cap=False), "Copper"); b.add(wobble(lathe([(.256, .205), (.12, .208), (.001, .206)], 30, 80, cap=False), .003, 18), "Cream"); [b.add(tube([(s * .285, -.07, .22), (s * .335, -.05, .235), (s * .335, .05, .235), (s * .285, .07, .22)], .010, 9), "Brass") for s in (-1, 1)]; b.add(tube([(.03, 0, .10), (.10, .05, .36), (.16, .08, .56)], .011, 9), "OakPale")
    with b.push(T(.28, -.05, .62)):                                    # plunge churn
        for i in range(12): b.add(box(.012, .066, .42, .004), "Oak", RZ(i * 30) @ T(.128, 0, 0) @ RY(-3.2))
        [b.add(lathe([(.139 - z * .058, z), (.143 - z * .058, z), (.142 - z * .058, z + .024), (.138 - z * .058, z + .024)], 26, cap=False), "Iron") for z in (.05, .20, .35)]; b.add(lathe([(.108, .415), (.112, .425), (.105, .445), (.022, .455), (.018, .47)], 24, 40), "OakPale"); b.add(tube([(0, 0, .45), (0, 0, .62)], .011, 9), "OakPale"); b.add(ball(.035), "OakPale", T(0, 0, .605))
    wheel(b, T(.60, .02, .62), .10, .075, "Cheese", True)
    for i, (x, r_, m_) in enumerate(((-.60, .10, "Cheese"), (-.36, .085, "CheeseWhite"), (-.13, .10, "Cheese"), (.12, .075, "CheeseWhite"), (.36, .10, "Bread"), (.60, .085, "Cheese"))): wheel(b, T(x, d / 2 - .13, 1.015), r_, .065, m_); i % 2 == 0 and wheel(b, T(x + .01, d / 2 - .13, 1.081), r_ * .92, .055, m_)
    for i in range(3): b.add(lathe([(.075, 0), (.08, .006), (.095, .20), (.06, .26), (.06, .31), (.066, .315)], 22, 40), "Zinc", T(-.45 + i * .24, 0, .19)); 
    from_sack(b, T(.45, 0, .19), .26, .22, .34); b.ground(.10, .4)
@asset("SM_Shelf_Tubs")
def shelftubs(b):
    for s in (-1, 1): plank(b, .05, .38, .60, "Oak", T(s * .575, 0, 0), .002, .008)
    for z in (.10, .40): b.add(box(1.12, .38, .03, .008), "Marble", T(0, 0, z), b=.6); b.add(tube([(-.55, -.185, z + .07), (.55, -.185, z + .07)], .006, 7), "Brass")
    b.add(box(1.10, .018, .52, .004), "Oak", T(0, .18, .05))
def tubp(b, m, fill="Liquid", s=1.):
    with b.push(m @ S(s)): b.add(lathe([(.062, 0), (.068, .006), (.082, .108), (.085, .114), (.083, .120), (.077, .116), (.063, .014), (.001, .010)], 26, 50, cap=False), "Enamel"); b.add(lathe([(.0835, .092), (.086, .094), (.0872, .110), (.0865, .116)], 26, cap=False), "PaintGreen")
@asset("SM_Prep_Tub")
def tub(b): tubp(b, np.eye(4)); b.add(wobble(lathe([(.074, .088), (.04, .098), (.001, .102)], 22, 80, cap=False), .004, 40), "Liquid")
@asset("SM_Shelf_Warm")
def shelfwarm(b):
    for sx in (-1, 1): plank(b, .05, .43, 1.20, "Chestnut", T(sx * .775, 0, 0), .002, .008)
    for z in (.12, .62, 1.15): b.add(box(1.52, .43, .035, .006), "Copper" if z < 1 else "Oak", T(0, 0, z)); z < 1 and (b.add(tube([(-.75, -.205, z + .10), (.75, -.205, z + .10)], .009, 9), "Brass"), [b.add(tube([(x, -.205, z + .03), (x, -.205, z + .10)], .006, 7), "Brass") for x in (-.7, -.25, .25, .7)])
    b.add(box(1.5, .02, 1.05, .004), "Chestnut", T(0, .205, .12)); [b.add(lathe([(.045, 0), (.05, -.004), (.03, -.03), (.001, -.032)][::-1], 16), "LampGlow", T(x, 0, z)) for x in (-.5, 0, .5) for z in (.615, 1.145)]
@asset("SM_Shelf_Pantry")
def shelfpantry(b):
    r = b.r; w, d, h = 2.0, .50, 2.20
    for x in (-.97, 0, .97):
        for y in (-.21, .21): plank(b, .055, .055, h, "Chestnut", T(x, y, 0), .003, .010)
    zs = (.14, .62, 1.08, 1.50, 1.90)
    for z in zs:
        for i in range(4): plank(b, w, .118, .028, "Oak", T(0, -.18 + i * .12, z), .003)
        for x in (-.97, 0, .97): plank(b, .03, .42, .06, "Chestnut", T(x, 0, z - .06), .001)
    from farm import basket, crate, sack
    for x, k in ((-.70, 0), (-.25, 1), (.28, 0), (.72, 1)):
        with b.push(T(x, 0, .168) @ S(.72, .95, .80)): (basket if k else crate)(b)
        for i in range(12): q = [("Tomato", .07), ("OakPale", .065), ("Lemon", .06), ("Pumpkin", .09)][int((x + .8) * 2.4) % 4]; b.add(ball(q[1] * r.uniform(.9, 1.1), None, i, 4, .06), q[0], T(x + r.uniform(-.17, .17), r.uniform(-.10, .10), .30 + .05 * (i % 3)))
    for i in range(3): from_sack(b, T(-.78 + i * .30, 0, .648), .27, .26, .36 - .03 * i)
    for i in range(4): bottle(b, T(.18 + i * .12, .10, .648), .33, .042, "OilGold"); bottle(b, T(.24 + i * .12, -.08, .648), .28, .038, ("OilGold", "SauceRed")[i % 2])
    for i in range(3): wheel(b, T(.82, 0, .648 + i * .075), .12, .072, "Cheese")
    F = ("Pasta", "SauceRed", "Flour", "Lemon", "SauceGreen", "CornKernel", "Compost", "Cream")
    for i in range(12): jar(b, T(-.86 + i * .155, .09 * (-1) ** i, 1.108), .19 + .03 * (i % 3), .058, F[i % 8])
    for i in range(10): jar(b, T(-.84 + i * .185, .05 * (-1) ** i, 1.528), .15 + .03 * (i % 2), .052, F[(i * 3) % 8], "Oak" if i % 3 else "Zinc")
    for i in range(3): b.add(lathe([(.10, 0), (.11, .01), (.14, .12), (.12, .22), (.10, .24), (.105, .26)], 24, 40), "Terracotta" if i % 2 else "Enamel", T(-.7 + i * .36, 0, 1.928))
    for i in range(2): env.barrel  # noqa
    for x in (.42, .70, .92):                                          # garlic braids on the front rail
        y = -.245; [b.add(tube([(x + .012 * math.sin(k * 40 + q * 2.1), y - .006 * math.cos(k * 40 + q * 2.1), 1.92 - k) for k in np.linspace(0, .42, 24)], .006, 5), "Straw") for q in range(3)]
        for k in range(11): s = 1 if k % 2 else -1; b.add(garlicp(.044), "Garlic", T(x + s * .026, y - .015, 1.80 - k * .031) @ RY(s * 60) @ RX(r.uniform(-20, 20)))
    b.ground(.12, .5)
def garlicp(d): n = 20; return grid(np.array([[(d / 2 * math.sin(t) ** .8 * (1 - .10 * abs(math.cos(3.5 * a)) ** 4) * math.cos(a) * k, d / 2 * math.sin(t) ** .8 * (1 - .10 * abs(math.cos(3.5 * a)) ** 4) * math.sin(a) * k, d * .42 * (1 - math.cos(t)) + (d * .5 * max(0, t / pi - .8) * 5) ** 1.0 * .5) for a in np.arange(n) * 2 * pi / n] for t, k in zip(np.linspace(.03, pi - .12, 11), [1] * 10 + [.9])]), closed_u=True, angle=80)
def logp(b, m, l, r_, seed):
    with b.push(m): b.add(tube([(-l / 2, 0, 0), (0, .006, .004), (l / 2, 0, 0)], [r_, r_ * 1.03, r_ * .97], 11, cap=False, wob=.18, seed=seed), "Bark"); [b.add(lathe([(r_ * .97, 0), (r_ * .5, .003), (.001, .002)], 11, 40, cap=False), "WoodCut", T(s * l / 2, 0, 0) @ RY(90 * s)) for s in (-1, 1)]
@asset("SM_Prop_FirewoodRack")
def rack(b):
    r = b.r
    for y in (-.15, .15): b.add(tube([(-.34, y, .60), (-.33, y, .05), (-.30, y, .04), (.30, y, .04), (.33, y, .05), (.34, y, .60)], .011, 8), "Iron"); [b.add(tube([(s * .33, y, .05), (s * .35, y, 0)], .011, 8), "Iron") for s in (-1, 1)]
    for s in (-1, 1): b.add(tube([(s * .34, -.15, .60), (s * .34, .15, .60)], .011, 8), "Iron"); b.add(tube([(s * .30, -.15, .04), (s * .30, .15, .04)], .011, 8), "Iron")
    for j in range(6):
        for i in range(6 - j % 2): q = r.uniform(.042, .053); logp(b, T(-.265 + i * .104 + .05 * (j % 2), r.uniform(-.015, .015), .105 + j * .088) @ RZ(90) @ RX(r.uniform(0, 360)), .38, q, i * 7 + j)
@asset("SM_Prop_FirewoodLog")
def flog(b): logp(b, T(0, 0, .05), .38, .05, 4)


# ------------------------------------------------------------------ drinks
@asset("SM_Food_Butter")
def butter(b):
    """Farm butter on waxed paper, one pat already cut."""
    g = 34; X_, Y_ = np.meshgrid(np.linspace(-.13, .13, g), np.linspace(-.11, .11, g)); q = np.maximum(np.abs(X_) / .13, np.abs(Y_) / .11); Z = .0012 + .020 * np.clip(q - .62, 0, 1) ** 1.4 * (1 + 1.6 * (fbm(np.stack([X_, Y_, 0 * X_], -1).reshape(-1, 3), 22, 3).reshape(g, g) - .3)) * 2.2; P = np.stack([X_, Y_, Z], -1)
    b.add(grid(P, angle=70), "Paper"); b.add(grid(P - [0, 0, .0008], angle=70, flip=True), "Paper", dirt=.2)
    def block(w, d, h, seed, n=8): p = stone(w, d, h, seed, n, .13, .012, 85); return p.warp(lambda V: V + np.stack([0 * V[:, 0], .0010 * np.sin(V[:, 0] * 90 + V[:, 2] * 40), 0 * V[:, 0]], 1), 85)
    b.add(block(.125, .068, .056, 3), "Butter", T(-.020, .004, .002)); b.add(block(.012, .066, .054, 5), "Butter", T(.058, .002, .003) @ RY(24)); b.add(block(.012, .066, .054, 6), "Butter", T(.076, -.004, .003) @ RY(58))
    for i in range(7): b.add(tube([(-.076 + i * .016, -.0315, .020), (-.072 + i * .016, -.0318, .032), (-.076 + i * .016, -.0315, .044)], .0011, 5), "Butter", b=.2)
    b.add(lathe([(.001, 0), (.006, .001), (.0065, .0025), (.001, .0035)], 10, 80), "Butter", T(-.020, .004, .0575))
@asset("SM_Station_WoodOven")
def woodoven(b):
    """Domed wood oven, 1.10 x 1.10 x 1.80. The mouth faces -Y at counter height."""
    r = b.r; hz = .92
    for k in range(4):                                                  # stone base with a log store
        for s in (-1, 1): [b.add(stone(.30 if (i + k) % 2 else .24, .34, .195, k * 7 + i, 4, .22, .06), "Limestone", T(s * .40, -.36 + i * .355, k * .20)) for i in range(3)]
        b.add(stone(.60, .22, .195, 40 + k, 5, .2, .05), "Limestone", T(0, .42, k * .20))
    b.add(box(1.0, .90, .02, .004), "Interior", T(0, .04, .0)); b.add(box(1.0, 1.0, .06, .012), "Chestnut", T(0, .02, .775)); b.add(box(1.10, 1.08, .085, .018), "Limestone", T(0, 0, .835))
    for j, n in ((0, 4), (1, 3), (2, 4)):
        for i in range(n): logp(b, T((i - (n - 1) / 2) * .125, -.05 + r.uniform(-.02, .02), .075 + j * .108) @ RZ(90) @ RX(r.uniform(0, 360)), .56, r.uniform(.050, .058), i * 5 + j)
    R = .53; mw, mh = .235, .15                                         # dome with a real opening
    def face(u, v): return np.array([R * math.cos(v) * math.cos(u), .02 + R * math.cos(v) * math.sin(u), hz + .56 * math.sin(v) ** .92])
    P = np.array([[face(u, v) for u in np.linspace(0, 2 * pi, 72, endpoint=False)] for v in np.linspace(0, pi / 2 - .01, 26)]); q = grid(P, closed_u=True, angle=85); F = q.L.reshape(-1, 4) if (q.tot == 4).all() else None; C = q.V[F].mean(1)
    out = ~((np.abs(C[:, 0]) < mw) & (C[:, 1] < 0) & (C[:, 2] < hz + mh + mw * np.sqrt(np.clip(1 - (C[:, 0] / mw) ** 2, 0, 1)) * .75)); g = Prim(q.V, F[out], q.UV.reshape(-1, 4, 2)[out].reshape(-1, 2), angle=85); b.add(wobble(g, .012, 7), "Plaster")
    q = grid(P * [.90, .90, 1] + [0, .002, -.03], closed_u=True, angle=85, flip=True); b.add(wobble(Prim(q.V, q.L.reshape(-1, 4)[out], q.UV.reshape(-1, 4, 2)[out].reshape(-1, 2), angle=85), .006, 9), "Soot")
    A = [(mw, 0), (mw, mh)] + [(mw * math.cos(a), mh + .75 * mw * math.sin(a)) for a in np.linspace(.12, pi - .12, 13)] + [(-mw, mh), (-mw, 0)]; b.add(grid(np.array([[(x, y, hz + z) for x, z in A] for y in (-.56, -.30)]), angle=50), "Terracotta", dirt=.5); b.add(grid(np.array([[(x, y, hz + z) for x, z in A] for y in (-.56, -.30)]), angle=50, flip=True), "Terracotta", dirt=.5)
    path = [(mw + .045, z) for z in (.036, .110)] + [((mw + .045) * math.cos(a), mh + .01 + (.75 * mw + .045) * math.sin(a)) for a in np.linspace(.10, pi - .10, 13)] + [(-mw - .045, z) for z in (.110, .036)]
    for i, (x, z) in enumerate(path):                                   # brick arch
        an = 0 if i < 2 or i > len(path) - 3 else math.degrees(math.atan2((z - mh) / .75, x)) ; b.add(stone(.088, .24, .062, i, 4, .16, .05), "Terracotta", T(x, -.45, hz + z) @ RY(-an) @ T(0, 0, -.031), b=r.random(), dirt=.15)
    b.add(box(.62, .26, .035, .010), "Limestone", T(0, -.42, hz - .02)); b.add(lathe([(.49, 0), (.48, .02), (.001, .02)], 40, 40), "Terracotta", T(0, .02, hz - .012), dirt=.6)
    b.add(stone(.30, .22, .06, 9, 6, 1, .25, 60), "Ember", T(.04, .14, hz)); [logp(b, T(.02 + .03 * i, .12 + .05 * i, hz + .06 + .03 * i) @ RZ(35 - 50 * i), .30, .030, 60 + i) for i in range(3)]
    for i in range(6): b.add(lathe([(.001, 0), (.024, .015), (.030, .05), (.019, .11), (.008, .17), (.0008, .21)], 10, 85).warp(lambda V, i=i: V * [1, .7, .7 + .1 * (i * 3 % 5)] + np.stack([.016 * np.sin(V[:, 2] * 24 + i * 2), 0 * V[:, 0], 0 * V[:, 0]], 1), 85), "Flame", T(-.06 + i * .042, .14 + .03 * (i % 2), hz + .05))
    b.add(lathe([(.105, 1.36), (.098, 1.42), (.080, 1.46), (.078, 1.70), (.092, 1.71), (.092, 1.735), (.074, 1.74)], 24, 40, cap=False), "Plaster", T(0, -.12, 0)); b.add(lathe([(.030, 1.74), (.14, 1.755), (.142, 1.765), (.05, 1.795), (.001, 1.80)], 24, 40), "Terracotta", T(0, -.12, 0))


def cylglass(b, r0, r1, h, t=.0025, base=.010): b.add(lathe([(r0 * .96, 0), (r0, .002), (r1, h - .001), (r1 - t * .5, h), (r1 - t, h - .001), (r0 - t, base), (.001, base)], 28, 50, cap=False), "GlassClear"); b.add(Prim([(r0 * .96 * math.cos(-k * pi / 14), r0 * .96 * math.sin(-k * pi / 14), 0) for k in range(28)], [list(range(28))]), "GlassClear")
def liquid(b, r0, r1, z0, z1, mat="Liquid"): b.add(lathe([(r0, z0), (r1, z1), (.001, z1)], 26, 50), mat)
def ice(b, x, y, z, s=.022, a=20): b.add(box(s, s, s, .004), "GlassClear", T(x, y, z) @ RZ(a) @ RX(a * .8))
@asset("SM_Drink_Glass")
def dglass(b): cylglass(b, .029, .035, .10); liquid(b, .0262, .0312, .0104, .080, "WaterLiquid")
@asset("SM_Drink_TallGlass")
def dtall(b):
    cylglass(b, .028, .035, .15); liquid(b, .0252, .0318, .0104, .130, "JuiceLiquid"); [ice(b, x, y, z, .021, a) for x, y, z, a in ((.008, .006, .118, 25), (-.010, .004, .108, 60), (.002, -.012, .122, 10))]; lemonslice(b, T(.033, 0, .150) @ RZ(20) @ RX(90), .024); b.add(tube([(-.012, .004, .02), (-.022, .010, .16)], .0032, 8), "PaintRed"); L(b, .03, .042, 6, T(-.004, -.010, .128) @ RZ(200), lift=20, droop=40, nu=2, nv=3)
@asset("SM_Drink_Cup")
def dcup(b):
    b.add(lathe([(.034, 0), (.038, .002), (.068, .012), (.070, .015), (.066, .0145), (.036, .006), (.001, .006)], 30, 45, cap=False), "Ceramic"); b.add(lathe([(.0655, .0148), (.0700, .0158), (.0712, .0145), (.0690, .0125)][::-1], 30, cap=False), "PaintGreen"); b.add(lathe([(.020, .007), (.024, .009), (.036, .030), (.0415, .062), (.0425, .066), (.0400, .066), (.0385, .062), (.033, .030), (.018, .013), (.001, .012)], 30, 50, cap=False), "Ceramic"); b.add(lathe([(.0425, .0600), (.0432, .0600), (.0437, .0655), (.0415, .0670)], 30, cap=False), "PaintGreen"); b.add(tube([(.036 + .024 * math.sin(t) ** .8, 0, .0405 + .0165 * math.cos(t)) for t in np.linspace(.12, pi - .12, 18)], [.0046 - .0010 * math.sin(t) for t in np.linspace(0, pi, 18)], 10, angle=85), "Ceramic"); liquid(b, .030, .0382, .050, .0585, "CoffeeLiquid"); b.add(lathe([(.0380, .0586), (.0300, .0592), (.0285, .0586)], 30, 80, cap=False), "Crema")
    with b.push(T(-.012, -.050, .014) @ RZ(80) @ S(.72)): old(b, "SM_Restaurant_Teaspoon_Osteria", np.eye(4), "Restaurant/Cutlery")
@asset("SM_Drink_WineGlass")
def dwine(b):
    b.add(lathe([(.034, 0), (.034, .002), (.010, .006), (.0045, .012), (.0038, .05), (.0045, .088), (.018, .096), (.034, .116), (.040, .142), (.036, .180), (.0335, .199), (.0325, .199), (.0348, .180), (.0385, .142), (.0325, .118), (.017, .099), (.001, .096)], 30, 60, cap=False), "GlassClear"); b.add(lathe([(.016, .0995), (.0318, .1185), (.0378, .142), (.0372, .150), (.001, .150)], 28, 60), "WineLiquid")


# ------------------------------------------------------------------ small props
@asset("SM_Prop_CardTerminal")
def card(b): 
    with b.push(RX(-14)): b.add(box(.084, .034, .175, .010), "PaintGreen", wear=0); b.add(box(.064, .004, .048, .002), "Screen", T(0, -.0175, .112)); [b.add(box(.016, .005, .011, .002), "PaintCream" if (i, j) not in ((0, 0), (2, 0)) else ("PaintRed" if i == 0 else "Lemon"), T(-.020 + i * .020, -.0175, .024 + j * .019)) for i in range(3) for j in range(4)]; b.add(box(.050, .006, .010, .001), "Interior", T(0, -.003, .170))
@asset("SM_Prop_OrderPad")
def pad(b):
    b.add(box(.10, .16, .004, .001), "Oak"); [b.add(box(.094 - .0006 * i, .140, .0016, .0002), "Paper", T(.0006 * math.sin(i * 3), -.006, .004 + i * .0017)) for i in range(5)]; b.add(box(.10, .020, .009, .002), "ClothRed", T(0, .070, .003)); [b.add(box(.066 - .012 * (i % 3), .0018, .0004, .0001), "Interior", T(-.008 - .006 * (i % 3), .044 - i * .013, .0126)) for i in range(7)]
    with b.push(T(.030, -.01, .0165) @ RZ(18) @ RX(90)): b.add(lathe([(.0038, -.055), (.0038, .050)], 6, 20), "Lemon"); b.add(lathe([(.0038, .050), (.0010, .062)], 6), "OakPale"); b.add(lathe([(.0010, .062), (.0002, .065)], 6), "Interior"); b.add(lathe([(.0040, -.064), (.0040, -.055)], 8), "ClothRed")
@asset("SM_Prop_Mop")
def mop(b):
    from farm import handle
    handle(b, -.98, .32, .012); b.add(box(.15, .05, .035, .01), "Oak", T(0, 0, -1.005)); r = b.r
    for i in range(90): x, y = r.uniform(-.07, .07), r.uniform(-.018, .018); s = 1 if y > 0 else -1; b.add(tube([(x, y, -.99), (x * 1.3, y + s * .03, -1.02), (x * 1.8 + r.uniform(-.02, .02), y + s * r.uniform(.035, .06), -1.07), (x * 2.0 + r.uniform(-.03, .03), y + s * r.uniform(.03, .08), -1.105)], [.005, .006, .006, .005], 5), "Linen", b=r.random())
def loaf(b, m, l=.20, w=.09, h=.07, cuts=4):
    with b.push(m): p = stone(l, w, h, 5, 8, .85, .05, 85); b.add(p, "Bread"); [b.add(stone(w * .62, .014, .010, i, 4, .8, .1, 85), "Crumb", T(-l * .30 + i * l * .20, 0, h * (.955 - .10 * abs(i - 1.5) ** 1.5)) @ RZ(62)) for i in range(cuts)]
@asset("SM_Prop_BreadBasket")
def breadbasket(b):
    r = b.r; W, D, H = .125, .095, .075; n = 26
    for j in range(8): t = (j + .5) / 8; f = .82 + .18 * t; b.add(tube([(W * (f + (.03 if (i + j) % 2 else -.03)) * math.cos(2 * pi * i / n), D * (f + (.03 if (i + j) % 2 else -.03)) * math.sin(2 * pi * i / n), H * t) for i in range(n + 1)], .0052, 5, False), "Wicker", b=r.random())
    b.add(tube([(W * math.cos(a), D * math.sin(a), H + .003 * math.sin(a * 14)) for a in np.linspace(0, 2 * pi, 60)], .007, 6, False), "Wicker"); b.add(lathe([(.82, 0), (.82, .01), (.001, .01)], 24), "Wicker", S(W, D, 1)); P = np.array([[(W * q * (1 + .10 * math.sin(a * 4) * (q > .9)) * math.cos(a), D * q * (1 + .10 * math.sin(a * 4) * (q > .9)) * math.sin(a), z - (.03 * abs(math.sin(a * 2)) if q > 1 else 0)) for a in np.linspace(0, 2 * pi, 48, endpoint=False)] for q, z in ((1.16, .055), (1.08, .082), (.94, .078), (.80, .04), (.4, .028), (.01, .026))]); b.add(grid(P, closed_u=True, angle=80), "ClothCheck"); loaf(b, T(-.03, .03, .035) @ RZ(20) @ RX(12), .19); loaf(b, T(.035, -.025, .036) @ RZ(-15) @ RX(-10), .17, .075)
    for i in range(3): b.add(stone(.075, .016, .065, i, 6, .75, .05, 85), "Bread", T(-.055 + i * .02, -.045, .045) @ RX(-28 + i * 4)); b.add(stone(.066, .0165, .056, i, 6, .75, .04, 85), "Crumb", T(-.055 + i * .02, -.0458, .050) @ RX(-28 + i * 4))
@asset("SM_Decal_Spill")
def spill(b): P = np.array([[(.27 * q * (1 + .20 * math.sin(a * 3 + .5) + .09 * math.sin(a * 5 + 2) + .04 * math.sin(a * 9)) * math.cos(a), .20 * q * (1 + .20 * math.sin(a * 3 + .5) + .09 * math.sin(a * 5 + 2)) * math.sin(a), .0055 * (1 - q ** 6) + .0004) for a in np.linspace(0, 2 * pi, 60, endpoint=False)] for q in (1, .985, .95, .85, .5, .01)]); b.add(grid(P, closed_u=True, angle=80), "Liquid"); [b.add(stone(s, s * .8, .004, i, 4, 1, .05, 85), "Liquid", T(x, y, 0)) for i, (x, y, s) in enumerate(((.27, .13, .05), (-.26, -.15, .06), (.20, -.20, .035), (-.24, .18, .03)))]
@asset("SM_Plates_Dirty")
def dirty(b):
    r = b.r; old(b, "SM_Restaurant_DinnerPlate"); b.add(wobble(stone(.10, .06, .004, 2, 6, .9, .2, 85), .004, 40), "SauceRed", T(-.02, .01, .009)); b.add(wobble(stone(.05, .035, .004, 4, 6, .9, .2, 85), .003, 40), "SauceGreen", T(.045, -.03, .009)); [b.add(rock(r.uniform(.002, .005), i, 2), r.choice(["Bread", "Crumb"]), T(r.uniform(-.07, .07), r.uniform(-.07, .07), .010)) for i in range(18)]; old(b, "SM_Restaurant_Fork_Osteria", T(.02, .01, .016) @ RZ(40), "Restaurant/Cutlery"); b.add(stone(.055, .035, .014, 4, 6, .8, .06, 85), "Bread", T(-.055, -.045, .010) @ RZ(30))


# ------------------------------------------------------------------ dishes, plated
def leafbit(b, x, y, z, s=.022, cell=9, mat="Crops"): L(b, s * .8, s, cell, T(x, y, z) @ RZ(b.r.uniform(0, 360)), mat, lift=b.r.uniform(62, 84), droop=28, cup=.5, nu=2, nv=4)
def basil(b, x=0, y=0, z=0, s=.030): [L(b, s * .72, s, 9, T(x, y, z) @ RZ(k * 122 + 15), "CropsBasil", lift=52 + 8 * k, droop=36, cup=.55, nu=4, nv=5) for k in range(3)]
def scatter(b, n, R, z, fn, dome=0):
    for i in range(n): a, q = b.r.uniform(0, 2 * pi), R * math.sqrt(b.r.random()); fn(q * math.cos(a), q * math.sin(a), z + dome * (1 - (q / R) ** 2), i)
def soup(b, mat, r=.074, z=.050): b.add(wobble(lathe([(r, z), (r * .5, z + .002), (.001, z + .0025)], 34, 80, cap=False), .0012, 30), mat)
@asset("SM_Food_Minestrone_Plated")
def minestrone(b):
    r = b.r; old(b, "SM_Restaurant_SoupBowl"); soup(b, "SoupBroth"); M = (("Carrot", "box"), ("CheeseWhite", "bean"), ("Stem", "box"), ("Tomato", "box"), ("Pasta", "ring"), ("Truffle", "bean"), ("LeafSolid", "bean"))
    def f(x, y, z, i): m, k = M[i % 6]; s = r.uniform(.009, .013); b.add(box(s, s, s, .002) if k == "box" else stone(s * 1.6, s, s * .9, i, 4, 1, .04, 85) if k == "bean" else tube([(-.007, 0, 0), (0, .001, 0), (.007, 0, 0)], .0045, 8), m, T(x, y, z - .003) @ RZ(r.uniform(0, 360)) @ RX(r.uniform(-25, 25)))
    scatter(b, 64, .066, .049, f, .004); scatter(b, 5, .05, .056, lambda x, y, z, i: leafbit(b, x, y, z, .024, 1)); basil(b, 0, 0, .058)
@asset("SM_Food_GardenSalad_Plated")
def salad(b):
    r = b.r; old(b, "SM_Restaurant_SoupBowl")
    for i in range(46): a, t = i * 137.5, i / 46; q = .050 * (1 - t) + .006; s = r.uniform(.044, .060); L(b, s * .85, s, (12, 12, 13, 12, 1)[i % 5], T(q * math.cos(math.radians(a)) * .8, q * math.sin(math.radians(a)) * .8, .036 + .034 * t) @ RZ(a + 90 + r.uniform(-30, 30)), lift=30 + 22 * (1 - t), droop=40, cup=.6, wave=.16, nu=4, nv=5)
    for i in range(7): a = i * 51; q = .034 + .012 * (i % 2); tomatohalf(b, T(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), .080) @ RZ(a) @ RY(34), .026)
    for i in range(7): a = i * 51 + 25; lath(b, T(.030 * math.cos(math.radians(a)), .030 * math.sin(math.radians(a)), .085) @ RZ(a) @ RY(r.uniform(20, 60)), .017)
    scatter(b, 6, .035, .092, lambda x, y, z, i: b.add(tube([(.012 * math.cos(a), .012 * math.sin(a), 0) for a in np.linspace(0, 5.6, 14)], .0016, 5), "Eggplant", T(x, y, z) @ RX(r.uniform(-30, 30)))); scatter(b, 5, .04, .088, lambda x, y, z, i: b.add(ball(.012, .015, i), "Interior", T(x, y, z)))
def lath(b, m, r): 
    with b.push(m): b.add(lathe([(r, 0), (r, .004)], 20), "Stem"); b.add(lathe([(r * .9, .0043), (.001, .0045)], 20, cap=False), "CropsCuke", b=.8); [b.add(stone(.0045, .002, .001, k, 2, 1), "Crumb", RZ(k * 45) @ T(r * .5, 0, .0044)) for k in range(8)]
def tomatohalf(b, m, d):
    with b.push(m): b.add(lathe([(.001, 0), (d * .30, d * .06), (d * .46, d * .22), (d * .5, d * .42), (d * .485, d * .44)], 20, 80, cap=False), "Tomato"); b.add(lathe([(d * .485, d * .44), (.001, d * .445)], 20, cap=False), "SauceRed", b=.9); [b.add(stone(d * .20, d * .30, d * .04, k, 3, 1), "PepperYellow", RZ(k * 120) @ T(d * .24, 0, d * .435)) for k in range(3)]
@asset("SM_Food_GrilledCorn_Plated")
def gcorn(b):
    r = b.r; old(b, "SM_Restaurant_SidePlate")
    for y, a in ((-.026, 12), (.028, 4)):
        with b.push(T(-.075, y, .034) @ RZ(a) @ RY(90)): cob(b, .155, .046, False); [b.add(stone(.004, .010, .030, i, 3, .8, .1), "Interior", RZ(r.uniform(0, 360)) @ T(.0205, 0, r.uniform(.02, .11))) for i in range(12)]
    b.add(box(.024, .024, .010, .004), "Cheese", T(.0, -.026, .058) @ RZ(20)); scatter(b, 14, .05, .055, lambda x, y, z, i: b.add(rock(.0022, i, 2), "LeafSolid", T(x, y * .6, z))); lemonwedge(b, T(.045, .062, .012) @ RZ(30))
def lemonwedge(b, m):
    with b.push(m): P = [(.026 * math.cos(t), 0, .015 * math.sin(t)) for t in np.linspace(0, pi, 9)]; b.add(stone(.050, .022, .020, 3, 6, .9, .02, 85), "Lemon"); b.add(stone(.044, .010, .017, 3, 6, .8, .02, 85), "PepperYellow", T(0, -.008, .004), b=1)
@asset("SM_Food_PumpkinSoup_Plated")
def psoup(b): old(b, "SM_Restaurant_SoupBowl"); soup(b, "SoupPumpkin"); b.add(tube([((.010 + .0065 * a) * math.cos(a), (.010 + .0065 * a) * math.sin(a), .0530) for a in np.linspace(0, 7.2, 50)], .0022, 6), "Cream", S(1, 1, 1)); scatter(b, 13, .04, .053, lambda x, y, z, i: b.add(stone(.012, .0065, .003, i, 4, 1, .02, 85), "Stem", T(x, y, z) @ RZ(b.r.uniform(0, 360)))); [L(b, .026, .036, 9, T(.004, 0, .054) @ RZ(k * 100), "CropsYoung", lift=62, droop=30, cup=.5, nu=2, nv=4) for k in range(3)]; scatter(b, 8, .05, .0525, lambda x, y, z, i: b.add(ball(.004, .001, i, 3), "OilGold", T(x, y, z)))
def pastabed(b, mat, z=.028, r=.070): b.add(wobble(lathe([(r, z - .006), (r * .8, z + .002), (.001, z + .006)], 32, 80, cap=False), .004, 26), mat)
def parm(b, R, z, n=26): scatter(b, n, R, z, lambda x, y, z_, i: b.add(box(.012, .003, .0012, .0004), "Crumb", T(x, y, z_) @ RZ(b.r.uniform(0, 360)) @ RX(b.r.uniform(-30, 30))), .006)
@asset("SM_Food_GnocchiPomodoro_Plated")
def gnocchi(b):
    r = b.r; old(b, "SM_Restaurant_PastaBowl"); pastabed(b, "SauceRed", .026)
    for i in range(36): a, t = i * 2.4, i / 36; q = .062 * math.sqrt(1 - t); g = stone(.026, .018, .016, i, 6, .95, .04, 85).warp(lambda V: V + np.stack([V[:, 0] * 0, V[:, 0] * 0, .0011 * np.sin(V[:, 0] * 900) * (V[:, 2] > .010)], 1), 60); b.add(g, "Pasta", T(q * math.cos(a), q * math.sin(a), .024 + .024 * t) @ RZ(r.uniform(0, 360)) @ RX(r.uniform(-20, 20))); i % 3 == 0 and b.add(wobble(stone(.030, .022, .007, i, 5, 1, .2, 85), .003, 50), "SauceRed", T(q * math.cos(a), q * math.sin(a), .036 + .024 * t))
    parm(b, .04, .056); basil(b, 0, 0, .060)
def layered(b, w, d, layers, z=.010):
    """Baked slab with visible layers: (material, height, overhang)."""
    for i, (m, h, o) in enumerate(layers): b.add(wobble(box(w + o, d + o, h, min(.004, h * .4), 12), .0016, 60, i), m, T(0, 0, z)); z += h * .94
    return z
@asset("SM_Food_Parmigiana_Plated")
def parmigiana(b): old(b, "SM_Restaurant_DinnerPlate"); b.add(wobble(stone(.16, .13, .004, 2, 7, .9, .2, 85), .003, 30), "SauceRed", T(0, 0, .009)); z = layered(b, .098, .078, [("Eggplant", .008, .004), ("SauceRed", .004, .006), ("CheeseWhite", .006, .003), ("Eggplant", .008, .004), ("SauceRed", .005, .006), ("CheeseWhite", .006, .004), ("Eggplant", .008, .002), ("SauceRed", .005, .004), ("Cheese", .005, 0)]); [b.add(wobble(stone(.022, .018, .006, i, 5, 1, .15, 85), .002, 60), ("CheeseWhite", "Bread", "SauceRed")[i % 3], T(-.034 + .023 * (i % 4), -.024 + .024 * (i // 4), z - .003)) for i in range(12)]; basil(b, .004, 0, z + .002, .036)
@asset("SM_Food_GardenLasagna_Plated")
def lasagna(b): old(b, "SM_Restaurant_DinnerPlate"); b.add(wobble(stone(.16, .13, .004, 2, 7, .9, .2, 85), .003, 30), "SauceRed", T(0, 0, .009)); z = layered(b, .100, .080, [("Pasta", .004, .006), ("SauceGreen", .006, .002), ("Cream", .005, .004), ("Pasta", .004, .006), ("SauceRed", .007, .002), ("Cream", .004, .004), ("Pasta", .004, .006), ("SauceGreen", .006, .002), ("Cream", .005, .004), ("Pasta", .004, .006), ("Cheese", .007, .002)]); [b.add(wobble(stone(.020, .016, .005, i, 5, 1, .15, 85), .002, 60), ("Bread", "CheeseWhite", "Bread")[i % 3], T(-.036 + .024 * (i % 4), -.026 + .026 * (i // 4), z - .003)) for i in range(12)]; tomatohalf(b, T(.082, -.04, .012) @ RY(20), .026); tomatohalf(b, T(.088, -.010, .012) @ RY(-20), .024); basil(b, 0, 0, z + .001, .034)
@asset("SM_Food_StuffedPeppers_Plated")
def speppers(b):
    old(b, "SM_Restaurant_DinnerPlate"); b.add(wobble(stone(.15, .11, .004, 2, 7, .9, .2, 85), .003, 30), "SauceRed", T(0, 0, .009))
    for x, y, m, k in ((-.043, .012, "Tomato", 0), (.044, .016, "PepperYellow", 40), (.002, -.046, "TomatoGreen", 80)):
        with b.push(T(x, y, .010) @ RZ(k)):
            n = 32; P = np.array([[(q * (1 - .10 * abs(math.cos(2 * a)) ** 6) * math.cos(a), q * (1 - .10 * abs(math.cos(2 * a)) ** 6) * math.sin(a), z) for a in np.arange(n) * 2 * pi / n] for q, z in ((.012, .002), (.026, .001), (.034, .012), (.038, .034), (.034, .054), (.031, .057), (.029, .053), (.030, .046))]); b.add(grid(P, closed_u=True, angle=70), m); b.add(wobble(stone(.060, .060, .030, 3, 7, 1, .10, 85), .006, 90), "Bread", T(0, 0, .038), b=.9); scatter(b, 34, .024, .060, lambda x_, y_, z_, i: b.add(rock(.0042, i, 2), ("SauceRed", "LeafSolid", "Bread", "Cheese")[i % 4], T(x_, y_, z_)), .008); basil(b, 0, 0, .068, .018)
def strands(b, n, mat, w=0., R=.055, z=.028, h=.030):
    r = b.r
    for i in range(n):
        a0 = r.uniform(0, 2 * pi); q = R * r.uniform(.35, 1); zz = z + h * (1 - (q / R) ** 2) * r.uniform(.5, 1); sp = r.uniform(3.2, 5.2); P = [(q * (1 + .10 * math.sin(3 * t + i)) * math.cos(a0 + t) + .008 * math.sin(i), q * (1 + .10 * math.sin(2 * t + i)) * math.sin(a0 + t) + .008 * math.cos(i), zz + .004 * math.sin(4 * t + i)) for t in np.linspace(0, sp, 22)]
        if w: P = np.array(P); b.add(grid(np.stack([P + [0, 0, w / 2], P * [.95, .95, 1] - [0, 0, w / 2]]).transpose(0, 1, 2), angle=80, flip=True), mat); b.add(grid(np.stack([P + [0, 0, w / 2], P * [.95, .95, 1] - [0, 0, w / 2]]) * [.985, .985, 1], angle=80), mat)
        else: b.add(tube(P, .0021, 6), mat)
@asset("SM_Food_TruffleTagliatelle_Plated")
def truffle(b):
    r = b.r; old(b, "SM_Restaurant_PastaBowl"); pastabed(b, "Cream", .024); strands(b, 58, "Pasta", .007)
    for i in range(9): a = i * 2.4; q = .036 * math.sqrt(i / 9); b.add(lathe([(.012, 0), (.0125, .0008), (.012, .0016)], 14), "Truffle", T(q * math.cos(a), q * math.sin(a), .062 - .10 * q) @ RZ(r.uniform(0, 360)) @ RX(r.uniform(12, 42)))
    parm(b, .045, .058, 16); [b.add(tube([(0, 0, 0), (.012, .004, .004), (.024, .002, .012)], .0009, 4), "Stem", T(0, 0, .064) @ RZ(k * 80)) for k in range(4)]
@asset("SM_Food_PestoSpaghetti_Plated")
def pestospaghetti(b):
    r = b.r; old(b, "SM_Restaurant_PastaBowl"); pastabed(b, "SauceGreen", .024); strands(b, 74, "PastaPesto")
    for i in range(14): a = i * 2.4; q = .040 * math.sqrt(i / 14); b.add(wobble(stone(.022, .016, .006, i, 5, 1, .2, 85), .003, 50), "SauceGreen", T(q * math.cos(a), q * math.sin(a), .060 - .10 * q) @ RZ(r.uniform(0, 360)))
    for i in range(5): a = i * 1.26 + .4; b.add(stone(.021, .021, .019, i, 6, 1, .03, 85), "Tomato", T(.052 * math.cos(a), .052 * math.sin(a), .040), dirt=0)
    for i in range(12): b.add(stone(.0075, .0040, .0036, i, 4, 1, .05, 85), "Crumb", T(r.uniform(-.042, .042), r.uniform(-.042, .042), .058) @ RZ(r.uniform(0, 360)))
    parm(b, .045, .060, 16); basil(b, 0, 0, .064)
@asset("SM_Food_LemonRavioli_Plated")
def ravioli(b):
    r = b.r; old(b, "SM_Restaurant_PastaBowl"); pastabed(b, "Cream", .024)
    def rav(m):
        with b.push(m):
            g = np.linspace(-1, 1, 17); P = np.array([[(x * .021 * (1 + .03 * math.sin(y * 28) * (abs(x) > .98)), y * .021 * (1 + .03 * math.sin(x * 28) * (abs(y) > .98)), .0022 + .0105 * max(0, 1 - max(abs(x), abs(y)) ** 3 * 1.65) ** .6) for x in g] for y in g]); b.add(grid(P, angle=60), "Pasta"); b.add(grid(P * [1, 1, -.25], angle=60, flip=True), "Pasta")
    for i, (x, y, z) in enumerate(((-.042, .012, 0), (.0, .044, 0), (.044, .012, 0), (.026, -.038, 0), (-.028, -.036, 0), (.002, .004, .006), (-.020, .018, .015), (.022, .010, .016))): rav(T(x, y, .030 + z) @ RZ(r.uniform(0, 90)) @ RX(r.uniform(-14, 14)) @ RY(r.uniform(-14, 14)))
    [b.add(tube([(0, 0, 0), (.006, .003, .002), (.013, 0, .001)], .0011, 4), "Lemon", T(r.uniform(-.045, .045), r.uniform(-.045, .045), .052) @ RZ(r.uniform(0, 360))) for _ in range(16)]; lemonslice(b, T(.052, -.028, .040) @ RZ(-30) @ RX(38), .022); basil(b, .0, .004, .060, .028)


# ------------------------------------------------------------------ dressing for the dining rooms
@asset("SM_SI_PendantLamp")
def pendant(b):
    """Pivot at the ceiling. The bulb sits 1.32 m below it."""
    b.add(lathe([(.001, 0), (.055, 0), (.055, -.012), (.020, -.040), (.001, -.042)][::-1], 18, 40), "Brass"); b.add(tube([(0, 0, -.03), (.002, 0, -.6), (0, 0, -1.10)], .005, 6), "Iron")
    b.add(lathe([(.022, -1.08), (.034, -1.10), (.036, -1.15), (.030, -1.16)][::-1], 18, 40), "Brass"); P = [(.034, -1.14), (.070, -1.155), (.15, -1.20), (.205, -1.27), (.215, -1.30), (.211, -1.302)]; b.add(lathe(P[::-1], 32, 50, cap=False), "EnamelGreen"); b.add(lathe([(q * .97, z - .003) for q, z in P], 32, 50, cap=False), "EnamelCream"); b.add(ball(.072), "LampGlow", T(0, 0, -1.29))
@asset("SM_SI_WineRack")
def winerack(b):
    r = b.r; w, d, h = 1.5, .40, 1.95
    for x in (-.72, 0, .72): plank(b, .045, d, h, "Chestnut", T(x, 0, 0), .003, .010)
    for z in (.05, .52, .94, 1.36, 1.90): plank(b, w, d, .035, "Chestnut", T(0, 0, z), .003, .010)
    b.add(box(w, .015, h - .1, .004), "Chestnut", T(0, d / 2 - .01, .05))
    for j, z in enumerate((.085, .555, .975)):
        for sx in (-.36, .36):
            for i in range(10): q = i % 5; k = i // 5; x = sx - .27 + q * .125 + .06 * k; zz = z + .043 + k * .105; r.random() < .86 and (bottle(b, T(x, .13, zz) @ RX(90), .29, .040, "GreenGlass"), b.add(lathe([(.0145, .262), (.0150, .292), (.001, .294)], 10), r.choice(["PaintRed", "Brass", "Interior"]), T(x, .13, zz) @ RX(90)))
    for i in range(9): x = -.62 + i * .155; bottle(b, T(x, .02 + .05 * (i % 2), 1.395), .30, .038, "GreenGlass" if i % 3 else "OilGold"); i % 3 and b.add(lathe([(.0395, .07), (.0395, .15)], 18, cap=False), "Paper", T(x, .02 + .05 * (i % 2), 1.395))
    for x, k in ((-.45, 1.), (.40, .8)): b.add(lathe([(.001, 0), (.09 * k, 0), (.15 * k, .10 * k), (.14 * k, .20 * k), (.07 * k, .27 * k), (.08 * k, .30 * k), (.065 * k, .30 * k), (.05 * k, .26 * k)], 24, 60), "Terracotta" if k == 1 else "Ceramic", T(x, 0, 1.935))
    b.ground(.12, .5)
@asset("SM_SI_Sideboard")
def sideboard(b):
    r = b.r; w, d, h = 1.7, .48, .90
    for x in (-.8, .8):
        for y in (-.19, .19): plank(b, .07, .07, .16, "Chestnut", T(x, y, 0), .002, .010)
    b.add(box(w - .04, d - .04, h - .20, .010), "PaintGreen", T(0, 0, .14)); plank(b, w + .06, d + .05, .045, "Oak", T(0, 0, h - .05), .003, .012)
    for i in range(3):
        x = (i - 1) * .55; b.add(box(.51, .022, .15, .006), "PaintGreen", T(x, -.225, .67)); b.add(box(.40, .010, .07, .004), "PaintGreen", T(x, -.238, .71)); b.add(ball(.026), "Brass", T(x, -.255, .735)); b.add(box(.51, .022, .47, .006), "PaintGreen", T(x, -.225, .17)); [b.add(box(.07, .012, .34, .004), "PaintGreen", T(x + (k - 1.5) * .085, -.238, .235)) for k in range(4)]; b.add(ball(.024), "Brass", T(x + .20, -.250, .45))
    for i in range(6): old(b, "SM_Restaurant_DinnerPlate", T(-.58, -.02, h + i * .011))
    for i in range(4): old(b, "SM_Restaurant_SidePlate", T(-.29, .03, h + i * .010))
    old(b, "SM_Restaurant_SoupBowl", T(.02, 0, h)); bottle(b, T(.30, .06, h), .28, .034); bottle(b, T(.40, .0, h), .24, .030, "OilRed" if "OilRed" in MATS else "OilGold")
    with b.push(T(.63, .02, h) @ S(.62)): env.pot(b, .13, .22); env.geranium(b, .20, .13)
    b.ground(.14, .5)
def _frame(b, m, w, h, kind, mat="Oak"):
    r = b.r
    with b.push(m):
        for s in (-1, 1): b.add(box(.035, .030, h, .006), mat, T(s * (w / 2 - .017), -.018, -h / 2)); b.add(box(w, .030, .035, .006), mat, T(0, -.0181, s * (h / 2 - .017) - .0175))
        b.add(box(w - .05, .010, h - .05, .002), "Paper", T(0, -.008, -h / 2 + .025)); W, H = w - .15, h - .15
        if kind == "hills":
            b.add(box(W, .002, H, .0005), "PaintSky", T(0, -.0145, -H / 2)); b.add(lathe([(.055, 0), (.055, .001), (.001, .0012)], 20), "Lemon", T(W * .22, -.0157, H * .22) @ RX(90))
            for k, (mt, z0, a) in enumerate((("PaintSage", -.02, .05), ("LeafSolid", -.09, .04), ("PaintGreen", -.17, .03))): X = np.linspace(-W / 2, W / 2, 22); Z = np.maximum(-H / 2, np.minimum(H * .3, (z0 + a * np.sin(X * 14 + k * 2.1) + .3 * a * np.sin(X * 31 + k)) * H / .42)); b.add(grid(np.array([[(x, -.0158 - k * .0008, -H / 2) for x in X], [(x, -.0158 - k * .0008, z) for x, z in zip(X, Z)]]), angle=80), mt)
        else:
            b.add(box(W, .002, H, .0005), "PaintCream", T(0, -.0145, -H / 2))
            if kind == "lemon": b.add(stone(W * .5, .012, H * .42, 3, 7, 1, .02, 85), "Lemon", T(0, -.017, -H * .28)); [b.add(leaf(W * .30, W * .52, 9, lift=20, droop=20, nu=2, nv=4), "Crops", T(0, -.022, H * .14) @ RY(a) @ RZ(0)) for a in (-65, 60)]
            if kind == "basil": [b.add(leaf(W * .42, W * .52, 6, lift=4, droop=6, nu=2, nv=4), "CropsBasil", T(0, -.020 - .001 * i, -H * .36 + .03 * i) @ RY(a)) for i, a in enumerate((-32, 30, 0))]
@asset("SM_SI_PictureSet_A")
def picA(b): _frame(b, T(-.30, 0, .10), .44, .56, "lemon"); _frame(b, T(.24, 0, .16), .50, .40, "hills", "Chestnut"); _frame(b, T(.20, 0, -.24), .30, .36, "basil")
@asset("SM_SI_PictureSet_B")
def picB(b): _frame(b, T(0, 0, .05), 1.05, .72, "hills")
@asset("SM_SI_WallPlates")
def plates(b): [old(b, n, T(x, -.004, z) @ RX(90) @ S(k)) for n, x, z, k in (("SM_Restaurant_DinnerPlate", 0, .10, 1.35), ("SM_Restaurant_SidePlate", -.36, .20, 1.3), ("SM_Restaurant_SidePlate", .36, .22, 1.3), ("SM_Restaurant_DinnerPlate", -.30, -.17, 1.), ("SM_Restaurant_DinnerPlate", .31, -.15, 1.05), ("SM_Restaurant_SidePlate", 0, -.24, 1.05))]
@asset("SM_SI_GarlicBraid")
def braid(b):
    r = b.r; b.add(tube([(0, -.02, .06), (0, -.03, 0), (0, -.045, -.7)], .012, 8, wob=.25), "StemGold")
    for i in range(15): a = i * 137.5; b.add(lathe([(.004, 0), (.022, .003), (.033, .018), (.028, .036), (.010, .050), (.005, .060)], 14, 80), "Garlic", T(.030 * math.cos(a), -.055 - .012 * abs(math.sin(a)), -.10 - .042 * i) @ RY(r.uniform(-60, 60)) @ RX(r.uniform(30, 80)))
    b.add(tube([(math.cos(a) * .016, -.03 + math.sin(a) * .016, .02) for a in np.linspace(0, 6.3, 12)], .003, 5), "Rope")
@asset("SM_SI_Planter_Olive")
def planterolive(b):
    env.pot(b, .24, .44); r = b.r
    with b.push(T(0, 0, .40)): env.tree(b, 1.45, (.46, .45, .50), .50, .032, "BarkOlive", 0, .20, 210, 5, None, 1.2, 1.0)
    b.ground(.12, .5)


@asset("SM_SI_TableCenter")
def tablecenter(b):
    """Small middle-of-table set that leaves the four place settings free: herb pot, salt, pepper and a candle glass."""
    r = b.r; env.pot(b, .034, .060); [b.add(leaf(.060, .075, 6, lift=14 + 9 * (i % 4), droop=34, cup=.25, nu=2, nv=4), "CropsBasil", T(0, 0, .052) @ RZ(i * 137.5), b=r.uniform(.3, 1)) for i in range(11)]
    for x, m in ((.075, "SaltGrain"), (.105, "Interior")): M = T(x, .035 * (1 if x < .1 else -.1), 0); b.add(lathe([(.012, 0), (.0135, .004), (.0125, .040), (.0115, .044)], 14, 50, cap=False), "GlassClear", M); b.add(lathe([(.001, .003), (.0112, .003), (.0106, .030), (.001, .031)], 12), m, M); b.add(lathe([(.0122, .043), (.0130, .046), (.0100, .055), (.001, .057)], 14, 50), "Steel", M)
    M = T(-.085, .01, 0); b.add(lathe([(.020, 0), (.026, .004), (.030, .050), (.0285, .050), (.0245, .008), (.001, .006)], 20, 50, cap=False), "GlassClear", M); b.add(lathe([(.001, .007), (.017, .007), (.017, .030), (.001, .031)], 16), "Cream", M); b.add(lathe([(.001, .033), (.0045, .038), (.0030, .047), (.0004, .056)], 8, 80), "Flame2", M)
@asset("SM_SI_Curtains")
def curtains(b):
    """Linen pair on an iron rod for a 1.0 to 1.1 m window. Pivot on the wall, at the sill, centred; the room is on -Y."""
    r = b.r; b.add(tube([(-.92, -.085, 1.66), (.92, -.085, 1.66)], .011, 9), "Iron"); [b.add(ball(.040), "Brass", T(s * .935, -.085, 1.64)) for s in (-1, 1)]; [b.add(tube([(s * .80, 0, 1.62), (s * .80, -.05, 1.63), (s * .80, -.085, 1.66)], .008, 7), "Iron") for s in (-1, 1)]
    for s in (-1, 1):
        nz, nx = 26, 44; P = np.zeros((nz, nx, 3))
        for j in range(nz):
            t = j / (nz - 1); z = 1.65 - 2.30 * t; tie = math.exp(-((t - .60) / .20) ** 2); wd = .40 * (1 - .62 * tie) + .05 * t; x0 = .88 + .02 * tie
            for i in range(nx): u = i / (nx - 1); P[j, i] = (s * (x0 - wd * u), -.085 - .030 * math.sin(u * 2 * pi * 5.5 + .6 * math.sin(t * 5 + s)) * (1 - .45 * tie) - .012 * math.sin(u * 23 + t * 4), z)
        b.add(grid(P, angle=85, flip=s < 0), "Linen", b=.5); b.add(grid(P + [0, .003, 0], angle=85, flip=s > 0), "Linen", b=.5); b.add(tube([(s * (.90 - .155 * q), -.125 + .05 * abs(q * 2 - 1) ** 2, .27 - .02 * math.sin(q * 3)) for q in np.linspace(0, 1, 9)], .014, 8), "ClothRed"); [b.add(tube([(s * (.89 - .40 * k / 6), -.085 + .012 * math.cos(a), 1.66 + .016 * math.sin(a)) for a in np.linspace(0, 6.28, 10)], .003, 5), "Brass") for k in range(7)]


def build(name): b = Build(name, seed=sum(map(ord, name))); REG[name](b); return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]
    for name in REG:
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); st = export(build(name), out); (out / (name + ".json")).write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
