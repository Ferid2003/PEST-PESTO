"""Pest & Pesto — first-person (in hand) animation previews for the Combat weapons.

Loads <Weapon>/<Weapon>.blend (one object per moving part), adds placeholder arms (gloved hands with
finger FK, sleeves) and plays a weapon's animation spec from <Weapon>/Source/<weapon>_fp.py.

Run:  python kit_fp.py <Weapon> <anim|all|poses> [percent] [samples] [frames_dir]
      frames -> <frames_dir>/<Weapon>/<anim>/f_####.png   (default frames_dir: ./fp_frames)

Spaces
  model space : the weapon scripts' cm, muzzle toward -X  (helper gp(x, y, z) converts a model point)
  gun space   : metres, muzzle toward +X, Z up, +Y = the weapon's left side, the side the player sees
  world       : camera at the origin looking down +X; the gun sits at BASE (lower right)

Animation spec (dict returned by each entry of ANIMS in the weapon's _fp.py):
  n      : last frame (30 fps)
  gun    : [(f, (x,y,z), (rx,ry,rz) [, cut])]            gun offset/rotation (deg, XYZ) about GRIP
  parts  : {part: dict(pivot=Vector, parent=None|part, keys=[(f,(dx,dy,dz),(rx,ry,rz)[,cut])] or fn=f(t)->((d),(r)),
                       show=[(f0,f1),...])}
  props  : {name: dict(build=fn()->object, space='gun'|part|prop, keys=[...], pivot=Vector, show=[(f0,f1)])}
  L / R  : [(f, space, pose, curl, thumb [, index_curl])]   wrist poses; space = 'gun', 'cam', a part or a prop
"""
import bpy, bmesh, math, os, sys
from pathlib import Path
from mathutils import Vector, Matrix, Euler, Quaternion

COMBAT = Path(__file__).resolve().parents[1]
D = math.radians; TAU = math.tau
MIRROR = Matrix.Diagonal((1, -1, 1, 1))
TO_GUN = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(1, 4)       # model (m, muzzle -X) -> gun (muzzle +X)


def gp(x, y, z):
    """Model-space cm -> gun-space metres."""
    return Vector((-x/100, -y/100, z/100))

def pose(loc, rot):
    return Matrix.Translation(Vector(loc)) @ Euler([D(a) for a in rot], 'XYZ').to_matrix().to_4x4()

def about(p, R):
    return Matrix.Translation(p) @ R.to_4x4() @ Matrix.Translation(-Vector(p))

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c) + (1,)


# ---------------- interpolation ----------------
def pchip(xs, ys, x):
    """Monotone cubic through (xs, ys) with flat ends: smooth, no overshoot, holds still on repeated keys."""
    n = len(xs)
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    h = [xs[i+1] - xs[i] for i in range(n-1)]; d = [(ys[i+1] - ys[i])/h[i] for i in range(n-1)]
    m = [0.0]*n
    for i in range(1, n-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i] + h[i-1], h[i] + 2*h[i-1]; m[i] = (w1 + w2)/(w1/d[i-1] + w2/d[i])
    k = max(i for i in range(n-1) if xs[i] <= x); t = (x - xs[k])/h[k]
    h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
    return h00*ys[k] + h10*h[k]*m[k] + h01*ys[k+1] + h11*h[k]*m[k+1]

def track(keys, t):
    """keys: [(frame, tuple, cut?)]; a key with cut=True starts a new piece (instant jump, e.g. an off-screen swap)."""
    pieces, cur = [], []
    for k in keys:
        if len(k) > 2 and k[2] and cur: pieces.append(cur); cur = []
        cur.append(k)
    pieces.append(cur)
    p = pieces[0]
    for q in pieces:
        if t >= q[0][0]: p = q
    xs = [k[0] for k in p]; dim = len(p[0][1])
    if len(p) == 1: return tuple(p[0][1])
    return tuple(pchip(xs, [k[1][i] for k in p], t) for i in range(dim))

def xform_keys(keys):
    """[(f, d, r, cut?)] -> track keys with a flat 6-tuple."""
    return [(k[0], tuple(k[1]) + tuple(k[2])) + ((k[3],) if len(k) > 3 else ()) for k in keys]

