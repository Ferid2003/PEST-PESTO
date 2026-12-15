"""Pest & Pesto - dish & plant design candidates. Run: python build_assets.py <outdir>"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Euler

TAU = math.tau

# ---------- palette / materials ----------
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c) + (1,)

MATS = {}
def M(name, hexc, rough=0.6, metal=0.0, sss=0.0):
    key = name
    if key in MATS and MATS[key].name in bpy.data.materials: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexc)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    m.diffuse_color = lin(hexc)
    MATS[key] = m; return m

def mats():
    return dict(
        ceramic=M("M_Ceramic_Cream", "#FFF1D0", 0.25),
        green=M("M_Ceramic_BottleGreen", "#20504A", 0.3),
        sage=M("M_Ceramic_Sage", "#518476", 0.3),
        oak=M("M_Wood_Oak", "#B57140", 0.55),
        chestnut=M("M_Wood_Chestnut", "#75412B", 0.7),
        terracotta=M("M_Terracotta", "#C0633D", 0.8),
        soil=M("M_Soil", "#4A3324", 0.95),
        pasta=M("M_Food_PastaPesto", "#C9B356", 0.45, sss=0.1),
        pesto=M("M_Food_Pesto", "#4E7A2A", 0.35),
        basil=M("M_Food_Basil", "#3F7D2F", 0.4, sss=0.15),
        tomato=M("M_Food_Tomato", "#C9372A", 0.25, sss=0.1),
        tomato_g=M("M_Food_TomatoUnripe", "#8FA83A", 0.3),
        mozz=M("M_Food_Mozzarella", "#FFF6E2", 0.35, sss=0.2),
        parm=M("M_Food_Parmesan", "#F2D58A", 0.5),
        dough=M("M_Food_Dough", "#E8C07A", 0.6),
        crust=M("M_Food_CrustBaked", "#C9833F", 0.6),
        sauce=M("M_Food_TomatoSauce", "#AA3931", 0.3),
        soup=M("M_Food_TomatoSoup", "#C9502E", 0.2),
        bread=M("M_Food_Crouton", "#D49A52", 0.7),
        leaf=M("M_Plant_Leaf", "#2F6B3A", 0.55, sss=0.1),
        olive_leaf=M("M_Plant_OliveLeaf", "#7E9466", 0.6),
        olive=M("M_Plant_Olive", "#3B2A3A", 0.3),
        lemon=M("M_Plant_Lemon", "#FBB320", 0.35),
        bark=M("M_Plant_Bark", "#6B4A35", 0.9),
        stem=M("M_Plant_Stem", "#5E8A3A", 0.6),
        twine=M("M_Fabric_Twine", "#D8C090", 0.9),
    )

# ---------- geometry helpers ----------
def new_obj(name, bm, materials):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in materials: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o

def lathe(name, prof, seg=48, materials=(), seg_mat=None, loc=(0, 0, 0)):
    """Revolve (r,z) profile around Z. seg_mat: material index per profile segment."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r*math.cos(TAU*i/seg), r*math.sin(TAU*i/seg), z)) for i in range(seg)])
    for k in range(len(prof)-1):
        for i in range(seg):
            j = (i+1) % seg
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k+1][j], rings[k+1][i]))
            f.material_index = seg_mat[k] if seg_mat else 0
            f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj(name, bm, materials); o.location = loc; return o

def leaf(name, length, width, mat, segs=6, curl=0.25, fold=0.25):
    """Single leaf card along +X, folded along the vein and curled down."""
    bm = bmesh.new(); L, C, R = [], [], []
    for s in range(segs+1):
        t = s/segs; w = width*0.5*(math.sin(math.pi*min(1, t*1.05))**0.8)
        x = t*length; z = -curl*length*t*t
        C.append(bm.verts.new((x, 0, z + fold*w*0.6)))
        L.append(bm.verts.new((x, w, z)))
        R.append(bm.verts.new((x, -w, z)))
    for s in range(segs):
        for a, b in ((L, C), (C, R)):
            f = bm.faces.new((a[s], a[s+1], b[s+1], b[s])); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    o.location = loc; o.rotation_euler = Euler(rot, 'XYZ')
    if scale: o.scale = scale
    return o

def prim(kind, mat, smooth=True, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**kw)
    o = bpy.context.active_object
    o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def jitter(o, amt, seed):
    rnd = random.Random(seed)
    for v in o.data.vertices:
        v.co += Vector((rnd.uniform(-amt, amt) for _ in range(3)))

