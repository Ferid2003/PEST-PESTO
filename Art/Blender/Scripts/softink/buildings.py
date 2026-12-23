"""Soft Ink buildings for L_Valley. Plan metres, north +y, the same coordinates as valley.py, so every mesh is placed at the world origin
(the mill sails and boats excepted: they pivot on their own hub or keel)."""
import sys
import env
from arch import *
from terrain import H as GH
from env import wallstones, post, tiles, tree

REG = {}
def asset(name, replaces=()):
    def d(fn): REG["SM_SI_" + name] = (fn, replaces); return fn
    return d


def letters(b, text, M, size, mat="Brass", depth=.022, font=None):
    """Raised lettering, centred, facing -Y."""
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size; c.extrude = depth / 2; c.bevel_depth = size * .012; c.bevel_resolution = 1; c.resolution_u = 3; c.align_x = "CENTER"; c.align_y = "CENTER"
    f = Path(__file__).resolve().parents[2] / "SoftInk" / "Fonts" / "sign.ttf"
    if f.exists(): c.font = bpy.data.fonts.load(str(f), check_existing=True)
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.array([v.co for v in me.vertices]); p = Prim(V, [list(q.vertices) for q in me.polygons], angle=30).boxuv(0); b.add(p, mat, M @ RX(90)); bpy.data.objects.remove(o)


def awning(b, w, u, v, W, out=1.0, drop=.42):
    """Striped cloth awning with a scalloped edge."""
    n = round(W / .22); r = []
    with b.push(on(w, u, v)):
        for i in range(n):
            x0, x1 = -W / 2 + i * W / n, -W / 2 + (i + 1) * W / n; m = "ClothRed" if i % 2 else "Linen"; P = [[(x, -out * t, -drop * t - .05 * math.sin(pi * t)) for x in (x0, x1)] for t in np.linspace(0, 1, 6)]
            g = grid(np.array(P), angle=60, flip=True); b.add(g, m); b.add(Prim(g.V, [f[::-1] for f in g.L.reshape(-1, 4)], g.UV.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)).warp(lambda V: V - [0, 0, .006]), m)
            k = 6; e = [(x0 + (x1 - x0) * i_ / k, -out - .004, -drop - (.15 + .05 * math.sin(pi * i_ / k))) for i_ in range(k + 1)]; F = [(x0, -out - .004, -drop), *e, (x1, -out - .004, -drop)]; f = list(range(len(F))); b.add(Prim(F, [f]), m); b.add(Prim(F, [f[::-1]]).warp(lambda V: V + [0, .006, 0]), m)
        for s in (-1, 1): b.add(tube([(s * W / 2, 0, -.02), (s * W / 2, -out, -drop)], .012, 7), "Iron"); b.add(tube([(s * W / 2, 0, -drop - .3), (s * W / 2, -out, -drop)], .012, 7), "Iron")


def cottage(b, x, y, z, w, d, h, mat="Plaster", shut="PaintGreen", front="S", arch=False, doorw=1.25, doorh=2.2, rise=None, hip=.58, chim=None, barn=False, win=True, boxes=True, seed=0, foot=.5, wins=None, pots=True):
    """A small estate building: plastered walls on a stone foot, tiled hip roof. `front` is the door side."""
    X0, X1, Y0, Y1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2; t = .34; sides = dict(S=((X0, Y0), (X1, Y0)), E=((X1, Y0), (X1, Y1)), N=((X1, Y1), (X0, Y1)), W=((X0, Y1), (X0, Y0))); r = b.r
    for k, (a, c) in sides.items():
        L = math.dist(a, c); n = np.array([(c[1] - a[1]) / L, -(c[0] - a[0]) / L]); dv = np.array([(c[0] - a[0]) / L, (c[1] - a[1]) / L]); ai = np.array(a) - n * t / 2; ci = np.array(c) - n * t / 2; op, items = [], []
        if k == front:
            dw, dh = (min(3.2, L * .42), min(3.1, h - .35)) if barn else (doorw, min(doorh, h - .3)); op.append((L / 2 - dw / 2, L / 2 + dw / 2, 0, dh, arch and not barn)); items.append(("d", L / 2, dw, dh))
        if win:
            W, Hw = (.95, 1.25) if h > 2.9 else (.6, .7); sill = min(.98, h - Hw - .55); side = ([L * .19, L * .81] if L > 5 else []) if k == front else ([L * .3, L * .7] if L > 7 else [L / 2] if L > 3 else []); side = wins.get(k, side) if wins else side
            for u in side: op.append((u - W / 2, u + W / 2, sill, sill + Hw)); items.append(("w", u, W, Hw, sill))
        ww = wall(b, ai, ci, z, z + h, t, op, mat)
        for it in items:
            if it[0] == "w": window(b, ww, it[1], it[4], it[2], it[3], mat=shut, box_=boxes and r.random() < .5 and k in (front, "S", "E"), lintel=r.choice(["stone", "wood"]) if h > 2.9 else "wood")
            elif barn:
                dw, dh = it[2], it[3]
                for s in (-1, 1): door(b, ww, it[1] + s * dw / 4, dw / 2, dh, mat=shut, surround=False, step=False)
                with b.push(on(ww, it[1], 0)):
                    plank(b, dw + .7, .20, .26, "Chestnut", T(0, .02, dh), .008, .016)
                    for s in (-1, 1):
                        for j in range(7): q = .26 if j % 2 else .36; b.add(stone(q, .16, dh / 7 - .006, r.randint(0, 99), 4, .10, .03), "Limestone", T(s * (dw / 2 + q / 2), .0, j * dh / 7))
            else: door(b, ww, it[1], it[2], it[3], arch, shut)
        sk = [(o[0] - .32, o[1] + .32) for o in op if o[2] < .1]; plinth(b, np.array(a), np.array(c), z - .15, foot + .15, skip=sk)
        if k == front and pots and not barn:
            for s in (-1, 1):
                with b.push(on(ww, L / 2 + s * (items[0][2] / 2 + .62), 0) @ T(0, -.36, 0)): pot(b, .20, .34); geranium(b, .31, .19)
            lantern(b, on(ww, L / 2 + items[0][2] / 2 + .48, min(2.25, h - .35)))
    for sx in (-1, 1):
        for sy in (-1, 1): quoins(b, x + sx * w / 2, y + sy * d / 2, z + foot, z + h - .02, sx, sy)
    rise = rise or min(d, w) * .235; al = "y" if d > w * 1.05 else None; roof(b, x, y, z + h, w, d, rise, hip, along=al)
    if chim: chimney(b, x + chim[0] * w, y + chim[1] * d, z + h, z + h + rise + .5)


def shed(b, x, y, z, w, d, h, front="S", mat="WoodGrey", shut="PaintSage", rise=None, open_=False):
    """Timber outbuilding: corner posts, uneven upright boards, tiled gable roof."""
    X0, X1, Y0, Y1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2; r = b.r; sides = dict(S=((X0, Y0), (X1, Y0)), E=((X1, Y0), (X1, Y1)), N=((X1, Y1), (X0, Y1)), W=((X0, Y1), (X0, Y0))); along = d > w; rise = rise or min(w, d) * .27
    for k, (a, c) in sides.items():
        L = math.dist(a, c); W_ = dict(o=np.array(a), d=np.array([(c[0] - a[0]) / L, (c[1] - a[1]) / L]), n=np.array([(c[1] - a[1]) / L, -(c[0] - a[0]) / L]), z=z, t=0); n = max(3, round(L / .17)); gab = (k in "NS") == along; dw, dh = min(1.1, L * .4), min(2.0, h - .12)
        with b.push(on(W_, 0, 0)):
            for i in range(n):
                u = (i + .5) * L / n; top = h + (rise * (1 - abs(u - L / 2) / (L / 2)) if gab else 0) - .02; z0 = r.uniform(0, .04)
                if k == front:
                    if open_ and .1 * L < u < .9 * L: z0 = h - .42 + r.uniform(0, .03)
                    elif abs(u - L / 2) < dw / 2: z0 = dh
                if top - z0 > .05: plank(b, L / n - .008, .026, top - z0, mat, T(u, .02 + r.uniform(-.004, .004), z0), .004, .004, 3)
            for v in ((.02,) if k == front else (.02, h * .5)): plank(b, L, .07, .10, "Chestnut", T(L / 2, .07, v), .003)
            plank(b, L + .1, .12, .14, "Chestnut", T(L / 2, .05, h - .14), .004, .012)
            if L > 2.6 and k != front: b.add(box(.62, .03, .52, .006), "GlassPane", T(L / 2, -.002, h * .5)); [plank(b, *q, "PaintCream", T(*p), .002) for q, p in (((.74, .05, .07), (L / 2, -.012, h * .5 - .07)), ((.74, .05, .07), (L / 2, -.012, h * .5 + .52)), ((.07, .05, .52), (L / 2 - .335, -.012, h * .5)), ((.07, .05, .52), (L / 2 + .335, -.012, h * .5)), ((.03, .04, .52), (L / 2, -.012, h * .5)))]
        if k == front and not open_: door(b, W_, L / 2, dw, dh, mat=shut, surround=False, back=.01, step=False); [plank(b, .09, .06, dh, "Chestnut", on(W_, L / 2 + s * (dw / 2 + .04), 0), .002) for s in (-1, 1)]; plank(b, dw + .3, .07, .11, "Chestnut", on(W_, L / 2, dh), .003)
        b.add(stone(.30, .30, .30, r.randint(0, 99), 4, .2, .06), "FieldStone", T(a[0], a[1], z - .20)); plank(b, .13, .13, h, "Chestnut", T(a[0], a[1], z + .06), .004, .014)
    ln, sp = (d, w) if along else (w, d); o = .28
    with b.push(T(x, y, z + h) @ RZ(90 if along else 0)):
        L2, S2 = ln / 2 + o, sp / 2; e = -o * rise / S2
        for sg in (1, -1): slope(b, (-L2 * sg, -(S2 + o) * sg, e), (L2 * sg, -(S2 + o) * sg, e), (L2 * sg, 0, rise), (-L2 * sg, 0, rise))
        ridge(b, (-L2, 0, rise), (L2, 0, rise))