def xmat(v, pivot):
    return Matrix.Translation(Vector(v[:3])) @ about(pivot, Euler([D(a) for a in v[3:6]], 'XYZ').to_matrix())


# ---------------- materials ----------------
def worn(name, hexc, edge_hex, rough, metal, chip=0.5, grain=0.04):
    """Dark finish with worn brighter edges (bevel-normal mask), roughness breakup and a fine grain bump."""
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

def fabric(name, hexc, rough=0.85):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.25
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 900; wv.wave_type = 'BANDS'
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 120
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'
    c = lin(hexc); mx.inputs[6].default_value = c; mx.inputs[7].default_value = tuple(v*0.55 for v in c[:3]) + (1,)
    nt.links.new(nz.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; bp.inputs["Distance"].default_value = 0.0003
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def glow(name, rgb, power):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = power; return m

def amats():
    return dict(glove=worn("M_FP_GloveLeather", "#3B2A21", "#8A6048", 0.5, 0.0, chip=0.5, grain=0.1),
                knuckle=worn("M_FP_KnucklePlate", "#24272B", "#7A8088", 0.35, 0.85),
                sleeve=fabric("M_FP_Sleeve", "#1B1F1C"),
                cuff=fabric("M_FP_Cuff", "#1A1D1B", 0.9),
                buckle=worn("M_FP_Buckle", "#6C4A26", "#C08A48", 0.3, 1.0),
                brass=worn("M_FP_Brass", "#8A6428", "#E0B060", 0.28, 1.0),
                dark=worn("M_FP_Dark", "#141518", "#50545C", 0.4, 0.8))


# ---------------- small mesh builders (props) ----------------
def mesh_obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if isinstance(mat, (list, tuple)):
        for mm in mat: me.materials.append(mm)
    else: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    return o

def cyl(bm, p, axis, r, h, n=14, mat=0):
    """Closed cylinder into bm, centred at p, along axis."""
    w = Vector(axis).normalized(); u = (Vector((0, 1, 0)) if abs(w.y) < .8 else Vector((1, 0, 0)))
    u = (u - w*u.dot(w)).normalized(); v = w.cross(u)
    rings = [[bm.verts.new(Vector(p) + w*s*h/2 + (u*math.cos(TAU*i/n) + v*math.sin(TAU*i/n))*r) for i in range(n)] for s in (-1, 1)]
    fs = [bm.faces.new((rings[0][i], rings[0][(i+1) % n], rings[1][(i+1) % n], rings[1][i])) for i in range(n)]
    fs += [bm.faces.new(rings[1]), bm.faces.new(rings[0][::-1])]
    for f in fs: f.material_index = mat
    return fs

def dup(name, src):
    """Copy of a weapon part object (shares the mesh), e.g. a second magazine."""
    o = bpy.data.objects.new(name, src.data); bpy.context.scene.collection.objects.link(o); return o


# ---------------- arms (each segment its own object, origin at its joint, pointing +X) ----------------
FINGERS = [("Index", 0.027, (0.044, 0.026, 0.021), 0.0096, 4), ("Middle", 0.009, (0.048, 0.029, 0.022), 0.0099, 0),
           ("Ring", -0.009, (0.045, 0.027, 0.021), 0.0094, -3), ("Pinky", -0.026, (0.035, 0.021, 0.018), 0.0083, -8)]
THUMB = ((0.042, 0.032, 0.026), 0.0112)

def seg(name, L, r, mat, r2=None):
    r2 = r2 or r*0.92
    bm = bmesh.new(); n = 10
    prof = [(-r*0.15, r*0.75), (0.0, r), (L*0.5, (r + r2)/2*1.02), (L, r2), (L + r2*0.55, r2*0.75), (L + r2*0.9, r2*0.3)]
    rings = [[bm.verts.new((x, rr*math.cos(TAU*i/n), rr*math.sin(TAU*i/n)*0.92)) for i in range(n)] for x, rr in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat)

def boxo(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.002):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0+x1)/2 + v.co.x*(x1-x0), (y0+y1)/2 + v.co.y*(y1-y0), (z0+z1)/2 + v.co.z*(z1-z0)))
    o = mesh_obj(name, bm, mat, False)
    if bevel:
        bv = o.modifiers.new("b", 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o

def hand(side, m):
    """Right-hand geometry in its local frame: wrist at origin, fingers +X, palm faces -Z, thumb toward +Y."""
    parts = {}
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co; v.co = Vector(((x + 0.5)*0.094, y*0.082*(1 - 0.12*(0.5 - x)), z*0.03 + (0.002 if z > 0 else 0)))
    palm = mesh_obj(side + "Palm", bm, m['glove'])
    bv = palm.modifiers.new("b", 'BEVEL'); bv.width = 0.011; bv.segments = 4
    palm.modifiers.new("s", 'SUBSURF').levels = 1
    parts["Palm"] = palm
    parts["KnucklePlate"] = boxo(side + "KnucklePlate", 0.062, 0.088, -0.034, 0.034, 0.012, 0.02, m['knuckle'])
    cf = seg(side + "GloveCuff", 0.022, 0.034, m['glove'], 0.035); cf.data.transform(Matrix.Translation((-0.018, 0, 0))); parts["GloveCuff"] = cf
    parts["WristBuckle"] = boxo(side + "WristBuckle", -0.014, -0.004, -0.009, 0.009, 0.031, 0.037, m['buckle'], 0)
    for name, y, Ls, r, sp in FINGERS:
        for j, L in enumerate(Ls): parts[f"{name}{j}"] = seg(f"{side}{name}{j}", L, r*(1 - 0.07*j), m['glove'])
    for j, L in enumerate(THUMB[0]): parts[f"Thumb{j}"] = seg(f"{side}Thumb{j}", L, THUMB[1]*(1 - 0.08*j), m['glove'])
    parts["Forearm"] = forearm(side, m)
    return parts

def forearm(side, m, L=0.52):
    bm = bmesh.new(); n = 14
    prof = [(-0.012, 0.036), (-0.02, 0.039), (-0.04, 0.040), (-0.05, 0.038), (-0.06, 0.038), (-0.15, 0.041), (-0.3, 0.047), (-L, 0.052), (-L - 0.05, 0.054)]
    rings = [[bm.verts.new((x, rr*math.cos(TAU*i/n), rr*math.sin(TAU*i/n)*0.9)) for i in range(n)] for x, rr in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(rings[0][::-1])
    o = mesh_obj(side + "Forearm", bm, [m['sleeve'], m['cuff']])
    for p in o.data.polygons:
        if p.center.x > -0.052: p.material_index = 1
    return o

def hand_fk(H, curl, thumb, idx=None, spread=0.0, left=False):
    idx = curl if idx is None else idx
    out = {k: Matrix.Identity(4) for k in ("Palm", "KnucklePlate", "GloveCuff", "WristBuckle")}
    for name, y, Ls, r, sp in FINGERS:
        c = idx if name == "Index" else curl
        M = Matrix.Translation((0.09 - (0.006 if name == "Pinky" else 0), y, 0.002)) @ Matrix.Rotation(D(sp*(1 + spread)), 4, 'Z')
        angs = (D(8 + 78*c), D(6 + 96*c), D(4 + 62*c))
        for j, L in enumerate(Ls):
            M = M @ Matrix.Rotation(angs[j], 4, 'Y'); out[f"{name}{j}"] = M.copy(); M = M @ Matrix.Translation((L, 0, 0))
    M = Matrix.Translation((0.022, 0.034, -0.012)) @ Matrix.Rotation(D(48), 4, 'Z') @ Matrix.Rotation(D(-35), 4, 'X') @ Matrix.Rotation(D(12), 4, 'Y')
    tang = ((D(-22*thumb), D(10 + 20*thumb)), (D(-8*thumb), D(12 + 45*thumb)), (D(0), D(8 + 45*thumb)))
    for j, L in enumerate(THUMB[0]):
        M = M @ Matrix.Rotation(tang[j][0], 4, 'Z') @ Matrix.Rotation(tang[j][1], 4, 'Y'); out[f"Thumb{j}"] = M.copy(); M = M @ Matrix.Translation((L, 0, 0))
    if left: out = {k: MIRROR @ v @ MIRROR for k, v in out.items()}
    return {k: H @ v for k, v in out.items()}

def arm_fk(H, body_dir, a=0.8):
    """Forearm matrix: origin at the wrist, -X toward an elbow behind it (blend of hand axis and body direction)."""
    w = H.translation; hx = H.col[0].xyz.normalized()
    d = (-hx*a + Vector(body_dir).normalized()*(1 - a)).normalized()
    x = -d; z = H.col[2].xyz; z = (z - x*z.dot(x)).normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4(); R.translation = w
    return R


# ---------------- scene ----------------
def load(weapon):
    bpy.ops.wm.open_mainfile(filepath=str(COMBAT/weapon/f"{weapon}.blend"))
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    gun = {}
    for o in sc.objects:
        o.data.transform(TO_GUN); o.data.update(); o.matrix_world = Matrix.Identity(4); gun[o.name] = o
    return sc, gun

def lights(sc, accent=(1.0, 0.55, 0.4)):
    wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.012, 0.014, 0.019, 1); bg.inputs[1].default_value = 1.0
    def area(name, loc, tgt, size, energy, col=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = energy; d.color = col
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area("Key", (0.3, 0.3, 0.75), (0.35, -0.1, -0.1), 0.9, 75, (1.0, 0.93, 0.85))
    area("Rim", (0.95, -0.7, 0.3), (0.25, -0.1, -0.1), 0.6, 45, tuple(.55 + .45*c for c in accent))
    area("Top", (0.6, 0.05, 0.6), (0.5, -0.12, -0.1), 0.5, 30, (0.85, 0.9, 1.0))
    area("Fill", (0.2, 0.9, -0.5), (0.4, -0.1, -0.1), 1.0, 6, (0.6, 0.7, 1.0))
    # a dim backdrop so the silhouette reads against something
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0)
    wall = mesh_obj("Backdrop", bm, glow("M_Backdrop", (0.035, 0.04, 0.05), 1.0), False)
    wall.location = (3.2, 0, 0); wall.rotation_euler = (0, D(90), 0)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

def camera(sc, lens=24):
    cd = bpy.data.cameras.new("FPCam"); cam = bpy.data.objects.new("FPCam", cd); sc.collection.objects.link(cam)
    cam.rotation_euler = Vector((1, 0, 0)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.clip_start = 0.01
    sc.camera = cam; return cam


# ---------------- evaluation ----------------
def lerp_pose(keys, t, ctx):
    """keys: [(frame, space, wrist_pose, curl, thumb [, idx])] — space-switching blend in gun space."""
    xs = [k[0] for k in keys]
    Ms = [ctx[k[1]] @ k[2] for k in keys]
    if len(keys) == 1:
        k = keys[0]; return Ms[0], k[3], k[4], (k[5] if len(k) > 5 else None)
    loc = tuple(pchip(xs, [M.translation[i] for M in Ms], t) for i in range(3))
    qs = [M.to_quaternion() for M in Ms]
    for i in range(1, len(qs)):
        if qs[i].dot(qs[i-1]) < 0: qs[i].negate()
    q = Quaternion(tuple(pchip(xs, [qq[i] for qq in qs], t) for i in range(4))).normalized()
    curl = pchip(xs, [k[3] for k in keys], t); th = pchip(xs, [k[4] for k in keys], t)
    idx = pchip(xs, [(k[5] if len(k) > 5 else k[3]) for k in keys], t)
    M = q.to_matrix().to_4x4(); M.translation = loc
    return M, curl, th, idx

def shown(spec, t):
    w = spec.get('show')
    return True if w is None else any(a <= t <= b for a, b in w)

def evaluate(S, A, t):
    """World matrices for the gun parts, props and both wrists at frame t."""
    gv = track(xform_keys(A['gun']), t)
    sway = Vector((0, 0.0018*math.sin(t/30*TAU*0.45), 0.0014*math.sin(t/30*TAU*0.9 + 1)))
    G = S['BASE'] @ Matrix.Translation(sway) @ xmat(gv, S['GRIP'])
    ctx = {'gun': Matrix.Identity(4), 'cam': G.inverted()}
    for name, p in A.get('parts', {}).items():
        sc = 1.0
        if 'fn' in p:
            r = p['fn'](t); v = tuple(r[0]) + tuple(r[1]); sc = r[2] if len(r) > 2 else 1.0
        else:
            v = track(xform_keys(p['keys']), t)
        M = xmat(v, p.get('pivot', Vector()))
        if sc != 1.0: M = M @ about(p.get('pivot', Vector()), Matrix.Diagonal((sc, sc, sc)))
        ctx[name] = ctx[p.get('parent', 'gun') or 'gun'] @ M
    for name, p in A.get('props', {}).items():
        v = track(xform_keys(p['keys']), t) if 'keys' in p else (0,)*6
        ctx[name] = ctx[p.get('space', 'gun')] @ xmat(v, p.get('pivot', Vector()))
    Lw = lerp_pose(A['L'], t, ctx) if A.get('L') else None
    Rw = lerp_pose(A['R'], t, ctx) if A.get('R') else (S['R_GRIP'], *S['R_CURL'])
    return G, ctx, Lw, Rw

def apply(S, A, scene_objs, t):
    gun, props, arms = scene_objs
    G, ctx, Lw, Rw = evaluate(S, A, t)
    if 'fx' in A: A['fx'](t)
    for name, o in gun.items():
        o.matrix_world = G @ ctx.get(name, Matrix.Identity(4))
        spec = A.get('parts', {}).get(name, {})
        o.hide_render = not shown(spec, t)
    for name, o in props.items():
        spec = A.get('props', {}).get(name)
        if spec is None: o.hide_render = True; continue
        o.matrix_world = G @ ctx[name]; o.hide_render = not shown(spec, t)
    for side, W, body, a in (("R", Rw, S.get('R_BODY', (-0.5, -0.45, -0.75)), S.get('R_A', 0.45)), ("L", Lw, S.get('L_BODY', (-0.3, 0.55, -0.8)), S.get('L_A', 0.25))):
        if W is None:
            for o in arms[side].values(): o.hide_render = True
            continue
        Mw, curl, th, idx = W; Hw = G @ Mw
        for k, M in hand_fk(Hw, curl, th, idx, left=(side == "L")).items():
            arms[side][k].matrix_world = M; arms[side][k].hide_render = False
        arms[side]["Forearm"].matrix_world = arm_fk(Hw, body, a); arms[side]["Forearm"].hide_render = False


def run(weapon, which, pct=50, samples=12, frames_dir="fp_frames", res=(1280, 720)):
    sc, gun = load(weapon)
    am = amats()
    S = dict(gp=gp, pose=pose, track=track, pchip=pchip, Vector=Vector, Matrix=Matrix, D=D, math=math, bmesh=bmesh, bpy=bpy,
             cyl=cyl, mesh_obj=mesh_obj, dup=dup, glow=glow, amats=am, gun=gun)
    src = COMBAT/weapon/"Source"/f"{weapon.lower()}_fp.py"
    exec(compile(open(src).read(), str(src), "exec"), S)
    props = S.get('PROPS', {})
    arms = {"R": hand("R", am), "L": hand("L", am)}
    lights(sc, S.get('ACCENT', (1.0, 0.55, 0.4))); camera(sc, S.get('LENS', 20))
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = pct
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    objs = (gun, props, arms)
    if os.environ.get('SIDECAM'):                                   # debug: look at the rig from the left side
        cam = sc.camera; side = 1 if os.environ['SIDECAM'] == 'L' else -1
        cam.location = (0.35, 1.1*side, 0.0); cam.data.lens = 30
        cam.rotation_euler = (Vector((0.3, -0.12, -0.12)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    out = Path(frames_dir)/weapon
    if which == "poses":
        d = out/"poses"; d.mkdir(parents=True, exist_ok=True)
        for an, frs in S['POSES'].items():
            A = S['ANIMS'][an]()
            for f in frs:
                apply(S, A, objs, f); bpy.context.view_layer.update()
                sc.render.filepath = str(d/f"{an}_{f:03d}.png"); bpy.ops.render.render(write_still=True)
        return
    for an in (S['ANIMS'] if which == "all" else [which]):
        A = S['ANIMS'][an](); d = out/an; d.mkdir(parents=True, exist_ok=True)
        for f in range(A['n'] + 1):
            if os.environ.get('RESUME') and (d/f"f_{f:04d}.png").exists(): continue   # pick up after an interruption
            apply(S, A, objs, f); bpy.context.view_layer.update()
            sc.render.filepath = str(d/f"f_{f:04d}.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    run(a[0], a[1] if len(a) > 1 else "all", int(a[2]) if len(a) > 2 else 50, int(a[3]) if len(a) > 3 else 12,
        a[4] if len(a) > 4 else "fp_frames")
