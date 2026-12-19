"""Kitchen props for Pest & Pesto. Dimensions in centimetres, Z up, front faces -Y.

Each builder fills an Asset and returns it. Separate moving parts (oven door, pot lid)
are their own assets with the pivot at the hinge or seat, see Restaurant/Kitchen/README.md.
"""
from math import pi, tau, cos, sin, radians
import bpy, bmesh
from mathutils import Vector, Matrix
from shapes import rbox, cyl, lathe, loft, torus, rod, to_object, boolean, Part


class Asset:
    def __init__(self, name, label):
        self.name, self.label = name, label
        self.col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.col)
        self.objs = []
        self.pivot = (0, 0, 0)      # cm; becomes the object origin
        self.note = ''

    def add(self, *parts):
        out = [to_object(self.name+'_part', p, self.col) for p in parts]
        self.objs.extend(out)
        return out[0] if len(out) == 1 else out

    def cut(self, target, *cutters, op='DIFFERENCE'):
        boolean(target, [to_object('cutter', c, self.col) for c in cutters], op)


# ---------------------------------------------------------------- toaster
def toaster():
    a = Asset('SM_Kitchen_Toaster', 'Toaster')
    L, W, H = 28, 16.5, 18.5
    a.add(rbox((L+1.6, W+1.6, 1.8), (0, 0, 1.6), .7, 'Steel', 3))              # chrome base
    for x in (-1, 1):
        for y in (-1, 1):
            a.add(cyl(1.1, 1, (x*(L/2-2.4), y*(W/2-2), .5), 'CastIron', n=12, bevel=.3))
    body = a.add(rbox((L, W, H), (0, 0, 2.2+H/2), 3.6, 'Sage', 6))
    # Two deep bread slots; cutter faces become the dark slot walls.
    a.cut(body, *[rbox((21.5, 3.2, 14), (0, y, 2.2+H-6), .5, 'CastIron', 2) for y in (-3.1, 3.1)])
    # Polished trim rings around the slots, and a chrome band at the waist.
    for y in (-3.1, 3.1):
        ring = a.add(rbox((23.2, 4.9, .7), (0, y, 2.2+H+.05), .34, 'Steel', 3))
        a.cut(ring, rbox((21.5, 3.2, 3), (0, y, 2.2+H), .5, 'CastIron', 2))
    band = a.add(rbox((L+.5, W+.5, .9), (0, 0, 7.2), 3.8, 'Steel', 6, edges='vertical'))
    # Lever on the right end, browning dial and cancel button below it.
    a.add(rbox((.8, 1.2, 9), (L/2+.15, 0, 11.4), .3, 'CastIron', 2))            # lever track
    a.add(rbox((3.4, 3.6, 1.9), (L/2+1.9, 0, 15.2), .8, 'Brass', 4))
    a.add(rbox((1.6, 1.2, 1.1), (L/2+.6, 0, 15.2), .3, 'Brass', 2))
    a.add(cyl(2.2, .5, (L/2+.15, 0, 5.4), 'Brass', (0, pi/2, 0), 28, .15))
    a.add(cyl(1.75, 1.5, (L/2+.9, 0, 5.4), 'Ivory', (0, pi/2, 0), 28, .45, r2=1.6))
    a.add(rbox((.35, .35, 1.3), (L/2+1.68, 0, 6.0), .12, 'DeepRed', 1))
    a.add(cyl(.75, .9, (L/2+.5, 0, 9.2), 'DeepRed', (0, pi/2, 0), 16, .25))
    # Brass oval badge on the front.
    b = cyl(1, .5, (0, 0, 0), 'Brass', (0, 0, 0), 32, .15)
    b.move(scale=(3.4, 1.35, 1)).move((0, -W/2-.05, 10.6), (pi/2, 0, 0))
    a.add(b)
    a.add(rbox((5, .3, .5), (0, -W/2-.22, 10.6), .1, 'DeepRed', 1))
    # Crumb tray pull on the left end.
    a.add(rbox((.6, 9, 1.2), (-L/2-.25, 0, 3.2), .25, 'Steel', 2))
    return a


# ---------------------------------------------------------------- range oven
OVEN_W, OVEN_D, TOP = 90, 62, 90
DOOR = dict(w=74, h=44, t=4.2, z=29.5)