SOLID = [(40, 54, -5, 7), (53, 65, -22.9, -15.1), (13, 19, -23, -19), (12.5, 15.5, -.5, 2.2), (51.5, 56.5, -38.7, -35.3)]
def fence(b, x0, y0, x1, y1, gate=None, h=1.12):
    inside = lambda p: any(a - .25 < p[0] < c + .25 and e - .25 < p[1] < f + .25 for a, c, e, f in SOLID)
    for a, c, k in (((x0, y0), (x0, y1), "W"), ((x1, y0), (x1, y1), "E"), ((x0, y0), (x1, y0), "S"), ((x0, y1), (x1, y1), "N")):
        L = math.dist(a, c); n = math.ceil(L / 2.4); n += (k == gate and n % 2 == 0); P = [np.array([a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n]) for i in range(n + 1)]; Z = [GH(*p) for p in P]; o = {"W": (-.075, 0), "E": (.075, 0), "S": (0, -.075), "N": (0, .075)}[k]
        for i in range(n + 1):
            if inside(P[i]): continue
            post(b, P[i][0], P[i][1], Z[i] + h + b.r.uniform(-.03, .05), .125, z0=Z[i] - .25)
            if i == n or (k == gate and i == n // 2) or inside(P[i + 1]): continue
            for v in (.40, .84):
                p, q = np.array([*P[i], Z[i] + v]), np.array([*P[i + 1], Z[i + 1] + v]); m = (p + q) / 2; l = np.linalg.norm(q - p); M = look((m[0] + o[0], m[1] + o[1], m[2] + b.r.uniform(-.02, .02)), q - p); plank(b, .11, .036, l + .10, b.r.choice(["Chestnut", "Chestnut", "WoodGrey"]), M @ T(0, 0, -(l + .1) / 2), .010)


# ------------------------------------------------------------------ the trattoria
FZ = .09                                                                 # ground-floor level
@asset("Trattoria", ("B01  Trattoria  |  Sala and pantry", "B04  Shopfront, steps and railings", "Pest and Pesto  |  fascia", "B05  Evening glass"))
def trattoria(b):
    t = .30; q = t / 2
    # Sala, two storeys. Walls stand on the draft's outer faces: x -22..-10, y 8..20.
    win = lambda y, z: (y - 8 - .5, y - 8 + .5, z - FZ, z - FZ + 1.42)
    E = wall(b, (-10 - q, 8), (-10 - q, 20), FZ, 7, t, [(5.2, 6.8, 0, 2.42, True)] + [win(y, z) for y, z in ((10.1, .98), (17.9, .98), (10.1, 4.5), (17.9, 4.5))] + [(5.45, 6.55, 4.32 - FZ, 6.4 - FZ)])
    Sw = wall(b, (-22, 8 + q), (-10, 8 + q), FZ, 7, t, [(5.0, 6.6, 0, 2.42)] + [(x + 22 - .5, x + 22 + .5, 4.5 - FZ, 5.92 - FZ) for x in (-20.21, -17.61, -14.78, -12.17)])
    wall(b, (-10, 20 - q), (-22, 20 - q), FZ, 7, t, [(4.8, 7.2, 0, 2.5)]); Wu = wall(b, (-22 + q, 20), (-22 + q, 8), FZ, 7, t, [(7, 10, 1.05, 2.36), (4.6, 6.2, 0, 2.49)])
    for y, z in ((10.1, .98), (17.9, .98), (10.1, 4.5), (17.9, 4.5)): window(b, E, y - 8, z - FZ, 1.0, 1.42, box_=z > 2)
    for x in (-20.21, -17.61, -14.78, -12.17): window(b, Sw, x + 22, 4.5 - FZ, 1.0, 1.42, box_=x in (-17.61, -12.17))
    # front door: arch, open leaves folded back, lanterns
    voussoirs(b, on(E, 6, 2.42 - .8), .8, .27, .20, 13, legs=2.42 - .8)
    for s in (-1, 1):
        with b.push(on(E, 6 + s * .8, 0) @ T(0, .26, 0) @ RZ(90 if s < 0 else -90)): [b.add(box(.155, .046, 1.62 + .6 * (1 - (i / 5) ** 2) ** .5, .006, 3), "PaintGreen", T(s * -1 * (.08 + i * .158) * -1 * (1 if s < 0 else 1) * (1), 0, .01)) for i in range(5)]
        lantern(b, on(E, 6 + s * 1.55, 2.30), 1.1)
    # balcony door, balcony with stone brackets and iron rail
    with b.push(on(E, 6, 4.32 - FZ)):
        for s in (-1, 1): b.add(box(.06, .07, 2.06, .006), "Oak", T(s * .52, .15, 0)); b.add(box(.05, .06, 2.0, .006), "Oak", T(s * .03, .14, 0)); shutter(b, .57, 2.08, T(s * .60, -.035, 0) @ (RZ(-7) if s > 0 else RZ(187)))
        b.add(box(1.0, .012, 1.98, .002), "GlassPane", T(0, .16, 0)); b.add(box(1.1, .07, .06, .006), "Oak", T(0, .15, 2.0)); [b.add(box(.48, .034, .03, .004), "Oak", T(s * .27, .145, z)) for s in (-1, 1) for z in (.62, 1.3)]
        for i in range(5): b.add(stone(.27, .15, .22, i + 40, 4, .10, .03), "Limestone", T((i - 2) * .275, 0, 2.09))
    for i in range(8): b.add(box(4.5 / 8 - .008, 1.14, .13, .025), "Limestone", T(-9.44, 11.75 + (i + .5) * 4.5 / 8, 4.17) @ RZ(90))
    for y in (12.0, 13.3, 14.7, 16.0):
        for j, (l, h_) in enumerate(((.80, .16), (.52, .15), (.28, .14))): b.add(stone(l, .20, h_, 70 + j, 4, .12, .02), "Limestone", T(-10 + l / 2 - .02, y, 4.01 - j * .145))
    rail = [(-9.95, 11.80, 5.22), (-8.92, 11.80, 5.22), (-8.92, 16.20, 5.22), (-9.95, 16.20, 5.22)]
    for dz in (0, -.86): b.add(tube([(x, y, z + dz) for x, y, z in rail], .020 if dz == 0 else .012, 8), "Iron")
    for p, c in zip(rail, rail[1:]):
        p, c = np.array(p), np.array(c); n = max(2, round(np.linalg.norm(c - p) / .135))
        for i in range(n): m = p + (c - p) * i / n; b.add(tube([m, m - [0, 0, .88]], .0085, 6), "Iron"); i % 3 == 0 and b.add(lathe([(.001, -.022), (.022, 0), (.001, .022)], 8, 80, cap=False), "Brass", T(*(m - [0, 0, .44])))
    for y in (12.7, 14.0, 15.3):
        with b.push(T(-8.80, y, 4.82) @ RZ(90)): planter(b, 1.12, "Terracotta", n=1)
    # sign, awnings, quoins, string course, stone foot
    with b.push(on(E, 6, 3.02 - FZ)):
        b.add(box(4.35, .09, .80, .02), "Chestnut", T(0, -.05, 0)); b.add(box(4.17, .03, .64, .012), "PaintGreen", T(0, -.108, .08)); letters(b, "PEST & PESTO", T(0, -.135, .405), .46)
        for z in (.115, .675): b.add(box(4.0, .012, .018, .003), "Brass", T(0, -.126, z))
    for y in (10.1, 17.9): awning(b, E, y - 8, 3.02 - FZ, 2.2)
    for sx, sy, x, y in ((1, -1, -10, 8), (1, 1, -10, 20), (-1, -1, -22, 8), (-1, 1, -22, 20)): quoins(b, x, y, (FZ + .6) if sx > 0 else 4.2, 6.98, sx, sy)
    for i in range(16):
        if abs(8.375 + i * .75 - 14) > 2.4: b.add(stone(.10, .75, .17, 100 + i, 4, .12, .03), "Limestone", T(-9.98, 8.375 + i * .75, 3.86))
    plinth(b, (-10, 8), (-10, 20), -.05, .72, skip=[(4.9, 7.1)]); plinth(b, (-22, 8), (-10, 8), -.05, .72, skip=[(4.7, 6.9)]); door(b, Sw, 5.8, 1.6, 2.42, surround=True, open_=-97, back=.27)
    roof(b, -16, 14, 7, 12, 12, 2.55, .19); chimney(b, -19.2, 16.4, 7.6, 9.9, .72)
    # kitchen wing: one storey, roof terrace with parapet
    W = wall(b, (-32 + q, 20), (-32 + q, 8), FZ, 5.05, t, [(1.2, 2.8, 0, 2.35), (9.05, 10.65, 0, 2.35), (4.4, 5.6, 1.35, 2.55)]); K = wall(b, (-32, 8 + q), (-22, 8 + q), FZ, 5.05, t, [(3.1, 4.3, 1.1, 2.5), (6.3, 7.5, 1.1, 2.5)]); N = wall(b, (-22, 20 - q), (-32, 20 - q), FZ, 5.05, t, [(2.6, 3.8, 1.1, 2.5), (6.2, 7.4, 1.1, 2.5)])
    for w_, us in ((K, (3.7, 6.9)), (N, (3.2, 6.8))): [window(b, w_, u, 1.1, 1.2, 1.4, box_=w_ is K) for u in us]
    window(b, W, 5.0, 1.35, 1.2, 1.2, lintel="wood"); door(b, W, 2.0, 1.6, 2.35, open_=-95, back=.27); door(b, W, 9.85, 1.6, 2.35, open_=-95, back=.27)
    for x0, y0, x1, y1 in ((-32, 8, -22, 8), (-32, 20, -22, 20), (-32, 8, -32, 20)):       # parapet coping
        L = math.dist((x0, y0), (x1, y1)); n = round(L / .52); a = 0 if y0 == y1 else 90
        for i in range(n): f = (i + .5) / n; b.add(stone(L / n - .006, .42, .10, 200 + i, 4, .12, .03), "Limestone", T(x0 + (x1 - x0) * f + (.15 if a else 0), y0 + (y1 - y0) * f + (0 if a else .15 * (1 if y0 < 14 else -1)), 5.04) @ RZ(a))
    for sy, y in ((-1, 8), (1, 20)): quoins(b, -32, y, FZ + .6, 5.0, -1, sy)
    plinth(b, (-32, 20), (-32, 8), -.05, .72, skip=[(.9, 3.1), (8.75, 10.95)]); plinth(b, (-32, 8), (-22, 8), -.05, .72); plinth(b, (-22, 20), (-32, 20), -.05, .72); chimney(b, -30.5, 14.5, 4.0, 7.0, 1.0, "PlasterWarm")
    # floors, inner walls, ceilings with beams
    for p, c_, sk in (((-10.3, 8.3), (-10.3, 19.7), [(4.75, 6.65)]), ((-10.3, 19.7), (-21.7, 19.7), [(4.4, 7.0)]), ((-21.7, 19.7), (-21.7, 8.3), [(4.15, 6.05), (6.55, 9.85)]), ((-21.7, 8.3), (-10.3, 8.3), [(4.55, 6.45)])): wainscot(b, p, c_, FZ, sk)
    b.add(box(21.6, 11.6, .20, .01), "Mortar", T(-21, 14, -.14)); r = b.r; tl = .30
    for i in range(int(21.4 / tl)):
        for j in range(int(11.4 / tl)): x, y = -31.7 + (i + .5) * tl, 8.3 + (j + .5) * tl; b.add(FT, "FloorTile", T(x, y, FZ - .028 + r.uniform(-.0015, .0015)), b=r.random(), dirt=r.uniform(0, .15), wear=.4)
    wall(b, (-32, 16), (-22, 16), FZ, 3.86, .2, [(.7, 2.3, 0, 2.4)], "PlasterWhite"); b.add(box(11.7, 11.7, .10, .01), "Plaster", T(-16, 14, 3.92)); b.add(box(9.9, 11.7, .10, .01), "Plaster", T(-27, 14, 3.92))
    for i in range(8): plank(b, 11.5, .17, .20, "Chestnut", T(-16, 9.1 + i * 1.4, 3.72), .012, .014)
    for i in range(7): plank(b, .17, 11.5, .20, "Chestnut", T(-30.6 + i * 1.2, 14, 3.72), .012, .014)
    paving(b, -27.0, 14, 4.12, 9.6, 11.6, 9, (.34, .42), "Terracotta", gap=.01)
    for u0, u1 in ((7, 10),): plank(b, .46, 3.2, .07, "Oak", T(-21.85, 11.5, 1.12), .004, .015); plank(b, .34, 3.4, .20, "Chestnut", T(-21.85, 11.5, 2.42), .006, .015)
    for j in range(4):
        with b.push(T(-29.5 + 1.95 * j, 12.9, 4.12) @ RZ(90)): planter(b, 3.6 if j in (0, 3) else 1.4, "Terracotta", .42, .40, 10 if j % 2 else 9)
    b.ground(.45, .55)
FT = box(.292, .292, .03, .004)


@asset("Terrace", ("B02  Piazzetta and vine pergola",))
def terrace(b):
    r = b.r; paving(b, -6.25, 15, .088, 7.5, 18, 5); paving(b, -23, 4, .096, 18, 8, 6, hole=lambda x, y: x < -30.2 and y > .8)
    X = (-31.4, -27, -23, -19, -15)
    for x in X:
        for y in (.43, 7.61):
            b.add(stone(.46, .46, .50, r.randint(0, 99), 5, .14, .04), "Limestone", T(x, y, 0)); plank(b, .20, .20, 2.72, "Chestnut", T(x, y, .46), .010, .02); b.add(stone(.36, .36, .10, r.randint(0, 99), 4, .14, .03), "Limestone", T(x, y, .46))
            for s in (-1, 1): plank(b, .10, .10, .74, "Chestnut", T(x + s * .50, y, 2.62) @ RY(-s * 45) @ T(0, 0, -.16), .004, .01)
        plank(b, .17, 8.6, .22, "Chestnut", T(x, 4.02, 3.30), .02, .018)
    for y in (.43, 7.61): plank(b, 17.4, .18, .24, "Chestnut", T(-23.2, y, 3.10), .02, .018)
    for i in range(32): plank(b, .085, 8.5, .11, "Chestnut", T(-31.5 + i * .54, 4.02, 3.51), .016, .010)
    vine(b, -31.8, -14.6, -.2, 8.2, 3.62, 5200, .55)
    for x in X:                                                         # vine stems and leaf clumps up each post
        limb(b, (x + .16, .30, 0), (x + .05, .35, 3.6), .045, .025, "Bark", k=9, seg=7)
        for i in range(34): z = r.uniform(.5, 3.5); s = r.uniform(.17, .28); a = r.uniform(0, 360); leafy(b, leafcard(s, s, 15, .3, 2, .1), T(x + .08, .33, z) @ RZ(a) @ T(0, .13, 0) @ RX(-r.uniform(30, 80)), (x, .33, z - .3), .3, .7, r.uniform(.2, 1))
    for k in range(4): bulbs(b, (X[k], .43, 3.05), (X[k + 1], 7.61, 3.05), .35, 9); bulbs(b, (X[k], 7.61, 3.05), (X[k + 1], .43, 3.05), .35, 9)
    # outside stair to the roof terrace, stone treads on a plastered flank
    n = 20
    for i in range(n): b.add(stone(1.52, .40, .17, 300 + i, 5, .08, .02), "Limestone", T(-31.0, 1.02 + .345 * i, .10 + .2 * (i + 1) - .17)); b.add(box(1.44, .345, .2 * (i + 1) - .10, .01), "Plaster", T(-31.0, 1.02 + .345 * i, .04), b=.8)
    for s in (-1, 1): b.add(tube([(-31.0 + s * .72, .95, 1.15), (-31.0 + s * .72, 7.6, 5.0)], .018, 7), "Iron"); [b.add(tube([(-31.0 + s * .72, 1.02 + .69 * i, .3 + .4 * i), (-31.0 + s * .72, 1.02 + .69 * i, 1.19 + .4 * i)], .010, 6), "Iron") for i in range(10)]
    # piazzetta: menu board, bench, lamp poles with string lights, pots
    with b.push(T(-6.42, 11.86, .09) @ RZ(98)): menuboard(b)
    with b.push(T(-5.92, 17.56, .09) @ RZ(-90)): bench(b)
    for y in (7.0, 21.4):
        plank(b, .10, .10, 5.4, "Chestnut", T(-3.1, y, .09), .01, .014); b.add(stone(.42, .42, .30, 5, 5, .2, .04), "Limestone", T(-3.1, y, .05))
    for p, q in (((-9.85, 8.3, 6.0), (-3.1, 7.0, 5.35)), ((-3.1, 7.0, 5.35), (-9.85, 14, 6.75)), ((-9.85, 14, 6.75), (-3.1, 21.4, 5.35)), ((-3.1, 21.4, 5.35), (-9.85, 19.7, 6.0))): bulbs(b, p, q, .55, 11)
    for y in (12.35, 15.65, 19.25, 8.9):
        with b.push(T(-9.35, y, .09)): pot(b, .22, .38); geranium(b, .35, .21)
    for y in (10.4, 17.6):
        b.add(lathe([(.62, 0), (.66, .02), (.80, .40), (.86, .43), (.88, .55), (.86, .58), (.78, .58), (.75, .48)], 30, 35, cap=False), "Terracotta", T(-8, y, .09) @ S(.72, .72, .95)); b.add(lathe([(.77, .50), (.4, .53), (.001, .54)], 24, cap=False), "Soil", T(-8, y, .09) @ S(.72, .72, .95))
        with b.push(T(-8, y, .56)): tree(b, 2.05, (.62, .60, .62), .85, .045, "Bark", 1, .155, 620, 6, (env.lemonfruit(.034), 20, "Lemon"), .7, 1.0); [b.add(leafcard(.13, .15, 9 if k % 2 else 8, .1, 2), "Foliage", RZ(k * 37) @ T(0, .33, .03) @ RX(-24), b=r.uniform(.5, 1)) for k in range(26)]
    b.ground(.3, .5)


def menuboard(b):
    """A-board that reads the same from both sides."""
    lines = [b.r.uniform(.22, .36) for _ in range(6)]
    for s in (0, 180):
        with b.push(RZ(s) @ T(0, -.19, 0) @ RX(-11)):
            for x in (-.31, .31): plank(b, .05, .032, 1.18, "Oak", T(x, 0, 0), .003)
            for z in (.16, 1.10): plank(b, .66, .032, .07, "Oak", T(0, 0, z), .003)
            b.add(box(.57, .014, .88, .003), "Slate", T(0, 0, .225))
            letters(b, "Menu", T(0, -.010, .98), .15, "Chalk", .003)
            for i, w in enumerate(lines): b.add(box(w, .003, .012, .001), "Chalk", T(-.23 + w / 2, -.009, .82 - i * .095)); b.add(box(.05, .003, .012, .001), "Chalk", T(.20, -.009, .82 - i * .095))


def bench(b, L=1.9):
    for x in (-L / 2 + .2, L / 2 - .2):
        for y in (-.2, .2): plank(b, .07, .07, .42, "Chestnut", T(x, y, 0), .002)
        plank(b, .06, .52, .07, "Chestnut", T(x, 0, .36), .002); plank(b, .06, .06, .52, "Chestnut", T(x, .24, .42) @ RX(-10), .002)
    for i in range(4): plank(b, L, .115, .034, "Oak", T(0, -.19 + i * .127, .43), .004)
    for z in (.60, .76): plank(b, L, .03, .11, "Oak", T(0, .27 + (z - .6) * .18, z) @ RX(-10), .004)


# ------------------------------------------------------------------ courtyard and farm buildings
@asset("Cortile", ("C01  Cortile and workrooms",))
def cortile(b):
    paving(b, -43, 14, .085, 22, 24, 8, (.36, .74), "PavingField")
    def low(p, q, h=2.2):
        wall(b, p, q, 0, h, .30, mat="PlasterWarm"); L = math.dist(p, q); n = max(1, round(L / .40)); d = (np.array(q) - p) / L
        ridge(b, (*p, h + .06), (*(np.array(q)), h + .0601), .34); plinth(b, p, q, -.1, .5); plinth(b, q, p, -.1, .5)
    for p, q in (((-54, 2), (-54, 7.9)), ((-54, 16.1), (-54, 17.9)), ((-46, 26), (-54, 26)), ((-36, 26), (-44, 26)), ((-54, 2), (-42, 2)), ((-38, 2), (-32, 2)), ((-32, 2), (-32, 8)), ((-32, 20), (-32, 26))): low(p, q)
    cottage(b, -50, 22, .09, 7.9, 7.9, 3.6, "PlasterWarm", front="E", chim=(-.27, .23)); cottage(b, -50, 12, .09, 7.9, 7.9, 3.6, front="E", arch=True, chim=(-.27, .2)); cottage(b, -40, 23, .09, 8, 5.9, 3.3, front="S", shut="PaintSage"); b.ground(.4, .6)
@asset("Pantry", ())
def pantry(b):
    """Sala Due: the second dining room behind the sala, reached through the sala's north arch (x -17.2 to -14.8). The sala's own wall closes the south side."""
    t = .30; q = t / 2; h = 3.95; Y0, Y1 = 20., 28.9; r = b.r; win = lambda u: (u - .55, u + .55, 1.0, 2.45)
    E = wall(b, (-10 - q, Y0), (-10 - q, Y1), FZ, FZ + h, t, [win(2.15), (3.8, 5.1, 0, 2.3), win(6.9)]); N = wall(b, (-10, Y1 - q), (-22, Y1 - q), FZ, FZ + h, t, [win(2.4), win(9.6)]); W = wall(b, (-22 + q, Y1), (-22 + q, Y0), FZ, FZ + h, t, [win(2.3), win(6.4)])
    for w_, us in ((E, (2.15, 6.9)), (N, (2.4, 9.6)), (W, (2.3, 6.4))): [window(b, w_, u, 1.0, 1.1, 1.45, box_=w_ is E) for u in us]
    door(b, E, 4.45, 1.3, 2.3, open_=-97, back=.27); lantern(b, on(E, 5.55, 2.2))
    for x, sx in ((-10, 1), (-22, -1)): quoins(b, x, Y1, FZ + .6, FZ + h - .02, sx, 1)
    plinth(b, (-10, Y0), (-10, Y1), -.05, .72, skip=[(3.55, 5.35)]); plinth(b, (-10, Y1), (-22, Y1), -.05, .72); plinth(b, (-22, Y1), (-22, Y0), -.05, .72); roof(b, -16, 24.6, FZ + h, 12, 8.6, 2.0, .0, along=None); chimney(b, -16, 28.35, FZ + h - .3, FZ + h + 2.3, .8)
    b.add(box(11.6, 9.0, .20, .01), "Mortar", T(-16, 24.4, -.14))
    for i in range(38):
        for j in range(29): b.add(FT, "FloorTile", T(-21.55 + i * .30, 20.12 + j * .30, FZ - .028 + r.uniform(-.0015, .0015)), b=r.random(), dirt=r.uniform(0, .15), wear=.4)
    b.add(box(11.7, 8.8, .08, .01), "Plaster", T(-16, 24.4, FZ + 3.62)); [plank(b, .17, 8.7, .20, "Chestnut", T(-21.2 + i * 1.3, 24.4, FZ + 3.42), .012, .014) for i in range(9)]
    for p, c_, sk in (((-10.3, 20.0), (-10.3, 28.6), [(3.7, 5.2)]), ((-10.3, 28.6), (-21.7, 28.6), [(4.6, 6.8)]), ((-21.7, 28.6), (-21.7, 20.0), [])): wainscot(b, p, c_, FZ, sk, .88)
    # stone fireplace on the north wall, with logs and a copper pot on the mantel
    with b.push(T(-16, Y1 - t, FZ)):
        for s in (-1, 1):
            for k in range(5): b.add(stone(.30, .52, .235, 400 + k + 10 * s, 5, .14, .03), "Limestone", T(s * .82, -.24, k * .23))
        b.add(stone(2.10, .60, .22, 431, 6, .10, .03), "Limestone", T(0, -.27, 1.15)); plank(b, 2.35, .42, .09, "Chestnut", T(0, -.36, 1.37), .006, .02); b.add(box(1.34, .05, 1.15, .01), "Interior", T(0, -.02, 0)); b.add(box(1.75, .42, 2.20, .06, 3), "PlasterWarm", T(0, -.18, 1.46)); b.add(stone(2.05, 1.0, .10, 440, 6, .12, .03), "Limestone", T(0, -.42, -.03))
        for i in range(5): b.add(tube([(-.34 + .02 * i, -.20 - .07 * (i % 3), .13 + .10 * (i // 3)), (.34 - .03 * i, -.18 - .07 * ((i + 1) % 3), .14 + .10 * (i // 3))], .055, 10, wob=.18, seed=i, angle=70), "Bark")
        for x, k in ((-.75, 1.), (.62, .8), (.90, .6)): b.add(lathe([(.001, 0), (.10 * k, 0), (.12 * k, .03 * k), (.12 * k, .17 * k), (.125 * k, .175 * k), (.115 * k, .175 * k), (.112 * k, .02 * k), (.001, .02 * k)], 26, 40), "Copper" if k > .7 else "Terracotta", T(x, -.36, 1.46))
    b.add(stone(.95, .42, .05, 9, 6, 1, .2, 60), "Ember", T(0, 0, 0) @ T(-16, Y1 - t - .22, FZ + .06)); [b.add(lathe([(.001, 0), (.030, .02), (.038, .06), (.024, .14), (.010, .21), (.0008, .27)], 10, 85).warp(lambda V, i=i: V * [1, .5, .7 + .09 * (i * 3 % 5)] + np.stack([.022 * np.sin(V[:, 2] * 22 + i * 2), 0 * V[:, 0], 0 * V[:, 0]], 1), 85), "Flame", T(-16 + (i - 3) * .085, Y1 - t - .24 - .04 * (i % 2), FZ + .10)) for i in range(7)]
    for s in (-1, 1): lantern(b, T(-16 + s * 1.75, Y1 - t, FZ + 2.1))
    b.ground(.35, .5)
@asset("Winery", ())
def winery(b): cottage(b, -49, 34, .09, 10, 8, 3.7, "PlasterWarm", front="S", barn=True, chim=None); b.ground(.4, .6)
@asset("CowBarn", ("I01  Pens pasture and market",))
def cowbarn(b): cottage(b, 47, 1, .04, 14, 12, 4.0, "PlasterWarm", "PaintSage", barn=True, foot=1.05, hip=.7, pots=False, boxes=False); b.ground(.5, .7)
@asset("SheepBarn", ())
def sheepbarn(b): cottage(b, 59, -19, .04, 12, 7.8, 3.9, "PlasterWarm", "PaintGreen", front="N", barn=True, foot=1.05, hip=.7, pots=False, boxes=False); b.ground(.5, .7)
@asset("HenHouse", ())
def henhouse(b): shed(b, 14, .83, .04, 3, 2.7, 2.0); b.ground(.4, .7)
@asset("GoatShed", ())
def goatshed(b): shed(b, 25, 2, .04, 3.5, 3.5, 2.22, shut="PaintGreen"); b.ground(.4, .7)
@asset("SheepShelter", ())
def shelter(b): shed(b, 16, -21, .04, 6, 4, 2.6, front="N", open_=True); b.ground(.4, .7)
@asset("DuckHouse", ())
def duckhouse(b): shed(b, 42.5, -25, .04, 3, 2.5, 1.9, front="W"); b.ground(.4, .7)
@asset("BeeShed", ())
def beeshed(b): shed(b, 54, -37, .04, 5, 3.4, 2.1, front="E", shut="PaintRed"); b.ground(.4, .7)


@asset("PenFences", ())
def penfences(b):
    for x0, x1, y0, y1, k in [(10, 18, -5, 3, "S"), (22, 34, -5, 5, "S"), (40, 68, -5, 7, "S"), (12, 26, -24, -11, "N"), (30, 46, -28, -11, "N"), (52, 66, -23, -11, "N"), (50, 66, -40, -29.5, "N"), (72, 116, -40, 20, "W")]: fence(b, x0, y0, x1, y1, k)
    r = b.r; n = 34                                                    # duck pond with a stone rim
    for i in range(n): a = i * 360 / n; b.add(stone(.62, 2 * pi * 5.05 / n * 1.02, .30, i, 4, .34, .10), "FieldStone", T(37.5, -18.6, 0) @ RZ(a) @ T(5.05 + r.uniform(-.06, .06), 0, -.10) @ RY(r.uniform(-4, 4)))
    b.add(lathe([(4.9, .10), (.01, .10)], 40, cap=False), "Water", T(37.5, -18.6, 0)); b.ground(.35, .7)
@asset("MarketStalls", ())
def market(b):
    for i in range(6):
        with b.push(T(29 + 3.4 * i, 23, .06)): stall(b, i)
def stall(b, k, w=2.2, d=1.1):
    r = b.r
    for x in (-w / 2, w / 2):
        plank(b, .08, .08, 2.05, "Chestnut", T(x, -d / 2, 0), .003); plank(b, .08, .08, 2.45, "Chestnut", T(x, d / 2, 0), .003)
    for z, y in ((.80, -.18), (.92, .25)): plank(b, w + .1, .46, .04, "Oak", T(0, y, z) @ RX(9), .003)
    plank(b, w, .03, .55, "PaintGreen" if k % 2 else "PaintRed", T(0, -d / 2 + .03, .26), .003); W_ = dict(o=np.array([-w / 2 - .1, d / 2 + .06]), d=np.array([1., 0]), n=np.array([0, -1.]), z=0, t=0); awning(b, W_, w / 2 + .1, 2.50, w + .3, d + .45, .52)
    for i in range(4):
        with b.push(T(-w / 2 + .3 + i * .53, -.16 + .4 * (i % 2), .87 + .11 * (i % 2)) @ RX(9) @ S(.5)): env.REG["SM_Env_Crate"](b)
    b.items = [it for it in b.items]


@asset("Mill", ("F01  Mulino  |  canvas and chestnut", "F02  Mill steps and stone coping"))
def mill(b):
    x, y = -66, -29; z = GH(x, y); r = b.r; n = 48; prof = lambda h: 4.35 - (4.35 - 2.78) * ((h + 1.55) / 13.5) ** .9
    with b.push(T(x, y, z)):
        A = np.arange(n) * 2 * pi / n; Zs = np.linspace(.9, 11.95, 20); P = np.array([[((prof(h) + (noise(np.array([[math.cos(a) * 3, math.sin(a) * 3, h * .8]]), 1, 4)[0] - .5) * .05) * math.cos(a), (prof(h) + (noise(np.array([[math.cos(a) * 3, math.sin(a) * 3, h * .8]]), 1, 4)[0] - .5) * .05) * math.sin(a), h) for a in A] for h in Zs]); b.add(grid(P, closed_u=True, angle=70), "PlasterWhite", b=.8)
        b.add(lathe([(prof(h) - .06, h) for h in (-1.2, 0, 1.0)], 48, cap=False), "Mortar", dirt=.4)
        for j in range(8):
            h = -1.2 + j * .29; R = prof(h) + .10 - j * .01; m = 36
            for i in range(m):
                a = (i + .5 * (j % 2)) * 360 / m; q = (a + 180) % 360 - 180
                if abs(q) < 9.4 and h > -.15: continue
                b.add(stone(.34, 2 * pi * R / m - .008, .288, r.randint(0, 999), 4, .16, .05), "Limestone", RZ(a) @ T(R - .15, 0, h))
        for h, k in ((6.1, .05), (11.75, .10)):
            for i in range(36): b.add(stone(.22, 2 * pi * prof(h) / 36, .20, i, 3, .12, .03), "Limestone", RZ(i * 10) @ T(prof(h) - .02 + k, 0, h))
        fw = lambda a, h: dict(o=np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * (prof(h) + .02), d=np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))]), n=np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]), z=h, t=0)
        for a in range(0, 360, 45):
            for h in (4.2, 7.9):
                if a == 0 and h < 5: continue
                with b.push(on(fw(a, h + .6), 0, -.6) @ RX(-5.5)): W_ = dict(o=np.zeros(2), d=np.array([1., 0]), n=np.array([0, -1.]), z=0, t=0); b.add(box(.86, .10, 1.24, .01), "Interior", T(0, .03, 0)); window(b, W_, 0, 0, .8, 1.2, back=-.03, box_=h < 5 and a % 90 == 0)
        W_ = fw(0, .6); W_["z"] = 0; W_["o"] = W_["o"] * (4.28 / np.linalg.norm(W_["o"])); door(b, W_, 0, 1.5, 2.55, True, "PaintGreen", back=.02); lantern(b, on(W_, 1.25, 2.4), 1.2)
        for i in range(4): b.add(stone(.55, 2.3 - i * .12, .20, i, 5, .10, .03), "Limestone", T(4.55 + .42 * (3 - i), 0, -.75 + i * .19))
        # cap: ring beam, curved shingled roof, finial
        b.add(lathe([(3.02, 11.92), (3.10, 11.96), (3.10, 12.20), (3.0, 12.24)], 48, 35), "Chestnut"); R = lambda t: 3.45 * (1 - t) ** .80 + .10; Hc = 3.6; rows = 17
        b.add(lathe([(R(t) - .10, 12.16 + t * Hc) for t in np.linspace(0, 1, 9)], 36, 60), "Chestnut", dirt=.6)
        for j in range(rows):
            t = j / rows; h = 12.12 + t * Hc; R0 = R(t); m = max(8, int(2 * pi * R0 / .22)); sl = math.degrees(math.atan2(R(t) - R(min(1, t + .06)), .06 * Hc))
            for i in range(m): w_ = 2 * pi * R0 / m; b.add(box(w_ * .95, .022, Hc / rows * 1.75, .005), "Chestnut" if r.random() < .75 else "WoodGrey", RZ((i + .5 * (j % 2) + r.uniform(-.06, .06)) * 360 / m) @ T(0, -R0, h) @ RX(-sl) @ T(0, 0, r.uniform(-.03, .01)))
        b.add(lathe([(.16, 15.66), (.10, 15.80), (.05, 15.95), (.05, 16.7), (.16, 16.85), (.18, 16.95), (.10, 17.08), (.02, 17.35)], 14, 60), "Brass")
        a = math.degrees(math.atan2(.342, .94)); b.add(tube([(1.5, 0, 12.35), (4.15, 0, 12.35)], .24, 14), "Chestnut", RZ(a)); [plank(b, 1.7, .18, .24, "Chestnut", RZ(a) @ T(3.0, s * .42, 11.98), .004, .02) for s in (-1, 1)]
    b.ground(.8, .7, z)
