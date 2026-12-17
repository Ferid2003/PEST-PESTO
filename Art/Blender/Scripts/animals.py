"""Pest & Pesto - farm animals: growth stages and products.
Run: python animals.py <animal> <outdir>   (animal: sheep)

Animals face +X (Unreal forward), Z up, metres, pivot at the bottom centre between the hooves.
Animals are never slaughtered: products are collected on a timer from the producing adult.
"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import M, MATS, prim, place, lathe, new_obj, leaf, TAU
from crops import finish, append, render


def amats():
    MATS.clear()
    return dict(
        wool=M("M_Animal_SheepWool", "#EDE2CC", 0.95, sss=0.05),
        wool_lamb=M("M_Animal_SheepWoolLamb", "#F6EEDD", 0.95, sss=0.05),
        wool_shorn=M("M_Animal_SheepWoolShorn", "#E3D2B4", 0.9, sss=0.05),
        face=M("M_Animal_SheepFace", "#C9A27E", 0.7, sss=0.1),
        ear_in=M("M_Animal_SheepEarInner", "#D9988A", 0.6, sss=0.15),
        nose=M("M_Animal_SheepNose", "#7E5048", 0.45),
        eye=M("M_Animal_Eye", "#1E1A18", 0.08),
        hoof=M("M_Animal_Hoof", "#4A3428", 0.5),
        twine=M("M_Fabric_Twine", "#D8C090", 0.9),
        meat=M("M_Food_LambMeat", "#A24840", 0.4, sss=0.1),
        meat_cut=M("M_Food_LambMeatCut", "#C2625A", 0.35, sss=0.1),
        fat=M("M_Food_LambFat", "#E8CFA8", 0.45, sss=0.1),
        bone=M("M_Food_Bone", "#EADFC8", 0.5),
        paper=M("M_Paper_Butcher", "#D9C2A0", 0.85),
        glass=glass_mat(),
        milk=M("M_Food_SheepMilk", "#FBF6EA", 0.25, sss=0.2),
        cork=M("M_Wood_Cork", "#B98A5A", 0.85),
        brass=M("M_Metal_AntiqueBrass", "#E0A556", 0.35, metal=1.0),
        label=M("M_Paper_LabelIvory", "#FFF1D0", 0.8),
        rind=M("M_Food_PecorinoRind", "#D4B27A", 0.75),
        cheese=M("M_Food_Pecorino", "#F3E4BE", 0.55, sss=0.1),
    )


def glass_mat():
    g = M("M_Glass_Clear", "#F2F5F0", 0.05)
    b = g.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.95; b.inputs["IOR"].default_value = 1.45
    return g


# ---------- helpers ----------
def blob(name, elems, mat, res=0.012, thresh=0.6, dec=None):
    """Metaball blob -> mesh. elems: (co, radius, (sx,sy,sz) or None, rot_quat or None)."""
    mb = bpy.data.metaballs.new(name); mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    for co, r, sc, *rest in elems:
        e = mb.elements.new(type='ELLIPSOID' if sc else 'BALL')
        e.co = co; e.radius = r
        if sc: e.size_x, e.size_y, e.size_z = sc
        if rest and rest[0] is not None: e.rotation = rest[0]
    o = bpy.data.objects.new(name, mb); bpy.context.collection.objects.link(o)
    to_mesh(o)
    o = bpy.context.active_object; o.data.materials.clear(); o.data.materials.append(mat)
    if dec and len(o.data.polygons):  # keep roughly `dec` triangles
        d = o.modifiers.new("Dec", 'DECIMATE'); d.ratio = min(1.0, dec/(2*len(o.data.polygons))); o = to_mesh(o)
    for p in o.data.polygons: p.use_smooth = True
    return o


def to_mesh(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    return bpy.context.active_object


def fluff(o, depth, cell, seed=0, smooth=2, target=None):
    """Puffy wool locks: Voronoi-cell domes pushed out along the normals, softened, then decimated."""
    t = bpy.data.textures.new(f"Wool{seed}", 'CLOUDS'); t.noise_basis = 'VORONOI_F1'; t.noise_scale = cell; t.noise_depth = 0
    d = o.modifiers.new("Locks", 'DISPLACE'); d.texture = t; d.mid_level = 1.0; d.strength = -depth; d.texture_coords = 'OBJECT'
    e = bpy.data.objects.new(f"WoolOff{seed}", None); bpy.context.collection.objects.link(e)
    e.location = (seed*0.37, seed*0.21, seed*0.13); d.texture_coords_object = e
    t2 = bpy.data.textures.new(f"WoolN{seed}", 'CLOUDS'); t2.noise_scale = cell*2.5
    d2 = o.modifiers.new("Wobble", 'DISPLACE'); d2.texture = t2; d2.strength = depth*0.5; d2.mid_level = 0.5
    if smooth:
        s = o.modifiers.new("Soft", 'SMOOTH'); s.factor = 0.6; s.iterations = smooth
    if target:
        n = len(o.data.polygons) * 2
        if n > target:
            dm = o.modifiers.new("Dec", 'DECIMATE'); dm.ratio = target / n
    o = to_mesh(o); bpy.data.objects.remove(e)
    for p in o.data.polygons: p.use_smooth = True
    return o


def locks(o, R, depth, rnd, target=None, smooth=4):
    """Cumulus wool: Poisson-scattered lock centres on the surface, each pushing up a round dome
    (hemispherical falloff), so the coat reads as soft puffs with creases between them."""
    from mathutils.kdtree import KDTree
    me = o.data; vs = me.vertices; gap = R*1.25
    order = list(range(len(vs))); rnd.shuffle(order)
    cells, centres = {}, []
    key = lambda c: (int(c.x//gap), int(c.y//gap), int(c.z//gap))
    for i in order:
        c = vs[i].co; k = key(c)
        near = [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for q in cells.get((k[0]+dx, k[1]+dy, k[2]+dz), ())]
        if all((c - q).length > gap for q in near):
            cells.setdefault(k, []).append(c.copy()); centres.append((c.copy(), R*rnd.uniform(0.85, 1.15)))
    kd = KDTree(len(centres))
    for j, (c, r) in enumerate(centres): kd.insert(c, j)
    kd.balance()
    # smoothed normals so every dome is pushed out along the coat, not along local mesh noise
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    n_s = [v.normal.copy() for v in bm.verts]
    for _ in range(4):
        n_s = [(n_s[v.index] + sum((n_s[e.other_vert(v).index] for e in v.link_edges), Vector())).normalized() for v in bm.verts]
    bm.free(); disp = []
    for v in vs:
        ws = sorted(((1 - (d/centres[j][1])**2)**1.5 for c, j, d in kd.find_range(v.co, R*1.2) if d < centres[j][1]), reverse=True)
        h = (ws[0] + 0.35*ws[1]) if len(ws) > 1 else (ws[0] if ws else 0.0)   # soft max: creases stay rounded
        disp.append(n_s[v.index]*depth*min(h, 1.1))
    for v, dv in zip(vs, disp):
        v.co += dv
    if smooth:
        sm = o.modifiers.new("Soft", 'SMOOTH'); sm.factor = 0.45; sm.iterations = smooth
    if target and len(me.polygons)*2 > target:
        dm = o.modifiers.new("Dec", 'DECIMATE'); dm.ratio = target/(len(me.polygons)*2)
    o = to_mesh(o)
    for p in o.data.polygons: p.use_smooth = True
    return o


def surf(o, origin, direction):
    """First hit on mesh o from origin along direction (world space)."""
    inv = o.matrix_world.inverted()
    ok, loc, nrm, _ = o.ray_cast(inv @ Vector(origin), (inv.to_3x3() @ Vector(direction)).normalized())
    return (o.matrix_world @ loc, (o.matrix_world.to_3x3() @ nrm).normalized()) if ok else (None, None)


def sphere(mat, r, loc, scale=(1, 1, 1), seg=16, rings=10, rot=(0, 0, 0)):
    s = prim("uv_sphere", mat, radius=r, segments=seg, ring_count=rings)
    return place(s, loc, rot, scale)


def leg(m, x, y, top, r, mat=None, hoof_h=0.05):
    """Tapered leg with a knee bump and a rounded, split-looking hoof."""
    H = top
    prof = [(0.0, hoof_h - 0.004), (r*0.92, hoof_h - 0.004), (r*0.85, hoof_h + 0.01), (r*0.78, H*0.18), (r*0.86, H*0.34),
            (r*1.02, H*0.42), (r*0.92, H*0.52), (r*1.0, H*0.75), (r*1.1, H), (0, H)]
    o = lathe("Leg", prof, 14, [mat or m['face']]); o.location = (x, y, 0)
    hp = [(0, 0.0), (r*1.12, 0.0), (r*1.18, 0.006), (r*1.12, hoof_h*0.7), (r*0.95, hoof_h), (0, hoof_h)]
    h = lathe("Hoof", hp, 14, [m['hoof']]); h.location = (x, y, 0)
    # cleft at the front of the hoof
    c = prim("cube", m['hoof'], size=1); place(c, (x + r*1.05, y, hoof_h*0.45), scale=(r*0.5, r*0.12, hoof_h*0.9))
    c.data.materials[0] = m['nose']
    return o


# ---------- sheep ----------
SHEEP = {  # proportions per stage (metres); lambs: big head, long legs, thin coat
    "lamb":     dict(s=0.52, leg=0.21, lx=0.22, ly=0.14, lz=0.14, head=0.78, depth=0.012, cell=0.036, puffs=140, shell=0.85, neck=0.6, wool='wool_lamb', tail=0.045, legr=0.024, britches=0.0, topknot=0.5),
    "juvenile": dict(s=0.75, leg=0.29, lx=0.30, ly=0.18, lz=0.17, head=0.88, depth=0.018, cell=0.05, puffs=200, shell=0.86, neck=0.5, wool='wool', tail=0.06, legr=0.029, britches=0.85, topknot=0.75),
    "adult":    dict(s=1.00, leg=0.32, lx=0.41, ly=0.27, lz=0.25, head=1.00, depth=0.032, cell=0.065, puffs=260, shell=0.87, neck=0.4, wool='wool', tail=0.075, legr=0.033, britches=1.0, topknot=1.0),
    "shorn":    dict(s=1.00, leg=0.32, lx=0.38, ly=0.22, lz=0.21, head=1.00, depth=0.006, cell=0.03, puffs=200, shell=0.8, neck=0.4, wool='wool_shorn', tail=0.05, legr=0.033, britches=0.0, topknot=0.0),
}


def sheep(m, rnd, p, target):
    lx, ly, lz, hs = p['lx'], p['ly'], p['lz'], p['head']
    bz = p['leg'] + lz*0.75            # body centre height
    wool = m[p['wool']]
    # head position: forward and up from the chest, nose pitched down
    hx, hz = lx*1.0 + 0.13*hs, bz + lz*0.6 + 0.09*hs*(1 + p['neck'])
    # --- fleece body: core volumes plus a crust of round puffs (one metaball so it all melts together)
    core = [((0, 0, bz), lx*0.95, (1.0, ly/lx, lz/lx)),
            ((-lx*0.5, 0, bz + lz*0.05), ly*0.95, (1.0, 1.0, lz/ly)),
            ((lx*0.5, 0, bz + lz*0.05), ly*0.95, (1.0, 0.98, lz/ly*1.05)),
            ((lx*0.85, 0, bz + lz*0.4), ly*0.7, (1.0, 0.9, 1.15)),                 # neck root
            ((hx - 0.11*hs, 0, hz - 0.05*hs), 0.085*hs, (1.0, 1.1, 1.1))]          # collar behind the head
    E = list(core)
    E.append(((-lx*1.0, 0, bz + lz*0.3), p['tail'], (1.0, 0.8, 1.25)))            # tail tuft
    if p['britches'] > 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                E.append(((sx*lx*0.6, sy*ly*0.45, bz - lz*0.55), ly*0.55*p['britches'], (1.0, 0.85, 1.3)))
    if p['topknot'] > 0:
        E.append(((hx - 0.02*hs, 0, hz + 0.09*hs), 0.075*hs*p['topknot'], (1.0, 1.15, 0.8)))
    body = blob("Fleece", E, wool, res=0.0085 if p['s'] > 0.6 else 0.0065)
    body = locks(body, p['cell'], p['depth'], rnd, target=target)
    # --- head: cranium + muzzle, tilted nose-down
    hd = blob("Head", [((0, 0, 0), 0.13*hs, (1.0, 0.82, 0.92)),
                       ((0.09*hs, 0, -0.03*hs), 0.105*hs, (1.0, 0.72, 0.8)),
                       ((0.125*hs, 0, -0.045*hs), 0.08*hs, (0.85, 0.82, 0.75))], m['face'], res=0.0075, dec=2400)
    hd.rotation_euler = (0, math.radians(30), 0); hd.location = (hx, 0, hz)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()
    # nose pad and mouth line
    tip, n = surf(hd, (hx + 0.5, 0, hz - 0.07*hs), (-1, 0, 0.25))
    if tip:
        sphere(m['nose'], 0.028*hs, tip - n*0.012*hs, (0.55, 1.0, 0.75), rot=(0, -math.radians(20), 0))
        for sy in (-1, 1):  # nostrils
            sphere(m['eye'], 0.0075*hs, tip + Vector((0.002, sy*0.014*hs, 0.006*hs)), (0.6, 1.0, 1.3), seg=8, rings=6)
    # eyes on the sides of the head, slightly forward
    for sy in (-1, 1):
        o = Vector((hx + 0.045*hs, sy*0.4, hz + 0.005*hs)); pt, nn = surf(hd, o, (0, -sy, 0))
        if pt:
            er = 0.021*hs*(1.15 if p['s'] < 0.6 else 1.0)   # lambs get slightly larger eyes
            sphere(m['eye'], er, pt - nn*er*0.4, (1, 0.75, 1.05), seg=16, rings=10)
            sphere(m['face'], er*1.15, pt - nn*er*0.55 + Vector((0, 0, er*0.55)), (1.1, 0.9, 0.45), seg=14, rings=8)  # heavy lid
    # ears: flat leaves sticking out sideways and drooping
    for sy in (-1, 1):
        L, W = 0.115*hs, 0.055*hs
        ear = sphere(m['face'], 1.0, (0, 0, 0), (L*0.5, W*0.5, W*0.17), seg=14, rings=8)
        inner = sphere(m['ear_in'], 1.0, (0.006*hs, 0, W*0.06), (L*0.4, W*0.36, W*0.1), seg=14, rings=8)
        for e_ in (ear, inner):
            e_.location += Vector((L*0.5, 0, 0))
        root = Vector((hx - 0.03*hs, sy*0.075*hs, hz + 0.045*hs))
        bpy.context.view_layer.update()
        for e_ in (ear, inner):
            mw = Matrix.Translation(root) @ Matrix.Rotation(sy*math.radians(95), 4, 'Z') @ Matrix.Rotation(math.radians(-sy*25), 4, 'X') \
                @ Matrix.Rotation(math.radians(18), 4, 'Y')
            e_.matrix_world = mw @ e_.matrix_world
    # legs reach up into the fleece
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(m, sx*lx*0.6, sy*ly*0.42, bz - lz*0.2, p['legr'])
    return body


def sheep_stage(key, target):
    return lambda m, rnd: sheep(m, rnd, SHEEP[key], target)


# ---------- products ----------
def wool_bundle(m, rnd):
    """Raw shorn fleece rolled into a bundle and tied with two loops of twine."""
    E = [((x, 0, 0.1), 0.13, (1.0, 0.95, 0.8)) for x in (-0.1, 0.0, 0.1)]
    b = blob("WoolBundle", E, m['wool'], res=0.007)
    b = locks(b, 0.032, 0.012, rnd, target=6000)
    vs = [b.matrix_world @ v.co for v in b.data.vertices]
    for x0 in (-0.075, 0.075):
        ring = [v for v in vs if abs(v.x - x0) < 0.008]
        ry = max(abs(v.y) for v in ring); z0 = min(v.z for v in ring); z1 = max(v.z for v in ring)
        rz = (z1 - z0)/2; cz = (z0 + z1)/2
        t = prim("torus", m['twine'], major_radius=1.0, minor_radius=0.0045, major_segments=40, minor_segments=6)
        bpy.ops.object.transform_apply(scale=True)
        for v in t.data.vertices:  # squash the ring onto the bundle's cross-section, biting in a little
            v.co.x *= ry*0.94; v.co.y *= rz*0.94
        place(t, (x0, 0, cz), (0, math.radians(90), 0))
        if x0 > 0:
            k = sphere(m['twine'], 0.012, (x0, 0, z1 - 0.012), (1.2, 1, 0.7))
            for a_ in (-0.6, 0.7):
                e = prim("cylinder", m['twine'], vertices=6, radius=0.0032, depth=0.055)
                place(e, (x0 + 0.022*math.cos(a_), 0.022*math.sin(a_), z1 - 0.014), (0, math.radians(75), a_))


def lamb_leg(m, rnd):
    """Leg of lamb (from the butcher in town: the farm sheep are kept for wool and milk)."""
    E = [((0.0, 0, 0.08), 0.14, (1.2, 0.95, 0.66)), ((-0.07, 0, 0.075), 0.12, (1.0, 0.95, 0.66)),
         ((0.13, 0, 0.06), 0.075, (1.3, 0.75, 0.65)), ((0.19, 0, 0.05), 0.045, (1.0, 0.75, 0.75))]
    meat = blob("Meat", E, m['meat'], res=0.007, dec=2500)
    meat.data.materials.append(m['meat_cut'])
    for f in meat.data.polygons:  # cut face at the wide end
        if f.normal.x < -0.75 and f.center.x < -0.1: f.material_index = 1
    # fat cap: a slightly raised copy of the thick end, so only its top shows through the meat
    blob("FatCap", [((0.0, 0, 0.088), 0.137, (1.15, 0.9, 0.62)), ((-0.07, 0, 0.083), 0.117, (0.95, 0.9, 0.62))], m['fat'], res=0.007, dec=1800)
    # cut bone on the wide end, shank bone sticking out of the narrow end
    sphere(m['bone'], 0.022, (-0.15, 0.01, 0.075), (0.3, 1, 1))
    bn = prim("cylinder", m['bone'], vertices=12, radius=0.013, depth=0.09); place(bn, (0.24, 0, 0.05), (0, math.radians(90), 0))
    for dy in (-0.009, 0.009):
        sphere(m['bone'], 0.013, (0.287, dy, 0.05), seg=10, rings=6)
    # butcher's paper underneath
    pp = prim("plane", m['paper'], size=1); place(pp, (0.04, 0, 0.002), (0, 0, math.radians(8)), (0.52, 0.36, 1))


def milk_bottle(m, rnd):
    """Glass bottle of sheep's milk, cork stopper, twine and a bottle-green label (1 L)."""
    H = 0.25
    out = [(0, 0), (0.042, 0), (0.046, 0.004), (0.047, 0.15), (0.042, 0.18), (0.024, 0.205), (0.019, 0.215), (0.019, 0.238), (0.022, 0.242), (0.022, 0.25), (0.016, 0.25), (0.016, 0.21), (0.0, 0.21)]
    lathe("Bottle", [(0, 0.004), (0.041, 0.004)] + out[2:9] + [(0.022, 0.25), (0.0155, 0.25), (0.0155, 0.24), (0.017, 0.215), (0.039, 0.18), (0.0435, 0.15), (0.043, 0.006), (0, 0.006)], 40, [m['glass']])
    lathe("Milk", [(0, 0.007), (0.042, 0.007), (0.0425, 0.15), (0.038, 0.18), (0.022, 0.2), (0, 0.2)], 40, [m['milk']])
    lathe("Cork", [(0, 0.232), (0.0158, 0.232), (0.017, 0.262), (0.015, 0.265), (0, 0.265)], 20, [m['cork']])
    lathe("Label", [(0.0478, 0.07), (0.0478, 0.11)], 40, [m['label']])
    t = prim("torus", m['twine'], major_radius=0.02, minor_radius=0.0022, major_segments=24, minor_segments=5); place(t, (0, 0, 0.207))
    tl = prim("cylinder", m['twine'], vertices=5, radius=0.002, depth=0.04); place(tl, (0.026, 0, 0.19), (0, math.radians(15), 0))
    tag = prim("cube", m['paper'], size=1); place(tag, (0.03, 0, 0.165), (0, math.radians(10), 0), (0.003, 0.022, 0.03))