def oven():
    a = Asset('SM_Kitchen_Oven', 'Range oven')
    W, D = OVEN_W, OVEN_D
    fy = -D/2                                   # front plane
    a.add(rbox((W-6, D-6, 8), (0, 2, 4), .8, 'CastIron', 2))                   # recessed plinth
    for x in (-1, 1):                                                            # turned brass feet
        for y in (-1, 1):
            a.add(lathe([(0, 0), (2.4, 0), (2.6, .6), (2, 2.5), (2.8, 6), (3.1, 7.5), (0, 7.5)],
                        'Brass', 20, (x*(W/2-5), y*(D/2-5)+1, 0)))
    body = a.add(rbox((W, D, TOP-7.5), (0, 0, 7.5+(TOP-7.5)/2), 2.2, 'BottleGreen', 5))
    # Oven cavity with a dark enamel liner behind the door.
    cav_w, cav_h, cav_z = 62, 36, DOOR['z']+DOOR['h']/2+1
    a.cut(body, rbox((cav_w, 48, cav_h), (0, fy+24-1, cav_z), 3, 'Enamel', 4))
    for z in (cav_z-6, cav_z+7):                                                 # rack runners
        for s in (-1, 1):
            a.add(rbox((1.2, 42, .8), (s*(cav_w/2-.5), fy+24, z), .3, 'Steel', 2))
    z = cav_z-5.3                                                                # wire rack
    for y in (fy+3, fy+44):
        a.add(rod((-cav_w/2+1.5, y, z), (cav_w/2-1.5, y, z), .35, 'Steel'))
    for i in range(13):
        x = -cav_w/2+3+i*(cav_w-6)/12
        a.add(rod((x, fy+2.5, z+.5), (x, fy+44.5, z+.5), .25, 'Steel', 8))
    a.add(rbox((30, .6, 7), (0, fy+46.5, cav_z+10), .3, 'BrushedSteel', 2))     # fan cover
    # Warming drawer.
    a.add(rbox((DOOR['w'], 2.6, 15), (0, fy-1.1, 11.2+7.5), 1.2, 'BottleGreen', 4))
    a.add(rbox((DOOR['w']-6, .5, 11), (0, fy-2.45, 18.7), .4, 'Sage', 3))
    _bar(a, (0, fy-2.4, 22.2), 30, 2.6)
    # Control panel with five knobs over a brass strip.
    a.add(rbox((W-6, 1.4, 10.5), (0, fy-.3, TOP-7.2), 1, 'Cream', 4))
    a.add(rod((-W/2+3, fy-1.2, TOP-1.6), (W/2-3, fy-1.2, TOP-1.6), .45, 'Brass'))
    for i, x in enumerate((-32, -18, 0, 18, 32)):
        a.add(cyl(3.1, .8, (x, fy-1.3, TOP-7.2), 'Brass', (pi/2, 0, 0), 32, .2))
        a.add(cyl(2.4, 2.6, (x, fy-2.9, TOP-7.2), 'Ivory', (pi/2, 0, 0), 28, .7, r2=2.1))
        a.add(rbox((.45, .8, 1.9), (x, fy-4.1, TOP-6.2), .18, 'DeepRed', 1))
        if i == 2:                                                               # oven dial gets a thermometer ring
            a.add(torus(3.9, .25, (x, fy-1.2, TOP-7.2), 'Brass', (pi/2, 0, 0), 32, 6))
    # Cooktop: enamel plate, four brass burners, cast iron grates.
    a.add(rbox((W-1, D-1, 1.4), (0, 0, TOP+.5), .6, 'Enamel', 3))
    for x in (-21, 21):
        for y, big in ((-12, True), (14, False)):
            r = 5 if big else 4
            a.add(lathe([(0, 0), (r+1.4, 0), (r+1.2, .7), (r, 1.4), (r, 2.1), (r-.6, 2.5), (0, 2.5)],
                        'Brass', 28, (x+(3 if big else -3)*(x/abs(x)), y, TOP+.6)))
            a.add(lathe([(0, 0), (r-.8, 0), (r-.8, .5), (r-1.2, 1.1), (0, 1.4)],
                        'CastIron', 24, (x+(3 if big else -3)*(x/abs(x)), y, TOP+2.0)))
        _grate(a, x, 1, TOP+1.2)
    # Backsplash with a brass rail.
    a.add(rbox((W, 4, 14), (0, D/2-2, TOP+7), 1.6, 'BottleGreen', 4))
    a.add(rbox((W-10, .6, 7), (0, D/2-4.2, TOP+7.5), .3, 'Terracotta', 2))
    for x in range(-35, 36, 10):                                               # tile joints
        a.add(rbox((.25, .3, 7), (x, D/2-4.5, TOP+7.5), .08, 'Cream', 1))
    a.add(rod((-W/2+5, D/2-5.5, TOP+12.2), (W/2-5, D/2-5.5, TOP+12.2), .5, 'Brass'))
    for x in (-W/2+5, W/2-5):
        a.add(cyl(.9, 2.4, (x, D/2-4.6, TOP+12.2), 'Brass', (pi/2, 0, 0), 14, .25))
    a.note = 'The door is SM_Kitchen_Oven_Door. Place it at the Oven_Door socket (see README).'
    return a