@asset("MillSails", ())
def sails(b):
    """Pivot on the axle, blades in the YZ plane, turning about +X. Place at the mill hub (see softink_place.py)."""
    b.add(lathe([(.26, -.35), (.34, -.28), (.34, .22), (.24, .34), (.10, .44), (.001, .46)], 18, 40), "Chestnut", RY(90)); b.add(lathe([(.36, -.05), (.375, -.05), (.375, .05), (.36, .05)], 20), "Iron", RY(90))
    for k in range(4):
        with b.push(RX(k * 90 + 27) @ RY(0)):
            plank(b, .17, .22, 9.6, "Chestnut", T(.06, 0, 0), .03, .02, 9); n = 13
            for i in range(n): plank(b, .05, 2.02, .07, "Oak", T(-.02 + .06 * (i / n), .86, 1.7 + i * .60), .004)
            for y in (-.10, .92, 1.84): plank(b, .05, .06, 7.6, "Oak", T(-.055, y, 1.62), .012)
            P = np.array([[(.055 + .16 * math.sin(pi * u) * (.5 + .5 * math.sin(pi * v)), .08 + 1.72 * u, 1.82 + 6.95 * v) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 19)])
            for lo, hi_, m in ((0, 14, "Linen"), (14, 18, "ClothRed")): b.add(grid(P[lo:hi_ + 1], angle=80), m); b.add(grid(P[lo:hi_ + 1] - [.008, 0, 0], angle=80, flip=True), m)
            for v in np.linspace(.03, .97, 8): b.add(tube([(.06, .02, 1.82 + 6.95 * v), (.04, .10, 1.82 + 6.95 * v + .05)], .012, 5), "Rope")