# ---------- shared parts ----------
def house_plate(m, r=0.135):
    """Cream ceramic plate with bottle-green rim band (house identity)."""
    s = r/0.135
    prof = [(0, 0.006), (0.085*s, 0.006), (0.105*s, 0.010), (0.122*s, 0.018), (0.131*s, 0.0215),
            (r, 0.0215), (r+0.002, 0.019), (0.12*s, 0.012), (0.095*s, 0.004), (0.09*s, 0.0), (0, 0.0)]
    seg_mat = [0, 0, 0, 1, 1, 1, 0, 0, 0, 0]
    return lathe("Plate", prof, 48, [m['ceramic'], m['green']], seg_mat)

def pot(m, H, R, seg=40):
    prof = [(0, H-0.03), (R-0.012, H-0.03), (R-0.012, H), (R+0.006, H+0.004), (R+0.012, H-0.002),
            (R+0.012, H-0.04), (R-0.002, H-0.046), (R*0.74, 0.012), (R*0.72, 0.0), (0, 0.0)]
    return lathe("Pot", prof, seg, [m['soil'], m['terracotta']], [0, 1, 1, 1, 1, 1, 1, 1, 1])

# ---------- DISHES ----------
def dish_pesto_spaghetti(m, rnd):
    house_plate(m)
    for i in range(9):
        R = rnd.uniform(0.022, 0.048) * (1 - i/16)
        t = prim("torus", m['pasta'], major_radius=R, minor_radius=0.0035, major_segments=22, minor_segments=6)
        place(t, (rnd.uniform(-.006, .006), rnd.uniform(-.006, .006), 0.012 + i*0.0045),
              (rnd.uniform(-.45, .45), rnd.uniform(-.45, .45), rnd.uniform(0, TAU)))
    for i in range(6):  # pesto dollops
        a = rnd.uniform(0, TAU); d = rnd.uniform(0, 0.03)
        s = prim("uv_sphere", m['pesto'], radius=0.009, segments=10, ring_count=6)
        place(s, (d*math.cos(a), d*math.sin(a), 0.045 + rnd.uniform(-.005, .005)), scale=(1.4, 1.1, 0.45))
    for i in range(3):  # cherry tomato halves
        a = TAU*i/3 + 0.4
        s = prim("uv_sphere", m['tomato'], radius=0.011, segments=12, ring_count=7)
        place(s, (0.055*math.cos(a), 0.055*math.sin(a), 0.016), scale=(1, 1, 0.75))
    for i, (x, y, z, rz) in enumerate([(0, 0, 0.055, 0.3), (-0.01, 0.005, 0.054, 2.4), (0.008, -0.008, 0.053, 4.2)]):
        place(leaf(f"Basil{i}", 0.04, 0.024, m['basil']), (x, y, z), (0.25, -0.35, rz))
    for i in range(5):  # parmesan shavings
        c = prim("cube", m['parm'], smooth=False, size=1)
        a = rnd.uniform(0, TAU)
        place(c, (0.03*math.cos(a), 0.03*math.sin(a), 0.05), (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), a), (0.012, 0.007, 0.0015))

def dish_pizza_margherita(m, rnd):
    b = prim("cylinder", m['oak'], vertices=40, radius=0.175, depth=0.018); place(b, (0, 0, 0.009))
    h = prim("cube", m['oak'], smooth=False, size=1); place(h, (0.225, 0, 0.009), scale=(0.11, 0.045, 0.018))
    base = prim("cylinder", m['dough'], vertices=40, radius=0.14, depth=0.008); place(base, (0, 0, 0.022))
    cr = prim("torus", m['crust'], major_radius=0.138, minor_radius=0.012, major_segments=40, minor_segments=8)
    place(cr, (0, 0, 0.026), scale=(1, 1, 0.85)); jitter(cr, 0.0015, 3)
    sc = prim("cylinder", m['sauce'], vertices=40, radius=0.127, depth=0.003); place(sc, (0, 0, 0.027))
    for i in range(7):
        a = TAU*i/7 + rnd.uniform(-.2, .2); d = 0.07 if i else 0
        s = prim("uv_sphere", m['mozz'], radius=0.022, segments=14, ring_count=7)
        place(s, (d*math.cos(a), d*math.sin(a), 0.029), scale=(1.15, 1, 0.28)); jitter(s, 0.002, i)
    for i in range(6):
        a = TAU*i/6 + 0.5; d = 0.045 + (i % 2)*0.04
        place(leaf(f"Basil{i}", 0.038, 0.024, m['basil'], curl=0.1), (d*math.cos(a), d*math.sin(a), 0.036), (0, -0.08, a))

