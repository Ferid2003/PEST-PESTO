"""Pest & Pesto - farm animals: growth stages and products.
Run: python animals.py <animal> <outdir>   (animal: sheep)

Animals face +X (Unreal forward), Z up, metres, pivot at the bottom centre between the hooves.
Animals are never slaughtered: products are collected on a timer from the producing adult.
"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import M, MATS, prim, place, lathe, new_obj, TAU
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
    if dec:  # keep roughly `dec` triangles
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


def leg(m, x, y, top, r, wool_mat=None, hoof_h=0.05):
    """Tapered leg with a knee bump and a rounded, split-looking hoof."""
    H = top
    prof = [(0.0, hoof_h - 0.004), (r*0.92, hoof_h - 0.004), (r*0.85, hoof_h + 0.01), (r*0.78, H*0.18), (r*0.86, H*0.34),
            (r*1.02, H*0.42), (r*0.92, H*0.52), (r*1.0, H*0.75), (r*1.1, H), (0, H)]
    o = lathe("Leg", prof, 14, [m['face']]); o.location = (x, y, 0)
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