@asset("Orto", ("E01  Orto and parcels",))
def orto(b):
    r = b.r
    for x, y, n, m in [(-49, -1.5, 3, 2), (-36, -16.5, 4, 3), (-52, -16.5, 4, 3), (-64, -1.5, 4, 2)]:
        for i in range(n):
            for j in range(m): bed(b, x + (i - (n - 1) / 2) * 2.82, y + (j - (m - 1) / 2) * 3.04, 2.2, 2.3)
        if n == 4 and m == 3: fence(b, x - 6, -22, x + 6, -11)
    # greenhouse frame over the west beds
    for y in (-4.8, 1.76):
        for z, h in ((.05, .16), (2.55, .14)): plank(b, 12.1, .13, h, "PaintGreen", T(-64, y, z), .006, .012)
    for i in range(9):
        x = -70 + i * 1.5
        for s in (-1, 1): plank(b, .09, .09, 2.5, "PaintGreen", T(x, -1.5 + s * 3.28, .1), .004, .01); p, q = np.array([x, -1.5 + s * 3.3, 2.66]), np.array([x, -1.5, 4.20]); l = np.linalg.norm(q - p); plank(b, .06, .08, l, "PaintGreen", look(p, q - p), .003)
        if i < 8:
            for s in (-1, 1): p, q = np.array([x + .75, -1.5 + s * 3.27, 2.70]), np.array([x + .75, -1.5, 4.18]); l = np.linalg.norm(q - p); b.add(box(1.42, .008, l, .002), "GlassPane", look(p, q - p) @ RZ(0 if s else 0), b=r.random())
    plank(b, 12.2, .12, .14, "PaintGreen", T(-64, -1.5, 4.18), .004, .012); b.ground(.25, .7)