def dish_tomato_soup(m, rnd):
    house_plate(m, 0.11)
    prof = [(0, 0.055), (0.072, 0.055), (0.076, 0.070), (0.082, 0.072), (0.085, 0.066),
            (0.08, 0.04), (0.06, 0.016), (0.042, 0.010), (0.04, 0.006), (0, 0.006)]
    lathe("Bowl", prof, 48, [m['soup'], m['sage'], m['ceramic']], [0, 2, 1, 1, 1, 2, 2, 2, 2])
    sw = prim("torus", m['mozz'], major_radius=0.026, minor_radius=0.003, major_segments=24, minor_segments=5)
    place(sw, (0.008, 0, 0.0555), scale=(1, 0.8, 0.35))
    sw2 = prim("torus", m['mozz'], major_radius=0.012, minor_radius=0.0025, major_segments=16, minor_segments=5)
    place(sw2, (0.012, 0.004, 0.0555), scale=(1, 0.8, 0.35))
    for i in range(5):
        a = rnd.uniform(0, TAU); d = rnd.uniform(0.035, 0.055)
        c = prim("cube", m['bread'], smooth=False, size=0.011)
        place(c, (d*math.cos(a), d*math.sin(a), 0.058), (rnd.uniform(0, .6), rnd.uniform(0, .6), a))
    place(leaf("Basil0", 0.035, 0.022, m['basil']), (-0.02, -0.01, 0.058), (0, -0.1, 2.0))
    place(leaf("Basil1", 0.03, 0.02, m['basil']), (-0.02, -0.01, 0.058), (0, -0.1, 3.3))

def dish_caprese(m, rnd):
    house_plate(m)
    n = 10
    for i in range(n):
        a = TAU*i/n
        mat = m['tomato'] if i % 2 == 0 else m['mozz']
        s = prim("cylinder", mat, vertices=20, radius=0.03, depth=0.009)
        place(s, (0.068*math.cos(a), 0.068*math.sin(a), 0.016 + 0.003*(i % 2)), (0, -0.35, a))
        if i % 2 == 0:
            place(leaf(f"Basil{i}", 0.034, 0.022, m['basil'], curl=0.15),
                  (0.04*math.cos(a+.3), 0.04*math.sin(a+.3), 0.026), (0, -0.15, a+.3))
    for i in range(4):
        place(leaf(f"Top{i}", 0.04, 0.025, m['basil']), (0, 0, 0.012), (0, -0.4, TAU*i/4))
    for i in range(14):  # olive-oil / pepper dots
        a = rnd.uniform(0, TAU); d = rnd.uniform(0.04, 0.1)
        s = prim("ico_sphere", m['pesto'], subdivisions=1, radius=0.0025)
        place(s, (d*math.cos(a), d*math.sin(a), 0.03))

# ---------- PLANTS ----------
def plant_basil(m, rnd):
    pot(m, 0.14, 0.075)
    for st in range(5):
        a = TAU*st/5 + rnd.uniform(-.3, .3); d = 0.025 if st else 0
        h = rnd.uniform(0.15, 0.22) if st else 0.25
        tilt = 0.18 if st else 0
        base = Vector((d*math.cos(a), d*math.sin(a), 0.11))
        dirv = Vector((math.sin(tilt)*math.cos(a), math.sin(tilt)*math.sin(a), math.cos(tilt)))
        c = prim("cylinder", m['stem'], vertices=6, radius=0.0035, depth=h)
        c.location = base + dirv*h/2; c.rotation_euler = dirv.to_track_quat('Z', 'Y').to_euler()
        nodes = 4
        for k in range(nodes):
            p = base + dirv*h*(0.35 + 0.65*(k+1)/nodes)
            size = 0.065*(1 - k*0.17)
            for side in (0, math.pi):
                rz = a + side + k*math.pi/2 + rnd.uniform(-.2, .2)
                place(leaf(f"L{st}_{k}", size, size*0.6, m['basil'], curl=0.35, fold=0.35),
                      tuple(p), (0, -0.35 + k*0.12, rz))