def _bar(a, centre, length, standoff):
    x, y, z = centre
    a.add(rod((x-length/2-1, y-standoff, z), (x+length/2+1, y-standoff, z), 1.0, 'Brass', 14))
    for s in (-1, 1):
        a.add(rod((x+s*length/2, y+.2, z), (x+s*length/2, y-standoff, z), .55, 'Brass'))
        a.add(cyl(1.1, .6, (x+s*length/2, y+.1, z), 'Brass', (pi/2, 0, 0), 14, .2))


def _grate(a, x, y, z):
    """Cast iron grate over two burners: a rounded frame with fingers."""
    w, d, t, h = 40, 56, 1.3, 2.2
    frame = a.add(rbox((w, d, h), (x, y, z+h/2), 1.2, 'CastIron', 3))
    a.cut(frame, rbox((w-2*t, d-2*t, h+2), (x, y, z+h/2), .8, 'CastIron', 2))
    a.add(rbox((w-1, t, h), (x, y, z+h/2), .4, 'CastIron', 2))
    for by in (-12, 14):
        for ang in range(0, 360, 90):
            v = Vector((cos(radians(ang+45)), sin(radians(ang+45)), 0))
            p0 = Vector((x, y+by, 0))+v*4.2
            p1 = Vector((x, y+by, 0))+v*12.5
            f = rod(p0, p1, .65, 'CastIron', 8)
            f.move((0, 0, z+h-.4))
            a.add(f)


def oven_door():
    a = Asset('SM_Kitchen_Oven_Door', 'Oven door')
    w, h, t = DOOR['w'], DOOR['h'], DOOR['t']
    # Built with the hinge line (bottom inner edge) at the origin, door closed, facing -Y.
    door = a.add(rbox((w, t, h), (0, -t/2, h/2), 1.6, 'BottleGreen', 5))
    win = rbox((44, t+2, 20), (0, -t/2, h/2+1.5), 2.2, 'BottleGreen', 4)
    a.cut(door, win)
    a.add(rbox((48, 1.2, 24), (0, -t/2, h/2+1.5), .5, 'Glass', 1))
    bezel = a.add(rbox((48, .9, 24), (0, -t-.25, h/2+1.5), .45, 'Brass', 3))
    a.cut(bezel, rbox((44, 3, 20), (0, -t-.25, h/2+1.5), 2.2, 'Brass', 4))
    a.add(rbox((w-8, .5, 4.5), (0, -t-.2, 4.2), .4, 'Sage', 3))
    a.add(rbox((14, .3, .9), (0, -t-.5, 4.2), .2, 'Lemon', 1))
    _bar(a, (0, -t, h-4.5), 62, 3.4)
    a.add(rbox((w-12, .5, h-12), (0, -.2, h/2), 1, 'Enamel', 2))                 # inner liner
    return a