def bed(b, x, y, w, d, h=.30, z=.02, soil=True):
    for s in (-1, 1): plank(b, w, .045, h, "Chestnut", T(x, y + s * (d / 2 - .02), z), .006, .008); plank(b, .045, d - .08, h, "Chestnut", T(x + s * (w / 2 - .02), y, z), .006, .008)
    for sx in (-1, 1):
        for sy in (-1, 1): plank(b, .075, .075, h + .07, "Chestnut", T(x + sx * (w / 2 - .055), y + sy * (d / 2 - .055), z - .02), .002)
    if soil: g = np.linspace(-1, 1, 15); P = np.array([[(x + u * (w / 2 - .04), y + v * (d / 2 - .04), z + h - .07 + .055 * (1 - max(abs(u), abs(v)) ** 6) + .04 * (noise(np.array([[x + u * w, y + v * d, 0]]), 2.4)[0] - .5)) for u in g] for v in g]); b.add(grid(P, angle=70), "Soil", b=.6)
def vinebay(b, posts=True):
    """4 m of trained vines along X, pivot at the first post. Placed 4 to a row, see PLACE."""
    r = b.r; post(b, 0, 0, 1.82, .10, z0=-.3)
    for v in (.75, 1.2, 1.65): b.add(tube([(0, 0, v), (2, 0, v - .012), (4, 0, v)], .006, 4, False), "Iron")
    for i in range(3):
        x = .67 + i * 1.33; limb(b, (x, 0, -.05), (x + r.uniform(-.1, .1), 0, .8), .045, .028, "Bark", k=6, seg=7); limb(b, (x - .62, 0, .84), (x + .62, 0, .84), .02, .016, "Bark", k=4, seg=5)
        for k in range(46): s = r.uniform(.20, .32); dx = r.uniform(-.7, .7); h = r.uniform(.78, 1.9); side = r.choice([-1, 1]); leafy(b, leafcard(s, s, 15, .3, 2, .1), T(x + dx, side * r.uniform(.02, .20), h) @ RZ(0 if side < 0 else 180) @ RX(r.uniform(0, 60)) @ RZ(r.uniform(-50, 50)), (x, 0, 1.1), .35, .7, min(1, max(0, (h - .6) + r.uniform(-.2, .2))))
        for k in range(4): grapes(b, T(x + r.uniform(-.55, .55), r.choice([-.13, .13]), r.uniform(.80, 1.02)), 1.3)
    b.ground(.3, .5)