def plant_lemon_tree(m, rnd):
    pot(m, 0.42, 0.24)
    t = prim("cone", m['bark'], vertices=10, radius1=0.04, radius2=0.022, depth=0.85); place(t, (0, 0, 0.39+0.425))
    for i in range(3):
        a = TAU*i/3 + .5
        b = prim("cone", m['bark'], vertices=7, radius1=0.02, radius2=0.008, depth=0.35)
        place(b, (0.07*math.cos(a), 0.07*math.sin(a), 1.15), (0, 0.6, a))
    blobs = []
    for i in range(8):
        a = TAU*i/7; d = 0.2 if i < 7 else 0
        r = rnd.uniform(0.2, 0.26) if i < 7 else 0.28
        c = Vector((d*math.cos(a), d*math.sin(a), 1.32 + rnd.uniform(-.08, .1) + (0.15 if i == 7 else 0)))
        s = prim("ico_sphere", m['leaf'], subdivisions=2, radius=r); s.location = c; jitter(s, 0.02, i)
        blobs.append((c, r))
    n = 0
    while n < 34:  # lemons spread over the whole canopy surface, only outer-facing spots
        c, r = rnd.choice(blobs)
        dv = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.9, 0.7))).normalized()
        p = c + dv*r*1.0
        if any((p - c2).length < r2*0.9 for c2, r2 in blobs if c2 != c): continue
        l = prim("uv_sphere", m['lemon'], radius=0.042, segments=12, ring_count=8)
        place(l, tuple(p), (rnd.uniform(0, 1), rnd.uniform(0, 1), 0), (1, 1, 1.3)); n += 1

def plant_olive_tree(m, rnd):
    pot(m, 0.32, 0.27)
    trunks = []
    for i, (a, lean, h) in enumerate([(0.3, 0.25, 0.75), (2.4, 0.35, 0.65), (4.3, 0.2, 0.8)]):
        b = prim("cone", m['bark'], vertices=8, radius1=0.035, radius2=0.014, depth=h)
        dv = Vector((math.sin(lean)*math.cos(a), math.sin(lean)*math.sin(a), math.cos(lean)))
        base = Vector((0.02*math.cos(a+3), 0.02*math.sin(a+3), 0.29))
        b.location = base + dv*h/2; b.rotation_euler = dv.to_track_quat('Z', 'Y').to_euler(); jitter(b, 0.004, i)
        trunks.append(base + dv*h)
    blobs = []
    for i in range(14):
        tip = trunks[i % 3]
        c = tip + Vector((rnd.uniform(-.17, .17), rnd.uniform(-.17, .17), rnd.uniform(-.05, .12)))
        r = rnd.uniform(0.11, 0.16)
        s = prim("ico_sphere", m['olive_leaf'], subdivisions=2, radius=r)
        place(s, tuple(c), scale=(1.15, 1.15, 0.7)); jitter(s, 0.018, i+20)
        blobs.append((c, r))
    n = 0
    while n < 60:  # olive clusters hanging on the outer canopy surface
        c, r = rnd.choice(blobs)
        dv = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 0.5))).normalized()
        p = c + Vector((dv.x*r*1.15, dv.y*r*1.15, dv.z*r*0.7)) * 1.02
        if any(((p - c2) * Vector((1/1.15, 1/1.15, 1/0.7))).length < r2*0.95 for c2, r2 in blobs if c2 != c): continue
        for k in range(rnd.choice((1, 2, 3))):  # small bunches of 1-3
            o = prim("uv_sphere", m['olive'], radius=0.016, segments=8, ring_count=6)
            off = Vector((rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), -0.022*k))
            place(o, tuple(p + off), (rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), 0), scale=(1, 1, 1.35)); n += 1

def plant_tomato(m, rnd):
    pot(m, 0.3, 0.17)
    s = prim("cube", m['oak'], smooth=False, size=1); place(s, (0.06, 0, 0.27+0.45), scale=(0.022, 0.022, 0.9))
    pts = [Vector((0, 0, 0.27))]
    for k in range(6):
        pts.append(pts[-1] + Vector((0.03 if k % 2 else -0.012, rnd.uniform(-.02, .02), 0.12)))
    for k in range(6):
        p0, p1 = pts[k], pts[k+1]; dv = (p1-p0)
        c = prim("cylinder", m['stem'], vertices=7, radius=0.009*(1-k*0.1), depth=dv.length)
        c.location = (p0+p1)/2; c.rotation_euler = dv.normalized().to_track_quat('Z', 'Y').to_euler()
        if k in (1, 3, 5):
            tw = prim("torus", m['twine'], major_radius=0.04, minor_radius=0.003, major_segments=12, minor_segments=4)
            place(tw, (0.03, p1.y/2, p1.z), scale=(1, 0.5, 1))
        for side in range(2):  # compound leaf: 3 leaflets
            rz = rnd.uniform(0, TAU)
            for j, (off, sz) in enumerate([(0.0, 0.07), (0.6, 0.05), (-0.6, 0.05)]):
                place(leaf(f"L{k}{side}{j}", sz, sz*0.55, m['leaf'], curl=0.4, fold=0.3),
                      tuple(p1), (0, -0.2 - 0.1*j, rz + off))
        if k in (1, 2, 4):  # truss of tomatoes
            for t in range(4 if k < 4 else 3):
                ripe = k < 4 or t == 0
                a = rnd.uniform(0, TAU)
                ball = prim("uv_sphere", m['tomato'] if ripe else m['tomato_g'], radius=0.028 - 0.003*t, segments=14, ring_count=9)
                place(ball, tuple(p1 + Vector((0.06*math.cos(a), 0.06*math.sin(a), -0.06 - 0.02*t))), scale=(1, 1, 0.88))