def pecorino(m, rnd):
    """Wheel of pecorino (made from sheep's milk in the kitchen) with a wedge cut out."""
    R, H, b = 0.11, 0.1, 0.014
    prof = [(0, 0)] + [(R - b + b*math.sin(a), b - b*math.cos(a)) for a in [i*math.pi/2/5 for i in range(6)]] + \
        [(R, b + (H - 2*b)*k/12) for k in range(1, 12)] + [(R - b + b*math.cos(a), H - b + b*math.sin(a)) for a in [i*math.pi/2/5 for i in range(6)]] + [(0, H)]
    w = lathe("Wheel", prof, 120, [m['rind']])
    w.data.materials.append(m['cheese'])
    # basket-weave dimples on the rind
    bm = bmesh.new(); bm.from_mesh(w.data)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r > R - b*0.5 and b < v.co.z < H - b:
            a = math.atan2(v.co.y, v.co.x)
            k = 1 - 0.03*max(0.0, math.sin(a*30)*math.sin((v.co.z - b)*math.pi/(H - 2*b)*6))
            v.co.x *= k; v.co.y *= k
    bm.to_mesh(w.data); bm.free()
    # wedge cut: boolean with a prism, new faces take the cheese material
    bm = bmesh.new(); a0, a1 = math.radians(-25), math.radians(25)
    pts = [(0, 0), (0.3*math.cos(a0), 0.3*math.sin(a0)), (0.3*math.cos(a1), 0.3*math.sin(a1))]
    vs = [bm.verts.new((x, y, z)) for z in (-0.05, H + 0.05) for x, y in pts]
    bm.faces.new(vs[:3][::-1]); bm.faces.new(vs[3:])
    for i in range(3):
        j = (i + 1) % 3; bm.faces.new((vs[i], vs[j], vs[3 + j], vs[3 + i]))
    cut = new_obj("Cut", bm, [m['cheese']]); cut.location = (-0.004, 0, 0)
    bo = w.modifiers.new("Wedge", 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    bo.material_mode = 'TRANSFER'
    to_mesh(w); bpy.data.objects.remove(cut)
    for p in w.data.polygons:
        p.use_smooth = p.material_index == 0


# ---------- cow ----------
def tube(name, pts, radii, mat, sides=10, cap=True):
    """Swept tube through pts (world space) with per-point radius; rounded closed ends."""
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(a).normalized(); v = t.cross(u)
        rings.append([bm.verts.new(p + radii[i]*(math.cos(TAU*k/sides)*u + math.sin(TAU*k/sides)*v)) for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            f = bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k])); f.smooth = True
    if cap:
        for r, end in ((rings[0], pts[0]), (rings[-1], pts[-1])):
            c = bm.verts.new(Vector(end))
            for k in range(sides):
                f = bm.faces.new((r[k], r[(k + 1) % sides], c)); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])


