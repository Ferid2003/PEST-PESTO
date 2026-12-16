"""Pest & Pesto - weapon concept drafts (original designs).
Run: python weapons.py [side|hero|reload|all] <outdir>   -> <outdir>/Rifle/{SM_Weapon_Rifle_Draft.blend, Previews/*.png}
     python weapon_sheet.py <outdir>/Rifle   -> Previews/sheet.png
Parts stay separate objects (Receiver, Magazine, ChargingHandle, Bolt, ...) so reload poses can be posed and later rigged."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
from build_assets import M, lin, new_obj, place, prim, MATS

TAU = math.tau
BORE = 0.05  # bore axis height; X forward, Z up, gun centred on Y = 0, detail side is -Y


# ---------- materials: dark, slick ----------
def emis(name, hexc, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexc)
    b.inputs["Emission Color"].default_value = lin(hexc)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = 0.3
    m.diffuse_color = lin(hexc); return m

def worn(name, hexc, edge_hex, rough, metal, chip=0.5, grain=0.04):
    """Dark finish with worn, brighter edges (Cycles bevel-normal mask), roughness breakup and a fine grain bump."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Metallic"].default_value = metal
    bev = N.new("ShaderNodeBevel"); bev.inputs["Radius"].default_value = 0.0022; bev.samples = 8
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = 'DOT_PRODUCT'
    L.new(bev.outputs[0], dot.inputs[0]); L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = N.new("ShaderNodeMapRange"); edge.inputs[1].default_value = 0.995; edge.inputs[2].default_value = 0.93
    L.new(dot.outputs["Value"], edge.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 260; nz.inputs["Detail"].default_value = 6
    chipm = N.new("ShaderNodeMapRange"); chipm.inputs[1].default_value = 0.62 - 0.2*chip; chipm.inputs[2].default_value = 0.66 - 0.2*chip
    L.new(nz.outputs["Fac"], chipm.inputs[0])
    mask = N.new("ShaderNodeMath"); mask.operation = 'MULTIPLY'; mask.use_clamp = True
    L.new(edge.outputs[0], mask.inputs[0]); L.new(chipm.outputs[0], mask.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = lin(hexc); mix.inputs[7].default_value = lin(edge_hex)
    L.new(mask.outputs[0], mix.inputs[0]); L.new(mix.outputs[2], b.inputs["Base Color"])
    rn = N.new("ShaderNodeTexNoise"); rn.inputs["Scale"].default_value = 35; rn.inputs["Detail"].default_value = 4
    rr = N.new("ShaderNodeMapRange"); rr.inputs[3].default_value = rough - 0.1; rr.inputs[4].default_value = rough + 0.12
    L.new(rn.outputs["Fac"], rr.inputs[0])
    rmix = N.new("ShaderNodeMix"); rmix.inputs[3].default_value = 0.22
    L.new(mask.outputs[0], rmix.inputs[0]); L.new(rr.outputs[0], rmix.inputs[2]); L.new(rmix.outputs[0], b.inputs["Roughness"])
    gn = N.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 1800
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = grain; bump.inputs["Distance"].default_value = 0.0002
    L.new(gn.outputs["Fac"], bump.inputs["Height"]); L.new(bev.outputs[0], bump.inputs["Normal"]); L.new(bump.outputs[0], b.inputs["Normal"])
    m.diffuse_color = lin(hexc); return m

def wmats():
    MATS.clear()
    d = dict(
        metal=worn("M_Weapon_Gunmetal", "#16181B", "#6E737A", 0.34, 0.85),
        dark=worn("M_Weapon_SteelDark", "#0C0D0F", "#5A5F66", 0.28, 0.9, chip=0.35),
        steel=worn("M_Weapon_SteelPolished", "#5E636A", "#B5BAC0", 0.2, 1.0, chip=0.2, grain=0.01),
        poly=worn("M_Weapon_Polymer", "#050506", "#26272A", 0.55, 0.0, chip=0.6, grain=0.12),
        rubber=M("M_Weapon_Rubber", "#08090A", 0.9),
        cut=M("M_Weapon_Interior", "#050506", 0.6, 0.5),
        brass=worn("M_Weapon_Brass", "#8C6230", "#E0A556", 0.32, 1.0, chip=0.8, grain=0.01),
        copper=M("M_Weapon_Copper", "#8E5236", 0.3, 1.0),
        glow=emis("M_Weapon_GlowRed", "#D0100A", 3.2),
        lens=emis("M_Weapon_LensRed", "#3A0D0B", 0.6),
        dot=emis("M_Weapon_ReticleDot", "#FF4A3A", 40.0),
        glass=glassm("M_Weapon_CellGlass"),
        glowdim=emis("M_Weapon_GlowCore", "#C00C06", 1.6),
    )
    d['poly'].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.22
    return d

def glassm(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.5, 0.12, 0.1, 1); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Transmission Weight"].default_value = 0.85; b.inputs["IOR"].default_value = 1.45
    m.diffuse_color = (0.5, 0.12, 0.1, 0.5); return m


# ---------- geometry helpers ----------
def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
    return o

def smooth(o, angle=35):
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    return o

def bevel(o, w=0.0015, seg=2, angle=40):
    b = o.modifiers.new("Bevel", 'BEVEL'); b.width = w; b.segments = seg
    b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.use_clamp_overlap = True
    apply_mods(o); return smooth(o)

def cut(o, cutters, solver='EXACT'):
    for c in cutters:
        b = o.modifiers.new("Cut", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = c; b.solver = solver
    apply_mods(o)
    for c in cutters: bpy.data.objects.remove(c)
    return o

def extrude(name, pts, y0, y1, mat):
    """Side profile pts [(x, z), ...] extruded across Y from y0 to y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def box(name, x0, x1, y0, y1, z0, z1, mat):
    return extrude(name, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, mat)

def cyl(name, mat, r, x0, x1, y=0.0, z=BORE, verts=16, axis='X'):
    o = prim("cylinder", mat, smooth=False, vertices=verts, radius=r, depth=abs(x1 - x0))
    if axis == 'X': place(o, ((x0 + x1)/2, y, z), (0, math.pi/2, 0))
    elif axis == 'Y': place(o, (x0, (y + z)/2, 0), (math.pi/2, 0, 0))  # unused
    o.name = name; return o

def disc(name, mat, r, depth, loc, axis='Y', verts=12):
    o = prim("cylinder", mat, smooth=False, vertices=verts, radius=r, depth=depth)
    place(o, loc, (math.pi/2, 0, 0) if axis == 'Y' else (0, 0, 0)); o.name = name; return bake(o)

def bake(o):  # freeze transforms so booleans/bevels work in world units
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4); return o

def screw(m, x, y, z, r=0.0032, side=-1):
    s = prim("cylinder", m['steel'], smooth=False, vertices=6, radius=r, depth=0.003)
    place(s, (x, y + side*0.0005, z), (math.pi/2, 0, 0.3))
    h = prim("cylinder", m['cut'], smooth=False, vertices=6, radius=r*0.45, depth=0.0034)
    place(h, (x, y + side*0.0008, z), (math.pi/2, 0, 0))


# ---------- the rifle ----------
def rifle(m):
    P = {}
    W = 0.024  # receiver half width
    # upper receiver: long, low, sloping nose
    up = extrude("Receiver", [(-0.135, 0.022), (0.215, 0.022), (0.235, 0.03), (0.235, 0.07), (0.205, 0.08),
                              (0.02, 0.082), (-0.08, 0.08), (-0.135, 0.072)], -W, W, m['metal'])
    cutters = [box("c_port", 0.0, 0.085, -W - 0.01, -0.009, 0.032, 0.062, m['cut']),        # ejection port pocket
               box("c_slot", 0.03, 0.2, -W - 0.01, -0.016, 0.066, 0.072, m['cut'])]          # charging-handle slot
    for i, x in enumerate((-0.12, -0.105, 0.1, 0.115, 0.13)):                                  # panel grooves
        cutters.append(box(f"c_g{i}", x, x + 0.002, -W - 0.01, -W + 0.0012, 0.026, 0.06 if x > 0 else 0.07, m['cut']))
    cutters.append(box("c_line", -0.12, 0.215, -W - 0.01, -W + 0.001, 0.0285, 0.0300, m['cut']))
    cut(up, cutters); P['receiver'] = bevel(up, 0.0016)
    # lower receiver with flared mag well
    lo = extrude("LowerReceiver", [(-0.1, 0.023), (0.135, 0.023), (0.135, 0.004), (0.122, -0.03), (0.03, -0.03),
                                   (0.018, -0.006), (-0.035, -0.006), (-0.07, 0.0), (-0.1, 0.004)], -0.021, 0.021, m['metal'])
    cut(lo, [box("c_well", 0.036, 0.117, -0.0145, 0.0145, -0.04, 0.03, m['cut'])])  # open mag well
    bevel(lo, 0.0016)
    # glowing seam between upper and lower
    box("GlowSeam", -0.09, 0.13, -W - 0.0006, -W + 0.001, 0.021, 0.0232, m['glow'])
    # pistol grip, raked back, with finger ridge and texture grooves
    g = extrude("Grip", [(-0.032, 0.0), (-0.066, 0.0), (-0.103, -0.112), (-0.096, -0.127), (-0.062, -0.127),
                         (-0.04, -0.06), (-0.028, -0.03)], -0.016, 0.016, m['poly'])
    gc = []
    for i in range(6):
        z = -0.035 - 0.014*i; x = -0.07 - 0.012*i - 0.004
        c = box(f"c_tex{i}", x - 0.03, x + 0.03, -0.03, -0.0145, z, z + 0.004, m['cut']); c.rotation_euler.y = -0.32; bake(c); gc.append(c)
    cut(g, gc); bevel(g, 0.003, 3)
    # trigger and guard
    from crops import tube
    tube("TriggerGuard", [Vector((0.03, 0, -0.004)), Vector((0.03, 0, -0.03)), Vector((0.0, 0, -0.04)), Vector((-0.028, 0, -0.04)), Vector((-0.04, 0, -0.03))],
         [0.0035]*5, m['metal'], 6)
    trg = extrude("Trigger", [(0.0, -0.004), (0.007, -0.004), (0.006, -0.016), (-0.002, -0.028), (-0.005, -0.026), (0.001, -0.016)], -0.003, 0.003, m['steel'])
    bevel(trg, 0.0008)
    # barrel, fluted, with octagonal muzzle brake
    brl = cyl("Barrel", m['dark'], 0.0105, 0.2, 0.655, verts=16); bake(brl)
    fl = []
    for k in range(6):
        a = TAU*k/6; c = cyl(f"c_flute{k}", m['cut'], 0.004, 0.58, 0.64, y=0.012*math.cos(a), z=BORE + 0.012*math.sin(a), verts=8); bake(c); fl.append(c)
    cut(brl, fl); smooth(brl, 40)
    mz = cyl("MuzzleBrake", m['dark'], 0.019, 0.64, 0.715, verts=8); bake(mz)
    ports = [box(f"c_mz{i}", x, x + 0.009, -0.03, 0.03, BORE - 0.007, BORE + 0.007, m['cut']) for i, x in enumerate((0.652, 0.668, 0.684))]
    ports.append(cyl("c_bore", m['cut'], 0.0075, 0.705, 0.72, verts=12)); bake(ports[-1])
    cut(mz, ports); bevel(mz, 0.0012)
    # handguard: long slim shroud with raked vents and a glow line
    hg = extrude("Handguard", [(0.205, 0.014), (0.47, 0.02), (0.57, 0.03), (0.575, 0.064), (0.56, 0.075), (0.205, 0.077)], -0.025, 0.025, m['metal'])
    vc = [box("c_barrelhole", 0.2, 0.6, -0.019, 0.019, BORE - 0.019, BORE + 0.019, m['cut'])]
    for i in range(7):
        x = 0.27 + 0.038*i
        c = extrude(f"c_vent{i}", [(x, 0.03), (x + 0.012, 0.03), (x + 0.026, 0.062), (x + 0.014, 0.062)], -0.04, 0.04, m['cut']); vc.append(c)
    vc.append(box("c_hgline", 0.215, 0.56, -0.03, -0.0245, 0.0228, 0.0242, m['cut']))
    cut(hg, vc); bevel(hg, 0.0018)
    box("GlowLine", 0.22, 0.555, -0.0252, -0.0238, 0.0229, 0.0241, m['glow'])
    # under-rail stub and gas block
    for i in range(6):  # heat-sink rings between handguard and brake
        r = cyl(f"HeatSink{i}", m['metal'], 0.0165, 0.583 + 0.009*i, 0.586 + 0.009*i, verts=16); bake(r); smooth(r)
    # exposed gas piston under the barrel, brass collars
    pis = cyl("GasPiston", m['steel'], 0.0055, 0.47, 0.63, z=BORE - 0.026, verts=10); bake(pis); smooth(pis)
    for x in (0.5, 0.6):
        c = cyl(f"PistonCollar{x}", m['brass'], 0.0075, x, x + 0.008, z=BORE - 0.026, verts=10); bake(c)
    blk = box("PistonBlock", 0.618, 0.64, -0.01, 0.01, BORE - 0.034, BORE - 0.008, m['dark']); bevel(blk, 0.0012)
    # top rail with teeth
    rail = box("Rail", -0.12, 0.55, -0.0105, 0.0105, 0.079, 0.086, m['dark']); bevel(rail, 0.0008)
    teeth = []
    for i in range(60):
        x = -0.115 + 0.011*i
        if 0.0 < x < 0.08: continue  # optic sits here
        teeth.append(box(f"Tooth{i}", x, x + 0.0055, -0.0115, 0.0115, 0.086, 0.0905, m['dark']))
    for t in teeth: bevel(t, 0.0006, 1)
    # reflex optic: low base, angled hood, red lens and dot
    ob = extrude("OpticBase", [(-0.002, 0.086), (0.078, 0.086), (0.07, 0.096), (0.004, 0.096)], -0.016, 0.016, m['metal']); bevel(ob, 0.0012)
    hood = extrude("OpticHood", [(0.028, 0.094), (0.078, 0.094), (0.07, 0.138), (0.04, 0.138)], -0.021, 0.021, m['metal'])
    cut(hood, [box("c_win", 0.0, 0.1, -0.016, 0.016, 0.1, 0.132, m['cut'])]); bevel(hood, 0.0015)
    lens = box("Lens", 0.055, 0.057, -0.016, 0.016, 0.1, 0.132, m['lens']); lens.rotation_euler.y = 0.12
    d = prim("ico_sphere", m['dot'], subdivisions=1, radius=0.0012); place(d, (0.054, 0, 0.115))
    # stock: buffer tube + skeletonised stock with cheek riser and rubber pad
    tb = cyl("BufferTube", m['dark'], 0.0145, -0.31, -0.13, z=0.05, verts=12); bake(tb); smooth(tb)
    st = extrude("Stock", [(-0.215, 0.078), (-0.415, 0.084), (-0.43, 0.074), (-0.43, -0.062), (-0.405, -0.07),
                          (-0.36, -0.055), (-0.25, 0.012), (-0.215, 0.03)], -0.017, 0.017, m['poly'])
    cut(st, [extrude("c_hole", [(-0.3, 0.02), (-0.385, -0.035), (-0.395, 0.06), (-0.31, 0.062)], -0.03, 0.03, m['cut']),
             box("c_slot1", -0.405, -0.27, -0.03, -0.0155, 0.068, 0.072, m['cut'])])
    bevel(st, 0.003, 3)
    pad = extrude("ButtPad", [(-0.43, 0.08), (-0.446, 0.082), (-0.448, -0.066), (-0.43, -0.065)], -0.018, 0.018, m['rubber']); bevel(pad, 0.003, 3)
    # raised armour plates on the receiver side
    pa = extrude("ArmorPlateRear", [(-0.125, 0.031), (-0.012, 0.031), (-0.004, 0.05), (-0.014, 0.075), (-0.125, 0.075)], -W - 0.0035, -W + 0.001, m['dark'])
    pcs = [box("c_pa", -0.11, -0.03, -W - 0.01, -W - 0.0025, 0.058, 0.06, m['cut'])]
    for i in range(5):  # raked vent slits with a glow behind
        x = -0.1 + 0.012*i
        pcs.append(extrude(f"c_slit{i}", [(x, 0.036), (x + 0.004, 0.036), (x + 0.011, 0.054), (x + 0.007, 0.054)], -W - 0.01, -W - 0.0012, m['cut']))
    cut(pa, pcs); bevel(pa, 0.0012)
    box("SlitGlow", -0.102, -0.035, -W - 0.0013, -W + 0.0004, 0.037, 0.053, m['glowdim'])
    pb = extrude("ArmorPlateFront", [(0.092, 0.03), (0.2, 0.03), (0.212, 0.045), (0.2, 0.062), (0.1, 0.062)], -W - 0.003, -W + 0.001, m['dark']); bevel(pb, 0.0012)
    pc = extrude("ArmorPlateLower", [(0.0, -0.004), (0.03, -0.004), (0.035, 0.019), (-0.06, 0.019), (-0.05, 0.004)], -0.0235, -0.019, m['dark']); bevel(pc, 0.001)
    # exposed hose from the receiver into the handguard, brass fittings
    tube("Hose", [Vector((0.15, -0.027, 0.012)), Vector((0.185, -0.031, 0.004)), Vector((0.225, -0.031, 0.008)), Vector((0.255, -0.028, 0.02))],
         [0.0042]*4, m['rubber'], 8)
    for x, y, z in ((0.15, -0.026, 0.012), (0.255, -0.0275, 0.02)):
        f = cyl(f"Fitting{x}", m['brass'], 0.0058, x - 0.006, x + 0.006, y=y, z=z, verts=8); bake(f)
    # side screws and a brass serial plate
    for x, z in ((-0.115, 0.05), (0.2, 0.05), (-0.085, 0.01), (0.12, 0.01), (0.25, 0.07), (0.52, 0.07)):
        screw(m, x, -W - 0.001 if x < 0.205 else -0.0255, z)
    plate = box("SerialPlate", -0.07, -0.03, -W - 0.0008, -W + 0.001, 0.036, 0.046, m['brass']); bevel(plate, 0.0005, 1)

    details(m, W)
    # moving parts
    P['bolt'] = bolt(m)
    P['handle'] = charging_handle(m)
    P['mag'] = magazine(m, "Magazine")
    return P

def details(m, W):
    from crops import tube
    def rot_about(o, pivot, ang, axis='Y'):
        o.matrix_basis = Matrix.Translation(pivot) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-Vector(pivot)); bake(o)
    # glowing core sleeve + copper induction coil around the barrel, seen through the handguard vents
    sl = cyl("CoreSleeve", m['glowdim'], 0.0125, 0.215, 0.565, verts=12); bake(sl)
    pts, rad = [], 0.0158
    n = int((0.555 - 0.225)/0.0075*8)
    for i in range(n + 1):
        a = TAU*i/8; x = 0.225 + 0.0075*i/8
        pts.append(Vector((x, rad*math.cos(a), BORE + rad*math.sin(a))))
    tube("InductionCoil", pts, [0.0019]*len(pts), m['copper'], 5)
    for x in (0.222, 0.558):
        r = cyl(f"CoilCap{x}", m['dark'], 0.0185, x - 0.004, x + 0.004, verts=12); bake(r)
    # ejection-port dust cover, hinged open below the port
    dc = box("DustCover", 0.004, 0.082, -W - 0.0025, -W - 0.001, 0.02, 0.032, m['metal'])
    box("DustCoverRib", 0.01, 0.076, -W - 0.0035, -W - 0.0024, 0.024, 0.0265, m['metal'])
    # fire selector, bolt catch, magazine release
    disc("SelectorHub", m['steel'], 0.005, 0.004, (-0.045, -0.0255, 0.009))
    lev = extrude("SelectorLever", [(-0.047, 0.006), (-0.043, 0.006), (-0.03, 0.022), (-0.025, 0.021), (-0.026, 0.026), (-0.034, 0.026)], -0.028, -0.0255, m['dark'])
    bevel(lev, 0.0007, 1)
    cat = extrude("BoltCatch", [(0.022, -0.004), (0.032, -0.004), (0.034, 0.014), (0.026, 0.016)], -0.0245, -0.021, m['steel']); bevel(cat, 0.0006, 1)
    disc("MagRelease", m['brass'], 0.0045, 0.004, (0.126, -0.0225, -0.005))
    # energy cell slung under the handguard: glass tube, glowing core, cage rods, brass caps, clamps
    cz, cx0, cx1 = 0.0, 0.27, 0.43
    g = cyl("CellGlass", m['glass'], 0.0085, cx0, cx1, z=cz, verts=14); bake(g); smooth(g)
    c = cyl("CellCore", m['glow'], 0.0038, cx0, cx1, z=cz, verts=8); bake(c)
    for k in range(4):
        a = TAU*k/4 + TAU/8
        rd = cyl(f"CellRod{k}", m['dark'], 0.0017, cx0 - 0.004, cx1 + 0.004, y=0.0105*math.cos(a), z=cz + 0.0105*math.sin(a), verts=6); bake(rd)
    for i, x in enumerate((cx0 - 0.012, cx1)):
        cap = cyl(f"CellCap{i}", m['brass'], 0.0118, x, x + 0.012, z=cz, verts=12); bake(cap); bevel(cap, 0.0008, 1)
        ring = cyl(f"CellCapRing{i}", m['dark'], 0.0125, x + 0.004, x + 0.007, z=cz, verts=12); bake(ring)
    for i, x in enumerate((0.3, 0.4)):
        cl = extrude(f"CellClamp{i}", [(x, 0.006), (x + 0.012, 0.006), (x + 0.012, 0.02), (x, 0.02)], -0.006, 0.006, m['metal']); bevel(cl, 0.0008)
        bnd = cyl(f"CellBand{i}", m['metal'], 0.0098, x, x + 0.012, z=cz, verts=14); bake(bnd)
    tube("CellCable", [Vector((cx0 - 0.012, -0.004, cz - 0.002)), Vector((0.225, -0.012, -0.012)), Vector((0.165, -0.016, -0.014)), Vector((0.134, -0.017, -0.008))],
         [0.0028]*4, m['rubber'], 6)
    # bottom rail with QD sling socket near the muzzle end
    br = box("BottomRail", 0.455, 0.555, -0.009, 0.009, 0.012, 0.024, m['dark']); bevel(br, 0.0007, 1)
    for i in range(8):
        x = 0.46 + 0.012*i; t = box(f"BRTooth{i}", x, x + 0.006, -0.01, 0.01, 0.008, 0.0125, m['dark']); bevel(t, 0.0005, 1)
    disc("QDSocket", m['steel'], 0.006, 0.006, (0.53, -0.025, 0.026), verts=10)
    # muzzle: bands and crown teeth
    for x in (0.643, 0.709):
        b = cyl(f"MuzzleBand{x}", m['steel'], 0.0198, x, x + 0.004, verts=8); bake(b)
    for k in range(6):
        a = TAU*k/6
        t = box(f"Crown{k}", 0.715, 0.722, -0.003, 0.003, -0.0035, 0.0035, m['dark'])
        t.location = (0, 0.0145*math.cos(a), BORE + 0.0145*math.sin(a)); t.rotation_euler.x = a
        bake(t)
    # optic turrets and battery cap
    disc("OpticWindage", m['dark'], 0.0068, 0.008, (0.055, -0.0245, 0.112), verts=14)
    disc("OpticWindageCap", m['steel'], 0.0052, 0.002, (0.055, -0.0292, 0.112), verts=14)
    disc("OpticElevation", m['dark'], 0.0062, 0.007, (0.053, 0, 0.1415), axis='Z', verts=14)
    em = cyl("OpticEmitter", m['dark'], 0.0045, 0.012, 0.03, z=0.101, verts=10); bake(em)
    # stock: cheek riser, adjustment latch, ribbed butt pad, sling loop
    ck = extrude("CheekRiser", [(-0.245, 0.08), (-0.395, 0.085), (-0.4, 0.093), (-0.255, 0.089)], -0.0135, 0.0135, m['rubber']); bevel(ck, 0.002, 2)
    la = extrude("StockLatch", [(-0.2, 0.034), (-0.165, 0.034), (-0.162, 0.028), (-0.19, 0.024), (-0.2, 0.028)], -0.008, 0.008, m['steel']); bevel(la, 0.0007, 1)
    tube("SlingLoop", [Vector((-0.405, -0.004, -0.062 + 0.0)), Vector((-0.41, -0.004, -0.079)), Vector((-0.425, -0.004, -0.083)), Vector((-0.43, -0.004, -0.07))],
         [0.0024]*4, m['steel'], 6)
    # grip base cap with screw, trigger-guard rear bolt
    gp = extrude("GripCap", [(-0.0975, -0.123), (-0.06, -0.123), (-0.062, -0.131), (-0.096, -0.131)], -0.0165, 0.0165, m['metal']); bevel(gp, 0.0009)
    # extra screws: handguard row, lower receiver, rails
    for x in (0.29, 0.37, 0.45):
        screw(m, x, -0.0255, 0.021, r=0.0026)
    for x, z in ((-0.06, -0.001), (0.1, -0.02), (0.13, 0.016)):
        screw(m, x, -0.0215, z, r=0.0026)
    # receiver status light
    box("StatusLight", -0.124, -0.118, -W - 0.0045, -W - 0.0025, 0.066, 0.071, m['glow'])

def bolt(m):
    b = box("BoltCarrier", -0.02, 0.085, -0.0175, 0.0175, 0.034, 0.06, m['steel'])
    cut(b, [box(f"c_bg{i}", 0.01 + 0.014*i, 0.016 + 0.014*i, -0.03, -0.016, 0.038, 0.056, m['cut']) for i in range(4)])
    bevel(b, 0.001)
    lug = cyl("BoltHead", m['steel'], 0.006, 0.085, 0.1, z=0.047, verts=10); bake(lug)
    return [b, lug]

def charging_handle(m):
    stem = box("HandleStem", 0.17, 0.185, -0.03, -0.014, 0.066, 0.072, m['dark'])
    knob = extrude("HandleKnob", [(0.162, 0.062), (0.19, 0.062), (0.196, 0.072), (0.188, 0.08), (0.166, 0.078)], -0.046, -0.028, m['metal'])
    bevel(knob, 0.002, 2)
    grip = box("HandleGrip", 0.164, 0.192, -0.0465, -0.044, 0.064, 0.077, m['glow'])
    return [stem, knob, grip]

def magazine(m, name):
    """Slightly curved box magazine with ribs, a witness window showing brass rounds and a top round on the feed lips."""
    pts = [(0.0, 0.0), (0.075, 0.0), (0.079, -0.07), (0.088, -0.15), (0.094, -0.19), (0.016, -0.2), (0.008, -0.12), (0.002, -0.06)]
    mg = extrude(name, pts, -0.0135, 0.0135, m['dark'])
    cs = [box(f"c_rib{i}", 0.0, 0.12, -0.03, -0.012, -0.178 + 0.006*i, -0.175 + 0.006*i, m['cut']) for i in range(2)]
    cs.append(box("c_window", 0.032, 0.05, -0.03, -0.009, -0.125, -0.035, m['cut']))
    cut(mg, cs); bevel(mg, 0.0015)
    base = extrude(name + "Base", [(0.012, -0.196), (0.1, -0.186), (0.103, -0.206), (0.012, -0.214)], -0.016, 0.016, m['metal']); bevel(base, 0.002)
    parts = [mg, base]
    for i in range(10):  # stacked rounds visible through the window
        r = cyl(f"{name}Round{i}", m['brass'], 0.0046, 0.028, 0.054, y=-0.008 + 0.003*(i % 2), z=-0.04 - 0.0088*i, verts=8); bake(r); smooth(r); parts.append(r)
    top = cyl(f"{name}TopRound", m['brass'], 0.0048, 0.012, 0.062, z=0.004, verts=10); bake(top)
    tip = prim("cone", m['copper'], smooth=True, vertices=10, radius1=0.0048, radius2=0.0005, depth=0.016); place(tip, (0.07, 0, 0.004), (0, math.pi/2, 0)); bake(tip)
    glow = box(name + "Counter", 0.054, 0.062, -0.0142, -0.012, -0.03, -0.012, m['glow'])
    parts += [top, tip, glow]
    for o in parts: o.location += Vector((0.04, 0, 0.012)); bake(o)
    return parts


# ---------- staging / rendering ----------
def set_pose(P, mag_drop=0.0, mag_tilt=0.0, handle_back=0.0, mag_in=True):
    for o in P['mag']:
        o.matrix_basis = (Matrix.Translation((0.03*mag_tilt, 0, -mag_drop)) @ Matrix.Translation((0.08, 0, 0.012)) @
                          Matrix.Rotation(-mag_tilt*0.5, 4, 'Y') @ Matrix.Translation((-0.08, 0, -0.012)))
        o.hide_render = not mag_in
    for o in P['handle'] + P['bolt']: o.matrix_basis = Matrix.Translation((-handle_back, 0, 0))

def studio(dark=True):
    sc = bpy.context.scene
    wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.06, 0.065, 0.075, 1)
    wd.node_tree.nodes["Background"].inputs[1].default_value = 0.15
    def area(name, loc, rot, size, energy, col=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = energy; d.color = col
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    area("Key", (0.3, -1.2, 1.4), (math.radians(45), 0, 0), 1.2, 110)
    area("Top", (0.15, 0, 1.6), (0, 0, 0), 2.5, 30)
    area("Rim", (-0.6, 1.2, 0.6), (math.radians(-70), 0, math.radians(200)), 1.0, 320, (1.0, 0.8, 0.65))
    area("Rim2", (1.2, 0.9, 0.3), (math.radians(-80), 0, math.radians(130)), 0.6, 160, (0.75, 0.85, 1.0))
    area("Low", (0.2, -1.0, -0.8), (math.radians(130), 0, 0), 1.2, 18, (0.8, 0.85, 1.0))
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 96
    sc.view_settings.view_transform = 'AgX'; sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'

def shoot(path, loc, target, lens=50, ortho=None, res=(1600, 900)):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
    cam.location = loc; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.lens = lens
    cd.clip_start = 0.01; sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)

if __name__ == "__main__":
    out = os.path.join(sys.argv[-1], "Rifle"); pv = os.path.join(out, "Previews"); os.makedirs(pv, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = wmats(); P = rifle(m)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    print("TRIS", tris)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "SM_Weapon_Rifle_Draft.blend"))
    studio()
    only = sys.argv[-2] if len(sys.argv) > 2 and sys.argv[-2] in ("side", "hero", "reload", "all") else "all"
    if only in ("side", "all"):
        set_pose(P); shoot(os.path.join(pv, "1_side.png"), (0.14, -3.0, 0.0), (0.14, 0, 0.0), ortho=1.28, res=(1800, 760))
    if only in ("hero", "all"):
        set_pose(P); shoot(os.path.join(pv, "2_hero.png"), (0.9, -1.02, 0.36), (0.2, 0, -0.005), lens=40, res=(1600, 1000))
    if only in ("reload", "all"):
        cam = ((-0.32, -0.62, 0.1), (0.07, 0, -0.04))
        charge = ((0.02, -0.55, 0.16), (0.12, 0, 0.0))
        for k, pose in enumerate((dict(), dict(mag_drop=0.16, mag_tilt=0.6), dict(mag_drop=0.045, mag_tilt=0.1), dict(handle_back=0.1))):
            c = charge if 'handle_back' in pose else cam
            set_pose(P, **pose); bpy.context.view_layer.update()
            shoot(os.path.join(pv, f"3_reload{k}.png"), c[0], c[1], lens=45, res=(900, 700))
    with open(os.path.join(out, "report.txt"), "w") as f: f.write(f"triangles {tris}\n")