# ---------------------------------------------------------------- chef knife
def chef_knife():
    a = Asset('SM_Kitchen_ChefKnife', "Chef's knife")
    # Lies flat on its side: blade along +Y, spine toward +X, thickness in Z.
    L = 20.5
    bm = bmesh.new()
    rows = []
    N, M = 30, 8
    for i in range(N+1):
        t = i/N
        y = 1.2+L*t
        spine = 1.0 - 1.55*(max(0, t-.62)/.38)**2
        edge = -3.6 + 3.05*(max(0, t-.45)/.55)**2.1
        if i == N:
            rows.append([bm.verts.new((spine, y, 0))])
            continue
        th = .24*(1-.55*t)
        ring = []
        for k in range(M+1):                                  # top face, spine -> edge
            s = k/M
            x = spine+(edge-spine)*s
            ring.append((x, th*min(1, (1-s)/.4)*.5+.012))
        for k in range(M-1, 0, -1):                           # bottom face, edge -> spine
            x, zz = ring[k]
            ring.append((x, -zz))
        rows.append([bm.verts.new((x, y, zz)) for x, zz in ring])
    for r0, r1 in zip(rows, rows[1:]):
        n = len(r0)
        for j in range(n):
            f = []
            for v in (r0[j], r0[(j+1) % n], r1[(j+1) % len(r1)], r1[j % len(r1)]):
                if v not in f:
                    f.append(v)
            bm.faces.new(f)
    bm.faces.new(rows[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    a.add(Part(bm, 'Steel'))
    # Brass bolster blending into the handle.
    a.add(loft([(-.4, 0, 0, -.2), (-.2, 2.0, 1.6, -.2), (.4, 2.5, 1.9, -.4), (1.2, 2.6, 1.5, -.8),
                (1.6, 1.0, .6, -1.2), (1.7, 0, 0, -1.2)], 'Brass', 16, .7))
    # Chestnut handle with three brass rivets.
    hs = [(-12.2, 0, 0), (-12.1, 1.6, 1.4), (-11.7, 2.5, 2.0), (-10.8, 2.9, 2.2), (-8, 2.6, 2.0),
          (-4, 2.35, 1.85), (-1.2, 2.4, 1.9), (-.5, 2.2, 1.8), (-.4, 0, 0)]
    a.add(loft([(y, w, h, -.15 if y < -10 else 0) for y, w, h in hs], 'Chestnut', 16, .62))
    for y in (-9.6, -6.2, -2.8):
        a.add(cyl(.42, h_at(hs, y)+.06, (0, y, 0), 'Brass', n=12, bevel=.08))
    a.add(cyl(.35, 2.3, (0, -11.75, 0), 'Brass', n=12, bevel=.08))            # lanyard eyelet
    return a


def h_at(hs, y):
    for (y0, _, h0), (y1, _, h1) in zip(hs, hs[1:]):
        if y0 <= y <= y1:
            return h0+(h1-h0)*(y-y0)/(y1-y0)
    return 2


# ---------------------------------------------------------------- cutting board
def cutting_board():
    a = Asset('SM_Kitchen_CuttingBoard', 'Cutting board')
    cu = bpy.data.curves.new('board', 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = .009
    cu.bevel_depth = .004
    cu.bevel_resolution = 3
    cu.resolution_u = 6

    def spline(pts):
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts)-1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x*.01, y*.01, 0, 1)
        sp.use_cyclic_u = True

    out = []
    def arc(cx, cy, r, a0, a1, n=8):
        for k in range(n+1):
            t = radians(a0+(a1-a0)*k/n)
            out.append((cx+r*cos(t), cy+r*sin(t)))
    W, Hh, R = 24, 36, 3                      # body 24 x 36 with a 9 cm paddle handle along +Y
    arc(W/2-R, -Hh/2+R, R, -90, 0)
    arc(W/2-R, Hh/2-R, R, 0, 60)
    out += [(6.2, Hh/2+1.5), (5, Hh/2+3)]
    arc(0, Hh/2+6.5, 5, 0, 180, 12)
    out += [(-5, Hh/2+3), (-6.2, Hh/2+1.5)]
    arc(-W/2+R, Hh/2-R, R, 120, 180)
    arc(-W/2+R, -Hh/2+R, R, 180, 270)
    spline(out)
    spline([(1.3*cos(tau*k/20), Hh/2+6.8+1.3*sin(tau*k/20)) for k in range(20)][::-1])
    ob = bpy.data.objects.new('board', cu)
    a.col.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    from shapes import material
    me.materials.append(material('HoneyOak'))
    board = bpy.data.objects.new('board', me)
    a.col.objects.link(board)
    a.objs.append(board)
    board.location.z = .013
    # Chestnut inlay strips across the end grain.
    for y in (-14.5, -13.4):
        a.add(rbox((W-.9, .45, 2.65), (0, y, 1.3), .2, 'Chestnut', 2))
    return a


# ---------------------------------------------------------------- frying pan
def frying_pan():
    a = Asset('SM_Kitchen_FryingPan', 'Frying pan')
    R, H, t = 13.5, 5, .45
    a.add(lathe([(0, 0), (R-3.2, 0), (R-2.2, .15), (R-1.1, .9), (R-.4, 2.6), (R+.1, H-.2), (R+.15, H),
                 (R-.32, H+.05), (R-.4-t, H-.3), (R-.8-t, 2.6), (R-1.5-t, .9+t*.6), (R-2.6-t, t+.2),
                 (R-3.4, t), (0, t)], 'CastIron', 48))
    # Riveted strap and turned chestnut handle with a brass ferrule.
    a.add(loft([(R-1.4, 0, 0, 0, 3.3), (R-1.1, 3.6, 2.2, 0, 3.3), (R+1.4, 3.2, 1.7, 0, 3.4),
                (R+5.5, 2.5, 1.6, 0, 4.2), (R+6.4, 0, 0, 0, 4.3)], 'CastIron', 16, .6))
    for x in (-.9, .9):
        a.add(cyl(.42, .5, (x, -(R-.6), 3.4), 'Brass', (pi/2, 0, 0), 12, .12))
    base = R+5
    a.add(loft([(base, 0, 0, 0, 4.25), (base+.05, 2.3, 2.3, 0, 4.25), (base+1.6, 2.4, 2.4, 0, 4.3),
                (base+1.7, 0, 0, 0, 4.3)], 'Brass', 20, 1))
    hs = [(base+1.6, 2.2), (base+2.6, 2.5), (base+7, 2.8), (base+13, 2.5), (base+16.5, 3.0),
          (base+17.6, 2.6), (base+18, 1.3), (base+18.1, 0)]
    a.add(loft([(y, w, w*.92, 0, 4.3+(y-base)*.12) for y, w in hs], 'Chestnut', 18, 1))
    a.add(torus(.55, .16, (0, base+17.2, 4.3+17.2*.12+1.25), 'Brass', (0, pi/2, 0), 14, 6))
    # Rotate so the handle points along -Y like the other tools.
    for o in a.objs:
        o.data.transform(Matrix.Rotation(pi, 4, 'Z'))
    return a


# ---------------------------------------------------------------- stock pot and lid
POT_R, POT_H = 12, 20


def stock_pot():
    a = Asset('SM_Kitchen_StockPot', 'Stock pot')
    R, H, t = POT_R, POT_H, .35
    a.add(lathe([(0, 0), (R-1, 0), (R-.2, .4), (R, 1.2), (R, H-.8), (R+.35, H-.3), (R+.3, H),
                 (R-t, H), (R-t, 1.2+t), (R-1-t, t+.1), (0, t)], 'Copper', 48))
    a.add(lathe([(0, -.01), (R-1.2, -.01), (R-.4, .3), (R+.04, 1.1), (R+.04, 2.4), (0, 2.4)],
                'BrushedSteel', 48))   # steel-clad base band
    for s in (-1, 1):                                                            # cast brass handles
        x = s*R
        a.add(rod((x-s*.2, -3.4, H-3.2), (x+s*3, -3.4, H-2.4), .55, 'Brass'))
        a.add(rod((x-s*.2, 3.4, H-3.2), (x+s*3, 3.4, H-2.4), .55, 'Brass'))
        a.add(rod((x+s*3, -3.6, H-2.4), (x+s*3, 3.6, H-2.4), .65, 'Brass'))
        for y in (-3.4, 3.4):
            a.add(cyl(.9, .5, (x-s*.05, y, H-3.2), 'Brass', (0, pi/2, 0), 14, .15))
    return a


def stock_pot_lid():
    a = Asset('SM_Kitchen_StockPot_Lid', 'Stock pot lid')
    R = POT_R
    a.add(lathe([(0, 2.6), (3, 2.45), (8, 1.6), (R-.2, .5), (R+.45, .25), (R+.5, 0), (R-.4, 0),
                 (R-.5, -.6), (R-.85, -.6), (R-.8, .2), (8, 1.2), (3, 2.05), (0, 2.2)], 'Copper', 48))
    a.add(lathe([(0, 2.4), (2, 2.4), (2.2, 2.7), (1.1, 3.1), (1.2, 4.6), (2.6, 5.1), (2.5, 5.8),
                 (1.6, 6.3), (0, 6.4)], 'Brass', 28))
    return a


# ---------------------------------------------------------------- moka pot
def moka_pot():
    a = Asset('SM_Kitchen_MokaPot', 'Moka pot')
    ph = pi/8
    a.add(lathe([(0, 0), (4.6, 0), (4.9, .3), (4.9, .6), (4.0, 7.0), (4.25, 7.3), (4.25, 8.2), (0, 8.2)],
                'BrushedSteel', 8, phase=ph))                                    # boiler
    a.add(cyl(.55, 1.2, (4.3, 0, 4.6), 'Steel', (0, pi/2-.15, 0), 12, .15))     # safety valve
    a.add(lathe([(0, 8.1), (4.35, 8.1), (4.4, 8.9), (4.0, 9.3), (4.1, 9.3), (5.2, 15.2), (5.3, 15.6),
                 (0, 15.6)], 'BrushedSteel', 8, phase=ph))                       # collector
    a.add(lathe([(0, 15.5), (5.45, 15.5), (5.5, 15.9), (4.6, 16.7), (2.2, 17.2), (0, 17.3)],
                'BrushedSteel', 8, phase=ph))                                    # lid
    a.add(lathe([(0, 17.1), (.9, 17.1), (1.05, 17.6), (.7, 18.2), (1.1, 18.8), (.8, 19.3), (0, 19.4)],
                'BottleGreen', 16))                                              # finial
    # Spout pinched from the octagon edge facing -Y.
    a.add(loft([(-4.6, 2.8, .9, 0, 15.3), (-5.6, 2.2, .7, 0, 15.6), (-6.6, 1.2, .5, 0, 16.1), (-6.8, 0, 0, 0, 16.2)],
               'BrushedSteel', 12, .7))
    # Bottle green heat-proof handle on the +Y side, brass collar.
    a.add(rbox((2.4, 2.8, 1.4), (0, 5.4, 14.0), .4, 'BrushedSteel', 2))
    a.add(loft([(6.4, 2.1, 1.2, 0, 14.1), (6.8, 2.2, 1.9, 0, 14.1), (8.0, 2.0, 2.0, 0, 13.4),
                (9.1, 1.9, 2.0, 0, 11.6), (9.6, 1.8, 1.9, 0, 9.6), (9.5, 1.7, 1.7, 0, 8.6),
                (9.3, 0, 0, 0, 8.4)], 'BottleGreen', 14, .8))
    a.add(rbox((2.2, 1.1, 2.0), (0, 6.15, 14.1), .35, 'Brass', 2))
    return a


# ---------------------------------------------------------------- rolling pin
def rolling_pin():
    a = Asset('SM_Kitchen_RollingPin', 'Rolling pin')
    R = 3.0
    barrel = [(-15.5, 0), (-15.5, R-.6), (-15.3, R-.1), (-14.8, R), (14.8, R), (15.3, R-.1), (15.5, R-.6), (15.5, 0)]
    a.add(lathe([(r, z) for z, r in barrel], 'HoneyOak', 32, (0, 0, R), (pi/2, 0, 0)))
    for s in (-1, 1):
        prof = [(0, 15.4), (1.1, 15.4), (1.0, 16.4), (.85, 17.0), (1.35, 20.2), (1.5, 22.0), (1.3, 23.0),
                (.7, 23.4), (0, 23.45)]
        p = lathe(prof, 'HoneyOak', 20)
        p.move(rot=(-pi/2 if s > 0 else pi/2, 0, 0)).move((0, 0, R))
        a.add(p)
        a.add(torus(1.0, .22, (0, s*16.7, R), 'Brass', (pi/2, 0, 0), 20, 6))
    a.add(torus(R+.02, .07, (0, 12.5, R), 'Chestnut', (pi/2, 0, 0), 40, 4))
    a.add(torus(R+.02, .07, (0, -12.5, R), 'Chestnut', (pi/2, 0, 0), 40, 4))
    return a


ALL = [toaster, oven, oven_door, chef_knife, cutting_board, frying_pan, stock_pot,
       stock_pot_lid, moka_pot, rolling_pin]