def cmats_add(m):
    m.update(
        coat=M("M_Animal_CowCoat", "#B8875A", 0.75, sss=0.05),
        coat_calf=M("M_Animal_CowCoatCalf", "#C9A07A", 0.75, sss=0.05),
        coat_dark=M("M_Animal_CowCoatDark", "#7A5238", 0.8),
        cream=M("M_Animal_CowCream", "#EAD9BC", 0.7, sss=0.05),
        goat=M("M_Animal_GoatCoat", "#8E5A3A", 0.8, sss=0.05),
        goat_kid=M("M_Animal_GoatCoatKid", "#A8724C", 0.8, sss=0.05),
        goat_dark=M("M_Animal_GoatCoatDark", "#4E3426", 0.85),
        goat_pale=M("M_Animal_GoatPale", "#E6D2B0", 0.8),
        cow_nose=M("M_Animal_CowNose", "#5A4440", 0.35),
        horn=M("M_Animal_Horn", "#E8DCC0", 0.45),
        horn_tip=M("M_Animal_HornTip", "#5A4A3E", 0.4),
        udder=M("M_Animal_Udder", "#E3A99A", 0.55, sss=0.15),
        leather=M("M_Leather_Strap", "#75412B", 0.6),
        enamel=M("M_Metal_EnamelSage", "#518476", 0.3),
        butter=M("M_Food_Butter", "#F3D98A", 0.35, sss=0.1),
        parchment=M("M_Paper_Parchment", "#F2E6CC", 0.8),
        ricotta=M("M_Food_Ricotta", "#FBF7EE", 0.6, sss=0.15),
        straw=M("M_Fabric_Wicker", "#D8C090", 0.85),
        mozz=M("M_Food_Mozzarella", "#FFF6E2", 0.35, sss=0.2),
        ceramic=M("M_Ceramic_Cream", "#FFF1D0", 0.25),
        green=M("M_Ceramic_BottleGreen", "#20504A", 0.3),
        beef=M("M_Food_BeefRaw", "#A33A35", 0.4, sss=0.1),
        terracotta=M("M_Terracotta", "#C0633D", 0.8),
        oak=M("M_Wood_Oak", "#B57140", 0.55),
        herb=M("M_Food_Herbs", "#4E7A2A", 0.5),
        pepper=M("M_Food_BlackPepper", "#2B2420", 0.6),
    )
    return m


COW = {  # metres; calves: big head and long legs, adults: deep barrel, horns, udder, bell
    "calf":   dict(leg=0.36, lx=0.36, ly=0.16, lz=0.19, head=0.88, coat='coat_calf', horns=0.0, udder=0.0, bell=0.0, legr=0.04, snout=0.72),
    "heifer": dict(leg=0.44, lx=0.55, ly=0.25, lz=0.29, head=1.05, coat='coat', horns=0.55, udder=0.0, bell=0.0, legr=0.052, snout=0.72),
    "adult":  dict(leg=0.5, lx=0.72, ly=0.33, lz=0.38, head=1.2, coat='coat', horns=1.0, udder=1.0, bell=1.0, legr=0.062, snout=0.72),
}

GOAT_BASE = dict(hornstyle='back', tail='up', dewlap=0.0, muzzle='goat', tuft='goat_dark', droop=35, ear=0.95, mz=0.72)
GOAT = {  # same body builder as the cow with goat proportions: slim, long neck, beard, swept-back horns, flag tail
    "kid":      dict(GOAT_BASE, leg=0.22, lx=0.23, ly=0.11, lz=0.13, head=0.58, coat='goat_kid', muzzle='goat_kid', horns=0.0, udder=0.0, bell=0.0, legr=0.026, neckup=0.03, beard=0.0),
    "juvenile": dict(GOAT_BASE, leg=0.28, lx=0.32, ly=0.15, lz=0.18, head=0.68, coat='goat', horns=0.4, udder=0.0, bell=0.0, legr=0.032, neckup=0.05, beard=0.0),
    "adult":    dict(GOAT_BASE, leg=0.33, lx=0.41, ly=0.2, lz=0.24, head=0.78, coat='goat', horns=1.0, udder=0.55, bell=1.0, legr=0.038, neckup=0.07, beard=1.0),
}