ASSETS = [
    ("D1", "SM_Food_PestoSpaghetti_Plated", "Pesto spaghetti", dish_pesto_spaghetti, "dish"),
    ("D2", "SM_Food_PizzaMargherita_Board", "Pizza margherita on oak board", dish_pizza_margherita, "dish"),
    ("D3", "SM_Food_TomatoSoup_Bowl", "Tomato soup in sage bowl", dish_tomato_soup, "dish"),
    ("D4", "SM_Food_CapreseSalad_Plated", "Caprese salad", dish_caprese, "dish"),
    ("P1", "SM_Farm_Basil_Potted", "Potted basil", plant_basil, "plant"),
    ("P2", "SM_Restaurant_LemonTree_Potted", "Potted lemon tree", plant_lemon_tree, "plant"),
    ("P3", "SM_Restaurant_OliveTree_Potted", "Potted olive tree", plant_olive_tree, "plant"),
    ("P4", "SM_Farm_Tomato_Stage03", "Tomato plant, fruiting", plant_tomato, "plant"),
]

def build(code, name, label, fn, kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    MATS.clear(); m = mats()
    fn(m, random.Random(hash(name) & 0xffff))
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # UVs
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # pivot: bottom centre
    zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    bpy.context.scene.cursor.location = (0, 0, zmin)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); o.location = (0, 0, 0)
    tris = sum(len(p.vertices)-2 for p in o.data.polygons)
    dims = tuple(round(d, 3) for d in o.dimensions)
    OUT = sys.argv[-1]
    d = os.path.join(OUT, code + "_" + name); os.makedirs(d, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, name + ".blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, name + ".glb"), use_selection=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + ".fbx"), use_selection=True, mesh_smooth_type='FACE')
    render(o, kind, os.path.join(OUT, "renders", code + ".png"))
    return dict(code=code, name=name, label=label, tris=tris, dims_m=dims, materials=[s.material.name for s in o.material_slots])

def render(o, kind, path):
    sc = bpy.context.scene
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    ctr = sum(bb, Vector()) / 8; rad = max((p - ctr).length for p in bb)
    elev, az = (math.radians(38), math.radians(-35)) if kind == "dish" else (math.radians(12), math.radians(-30))
    dv = Vector((math.cos(elev)*math.sin(-az), -math.cos(elev)*math.cos(az), math.sin(elev)))
    bpy.ops.object.camera_add(location=ctr + dv*rad*6); cam = bpy.context.active_object
    cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = rad*2.1; cam.data.clip_end = rad*20
    sc.camera = cam
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(45), math.radians(-10), math.radians(-40)))
    sun = bpy.context.active_object.data; sun.energy = 3.5; sun.angle = math.radians(12)
    bpy.ops.object.light_add(type='AREA', location=ctr + Vector((-rad*3, -rad*2, rad*2)))
    fill = bpy.context.active_object; fill.data.energy = 30*rad*rad*10; fill.data.size = rad*3
    fill.rotation_euler = (ctr - fill.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=rad*20); bpy.context.active_object.is_shadow_catcher = True
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 1.0, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 640
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
  OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
  ONLY = [c for c in os.environ.get("ONLY", "").split(",") if c]
  rp = os.path.join(OUT, "report.json")
  prev = {r["code"]: r for r in json.load(open(rp))} if os.path.exists(rp) else {}
  report = [build(*a) for a in ASSETS if not ONLY or a[0] in ONLY]
  prev.update({r["code"]: r for r in report})
  json.dump([prev[a[0]] for a in ASSETS if a[0] in prev], open(rp, "w"), indent=1)
  for r in report: print(r)