@asset("VineBay_A", ())
def vineA(b): vinebay(b)
@asset("VineBay_B", ())
def vineB(b): vinebay(b)


@asset("Molo", ("M01  Molo and turning square",))
def molo(b):
    r = b.r; paving(b, 0, -104, -4.23, 18, 8, 12, (.5, 1.0)); z = -4.25
    for s in range(20): b.add(stone(.92, .5, .42, s, 4, .14, .04), "Limestone", T(-8.55 + s * .9, -108.0, z - .40))
    for j in range(6):                                                  # masonry below the waterline, darker and green where it stays wet
        for s in range(20): b.add(stone(.92, .5, .44, s + 40 * j, 4, .14, .04), "Limestone", T(-8.55 + s * .9 + .45 * (j % 2), -107.9 + .03 * j, z - .84 - .43 * j), dirt=min(.9, .25 + .18 * j))
        for sx in (-1, 1): [b.add(stone(.5, .92, .44, s + 90 * j, 4, .14, .04), "Limestone", T(sx * 8.95, -107.4 + s * .9 + .45 * (j % 2), z - .84 - .43 * j), dirt=min(.9, .25 + .18 * j)) for s in range(8)]
    for sx in (-1, 1): [b.add(stone(.5, .92, .42, s, 4, .14, .04), "Limestone", T(sx * 8.95, -107.4 + s * .9, z - .40)) for s in range(8)]
    for i in range(162): plank(b, 4.2 + r.uniform(-.06, .06), .215, .06, r.choice(["WoodGrey", "WoodGrey", "OakPale"]), T(r.uniform(-.03, .03), -108.35 - .2255 * i, z - .05) @ RX(r.uniform(-.5, .5)), .004, .010, 2)
    for s in (-1.6, 1.6): plank(b, .18, 36.5, .24, "Chestnut", T(s, -126.4, z - .30), .02, .02, 9)
    for i in range(89): plank(b, .215, 3.55, .06, r.choice(["WoodGrey", "WoodGrey", "OakPale"]), T(-9.95 + .2255 * i, -146.35, z - .05), .004, .010, 2)
    for i in range(11):
        y = -109.6 - 3.55 * i
        for s in (-1, 1): h = .95 if i % 2 == 0 else .12; b.add(tube([(s * 2.18, y, -9.5), (s * 2.16, y, z + h)], [.17, .145], 11, wob=.08, seed=i), "WoodGrey"); [b.add(tube([(s * 2.16 + .162 * math.cos(a), y + .162 * math.sin(a), z + .55 + k * .045) for a in np.linspace(0, 2 * pi, 13)], .022, 6, False), "Rope") for k in range(4) if i % 2 == 0]
        if i % 2 == 0 and i < 10:
            for s in (-1, 1): P = [np.array([s * 2.16, y - 7.1 * t, z + .78 - .42 * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 13)]; b.add(tube(P, .022, 6, False), "Rope")
    for x in (-9.6, -5, 5, 9.6): b.add(tube([(x, -148.0, -9.5), (x, -148.0, z + .9)], [.17, .145], 11, wob=.08, seed=int(x)), "WoodGrey")
    for i, (x, y) in enumerate(((-2.16, -109.6), (2.16, -123.8), (-2.16, -138), (-9.6, -148), (9.6, -148))): plank(b, .10, .10, 2.7, "Chestnut", T(x, y + .2, z), .006, .012); lantern(b, T(x, y + .2, z + 2.5), 1.3)
    for x, y, s in ((-7.8, -101.6, .5), (-7.2, -102.4, .45), (7.6, -101.4, .5)):
        with b.push(T(x, y, -4.23)): barrel_(b, s)
    b.ground(.3, .5, z)
def barrel_(b, s=.5, m="Oak"):
    R = lambda t: s * (.42 + .13 * math.sin(pi * t)); hh = s * 1.7
    for i in range(16): a = i * 360 / 16; P = np.array([[(R(t) * math.cos(q), R(t) * math.sin(q), t * hh) for q in np.radians([a + .6, a + 11.25, a + 21.9])] for t in np.linspace(0, 1, 9)]); b.add(grid(P, angle=70), m)
    for t in (.08, .27, .73, .92): b.add(lathe([(R(t - .025) + .002, (t - .025) * hh), (R(t - .025) + .009, (t - .025) * hh), (R(t + .025) + .009, (t + .025) * hh), (R(t + .025) + .002, (t + .025) * hh)], 28, cap=False), "Iron")
    b.add(lathe([(R(.96), hh * .965), (.001, hh * .965)], 20, cap=False), "OakPale")
def footing(b, x, y, z, w, d, n=5):
    """Stone base that carries a waterside house down to the seabed, with a walkable ledge."""
    X, Y = w / 2 + .45, d / 2 + .45; paving(b, x, y, z - .005, 2 * X, 2 * Y, 21, (.5, .9))
    for j in range(n):
        for (ax, ay), (cx, cy) in (((-X, -Y), (X, -Y)), ((X, -Y), (X, Y)), ((X, Y), (-X, Y)), ((-X, Y), (-X, -Y))):
            L = math.dist((ax, ay), (cx, cy)); k = round(L / .85); a = math.degrees(math.atan2(cy - ay, cx - ax))
            for i in range(k): t = (i + .5 * (j % 2)) / k; b.add(stone(L / k - .01, .46, .43, i + 31 * j, 4, .14, .04), "Limestone", T(x + ax + (cx - ax) * t, y + ay + (cy - ay) * t, z - .52 - .43 * j) @ RZ(a), dirt=min(.9, .1 + .2 * j))
@asset("BoatHouse_W", ())
def boathouse(b): cottage(b, -13, -101, -4.22, 8, 6, 3.35, "PlasterWhite", "PaintGreen", front="E", chim=(-.27, .2)); footing(b, -13, -101, -4.22, 8, 6); b.ground(.4, .6, -4.22)
@asset("BoatHouse_E", ())
def boathouse2(b): cottage(b, 14, -101, -4.22, 8, 6, 3.35, "PlasterWarm", "PaintSage", front="W", barn=True, pots=False); footing(b, 14, -101, -4.22, 8, 6); b.ground(.4, .6, -4.22)
@asset("Boat", ())
def boat(b, L=7.2, W=2.1):
    """Small wooden sailing boat, pivot at the waterline, bow to +X."""
    st = np.linspace(0, 1, 17); wd = lambda t: W / 2 * (math.sin(pi * min(1, .20 + t * .80)) ** .62 if t < 1 else 0); sheer = lambda t: .55 + .55 * (2 * t - .9) ** 2 * (1 if t > .45 else .5); keel = lambda t: -.42 + .75 * max(0, t - .62) ** 1.6 * 2.4
    for sd in (1, -1):
        P = []
        for t in st:
            w, s, k = max(wd(t), .012), sheer(t), keel(t); P.append([(-L / 2 + t * L + .25 * v * max(0, t - .7), sd * w * (math.sin(v * pi / 2) ** .72), k + (s - k) * v ** 1.25) for v in np.linspace(0, 1, 9)])
        P = np.array(P)
        for lo, hi_, m in ((0, 5, "PaintGreen"), (5, 7, "PaintCream"), (7, 8, "Oak")): b.add(grid(P[:, lo:hi_ + 1], angle=60, flip=sd < 0), m, b=.7)
        b.add(grid(P[:, 2:] * [.99, .95, 1], angle=60, flip=sd > 0), "OakPale", b=.5); b.add(tube(P[:, 8] + [0, 0, .015], .035, 7), "Chestnut")
    fl = lambda t: wd(t) * .95 * math.sin(pi / 2 * min(1, max(0, (.12 - keel(t)) / (sheer(t) - keel(t))) ** .8)) ** .72      # floor follows the hull at its own height
    b.add(grid(np.array([[(-L / 2 + t * L * .97 + .08, s * fl(t), .12) for s in (-1, 1)] for t in st if keel(t) < .10]), flip=True), "Oak")
    for x in (-1.9, -.6, 1.1): w = wd((x + L / 2) / L) * 1.86; plank(b, .28, w, .045, "Oak", T(x, 0, .42), .003)
    b.add(tube([(.9, 0, -.1), (.95, 0, 7.4)], [.075, .04], 10), "Chestnut"); b.add(tube([(.9, 0, 1.05), (-3.1, 0, 1.25)], .045, 8), "Chestnut")
    def sail(A, B, C, m, belly):                                       # A foot front, B foot back, C head
        A, B, C = map(np.array, (A, B, C)); n = 11; P = np.array([[A + (C - A) * v + (B - A) * (1 - v) * u + np.array([0, belly * math.sin(pi * u) * math.sin(pi * min(1, v * .9 + .1)), 0]) for u in np.linspace(0, 1, n)] for v in np.linspace(0, .985, n)]); b.add(grid(P, angle=80, flip=True), m); b.add(grid(P + [0, .01, 0], angle=80), m)
    sail((.82, 0, 1.2), (-3.0, 0, 1.4), (.90, 0, 7.1), "Linen", .42); sail((3.5, 0, 1.0), (1.15, 0, 1.25), (1.0, 0, 6.2), "ClothRed", .30); b.add(tube([(3.75, 0, .95), (.96, 0, 7.2)], .012, 5), "Rope"); b.add(tube([(-3.5, 0, .7), (.94, 0, 7.3)], .012, 5), "Rope")


@asset("NorthGate", ("K01  Santuario  |  chapel shell and gate",))
def northgate(b):
    for x in (-3.18, 3.18):
        z = GH(x, 115)
        for j in range(11): b.add(stone(1.02 if j % 2 else .96, 1.24 if j % 2 else 1.18, .345, j + int(x * 9), 5, .09, .03), "Limestone", T(x, 115, z - .3 + j * .34))
        b.add(stone(1.30, 1.52, .16, 3, 5, .08, .02), "Limestone", T(x, 115, z + 3.44))
        with b.push(T(x, 115, z + 3.58)):
            for a in range(4):
                with b.push(RZ(a * 90)): slope(b, (-.72, -.72, 0), (.72, -.72, 0), (0, 0, .62), (0, 0, .62), .17, .34, fascia=False)
        lantern(b, T(x - np.sign(x) * .52, 115 - .3, z + 2.5) @ RZ(-90 if x > 0 else 90), 1.5)
    z = GH(0, 115); plank(b, 6.0, .22, .28, "Chestnut", T(0, 115, z + 3.05), .012, .02)
    with b.push(T(0, 114.86, z + 2.35)): b.add(box(3.1, .06, .60, .012), "PaintGreen"); letters(b, "PEST & PESTO", T(0, -.035, .30), .34); [b.add(tube([(s * 1.3, 0, .6), (s * 1.3, .1, .74)], .012, 6), "Iron") for s in (-1, 1)]
    b.ground(.5, .7, z)
@asset("BusStop", ())
def busstop(b):
    z = GH(6, 42)
    with b.push(T(6, 42, z)):
        for x in (-1.6, 1.6):
            for y in (-1.45, 1.45): b.add(stone(.32, .32, .34, 4, 4, .16, .04), "Limestone", T(x, y, -.12)); plank(b, .16, .16, 2.5, "Chestnut", T(x, y, .2), .008, .016)
        for i in range(17): plank(b, .024, .165, 1.5, "PaintGreen", T(1.60, -1.34 + i * .1675, .55), .003, .004, 2)
        with b.push(T(1.15, 0, 0) @ RZ(-90)): bench(b, 2.5)
        for s in (0, 180): slope(b, *[(T(0, 0, 0) @ RZ(s) @ np.array([*p, 1.]))[:3] for p in ((-1.9, -1.9, 2.55), (1.9, -1.9, 2.55), (1.9, 0, 3.4), (-1.9, 0, 3.4))])
        ridge(b, (-1.9, 0, 3.4), (1.9, 0, 3.4))
        for x in (-1.6, 1.6): plank(b, .12, 3.0, .16, "Chestnut", T(x, 0, 2.56), .004); plank(b, .10, .10, .72, "Chestnut", T(x, 0, 2.66), .002)
    b.ground(.4, .6, z)


# ------------------------------------------------------------------ prop-sized buildings that keep their SM_Env names
@asset("Farmhouse")
def farmhouse(b):
    """Two storeys, front to +X, 10.95 x 14.3 x 10.25 m with the roof."""
    W, D, h, t = 9.9, 13.2, 6.7, .36; X, Y = W / 2, D / 2; q = t / 2; up = 3.75; F = [(1.7, 1.0), (4.6, 1.0), (8.6, 1.0), (11.5, 1.0)]; U = [(1.7, up + .35), (4.95, up + .35), (8.25, up + .35), (11.5, up + .35)]; op = lambda L: [(u - .5, u + .5, v, v + 1.4) for u, v in L]
    f = wall(b, (X - q, -Y), (X - q, Y), 0, h, t, op(F + U) + [(5.95, 7.25, 0, 2.45, True)], "PlasterWhite"); S1 = [(2.6, 1.0), (7.3, 1.0), (2.6, up + .35), (7.3, up + .35)]
    s = wall(b, (-X, -Y + q), (X, -Y + q), 0, h, t, op(S1), "PlasterWhite"); n = wall(b, (X, Y - q), (-X, Y - q), 0, h, t, op(S1), "PlasterWhite"); k = wall(b, (-X + q, Y), (-X + q, -Y), 0, h, t, op(F[:1] + F[3:] + U) + [(6.0, 7.2, 0, 2.3)], "PlasterWhite")
    for w, L in ((f, F + U), (s, S1), (n, S1), (k, F[:1] + F[3:] + U)): [window(b, w, u, v, 1.0, 1.4, box_=v > 2 and (i % 2 == 0 or w is f), lintel="wood" if v > 2 else "stone") for i, (u, v) in enumerate(L)]
    door(b, f, 6.6, 1.3, 2.45, True, "PaintGreen"); door(b, k, 6.6, 1.2, 2.3, mat="PaintSage")
    for a, c, sk in (((X, -Y), (X, Y), [(5.6, 7.6)]), ((X, Y), (-X, Y), []), ((-X, Y), (-X, -Y), [(5.6, 7.6)]), ((-X, -Y), (X, -Y), [])): plinth(b, a, c, -.12, .82, skip=sk)
    for sx in (-1, 1):
        for sy in (-1, 1): quoins(b, sx * X, sy * Y, .7, h - .02, sx, sy)
    roof(b, 0, 0, h, W, D, 2.75, .32, along="y", over=.52); chimney(b, -1.7, 3.6, 7.6, 10.0, .75); chimney(b, 1.5, -4.0, 7.4, 9.5, .62); lantern(b, on(f, 5.35, 2.25), 1.1); lantern(b, on(f, 7.85, 2.25), 1.1)
    for y in (-1.25, 1.25):
        with b.push(T(X + .42, y, 0)): pot(b, .24, .42); geranium(b, .39, .23)
    b.ground(.6, .65)
@asset("Shed")
def bigshed(b): shed(b, 0, 0, 0, 5.6, 6.4, 2.9, front="E", rise=1.75); b.ground(.4, .7)
@asset("SellStand")
def sellstand(b):
    """Farm stand, 1.5 x 3.2 x 2.84 m, open side to +X."""
    with b.push(RZ(90) @ S(1.28, 1.02, 1.10)): stall(b, 1)
@asset("Pergola")
def pergola(b):
    r = b.r
    for x in (-2.35, 2.35):
        for y in (-3.7, 0, 3.7): b.add(stone(.42, .42, .42, r.randint(0, 99), 5, .14, .04), "Limestone", T(x, y, -.04)); plank(b, .17, .17, 2.45, "Chestnut", T(x, y, .34), .010, .018)
        plank(b, .16, 8.3, .20, "Chestnut", T(x, 0, 2.74), .016, .018)
    for i in range(15): plank(b, 5.7, .085, .12, "Chestnut", T(0, -3.9 + i * .557, 2.93), .012, .010)
    vine(b, -2.8, 2.8, -4.1, 4.1, 3.04, 1700, .5)
    for y in (-3.7, 3.7):
        limb(b, (2.5, y, 0), (2.4, y, 3.0), .05, .03, "Bark", k=8, seg=7)
        for i in range(44): z = r.uniform(.4, 2.9); s = r.uniform(.18, .30); leafy(b, leafcard(s, s, 15, .3, 2, .1), T(2.42, y, z) @ RZ(r.uniform(0, 360)) @ T(0, .14, 0) @ RX(-r.uniform(30, 80)), (2.4, y, z - .3), .3, .7, r.uniform(.2, 1))
    with b.push(RZ(90)):
        plank(b, 2.4, .20, .05, "Oak", T(0, 0, .70), .006); [plank(b, 2.4, .19, .045, "Oak", T(0, y, .70), .006) for y in (-.40, -.20, .20, .40)]; [plank(b, .09, .09, .70, "Chestnut", T(x, y, 0), .003) for x in (-1.0, 1.0) for y in (-.34, .34)]
        for y in (-.85, .85): plank(b, 2.3, .28, .05, "Oak", T(0, y, .42), .006); [plank(b, .08, .22, .42, "Chestnut", T(x, y, 0), .003) for x in (-.9, .9)]
    b.ground(.35, .6)


OWN = {"SM_SI_Farmhouse", "SM_SI_Shed", "SM_SI_SellStand", "SM_SI_Pergola"}       # swapped onto the old SM_Env actors instead


def placements():
    """Meshes that are not placed at the world origin: name -> [(x, y, z, yaw, pitch)] in plan metres and degrees."""
    P = {"VineBay_A": [], "VineBay_B": []}
    for y in [31, 33.5, 36, 38.5, 41, 43.5, 46, 52, 54.5, 57, 59.5, 62, 64.5, 67]:
        for x in (-100, -82):
            for i in range(4): a = x - 8 + 4 * i; z0, z1 = GH(a, y), GH(a + 4, y); P["VineBay_" + "AB"[(i + int(y)) % 2]].append((a, y, round(z0, 3), 0, round(math.degrees(math.atan2(z1 - z0, 4)), 2)))
    P["MillSails"] = [(-66 + 4.15 * .94, -29 + 4.15 * .342, round(GH(-66, -29) + 12.35, 3), 20, 0)]
    P["Boat"] = [(4.9, -121, -5.2, 92, 0), (-4.8, -131.5, -5.2, 86, 0), (13.5, -139, -5.2, 160, 0)]
    return P


def dressing():
    """Furniture that stands in the restaurant as separate actors: [(mesh, x, y, z, yaw)] in plan metres and degrees."""
    r = random.Random(12); O = []
    def dining(x, y, z):
        a = r.uniform(-6, 6); O.append(("SM_SI_DiningTable", x, y, z, round(a, 1)))
        for k in range(4): q = math.radians(a + 90 * k); O.append(("SM_Trat_Chair", round(x - .84 * math.sin(q), 3), round(y + .84 * math.cos(q), 3), z, round(a + 90 * k + r.uniform(-8, 8), 1)))
    [dining(-19.5 + 3.65 * (i % 3), 10.5 + 6.7 * (i // 3), FZ) for i in range(6)]; [dining(-27.6 + 5.6 * (i % 3), 2.08 + 3.8 * (i // 3), .10) for i in range(6)]
    [dining(-19.57 + 3.62 * (i % 3), 22.33 + 4.11 * (i // 3) - (.45 if i > 2 else 0), FZ) for i in range(6)]; [dining(-28.7 + 1.95 * j, 17.7, 4.13) for j in range(3)]
    O += [("SM_SI_TableCenter", *q[1:4][:2], round(q[3] + .75, 3), q[4]) for q in O if q[0] == "SM_SI_DiningTable"]
    O += [("SM_SI_Curtains", -10.32, y, FZ + .93, -90) for y in (10.1, 17.9, 22.15, 26.9)] + [("SM_SI_Curtains", x, 28.58, FZ + 1.0, 0) for x in (-12.4, -19.6)] + [("SM_SI_Curtains", -21.68, y, FZ + 1.0, 90) for y in (26.6, 22.5)]
    for x in (-19.5, -15.85, -12.2):
        for y in (10.5, 17.2): O.append(("SM_SI_PendantLamp", x, y, 3.72, 0))
        for y in (22.33, 26.0): O.append(("SM_SI_PendantLamp", x + .02, y, 3.51, 0))
    O += [("SM_SI_Sideboard", -11.0, 9.4, FZ, -90), ("SM_SI_WineRack", -13.6, 19.42, FZ, 0), ("SM_SI_WineRack", -19.4, 19.42, FZ, 0), ("SM_SI_Sideboard", -21.35, 24.2, FZ, 90), ("SM_SI_WineRack", -20.9, 28.35, FZ, 0) if 0 else ("SM_SI_Planter_Olive", -11.0, 28.0, FZ, 0),
          ("SM_SI_Planter_Olive", -20.9, 9.1, FZ, 0), ("SM_SI_Planter_Olive", -11.0, 19.0, FZ, 40), ("SM_SI_PictureSet_A", -10.31, 12.2 - .4, 1.75, -90), ("SM_SI_PictureSet_B", -12.7, 8.31, 1.7, 180), ("SM_SI_WallPlates", -19.4, 8.31, 1.75, 180), ("SM_SI_PictureSet_A", -21.69, 20.8, 1.75, 90) if 0 else ("SM_SI_WallPlates", -21.69, 24.2, 1.75, 90),
          ("SM_SI_PictureSet_B", -16.0, 28.20, 2.45, 0), ("SM_SI_PictureSet_A", -18.1, 28.59, 1.7, 0) if 0 else ("SM_SI_GarlicBraid", -23.0, 8.31, 2.1, 180)]
    return O


def build(name): fn, rep = REG[name]; b = Build(name, seed=sum(map(ord, name))); fn(b); return b


if __name__ == "__main__":
    out = Path(sys.argv[1]); only = sys.argv[2:]; out.mkdir(parents=True, exist_ok=True); (out / "dressing.json").write_text(json.dumps(dressing()))
    for name in REG:
        if only and not any(o.lower() in name.lower() for o in only): continue
        reset(); b = build(name); st = export(b, out / name[6:]); st["replaces"] = list(REG[name][1]); f = out / (name + ".json"); st["place"] = placements().get(name[6:], [(0, 0, 0, 0, 0)] if name not in OWN else []); f.write_text(json.dumps(st)); print(name, st["tris"], st["min"], st["max"], flush=True)