def cow(m, rnd, p):
    m = cmats_add(m)
    lx, ly, lz, hs = p['lx'], p['ly'], p['lz'], p['head']
    coat = m[p['coat']]
    bz = p['leg'] + lz*0.85
    hx, hz = lx*1.12 + 0.2*hs, bz + lz*0.5 + 0.05*hs + p.get('neckup', 0.0)
    neck = Vector((lx*0.98, 0, bz + lz*0.28))
    E = [((0, 0, bz), lx, (1.0, ly/lx, lz/lx)),
         ((-lx*0.62, 0, bz + lz*0.12), ly*1.05, (1.15, 1.0, lz/ly*0.95)),            # hips / rump
         ((lx*0.55, 0, bz + lz*0.02), ly*1.05, (1.1, 0.95, lz/ly*1.05)),             # chest
         ((-lx*0.85, 0, bz + lz*0.45), ly*0.7, (1.0, 1.05, 0.55)),                   # pin bones, flat top of the rump
         (tuple(neck), ly*0.95, (1.25, 0.82, 1.0)),                                  # neck root
         ((lx*0.98 + 0.12*hs, 0, bz + lz*0.38 + p.get('neckup', 0.0)*0.5), 0.16*hs, (1.4, 0.75, 1.0)),   # neck
         ((lx*1.0, 0, bz - lz*0.35), ly*0.55*p.get('dewlap', 1.0), (1.2, 0.35, 0.9))]   # dewlap
    for sx in (-1, 1):  # thighs and shoulders melt into the body
        for sy in (-1, 1):
            E.append(((sx*lx*0.68, sy*ly*0.6, bz - lz*0.5), ly*0.7, (1.0, 0.8, 1.5)))
    body = blob("Body", E, coat, res=0.014 if lx > 0.5 else 0.01, dec=9000)
    # head: cranium, long face, broad pale muzzle
    sn = p.get('snout', 1.0)   # face length: <1 shortens the nose
    hd = blob("Head", [((0, 0, 0), 0.2*hs, (1.0, 0.85, 0.9)),
                       ((0.19*hs*sn, 0, -0.03*hs), 0.19*hs, (1.3*sn, 0.6, 0.66))], coat, res=0.009, dec=2500)
    mz = blob("Muzzle", [((0.3*hs*sn*(0.92 if p.get('mz', 1) < 1 else 1), 0, -0.06*hs), 0.165*hs*p.get('mz', 1.0), (0.72, 0.82, 0.7))], m[p.get('muzzle', 'cream')], res=0.008, dec=1200)
    for o in (hd, mz):
        o.rotation_euler = (0, math.radians(32), 0); o.location = (hx, 0, hz)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()
    vv = [mz.matrix_world @ v.co for v in mz.data.vertices]
    tip = max(vv, key=lambda v: v.x - 0.6*v.z); n = Vector((0.85, 0, -0.5))
    if tip:
        sphere(m['cow_nose'], 0.06*hs, tip - n*0.018*hs, (0.4, 1.2, 0.85), rot=(0, math.radians(30), 0))
        for sy in (-1, 1):
            sphere(m['eye'], 0.012*hs, tip + Vector((0.012*hs, sy*0.033*hs, -0.004*hs)), (0.6, 1.0, 1.4), seg=8, rings=6)
    for sy in (-1, 1):
        pt, nn = surf(hd, (hx + 0.05*hs, sy*0.6, hz + 0.01*hs), (0, -sy, 0))
        if pt:
            er = 0.026*hs*(1.15 if hs < 0.75 else 1.0)
            sphere(m['eye'], er, pt - nn*er*0.4, (1, 0.75, 1.05), seg=16, rings=10)
            sphere(m['coat_dark'], er*1.18, pt - nn*er*0.55 + Vector((0, 0, er*0.55)), (1.1, 0.9, 0.42), seg=14, rings=8)
        # ears: broad leaves out sideways, a little drooped
        L, W = 0.18*hs*p.get('ear', 1.0), 0.095*hs
        root = Vector((hx - 0.03*hs, sy*0.12*hs, hz + 0.05*hs))
        ear = sphere(coat, 1.0, (L*0.5, 0, 0), (L*0.5, W*0.5, W*0.16), seg=16, rings=8)
        inner = sphere(m['ear_in'], 1.0, (L*0.52, 0, W*0.06), (L*0.4, W*0.36, W*0.1), seg=16, rings=8)
        bpy.context.view_layer.update()
        mw = Matrix.Translation(root) @ Matrix.Rotation(sy*math.radians(85), 4, 'Z') @ Matrix.Rotation(-sy*math.radians(p.get('droop', 20)), 4, 'X') \
            @ Matrix.Rotation(math.radians(12), 4, 'Y')
        for e_ in (ear, inner): e_.matrix_world = mw @ e_.matrix_world
        if p['horns'] > 0:  # short horns curving out, up and forward
            h = p['horns']; b0, _ = surf(hd, (hx - 0.07*hs, sy*0.1*hs, hz + 1.0), (0, 0, -1))
            b0 = (b0 or Vector((hx - 0.07*hs, sy*0.1*hs, hz + 0.1*hs))) - Vector((0, 0, 0.01))
            if p.get('hornstyle') == 'back':  # goat: sweep up and back in a scimitar curve
                pts = [b0 + Vector((-0.22*h*t*t*hs - 0.03*h*t*hs, sy*(0.04*h*t*hs), 0.2*h*t*hs - 0.05*h*t*t*hs)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
            else:
                pts = [b0 + Vector((0.03*h*t*t, sy*(0.13*h*t), 0.11*h*t*t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
            tube("Horn", pts[:4], [0.026*hs*(1 - 0.55*t) for t in (0, 0.25, 0.5, 0.75)], m['horn'], sides=10, cap=False)
            tube("HornTip", pts[3:], [0.026*hs*0.45, 0.004], m['horn_tip'], sides=10)
    # lower legs with hooves, a dark tail with a tuft
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(m, sx*lx*0.68, sy*ly*0.6, bz - lz*0.55, p['legr'], mat=coat, hoof_h=0.07*p['legr']/0.055)
    tx = -lx*1.02
    tp = [(tx + 0.06, 0, bz + lz*0.4), (tx - 0.01, 0, bz + lz*0.15), (tx - 0.04, 0.02, bz - lz*0.6), (tx - 0.035, 0.03, p['leg']*0.45)]
    if p.get('tail') == 'up':  # goat: short flag tail flicked up
        tp = [(tx + 0.05, 0, bz + lz*0.45), (tx - 0.02, 0, bz + lz*0.6), (tx - 0.035, 0, bz + lz*0.85)]
        tube("Tail", tp, [0.03*hs, 0.028*hs, 0.012*hs], coat, sides=8)
        blob("TailTuft", [((tp[-1][0] - 0.005, 0, tp[-1][2] - 0.01), 0.04*hs, (0.7, 0.8, 1.5))], m[p.get('tuft', 'coat_dark')], res=0.006, dec=400)
    else:
        tube("Tail", tp, [0.025*hs, 0.018*hs, 0.014*hs, 0.012*hs], coat, sides=8)
        blob("TailTuft", [((tp[-1][0], tp[-1][1], tp[-1][2] - 0.06*hs), 0.06*hs, (0.8, 0.8, 1.6))], m['coat_dark'], res=0.008, dec=600)
    if p.get('beard', 0) > 0:  # chin beard hanging under the jaw
        vv = [hd.matrix_world @ v.co for v in hd.data.vertices]
        chin = min((v for v in vv if v.x > hx + 0.05*hs), key=lambda v: v.z)
        blob("Beard", [((chin.x - 0.02, 0, chin.z - 0.02*hs), 0.075*hs*p['beard'], (0.6, 0.65, 1.5)),
                       ((chin.x - 0.035, 0, chin.z - 0.09*hs), 0.055*hs*p['beard'], (0.55, 0.6, 1.5))], m[p.get('tuft', 'coat_dark')], res=0.005, dec=900)
    if p['udder'] > 0:
        uz = bz - lz*0.95
        k = p['udder']
        blob("Udder", [((-lx*0.45, 0, uz), 0.17*k, (1.1, 0.95, 0.7)), ((-lx*0.55, 0, uz - 0.03*k), 0.12*k, (1.2, 1.2, 0.7))], m['udder'], res=0.008*max(k, 0.6), dec=1500)
        teats = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)] if k > 0.8 else [(0, -1), (0, 1)]   # goats have two
        for sx, sy in teats:
            tube("Teat", [(-lx*0.5 + sx*0.055*k, sy*0.05*k, uz - 0.02*k), (-lx*0.5 + sx*0.055*k, sy*0.05*k, uz - 0.12*k)], [0.016*k, 0.012*k], m['udder'], sides=8)
    if p['bell'] > 0:  # leather collar with an antique brass bell under the throat
        c = Vector((lx*0.98 + 0.13*hs, 0, bz + lz*0.45)); ax = Vector((0.8, 0, 0.6)).normalized()
        u = Vector((0, 1, 0)); w = ax.cross(u)
        ring = []
        for k in range(32):
            a_ = TAU*k/32; d = math.cos(a_)*u + math.sin(a_)*w
            pt, _ = surf(body, c + d*1.0, -d)   # outermost surface of the neck in this direction
            ring.append((pt if pt else c + d*0.15) + d*0.008)
        ring.append(ring[0])
        k = min(1.0, hs/1.2 + 0.2)   # smaller bell on smaller animals
        col = tube("Collar", ring, [0.018*k]*len(ring), m['leather'], sides=6, cap=False)
        bpy.context.view_layer.update()
        low = min((col.matrix_world @ v.co for v in col.data.vertices), key=lambda v: v.z)
        lathe("Bell", [(r*k, z*k) for r, z in [(0, -0.12), (0.055, -0.12), (0.05, -0.1), (0.04, -0.05), (0.032, -0.01), (0.02, 0.0), (0, 0.005)]], 24, [m['brass']], loc=low + Vector((0.01, 0, -0.01)))
        sphere(m['hoof'], 0.016*k, low + Vector((0.01, 0, -0.135*k)), seg=10, rings=6)
    return body


def cow_stage(key):
    return lambda m, rnd: cow(m, rnd, COW[key])


def goat_stage(key):
    return lambda m, rnd: cow(m, rnd, GOAT[key])


def milk_can(m, rnd):
    """Small 2 L enamel milk can, sage green with a brass lid and bail handle."""
    m = cmats_add(m)
    lathe("Can", [(0, 0.004), (0.07, 0.004), (0.074, 0.012), (0.074, 0.16), (0.07, 0.175), (0.045, 0.2), (0.04, 0.22), (0.043, 0.226), (0.0, 0.226)], 40, [m['enamel']])
    lathe("Base", [(0, 0), (0.072, 0), (0.076, 0.006), (0.076, 0.014), (0.0, 0.014)], 40, [m['brass']])
    lathe("Band", [(0.0745, 0.07), (0.0755, 0.075), (0.0755, 0.095), (0.0745, 0.1)], 40, [m['ceramic']])
    lathe("Lid", [(0, 0.222), (0.046, 0.222), (0.047, 0.232), (0.035, 0.24), (0.012, 0.243), (0.012, 0.256), (0.018, 0.26), (0, 0.262)], 32, [m['brass']])
    arc = [(0.0, 0.077*math.cos(a), 0.16 + 0.135*math.sin(a)) for a in [i*math.pi/10 for i in range(11)]]
    tube("Bail", arc, [0.004]*len(arc), m['brass'], sides=8)
    for sy in (-1, 1): sphere(m['brass'], 0.009, (0, sy*0.074, 0.16), (0.5, 1, 1))


def butter(m, rnd):
    """Block of butter on unfolded parchment, one end sliced off and a curl on top."""
    m = cmats_add(m)
    pp = prim("plane", m['parchment'], size=1); place(pp, (0, 0, 0.001), (0, 0, math.radians(-6)), (0.24, 0.2, 1))
    b = prim("cube", m['butter'], size=1); place(b, (0, 0, 0.03), scale=(0.13, 0.065, 0.06))
    bv = b.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.006; bv.segments = 3
    to_mesh(b)
    for p in b.data.polygons: p.use_smooth = True
    sl = prim("cube", m['butter'], size=1); place(sl, (0.1, 0.03, 0.012), (0, math.radians(-8), math.radians(15)), (0.012, 0.06, 0.05))
    bv = sl.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.003; bv.segments = 2; to_mesh(sl)
    for x in (-0.13, 0.13):  # folded flaps of the wrapper
        f = prim("plane", m['parchment'], size=1); place(f, (x*0.78, 0, 0.012), (0, math.radians(18 if x > 0 else -18), 0), (0.05, 0.12, 1))


def ricotta(m, rnd):
    """Fresh ricotta turned out of its woven basket mould, basket beside it."""
    m = cmats_add(m)
    prof = [(0, 0), (0.05, 0), (0.06, 0.01), (0.062, 0.05), (0.05, 0.075), (0.028, 0.088), (0, 0.092)]
    r = lathe("Ricotta", prof, 40, [m['ricotta']])
    for v in r.data.vertices:  # basket weave imprint
        a = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
        if rr > 0.03 and 0.008 < v.co.z < 0.07:
            k = 1 + 0.03*math.sin(a*26)*math.sin(v.co.z*180); v.co.x *= k; v.co.y *= k
    bprof = [(0, 0.0), (0.045, 0.0), (0.056, 0.01), (0.066, 0.075), (0.071, 0.082), (0.0675, 0.084), (0.062, 0.078), (0.052, 0.012), (0, 0.008)]
    bk = lathe("Basket", bprof, 48, [m['straw']], loc=(0.16, 0.02, 0))
    for v in bk.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        if 0.008 < v.co.z < 0.078:
            k = 1 + 0.035*max(0.0, math.sin(a*24))*(1 if int(v.co.z*90) % 2 else -0.5); v.co.x *= k; v.co.y *= k
    r.location = (0, 0, 0)


def mozzarella(m, rnd):
    """Two mozzarella balls with knotted tops in a cream bowl with the bottle-green rim."""
    m = cmats_add(m)
    lathe("Bowl", [(0, 0.008), (0.06, 0.008), (0.1, 0.035), (0.118, 0.06), (0.122, 0.062), (0.125, 0.058), (0.105, 0.03), (0.06, 0.0), (0, 0.0)],
          48, [m['ceramic'], m['green']], [0, 0, 1, 1, 1, 0, 0, 0])
    for (x, y, s) in ((-0.035, -0.02, 1.0), (0.04, 0.03, 0.85)):
        b = lathe("Mozz", [(0, 0), (0.03*s, 0.002), (0.048*s, 0.02*s), (0.05*s, 0.04*s), (0.04*s, 0.065*s), (0.018*s, 0.078*s), (0.008*s, 0.088*s), (0.0, 0.09*s)], 32, [m['mozz']], loc=(x, y, 0.012))
        sphere(m['mozz'], 0.009*s, (x, y, 0.012 + 0.09*s), (1.3, 1, 0.7))


def beef_steak(m, rnd):
    """T-bone steak: rounded slab with a fat rim along the back edge and the T-bone set into it, on butcher's paper."""
    m = cmats_add(m)
    pp = prim("plane", m['paper'], size=1); place(pp, (0, 0, 0.001), (0, 0, math.radians(5)), (0.36, 0.28, 1))
    bm = bmesh.new(); n = 64; T = 0.024; ring = []
    for i in range(n):
        a = TAU*i/n
        r = 1 + 0.12*math.cos(2*a) - 0.1*math.exp(-((a - 4.7) % TAU - 0)**2*4 if False else 0) - 0.08*math.exp(-(((a - 4.71 + math.pi) % TAU) - math.pi)**2*6)
        ring.append((0.13*r*math.cos(a), 0.09*r*math.sin(a)))
    bot = [bm.verts.new((x, y, 0.002)) for x, y in ring]; top = [bm.verts.new((x, y, T)) for x, y in ring]
    bm.faces.new(bot[::-1]); ft = bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        a = TAU*(i + 0.5)/n
        f.material_index = 1 if 0.35 < a < 2.6 else 0          # fat rim along the back (+Y) edge
    st = new_obj("Steak", bm, [m['beef'], m['fat']])
    bv = st.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.007; bv.segments = 3; bv.limit_method = 'NONE'
    to_mesh(st)
    for p in st.data.polygons: p.use_smooth = True
    # T-bone: long bar across and a short stem, flush with the top
    for loc, sc in (((0.0, 0.0, T*0.5 + 0.002), (0.2, 0.014, T + 0.002)), ((0.0, -0.032, T*0.5 + 0.002), (0.01, 0.064, T + 0.001))):
        c = prim("cube", m['bone'], size=1); place(c, loc, scale=sc)
        b2 = c.modifiers.new("Bevel", 'BEVEL'); b2.width = 0.003; b2.segments = 2; to_mesh(c)
    # fat band wrapping the back edge
    arc = []
    for i in range(16):
        a = 0.3 + 2.4*i/15; r = 1 + 0.12*math.cos(2*a)
        arc.append((0.13*r*math.cos(a)*0.985, 0.09*r*math.sin(a)*0.985, T*0.5 + 0.001))
    tube("Fat", arc, [T*0.55]*len(arc), m['fat'], sides=10)


def goat_milk(m, rnd):
    """Goat's milk in a small terracotta jug (brocca) with a cream glaze inside and a pinched spout."""
    m = cmats_add(m)
    prof = [(0, 0.004), (0.05, 0.004), (0.058, 0.03), (0.062, 0.07), (0.052, 0.11), (0.04, 0.135), (0.042, 0.15), (0.046, 0.16),
            (0.042, 0.162), (0.036, 0.15), (0.034, 0.135), (0.0, 0.135)]
    j = lathe("Jug", prof, 40, [m['terracotta'], m['milk']], [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1])
    for v in j.data.vertices:   # pinch a spout at +X near the rim
        if v.co.z > 0.13 and v.co.x > 0:
            a = math.atan2(v.co.y, v.co.x)
            if abs(a) < 0.6: v.co.x += 0.018*(1 - abs(a)/0.6)*(v.co.z - 0.13)/0.03
    lathe("Base", [(0, 0), (0.048, 0), (0.05, 0.004), (0, 0.004)], 40, [m['terracotta']])
    hp = [(-0.03 - 0.05*math.sin(a), 0, 0.1 + 0.045*math.cos(a)) for a in [k*math.pi/10 for k in range(11)]]
    tube("Handle", hp, [0.0085]*len(hp), m['terracotta'], sides=10, cap=False)
    lathe("Band", [(0.0605, 0.055), (0.0625, 0.06), (0.0625, 0.068), (0.0605, 0.072)], 40, [m['green']])


def caprino(m, rnd):
    """Fresh caprino: three small rounds on an oak board, one rolled in herbs, one in black pepper."""
    m = cmats_add(m)
    bd = prim("cube", m['oak'], size=1); place(bd, (0, 0, 0.009), scale=(0.26, 0.15, 0.018))
    bv = bd.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.004; bv.segments = 2; to_mesh(bd)
    R, H = 0.032, 0.032
    for i, (x, y, coat) in enumerate(((-0.07, 0.01, None), (0.0, -0.02, 'herb'), (0.07, 0.015, 'pepper'))):
        prof = [(0, 0)] + [(R - 0.008 + 0.008*math.sin(a), 0.008 - 0.008*math.cos(a)) for a in [k*math.pi/2/4 for k in range(5)]] + \
               [(R - 0.008 + 0.008*math.cos(a), H - 0.008 + 0.008*math.sin(a)) for a in [k*math.pi/2/4 for k in range(5)]] + [(0, H)]
        lathe("Caprino", prof, 32, [m['ricotta']], loc=(x, y, 0.018))
        if coat:
            r2 = random.Random(i)
            for _ in range(70):
                a = r2.uniform(0, TAU); z = r2.uniform(0.004, H - 0.002)
                rr = R + 0.0005 if z < H - 0.006 else r2.uniform(0, R - 0.004)
                zz = z if z < H - 0.006 else H + 0.0005
                d = sphere(m['herb'] if coat == 'herb' else m['pepper'], 0.0022 if coat == 'herb' else 0.0016,
                           (x + rr*math.cos(a), y + rr*math.sin(a), 0.018 + zz), (1.4, 1.0, 0.5) if coat == 'herb' else (1, 1, 1), seg=6, rings=4)
    lf = leaf("Basil", 0.05, 0.026, m['herb'], segs=5, curl=0.1); place(lf, (0.09, -0.045, 0.02), (0, 0, math.radians(200)))


def goat_chops(m, rnd):
    """Two goat chops, each a small round eye of meat with a fat edge and a long clean rib bone, on butcher's paper."""
    m = cmats_add(m)
    pp = prim("plane", m['paper'], size=1); place(pp, (0, 0, 0.001), (0, 0, math.radians(-4)), (0.3, 0.22, 1))
    for i, (x, y, a) in enumerate(((-0.05, 0.02, 0.15), (0.04, -0.03, -0.25))):
        rot = Matrix.Rotation(a, 3, 'Z'); o = Vector((x, y, 0))
        P = lambda dx, dy, dz: tuple(o + rot @ Vector((dx, dy, dz)))
        blob("Chop", [(P(0, 0, 0.012), 0.065, (1.0, 0.85, 0.28)), (P(0.035, 0.0, 0.012), 0.045, (1.0, 0.8, 0.28))], m['beef'], res=0.004, dec=900)
        arc = [P(-0.035*math.cos(t) + 0.005, 0.036*math.sin(t), 0.012) for t in [math.pi/2*(k/6 - 1)*1.6 for k in range(13)]]
        tube("ChopFat", arc, [0.0095]*len(arc), m['fat'], sides=8)
        tube("Rib", [P(0.04, 0.0, 0.012), P(0.15, 0.008, 0.013)], [0.0065, 0.006], m['bone'], sides=8)


# ---------- birds ----------
def bmats_add(m):
    m = cmats_add(m)
    m.update(
        hen=M("M_Animal_HenFeather", "#9A4A2C", 0.8, sss=0.05), hen_dark=M("M_Animal_HenFeatherDark", "#5E2A1C", 0.8),
        hen_light=M("M_Animal_HenFeatherLight", "#C27A48", 0.8, sss=0.05),
        chick=M("M_Animal_ChickDown", "#F5D46A", 0.9, sss=0.1), comb=M("M_Animal_Comb", "#AA3931", 0.45, sss=0.15),
        beak=M("M_Animal_Beak", "#E8B04A", 0.4), leg_y=M("M_Animal_BirdLegYellow", "#E0A84A", 0.5),
        turkey=M("M_Animal_TurkeyFeather", "#4A3A30", 0.6), turkey_bronze=M("M_Animal_TurkeyBronze", "#7A5A3A", 0.5, metal=0.2),
        turkey_band=M("M_Animal_TurkeyBand", "#E8DCC0", 0.7), turkey_head=M("M_Animal_TurkeyHead", "#9AB4C8", 0.5, sss=0.1),
        poult=M("M_Animal_PoultDown", "#C9A878", 0.9, sss=0.05), leg_pink=M("M_Animal_BirdLegPink", "#C9918A", 0.55),
        duck=M("M_Animal_DuckFeather", "#F4EEE0", 0.75, sss=0.05), duck_shade=M("M_Animal_DuckFeatherShade", "#E2D8C4", 0.8),
        bill=M("M_Animal_DuckBill", "#E8862E", 0.4), leg_o=M("M_Animal_DuckFoot", "#E8862E", 0.5),
        duckling=M("M_Animal_DucklingDown", "#F7DC5A", 0.9, sss=0.1),
        egg_brown=M("M_Food_EggBrown", "#D8A877", 0.45), egg_cream=M("M_Food_EggCream", "#EFE1C6", 0.45),
        egg_duck=M("M_Food_EggDuck", "#E3ECE2", 0.4), speckle=M("M_Food_EggSpeckle", "#8A5E3E", 0.5),
        skin=M("M_Food_PoultrySkin", "#E6B496", 0.45, sss=0.15), duck_meat=M("M_Food_DuckBreast", "#8E3A34", 0.4, sss=0.1),
        hay=M("M_Plant_Straw", "#D9B35A", 0.85), linen=M("M_Fabric_Linen", "#FFF1D0", 0.85),
    )
    return m


def bird(m, rnd, p):
    """Shared bird builder (chicken, turkey, duck). Facing +X, feet on Z=0."""
    m = bmats_add(m)
    s = p['s']; L, W, Hh = p['body']; legh = p['legh']*s
    feather = m[p['coat']]
    bz = legh + Hh*s*0.75
    hx, hz = L*s*0.62 + p.get('neckx', 0.0)*s, bz + Hh*s*0.55 + p['neck']*s
    hr = p['head']*s
    E = [((0, 0, bz), L*s, (1.0, W/L, Hh/L)),
         ((L*s*0.4, 0, bz - Hh*s*0.1), W*s*0.95, (1.0, 0.95, 1.05)),                 # breast
         ((-L*s*0.55, 0, bz + Hh*s*p.get('rump', 0.25)), W*s*0.7, (1.2, 0.85, 0.8)),  # rump rising to the tail
         ((hx*0.75, 0, (bz + hz)/2), hr*1.05, (1.0, 0.95, 1.6)),                     # neck
         ((hx, 0, hz), hr, (1.15, 0.92, 1.0))]                                       # head
    body = blob("Body", E, feather, res=p.get('res', 0.006)*s**0.5, dec=6000)
    if p.get('headmat'):  # bare skin on the head and upper neck (turkey)
        blob("BareHead", [((hx*0.85, 0, hz - hr*0.9), hr*0.75, (1.0, 0.9, 1.6)), ((hx, 0, hz), hr*1.04, (1.15, 0.92, 1.0))], m[p['headmat']], res=0.004*s**0.5, dec=1500)
    if p.get('fluff', 0) > 0:
        body = locks(body, p['fluff']*s, p['fluff']*s*0.35, rnd, target=6000)
    # wings folded on the flanks
    for sy in (-1, 1):
        blob("Wing", [((-L*s*0.05, sy*W*s*0.78, bz + Hh*s*0.1), L*s*0.62, (1.0, 0.25, 0.55)),
                      ((-L*s*0.5, sy*W*s*0.62, bz + Hh*s*0.2), L*s*0.4, (1.0, 0.25, 0.45))], m[p.get('wing', p['coat'])], res=0.005*s**0.5, dec=1200)
    bpy.context.view_layer.update()
    # beak / bill
    tipx = hx + hr*1.05
    if p['beak'] == 'bill':
        bl = hr*1.15*p.get('billk', 1.0)
        sphere(m['bill'], 1.0, (tipx + bl*0.25, 0, hz - hr*0.2), (bl*0.62, bl*0.34, bl*0.12), seg=20, rings=10, rot=(0, math.radians(8), 0))
        sphere(m['bill'], 1.0, (tipx - bl*0.05, 0, hz - hr*0.08), (bl*0.4, bl*0.3, bl*0.2), seg=16, rings=8)
    else:
        bl = hr*0.75
        bk = lathe("Beak", [(hr*0.32, 0), (hr*0.26, bl*0.45), (hr*0.12, bl*0.85), (0, bl)], 14, [m['beak']])
        bk.rotation_euler = (0, math.radians(100), 0); bk.location = (tipx - hr*0.25, 0, hz - hr*0.05)
    # eyes
    for sy in (-1, 1):
        pt, nn = surf(body, (hx + hr*0.35, sy*1.0, hz + hr*0.15), (0, -sy, 0))
        if pt:
            er = hr*p.get('eye', 0.2)
            sphere(m['eye'], er, pt - nn*er*0.35, (1, 0.7, 1), seg=12, rings=8)
    # comb and wattles (chicken)
    if p.get('comb', 0) > 0:
        c = p['comb']*hr
        for k in range(5):  # serrated single comb: overlapping lobes sunk into the crown
            t = k/4; r = c*(0.42 + 0.16*math.sin(t*math.pi))
            sphere(m['comb'], r, (hx + hr*0.45 - hr*0.9*t, 0, hz + hr*0.62 + c*0.35*math.sin(t*math.pi)), (0.85, 0.45, 1.3), seg=12, rings=8)
        sphere(m['comb'], c*0.55, (hx + hr*0.0, 0, hz + hr*0.6), (2.3, 0.5, 0.7), seg=14, rings=8)
        for sy in (-1, 1):
            sphere(m['comb'], c*0.38, (tipx - hr*0.3, sy*hr*0.12, hz - hr*0.55 - c*0.15), (0.75, 0.55, 1.4), seg=12, rings=8)
        sphere(m['comb'], c*0.32, (tipx - hr*0.35, 0, hz - hr*0.38), (1.0, 1.4, 0.8), seg=12, rings=8)
    # turkey: bare blue head, red snood and wattle
    if p.get('snood', 0) > 0:
        k = p['snood']*hr
        tube("Snood", [(tipx - hr*0.1, 0, hz + hr*0.5), (tipx + hr*0.05, 0, hz + hr*0.2), (tipx + hr*0.15, 0, hz - hr*0.6)], [k*0.18, k*0.15, k*0.12], m['comb'], sides=8)
        blob("Wattle", [((hx + hr*0.4, 0, hz - hr*1.0), k*0.5, (0.7, 0.6, 1.4)), ((hx + hr*0.1, 0, hz - hr*1.5), k*0.45, (0.8, 0.7, 1.2))], m['comb'], res=0.004*s**0.5, dec=900)
    # tail
    tx = -L*s*0.85; tz = bz + Hh*s*p.get('rump', 0.25)
    if p['tail'] == 'fan':  # strutting turkey: big upright fan, banded tips
        n = 21
        for i in range(n):
            a = math.radians(-85 + 170*i/(n - 1))
            d = Vector((-0.15, math.sin(a), math.cos(a))).normalized()
            Lf = p['tail_len']*s
            f = sphere(m['turkey'] if i % 2 else m['turkey_bronze'], 1.0, (0, 0, 0), (Lf*0.5, Lf*0.12, Lf*0.02), seg=14, rings=8)
            tipb = sphere(m['turkey_band'], 1.0, (0, 0, 0), (Lf*0.1, Lf*0.1, Lf*0.022), seg=12, rings=6)
            bpy.context.view_layer.update()
            R = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
            f.matrix_world = Matrix.Translation(Vector((tx, 0, tz)) + d*Lf*0.5) @ R @ f.matrix_world
            tipb.matrix_world = Matrix.Translation(Vector((tx, 0, tz)) + d*Lf*0.96) @ R @ tipb.matrix_world
    elif p['tail'] == 'sickle':  # hen: soft tuft of tail feathers swept up and back
        k = p['tail_len']*s
        Et = []
        for i, yy in enumerate((-0.02, 0.0, 0.02)):
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                Et.append(((tx + 0.03*s - 0.06*k*t - 0.04*k*t*t, yy*s*(1 + 0.6*t), tz + 0.075*k*t - 0.01*k*t*t*(1 if i != 1 else 0)), 0.055*s*(1.0 - 0.35*t), (1.0, 0.5, 1.1)))
        blob("Tail", Et, m[p.get('tailmat', p['coat'])], res=0.004*s**0.5, dec=1500)
    elif p['tail'] == 'duck':
        sphere(feather, 1.0, (tx + 0.03*s, 0, tz + 0.005*s), (0.055*s, 0.04*s, 0.022*s), seg=16, rings=8, rot=(0, math.radians(-15), 0))
    # legs and feet
    legm = m[p['legmat']]
    for sy in (-1, 1):
        fx, fy = L*s*0.05, sy*W*s*0.38
        r = p['legr']*s
        tube("Leg", [(fx - 0.01*s, fy, bz - Hh*s*0.4), (fx, fy, legh*0.5), (fx + 0.005*s, fy, r)], [r*1.1, r, r*0.9], legm, sides=8)
        toes = [(1.0, 0.0), (0.85, 0.45), (0.85, -0.45), (-0.5, 0.0)]
        tl = p['toe']*s
        for dx, dy in toes:
            tube("Toe", [(fx, fy, r*0.8), (fx + dx*tl, fy + dy*tl, r*0.6)], [r*0.75, r*0.5], legm, sides=6)
        if p.get('webbed'):
            bmw = bmesh.new()
            vs = [bmw.verts.new(v) for v in ((fx, fy, r*0.55), (fx + 0.85*tl, fy + 0.45*tl, r*0.5), (fx + 1.0*tl, fy, r*0.5), (fx + 0.85*tl, fy - 0.45*tl, r*0.5))]
            bmw.faces.new((vs[0], vs[1], vs[2])); bmw.faces.new((vs[0], vs[2], vs[3]))
            web = new_obj("Web", bmw, [legm])
            sol = web.modifiers.new("T", 'SOLIDIFY'); sol.thickness = r*0.35; to_mesh(web)
    return body


BIRDS = {
    "chick":   dict(s=0.32, body=(0.12, 0.1, 0.1), legh=0.06, neck=0.02, neckx=0.03, head=0.075, coat='chick', beak='cone', tail='none', legmat='leg_y', legr=0.014, toe=0.045, fluff=0.03, eye=0.18),
    "pullet":  dict(s=0.7, body=(0.13, 0.085, 0.09), legh=0.08, neck=0.05, neckx=0.02, head=0.05, coat='hen_light', wing='hen', beak='cone', tail='sickle', tail_len=0.8, tailmat='hen_dark', legmat='leg_y', legr=0.011, toe=0.04, comb=0.35, eye=0.2),
    "hen":     dict(s=1.0, body=(0.15, 0.1, 0.105), legh=0.075, neck=0.055, neckx=0.02, head=0.052, coat='hen', wing='hen_dark', beak='cone', tail='sickle', tail_len=1.0, tailmat='hen_dark', legmat='leg_y', legr=0.011, toe=0.045, comb=0.8, eye=0.2, rump=0.4),
    "poult":   dict(s=0.42, body=(0.13, 0.1, 0.1), legh=0.08, neck=0.03, neckx=0.03, head=0.075, coat='poult', beak='cone', tail='none', legmat='leg_pink', legr=0.014, toe=0.05, fluff=0.03, eye=0.17),
    "turkey_j": dict(s=0.75, body=(0.22, 0.14, 0.15), legh=0.13, headmat='turkey_head', neck=0.1, neckx=0.03, head=0.055, coat='turkey', wing='turkey_bronze', beak='cone', tail='sickle', tail_len=1.2, tailmat='turkey', legmat='leg_pink', legr=0.016, toe=0.07, snood=0.0, eye=0.2, rump=0.3),
    "turkey":  dict(s=1.0, body=(0.27, 0.19, 0.2), legh=0.15, headmat='turkey_head', neck=0.12, neckx=0.04, head=0.06, coat='turkey', wing='turkey_bronze', beak='cone', tail='fan', tail_len=0.42, legmat='leg_pink', legr=0.018, toe=0.08, snood=1.0, eye=0.2, rump=0.35),
    "duckling": dict(s=0.35, billk=0.62, body=(0.13, 0.095, 0.085), legh=0.06, neck=0.04, neckx=0.02, head=0.07, coat='duckling', beak='bill', tail='none', legmat='leg_o', legr=0.013, toe=0.05, webbed=True, fluff=0.03, eye=0.17),
    "duck_j":  dict(s=0.75, body=(0.17, 0.1, 0.085), legh=0.06, neck=0.07, neckx=0.03, head=0.05, coat='duck_shade', wing='duck', beak='bill', tail='duck', legmat='leg_o', legr=0.011, toe=0.05, webbed=True, eye=0.17, rump=0.2),
    "duck":    dict(s=1.0, body=(0.2, 0.115, 0.095), legh=0.06, neck=0.09, neckx=0.03, head=0.052, coat='duck', wing='duck_shade', beak='bill', tail='duck', legmat='leg_o', legr=0.012, toe=0.055, webbed=True, eye=0.17, rump=0.25),
}


def bird_stage(key):
    return lambda m, rnd: bird(m, rnd, BIRDS[key])


def egg_shape(name, mat, L, R, loc=(0, 0, 0), rot=(0, 0, 0)):
    prof = [(0, 0)] + [(R*math.sin(a)*(1 - 0.12*math.cos(a)), L*(1 - math.cos(a))/2) for a in [k*math.pi/18 for k in range(1, 18)]] + [(0, L)]
    e = lathe(name, prof, 36, [mat]); e.location = loc; e.rotation_euler = rot
    return e


def chicken_egg(m, rnd):
    """Single brown hen's egg lying on its side."""
    m = bmats_add(m)
    egg_shape("Egg", m['egg_brown'], 0.058, 0.022, (0.029, 0, 0.0215), (0, math.radians(-90), 0))


def egg_basket(m, rnd):
    """Wicker basket with a straw bed and six eggs in mixed brown and cream shells."""
    m = bmats_add(m)
    prof = [(0, 0.005), (0.08, 0.005), (0.1, 0.02), (0.115, 0.075), (0.12, 0.085), (0.115, 0.087), (0.108, 0.078), (0.092, 0.022), (0.07, 0.014), (0, 0.014)]
    b = lathe("Basket", prof, 48, [m['straw']])
    for v in b.data.vertices:   # woven texture: alternating in/out bands
        a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y)
        if 0.015 < v.co.z < 0.08 and r > 0.09:
            k = 1 + 0.025*math.sin(a*28 + (math.pi if int(v.co.z*110) % 2 else 0)); v.co.x *= k; v.co.y *= k
    arc = [(0.0, 0.112*math.cos(a), 0.08 + 0.12*math.sin(a)) for a in [i*math.pi/14 for i in range(15)]]
    tube("Handle", arc, [0.007]*len(arc), m['oak'], sides=8)
    blob("Straw", [((0, 0, 0.03), 0.1, (1.0, 1.0, 0.3))], m['hay'], res=0.006, dec=800)
    r2 = random.Random(3)
    for i, (x, y) in enumerate(((-0.04, -0.03), (0.02, -0.045), (0.055, 0.0), (0.01, 0.035), (-0.045, 0.03), (-0.005, -0.002))):
        egg_shape("Egg", m['egg_brown'] if i % 2 == 0 else m['egg_cream'], 0.056, 0.021, (x - 0.02, y, 0.045 + (0.012 if i == 5 else 0)),
                  (r2.uniform(-0.3, 0.3), math.radians(-90 + r2.uniform(-15, 15)), r2.uniform(0, TAU)))


def drumsticks(m, rnd, mat_key='skin', scale=1.0, n=2):
    """Raw poultry drumsticks on butcher's paper."""
    m = bmats_add(m)
    pp = prim("plane", m['paper'], size=1); place(pp, (0, 0, 0.001), (0, 0, math.radians(6)), (0.28*scale, 0.2*scale, 1))
    for i, (x, y, a) in enumerate(((-0.02, 0.03, 0.2), (0.01, -0.035, -0.15))[:n]):
        rot = Matrix.Rotation(a, 3, 'Z'); o = Vector((x, y, 0))*scale
        P = lambda dx, dy, dz: tuple(o + rot @ (Vector((dx, dy, dz))*scale))
        blob("Drum", [(P(-0.04, 0, 0.026), 0.05*scale, (1.2, 0.9, 0.72)), (P(-0.005, 0, 0.022), 0.042*scale, (1.2, 0.8, 0.66)),
                      (P(0.03, 0, 0.018), 0.03*scale, (1.3, 0.7, 0.6))], m[mat_key], res=0.004*scale, dec=1200)
        tube("Bone", [P(0.04, 0, 0.016), P(0.085, 0, 0.016)], [0.0065*scale, 0.0055*scale], m['bone'], sides=8)
        sphere(m['bone'], 0.009*scale, P(0.09, 0, 0.016), (1.0, 1.1, 0.9), seg=10, rings=6)


def turkey_egg(m, rnd):
    """Turkey egg: larger than a hen's, cream with brown speckles."""
    m = bmats_add(m)
    e = egg_shape("Egg", m['egg_cream'], 0.07, 0.025, (0.035, 0, 0.0245), (0, math.radians(-90), 0))
    r2 = random.Random(9)
    for _ in range(60):
        t = r2.uniform(0.08, 0.92)*math.pi; a = r2.uniform(0, TAU)
        rr = 0.025*math.sin(t)*(1 - 0.12*math.cos(t)) - 0.0006; z = 0.07*(1 - math.cos(t))/2
        pt = Vector((rr*math.cos(a), rr*math.sin(a), z))
        pt = Matrix.Rotation(math.radians(-90), 3, 'Y') @ pt + Vector((0.035, 0, 0.0245))
        sphere(m['speckle'], r2.uniform(0.0009, 0.0016), pt, seg=6, rings=4)


def turkey_leg(m, rnd):
    """One big raw turkey drumstick on butcher's paper."""
    drumsticks(m, rnd, 'skin', scale=1.6, n=1)


def duck_egg(m, rnd):
    """Duck egg: a touch bigger than a hen's, pale green-white shell."""
    m = bmats_add(m)
    egg_shape("Egg", m['egg_duck'], 0.064, 0.023, (0.032, 0, 0.0225), (0, math.radians(-90), 0))


def feather(m, mat, base, d, L, curve=0.2):
    """Single soft feather: flattened vane with a thin quill."""
    d = Vector(d).normalized()
    f = sphere(mat, 1.0, (0, 0, 0), (L*0.5, L*0.16, L*0.02), seg=14, rings=8)
    bpy.context.view_layer.update()
    R = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    f.matrix_world = Matrix.Translation(Vector(base) + d*L*0.55) @ R @ Matrix.Rotation(curve, 4, 'Y') @ f.matrix_world
    tube("Quill", [Vector(base), Vector(base) + d*L*1.02], [L*0.02, L*0.008], mat, sides=6)


def duck_down(m, rnd):
    """Linen pouch of duck down, tied with twine, feathers spilling out of the top, two loose ones beside it."""
    m = bmats_add(m)
    blob("Pouch", [((0, 0, 0.055), 0.1, (1.0, 1.0, 0.8)), ((0, 0, 0.105), 0.045, None), ((0, 0, 0.135), 0.06, (1.0, 1.0, 0.45))], m['linen'], res=0.004, dec=2500)
    t = prim("torus", m['twine'], major_radius=0.034, minor_radius=0.004, major_segments=32, minor_segments=6); place(t, (0, 0, 0.125))
    blob("Down", [((0.01*math.cos(a), 0.012*math.sin(a), 0.148 + 0.008*(k % 2)), 0.03, None) for k, a in enumerate([0, 2, 4])], m['duck'], res=0.004, dec=1200)
    r2 = random.Random(4)
    for k in range(6):
        a = TAU*k/6 + r2.uniform(-0.3, 0.3)
        feather(m, m['duck'], (0.01*math.cos(a), 0.01*math.sin(a), 0.14), (0.5*math.cos(a), 0.5*math.sin(a), 1.0), r2.uniform(0.055, 0.075), curve=0.25)
    for (x, y, a) in ((0.12, 0.02, 0.4), (0.1, -0.06, -0.8)):
        feather(m, m['duck'], (x, y, 0.004), (math.cos(a), math.sin(a), 0.05), 0.07, curve=0.0)


def duck_breast(m, rnd):
    """Duck breast with its thick skin-and-fat cap scored in a diamond pattern, on butcher's paper."""
    m = bmats_add(m)
    pp = prim("plane", m['paper'], size=1); place(pp, (0, 0, 0.001), (0, 0, math.radians(-5)), (0.28, 0.2, 1))
    blob("Breast", [((0, 0, 0.018), 0.08, (1.3, 0.75, 0.3)), ((0.06, 0.005, 0.015), 0.05, (1.2, 0.7, 0.3))], m['duck_meat'], res=0.004, dec=1500)
    cap = blob("Skin", [((0, 0, 0.026), 0.077, (1.3, 0.72, 0.28)), ((0.06, 0.005, 0.023), 0.047, (1.2, 0.68, 0.28))], m['skin'], res=0.0025)
    ca, sa = math.cos(math.radians(40)), math.sin(math.radians(40))
    for v in cap.data.vertices:   # diamond scoring pressed into the skin
        if v.normal.z > 0.6:
            u = (v.co.x*ca + v.co.y*sa)/0.02; w = (v.co.x*ca - v.co.y*sa)/0.02
            d = min(abs(u - round(u)), abs(w - round(w)))
            if d < 0.14: v.co.z -= 0.0018*(1 - d/0.14)


# ---------- bees ----------
def beemats_add(m):
    m = bmats_add(m)
    wing = M("M_Animal_BeeWing", "#F4F1E6", 0.1)
    b = wing.node_tree.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = 0.7; b.inputs["Alpha"].default_value = 0.75
    m.update(
        bee_y=M("M_Animal_BeeYellow", "#FBB320", 0.55, sss=0.05), bee_k=M("M_Animal_BeeBlack", "#2A211C", 0.6),
        bee_fuzz=M("M_Animal_BeeFuzz", "#D9A040", 0.9), wing=wing,
        hive_green=M("M_Wood_PaintedBottleGreen", "#20504A", 0.6), hive_sage=M("M_Wood_PaintedSage", "#518476", 0.6),
        hive_cream=M("M_Wood_PaintedCream", "#F5DCAD", 0.65), chestnut=M("M_Wood_Chestnut", "#75412B", 0.7),
        roof=M("M_Terracotta", "#C0633D", 0.8), dark=M("M_Hive_Entrance", "#2A211C", 0.9),
        honey=M("M_Food_Honey", "#E9A23B", 0.15, sss=0.3), wax=M("M_Food_BeeswaxCapped", "#F2D27A", 0.5, sss=0.15),
        wax_block=M("M_Food_Beeswax", "#E8B84A", 0.45, sss=0.2),
    )
    return m


def glass_like(name, hexc, trans):
    g = M(name, hexc, 0.12, sss=0.1)
    b = g.node_tree.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.5
    return g


def bee(m, loc=(0, 0, 0), s=1.0, yaw=0.0, wings_up=0.35):
    """Stylized honey bee, ~1.6 cm long at s=1, facing +X (rotated by yaw)."""
    R = Matrix.Rotation(yaw, 3, 'Z'); o = Vector(loc)
    P = lambda x, y, z: o + R @ (Vector((x, y, z))*s)
    objs = []
    # abdomen: striped lathe along X
    prof = [(0, -0.0105), (0.0035, -0.0098), (0.0052, -0.008), (0.0058, -0.0055), (0.0058, -0.003), (0.0055, -0.0005), (0.0045, 0.0015), (0.0, 0.002)]
    ab = lathe("Abdomen", prof, 16, [m['bee_y'], m['bee_k']], [1, 0, 1, 0, 1, 0, 0])
    ab.scale = (s, s, s); ab.rotation_euler = (0, math.radians(90 + 12), yaw); ab.location = P(-0.0035, 0, 0.0)
    sphere(m['bee_fuzz'], 0.0042*s, P(0.0, 0, 0.0005), seg=12, rings=8)                         # fuzzy thorax
    sphere(m['bee_k'], 0.003*s, P(0.0048, 0, -0.0003), (1.0, 1.15, 1.05), seg=12, rings=8)      # head
    for sy in (-1, 1):
        sphere(m['eye'], 0.0013*s, P(0.0058, sy*0.0022, 0.0004), seg=8, rings=6)
        tube("Antenna", [P(0.006, sy*0.001, 0.0018), P(0.0075, sy*0.0022, 0.0038), P(0.0092, sy*0.003, 0.0038)], [0.00028*s]*3, m['bee_k'], sides=5)
        for k, a in ((0, 0.0), (1, 0.6)):   # fore and hind wing
            w = sphere(m['wing'], 1.0, (0, 0, 0), (0.0045*s*(1 - 0.25*k), 0.0018*s*(1 - 0.2*k), 0.0002*s), seg=12, rings=6)
            bpy.context.view_layer.update()
            w.matrix_world = Matrix.Translation(P(-0.0025 - 0.001*k, sy*0.0045, 0.0042)) @ \
                (R @ Matrix.Rotation(-sy*(0.35 + a), 3, 'Z') @ Matrix.Rotation(sy*wings_up, 3, 'X')).to_4x4() @ w.matrix_world
        for dx in (0.002, 0.0, -0.002):   # legs
            tube("Leg", [P(dx, sy*0.002, -0.002), P(dx + 0.0005, sy*0.0045, -0.0035), P(dx - 0.0005, sy*0.0055, -0.0065)], [0.0004*s, 0.00035*s, 0.0003*s], m['bee_k'], sides=5)


def box(mat, c, size, bevel=0.004):
    b = prim("cube", mat, size=1); place(b, c, scale=size)
    bv = b.modifiers.new("Bevel", 'BEVEL'); bv.width = bevel; bv.segments = 2; to_mesh(b)
    for p in b.data.polygons: p.use_smooth = False
    return b


def hive_box(m, z, h, mat, W=0.5, D=0.42):
    box(mat, (0, 0, z + h/2), (W, D, h))
    for sy in (-1, 1):
        box(m['chestnut'], (0, sy*(D/2 + 0.004), z + h*0.68), (0.12, 0.012, 0.025), bevel=0.003)
    return z + h


def hive(m, rnd, boxes, small=False, bees=0):
    """Wooden beehive on an oak stand: painted boxes, terracotta gabled roof, entrance slot facing +X."""
    m = beemats_add(m)
    W, D = (0.3, 0.42) if small else (0.5, 0.42)
    for sx in (-1, 1):  # stand
        for sy in (-1, 1):
            box(m['oak'], (sx*(W/2 - 0.04), sy*(D/2 - 0.04), 0.1), (0.05, 0.05, 0.2), bevel=0.005)
    box(m['oak'], (0, 0, 0.215), (W + 0.04, D + 0.04, 0.03))                      # bottom board
    box(m['oak'], (W/2 + 0.07, 0, 0.21), (0.12, D*0.8, 0.012), bevel=0.003)         # landing board
    z = 0.23
    for k, (h, key) in enumerate(boxes):
        b0 = z; box(m[key], (0, 0, z + h/2), (W, D, h)); z += h
        for sy in (-1, 1):
            box(m['chestnut'], (0, sy*(D/2 + 0.005), b0 + h*0.68), (W*0.3, 0.012, 0.025), bevel=0.003)
        if k < len(boxes) - 1:
            box(m['hive_cream'], (0, 0, z), (W + 0.004, D + 0.004, 0.006), bevel=0.002)   # seam between boxes
    box(m['dark'], (W/2 + 0.001, 0, 0.243), (0.006, W*0.6 if small else 0.28, 0.014), bevel=0.002)   # entrance slot
    # gabled roof
    box(m['hive_cream'], (0, 0, z + 0.02), (W + 0.04, D + 0.04, 0.04))
    rz = z + 0.04
    bm = bmesh.new(); hw, hd, rh = (W + 0.08)/2, (D + 0.1)/2, 0.09
    v = [bm.verts.new(p) for p in ((-hw, -hd, rz), (hw, -hd, rz), (hw, 0, rz + rh), (-hw, 0, rz + rh), (-hw, hd, rz), (hw, hd, rz))]
    for f in ((v[0], v[1], v[2], v[3]), (v[3], v[2], v[5], v[4]), (v[0], v[3], v[4]), (v[1], v[5], v[2]), (v[0], v[4], v[5], v[1])):
        bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rf = new_obj("Roof", bm, [m['roof']])
    sol = rf.modifiers.new("T", 'SOLIDIFY'); sol.thickness = 0.015; bv = rf.modifiers.new("B", 'BEVEL'); bv.width = 0.004; bv.segments = 2
    to_mesh(rf)
    tube("Ridge", [(-hw - 0.005, 0, rz + rh + 0.006), (hw + 0.005, 0, rz + rh + 0.006)], [0.012, 0.012], m['roof'], sides=10)
    r2 = random.Random(len(boxes))
    for i in range(bees):  # bees around the entrance and landing board
        if i < bees//2:
            bee(m, (W/2 + 0.04 + r2.uniform(0, 0.07), r2.uniform(-0.15, 0.15), 0.224), s=1.0, yaw=r2.uniform(0, TAU), wings_up=0.2)
        else:
            bee(m, (W/2 + r2.uniform(0.05, 0.35), r2.uniform(-0.3, 0.3), r2.uniform(0.25, 0.6)), s=1.0, yaw=r2.uniform(-1.5, 1.5) + math.pi, wings_up=0.8)


def hive_stage01(m, rnd):  # nucleus box: a small swarm just moved in
    hive(m, rnd, [(0.24, 'hive_sage')], small=True, bees=4)

def hive_stage02(m, rnd):  # one brood box, colony growing
    hive(m, rnd, [(0.24, 'hive_green')], bees=8)

def hive_stage03(m, rnd):  # brood box plus two honey supers: producing
    hive(m, rnd, [(0.24, 'hive_green'), (0.16, 'hive_sage'), (0.16, 'hive_cream')], bees=14)


def hero_bee(m, rnd):
    """Single honey bee at true size (~1.6 cm), e.g. for flying particles or a pickup icon."""
    m = beemats_add(m); bee(m, (0, 0, 0.0075), s=1.0, wings_up=0.5)


def honey_jar(m, rnd):
    """Glass jar of honey, linen cover tied with twine, wooden dipper resting against it."""
    m = beemats_add(m)
    lathe("Jar", [(0, 0.004), (0.04, 0.004), (0.046, 0.012), (0.048, 0.08), (0.044, 0.095), (0.036, 0.1), (0.036, 0.11), (0.038, 0.112), (0.038, 0.118), (0.032, 0.118), (0.032, 0.102), (0.042, 0.094), (0.0445, 0.08), (0.0435, 0.012), (0.0, 0.008)], 40, [m['glass']])
    lathe("Honey", [(0, 0.008), (0.043, 0.01), (0.0435, 0.08), (0.041, 0.09), (0.0, 0.09)], 40, [m['honey']])
    lathe("Cloth", [(0, 0.124), (0.03, 0.123), (0.04, 0.119), (0.0415, 0.11), (0.046, 0.1)], 24, [m['linen']])
    t = prim("torus", m['twine'], major_radius=0.0395, minor_radius=0.0025, major_segments=32, minor_segments=5); place(t, (0, 0, 0.11))
    lathe("Label", [(0.0485, 0.035), (0.0485, 0.065)], 40, [m['label']] if 'label' in m else [m['linen']])
    # dipper
    dz = Vector((0.07, 0.02, 0.0)); d = Vector((-0.35, -0.05, 1)).normalized()
    tube("DipperHandle", [dz + d*0.03, dz + d*0.16], [0.0045, 0.004], m['oak'], sides=8)
    for k in range(4):
        sphere(m['oak'], 0.012 - 0.0015*abs(k - 1.5), dz + d*(0.006 + k*0.008), (1, 1, 0.55), seg=12, rings=6)
    sphere(m['honey'], 0.006, dz + Vector((0, 0, -0.004)), (1.4, 1.4, 0.6), seg=10, rings=6)


def honeycomb_frame(m, rnd):
    """Wooden frame of honeycomb pulled from the super: capped wax cells with a patch of open golden cells."""
    m = beemats_add(m)
    W, H, T = 0.44, 0.22, 0.026
    box(m['oak'], (0, 0, H + 0.01), (W + 0.06, T, 0.02), bevel=0.003)        # top bar with lugs
    box(m['oak'], (0, 0, 0.006), (W, T*0.8, 0.012), bevel=0.003)
    for sx in (-1, 1): box(m['oak'], (sx*W/2, 0, H/2 + 0.006), (0.014, T, H), bevel=0.003)
    box(m['wax'], (0, 0, H/2 + 0.006), (W - 0.014, T*0.6, H - 0.006), bevel=0.002)
    r = 0.0085; dx = r*math.sqrt(3); dz = r*1.5
    nz = int((H - 0.02)/dz); nx = int((W - 0.03)/dx)
    for side in (-1, 1):
        for j in range(nz):
            for i in range(nx):
                x = -W/2 + 0.022 + i*dx + (dx/2 if j % 2 else 0); z = 0.018 + j*dz
                if x > W/2 - 0.015: continue
                open_ = math.hypot((x + 0.08)/0.09, (z - 0.09)/0.06) < 1.0
                c = prim("cylinder", m['honey'] if open_ else m['wax'], smooth=False, vertices=6, radius=r*0.93, depth=0.004 if open_ else 0.007)
                place(c, (x, side*(T*0.3 + (0.001 if open_ else 0.0035)), z), (math.radians(90), 0, 0), (1, 1, 1))
                c.rotation_euler = (math.radians(90), math.radians(30), 0)


def beeswax(m, rnd):
    """Bar of yellow beeswax with a hexagon stamp, and a rolled beeswax candle."""
    m = beemats_add(m)
    box(m['wax_block'], (0, 0, 0.02), (0.11, 0.06, 0.04), bevel=0.006)
    for k in range(3):
        c = prim("cylinder", m['wax'], smooth=False, vertices=6, radius=0.009, depth=0.003); place(c, (-0.02 + k*0.02, 0, 0.0405))
    lathe("Candle", [(0, 0), (0.014, 0), (0.0145, 0.004), (0.0145, 0.11), (0.012, 0.114), (0.0, 0.114)], 24, [m['wax_block']], loc=(0.1, 0.02, 0))
    tube("Wick", [(0.1, 0.02, 0.112), (0.1, 0.02, 0.124), (0.102, 0.021, 0.128)], [0.0012]*3, m['twine'], sides=5)


# ---------- build ----------
ANIMALS = {
    "sheep": [
        ("SM_Animal_Sheep_Stage01_Lamb", "Stage 1 · Lamb", sheep_stage("lamb", 7000), "animal"),
        ("SM_Animal_Sheep_Stage02_Juvenile", "Stage 2 · Juvenile", sheep_stage("juvenile", 10000), "animal"),
        ("SM_Animal_Sheep_Stage03_Adult", "Stage 3 · Adult, full fleece (producing)", sheep_stage("adult", 13000), "animal"),
        ("SM_Animal_Sheep_Stage03_Shorn", "Stage 3 · Adult, freshly shorn", sheep_stage("shorn", 10000), "animal"),
        ("SM_Food_SheepWool", "Raw wool bundle", wool_bundle, ""),
        ("SM_Food_SheepMilk", "Sheep's milk, 1 L bottle", milk_bottle, ""),
        ("SM_Food_LambLeg", "Sheep meat · leg of lamb", lamb_leg, ""),
        ("SM_Food_Pecorino", "Pecorino wheel (from milk)", pecorino, ""),
    ],
    "cow": [
        ("SM_Animal_Cow_Stage01_Calf", "Stage 1 · Calf", cow_stage("calf"), "animal"),
        ("SM_Animal_Cow_Stage02_Heifer", "Stage 2 · Heifer", cow_stage("heifer"), "animal"),
        ("SM_Animal_Cow_Stage03_Adult", "Stage 3 · Adult dairy cow (producing)", cow_stage("adult"), "animal"),
        ("SM_Food_CowMilk", "Cow's milk, 2 L enamel can", milk_can, ""),
        ("SM_Food_Butter", "Butter block", butter, ""),
        ("SM_Food_Ricotta", "Ricotta with its basket", ricotta, ""),
        ("SM_Food_Mozzarella", "Mozzarella in a bowl", mozzarella, ""),
        ("SM_Food_BeefSteak", "Beef · T-bone steak", beef_steak, ""),
    ],
    "chicken": [
        ("SM_Animal_Chicken_Stage01_Chick", "Stage 1 · Chick", bird_stage("chick"), "animal"),
        ("SM_Animal_Chicken_Stage02_Pullet", "Stage 2 · Pullet", bird_stage("pullet"), "animal"),
        ("SM_Animal_Chicken_Stage03_Hen", "Stage 3 · Laying hen (producing)", bird_stage("hen"), "animal"),
        ("SM_Food_ChickenEgg", "Hen's egg", chicken_egg, ""),
        ("SM_Food_EggBasket", "Basket of eggs", egg_basket, ""),
        ("SM_Food_ChickenDrumsticks", "Chicken meat · drumsticks", drumsticks, ""),
    ],
    "turkey": [
        ("SM_Animal_Turkey_Stage01_Poult", "Stage 1 · Poult", bird_stage("poult"), "animal"),
        ("SM_Animal_Turkey_Stage02_Juvenile", "Stage 2 · Juvenile", bird_stage("turkey_j"), "animal"),
        ("SM_Animal_Turkey_Stage03_Adult", "Stage 3 · Adult, tail fanned (producing)", bird_stage("turkey"), "animal"),
        ("SM_Food_TurkeyEgg", "Turkey egg", turkey_egg, ""),
        ("SM_Food_TurkeyLeg", "Turkey meat · drumstick", turkey_leg, ""),
    ],
    "duck": [
        ("SM_Animal_Duck_Stage01_Duckling", "Stage 1 · Duckling", bird_stage("duckling"), "animal"),
        ("SM_Animal_Duck_Stage02_Juvenile", "Stage 2 · Juvenile", bird_stage("duck_j"), "animal"),
        ("SM_Animal_Duck_Stage03_Adult", "Stage 3 · Adult duck (producing)", bird_stage("duck"), "animal"),
        ("SM_Food_DuckEgg", "Duck egg", duck_egg, ""),
        ("SM_Food_DuckDown", "Duck down and feathers", duck_down, ""),
        ("SM_Food_DuckBreast", "Duck meat · breast", duck_breast, ""),
    ],
    "bee": [
        ("SM_Animal_Beehive_Stage01_Nucleus", "Stage 1 · Nucleus box, new swarm", hive_stage01, "animal"),
        ("SM_Animal_Beehive_Stage02_Colony", "Stage 2 · One-box colony", hive_stage02, "animal"),
        ("SM_Animal_Beehive_Stage03_Full", "Stage 3 · Full hive (producing)", hive_stage03, "animal"),
        ("SM_Animal_Bee", "Honey bee (true size)", hero_bee, ""),
        ("SM_Food_HoneyJar", "Jar of honey with dipper", honey_jar, ""),
        ("SM_Food_HoneycombFrame", "Honeycomb frame", honeycomb_frame, ""),
        ("SM_Food_Beeswax", "Beeswax bar and candle", beeswax, ""),
    ],
    "goat": [
        ("SM_Animal_Goat_Stage01_Kid", "Stage 1 · Kid", goat_stage("kid"), "animal"),
        ("SM_Animal_Goat_Stage02_Juvenile", "Stage 2 · Juvenile", goat_stage("juvenile"), "animal"),
        ("SM_Animal_Goat_Stage03_Adult", "Stage 3 · Adult nanny goat (producing)", goat_stage("adult"), "animal"),
        ("SM_Food_GoatMilk", "Goat's milk, terracotta jug", goat_milk, ""),
        ("SM_Food_Caprino", "Caprino rounds on a board (from milk)", caprino, ""),
        ("SM_Food_GoatChops", "Goat meat · two chops", goat_chops, ""),
    ],
}


def make(name, fn, d, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = amats(); fn(m, random.Random(seed)); return finish(name, d)


if __name__ == "__main__":
    animal, OUT = sys.argv[-2], sys.argv[-1]
    adir = os.path.join(OUT, animal.capitalize()); pdir = os.path.join(adir, "Previews")
    os.makedirs(pdir, exist_ok=True)
    only = os.environ.get("ONLY")
    report = {animal: []}
    for i, (n, l, fn, kind) in enumerate(ANIMALS[animal]):
        if only and str(i + 1) not in only.split(","):
            continue
        report[animal].append(make(n, fn, adir, 200 + i) | {"label": l, "on_plot": kind})
    if not only:
        json.dump(report, open(os.path.join(adir, "report.json"), "w"), indent=1)
    blend = lambda n: os.path.join(adir, n + ".blend")
    for r in report[animal]:
        k = [a[0] for a in ANIMALS[animal]].index(r["name"])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        o = append(blend(r["name"]), r["name"], (0, 0, 0))
        render([o], os.path.join(pdir, f"{k+1}_{r['name']}.png"), elev=12 if r["on_plot"] else 28, az=-40, scale=1.15)
    if not only:
        bpy.ops.wm.read_factory_settings(use_empty=True); objs = []; x = 0.0
        for r in report[animal]:
            w = r["dims_m"][0]; x += w/2
            objs.append(append(blend(r["name"]), r["name"], (x, 0, 0))); x += w/2 + 0.18
        render(objs, os.path.join(pdir, "0_lineup.png"), elev=10, az=-12, res=(1600, 640), scale=1.05)
    print(json.dumps(report, indent=1))
