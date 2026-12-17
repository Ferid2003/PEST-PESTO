"""Pest & Pesto - night arena enemies: the parasite brood.
Run: python Art/Blender/Combat/Enemies/Source/enemies.py [gnawling|husk|sporemaw|tyrant ...]
     (no argument builds all four, then renders previews and the line-up)

Original designs. Every enemy is a supernatural parasite: dark chitin over raw flesh, bone and teeth, with a
sickly green ichor glow in sacs, eyes and wounds (the weak points read as glow). They face +X (Unreal forward),
Z up, metres, pivot at the bottom centre. Static meshes in a neutral stance, ready to be rigged (see README).
Materials: M_Parasite_Chitin, _Flesh, _Sinew, _Bone, _Teeth, _Maw (dark mouth interior), _Ichor (emissive).
"""
import bpy, bmesh, math, random, sys, os, json
from pathlib import Path
from mathutils import Vector as V, Matrix, Euler
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE.parents[2]/"Scripts"))
from build_assets import M, MATS, prim, place, new_obj, lin, TAU
from animals import blob, tube, to_mesh

R = random.Random(7)


# ---------------------------------------------------------------- materials
def mats():
    MATS.clear()
    ichor = M("M_Parasite_Ichor", "#2E4A12", 0.35, sss=0.0)
    b = ichor.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = lin("#9BFF3A"); b.inputs["Emission Strength"].default_value = 4.0
    eye = M("M_Parasite_Eye", "#3A4A10", 0.1)
    b = eye.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = lin("#E8FF6A"); b.inputs["Emission Strength"].default_value = 14.0
    sack = M("M_Parasite_SporeSack", "#2C3E14", 0.3, sss=0.15)
    b = sack.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = lin("#6CC425"); b.inputs["Emission Strength"].default_value = 0.55
    return dict(
        sack=sack,
        chitin=M("M_Parasite_Chitin", "#251A1E", 0.38, metal=0.1),
        chitin2=M("M_Parasite_ChitinRidge", "#3A2A2C", 0.4, metal=0.1),
        flesh=M("M_Parasite_Flesh", "#4C1618", 0.5, sss=0.06),
        sinew=M("M_Parasite_Sinew", "#6A2724", 0.45, sss=0.06),
        bone=M("M_Parasite_Bone", "#8A7A62", 0.55),
        teeth=M("M_Parasite_Teeth", "#CDBF9E", 0.3),
        maw=M("M_Parasite_Maw", "#160608", 0.6),
        ichor=ichor, eye=eye,
    )


# ---------------------------------------------------------------- helpers
def cr(pts, n=5):
    """Catmull-Rom smoothing: n samples per span through pts."""
    P = [V(p) for p in pts]; P = [P[0]*2 - P[1]] + P + [P[-1]*2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        for k in range(n):
            t = k/n; t2, t3 = t*t, t*t*t
            out.append(0.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t2 + (-p0 + 3*p1 - 3*p2 + p3)*t3))
    out.append(P[-2]); return out


def limb(name, pts, radii, mat, sides=10, n=5):
    """Smooth swept tube through control points; radii are per control point (linearly blended)."""
    sm = cr(pts, n); m = len(pts) - 1
    rr = []
    for j in range(len(sm)):
        f = min(j/n, m - 1e-6); i = int(f); t = f - i
        rr.append(radii[i]*(1 - t) + radii[min(i+1, m)]*t)
    return tube(name, [tuple(p) for p in sm], rr, mat, sides=sides)


def spike(mat, base, d, L, r, bend=(0, 0, 0), sides=8):
    d = V(d).normalized(); base = V(base); b = V(bend)
    pts = [base - d*r*0.6, base + d*L*0.45 + b*0.4, base + d*L*0.8 + b*0.85, base + d*L + b]
    return limb("Spike", pts, [r, r*0.62, r*0.28, r*0.04], mat, sides=sides, n=3)


def ell(mat, loc, size, rot=(0, 0, 0), seg=24, rings=14):
    o = prim("uv_sphere", mat, radius=1, segments=seg, ring_count=rings)
    return place(o, loc, rot, size)


def lumpy(o, strength, scale, seed=0, kind='CLOUDS'):
    """Organic lumps: cloud-noise displacement along the normals (seed shifts the noise)."""
    t = bpy.data.textures.new(f"Lump{seed}", kind); t.noise_scale = scale
    d = o.modifiers.new("Lump", 'DISPLACE'); d.texture = t; d.strength = strength; d.mid_level = 0.5
    e = bpy.data.objects.new(f"LumpOff{seed}", None); bpy.context.collection.objects.link(e)
    e.location = (seed*1.37, seed*0.71, seed*0.53); d.texture_coords = 'OBJECT'; d.texture_coords_object = e
    o = to_mesh(o); bpy.data.objects.remove(e)
    for p in o.data.polygons: p.use_smooth = True
    return o


def ell_along(mat, a, b, r, ry=None, seg=20, rings=10):
    """Ellipsoid plate stretched between points a and b (radius r across, ry sideways)."""
    a, b = V(a), V(b); d = b - a
    o = prim("uv_sphere", mat, radius=1, segments=seg, ring_count=rings)
    o.location = (a + b)/2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'X')
    o.scale = (r, ry or r, d.length/2); return o


def blade(mat, root, axis_u, axis_v, L, W, thick, curl=0.35, n=18):
    """Curved scythe blade. axis_u: along the blade, axis_v: towards the spine side (blade curls away from v)."""
    u = V(axis_u).normalized(); v = V(axis_v); v = (v - u*v.dot(u)).normalized(); w = u.cross(v)
    bm = bmesh.new(); rows = []
    for k in range(n + 1):
        t = k/n
        c = V(root) + u*(L*t) - v*(curl*L*t*t)                           # edge line (sharp side)
        wid = W*(math.sin(math.pi*min(t*1.15, 1))**0.7)*(1 - 0.25*t) + 0.01
        sp = c + v*wid                                                    # spine side
        th = thick*(1 - 0.85*t)
        rows.append([bm.verts.new(sp + w*th), bm.verts.new(sp - w*th), bm.verts.new(c)])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], b[0], b[2], a[2])); bm.faces.new((a[2], b[2], b[1], a[1])); bm.faces.new((a[1], b[1], b[0], a[0]))
    bm.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj("Blade", bm, [mat])


def teeth_ring(m, centre, normal, R, n, L, r, inward=0.5, mat=None):
    """Ring of teeth around a mouth opening, pointing into it."""
    c = V(centre); nn = V(normal).normalized()
    a = V((0, 0, 1)) if abs(nn.z) < 0.9 else V((1, 0, 0))
    e1 = nn.cross(a).normalized(); e2 = nn.cross(e1)
    for k in range(n):
        ang = TAU*k/n + R*0.0; rv = e1*math.cos(ang) + e2*math.sin(ang)
        base = c + rv*R
        spike(mat or m["teeth"], base, (-rv*inward + nn*(1 - inward)), L*(0.8 + 0.4*((k*37) % 7)/7), r)


def sym(fn):
    for s in (1, -1): fn(s)


# ---------------------------------------------------------------- 1. Gnawling (swarmer)
def gnawling(m):
    """Dog-sized swarming mite: segmented bloated abdomen with ichor sacs, four hooked mandibles around a
    round leech maw, six needle legs. Fast fodder; the glowing sacs pop on a hit."""
    Z = 0.36
    # abdomen: flesh core + dorsal chitin plates + glowing sacs in the gaps
    seg = [(-0.12, Z + 0.02, 0.17), (-0.30, Z + 0.06, 0.2), (-0.48, Z + 0.07, 0.19), (-0.63, Z + 0.04, 0.14), (-0.74, Z, 0.09)]
    body = blob("Abdomen", [((x, 0, z), r*1.15, None) for x, z, r in seg], m["flesh"], res=0.02)
    lumpy(body, 0.025, 0.08, 1)
    for i, (x, z, r) in enumerate(seg):
        ell(m["chitin"], (x + 0.02, 0, z + r*0.55), (r*0.7, r*1.12, r*0.5), (0, math.radians(-10 - i*4), 0))
        ell(m["chitin2"], (x - r*0.45, 0, z + r*0.6), (r*0.12, r*1.0, r*0.35), (0, math.radians(-10 - i*4), 0), seg=16, rings=8)
        if i < 4:
            for s in (1, -1):
                ell(m["ichor"], (x - 0.09, s*r*0.62, z + 0.02), (0.045, 0.04, 0.05), seg=12, rings=8)
        spike(m["chitin2"], (x, 0, z + r*1.05), (-0.4, 0, 1), 0.07 + 0.02*(i % 2), 0.018)
    # thorax and head
    ell(m["chitin"], (0.05, 0, Z), (0.13, 0.13, 0.11))
    ell(m["chitin2"], (0.05, 0, Z + 0.06), (0.1, 0.1, 0.06))
    head = ell(m["chitin"], (0.22, 0, Z + 0.01), (0.14, 0.15, 0.12))
    ell(m["chitin2"], (0.2, 0, Z + 0.1), (0.1, 0.05, 0.05), (0, math.radians(-20), 0))
    for s in (1, -1): spike(m["chitin2"], (0.16, s*0.09, Z + 0.09), (-0.6, s*0.5, 0.6), 0.12, 0.022, bend=(0, 0, 0.03))
    mouth = (0.33, 0, Z - 0.01)
    ell(m["maw"], mouth, (0.035, 0.075, 0.07), seg=16, rings=10)
    ell(m["sinew"], (0.315, 0, Z - 0.01), (0.03, 0.09, 0.085), seg=20, rings=12)  # lip ring
    teeth_ring(m, mouth, (1, 0, 0), 0.07, 10, 0.05, 0.012, inward=0.7)
    for sy, sz in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:                         # four hooked mandibles
        base = V((0.3, sy*0.07, Z + sz*0.06))
        limb("Mandible", [base, base + V((0.1, sy*0.06, sz*0.03)), base + V((0.2, sy*0.03, sz*0.0)), base + V((0.24, -sy*0.03, -sz*0.03))],
             [0.022, 0.017, 0.01, 0.002], m["bone"], sides=8, n=4)
    for i, (dy, dz) in enumerate([(0.035, 0.085), (-0.035, 0.085), (0.07, 0.06), (-0.07, 0.06), (0.0, 0.1), (0.1, 0.03)]):
        ell(m["eye"], (0.26 - abs(dy)*0.4, dy, Z + dz), (0.014,)*3, seg=10, rings=6)
    ell(m["eye"], (0.24, -0.1, Z + 0.03), (0.012,)*3, seg=10, rings=6)
    # six legs
    def legs(s):
        for x, dx in [(0.12, 0.16), (0.03, 0.02), (-0.07, -0.16)]:
            root = V((x, s*0.1, Z)); knee = V((x + dx*0.5, s*0.3, Z + 0.12)); foot = V((x + dx*1.2, s*0.42, 0.0))
            limb("Leg", [root, root.lerp(knee, 0.5) + V((0, 0, 0.03)), knee, knee.lerp(foot, 0.55) + V((0, s*0.03, 0)), foot], [0.04, 0.045, 0.032, 0.022, 0.005], m["chitin"], sides=10)
            spike(m["chitin2"], knee, (0, s*0.3, 1), 0.06, 0.012)
            ell(m["sinew"], knee, (0.026,)*3, seg=10, rings=6)
    sym(legs)


# ---------------------------------------------------------------- 2. Husk (infested walker)
def husk(m):
    """A tall host hollowed out by the brood: hunched frame under chitin plates, an open ribcage around a glowing
    parasite heart, scythe forearms and a bloom of tendrils bursting from a blister on the back. Melee bruiser;
    the heart is the weak point."""
    def leg(s):
        hip = V((0, s*0.17, 1.0)); knee = V((0.22, s*0.21, 0.62)); ank = V((-0.08, s*0.21, 0.22)); ball = V((0.04, s*0.21, 0.05))
        limb("Thigh", [hip, hip.lerp(knee, 0.5) + V((0.03, 0, 0)), knee], [0.13, 0.12, 0.075], m["flesh"], sides=12)
        limb("Shin", [knee, ank, ball], [0.075, 0.06, 0.05], m["sinew"], sides=10)
        ell_along(m["chitin"], hip.lerp(knee, 0.15) + V((0.05, s*0.03, 0)), hip.lerp(knee, 0.85) + V((0.06, s*0.03, 0)), 0.1, 0.09)
        ell_along(m["chitin"], knee + V((0.05, 0, -0.02)), ank.lerp(knee, 0.15) + V((0.04, 0, 0)), 0.07, 0.075)
        ell(m["chitin2"], knee + V((0.04, 0, 0)), (0.07, 0.08, 0.07))
        for dy in (-0.06, 0, 0.06):
            limb("Toe", [ball, ball + V((0.12, dy*1.4, -0.02)), ball + V((0.2, dy*1.8, -0.05))], [0.035, 0.024, 0.004], m["bone"], sides=8, n=3)
        spike(m["bone"], ank, (-1, 0, 0.2), 0.14, 0.025)
    sym(leg)
    ell(m["chitin"], (0, 0, 1.03), (0.16, 0.24, 0.12))
    torso = blob("Torso", [((-0.04, 0, 1.18), 0.25, (0.8, 1.0, 1.0)), ((-0.08, 0, 1.42), 0.32, (0.85, 1.15, 1.0)),
                           ((0.0, 0, 1.66), 0.3, (0.9, 1.45, 0.8)), ((-0.16, 0, 1.6), 0.22, None)], m["flesh"], res=0.03)
    lumpy(torso, 0.035, 0.12, 2)
    for i, (z, w) in enumerate(((1.2, 0.2), (1.36, 0.25), (1.52, 0.28), (1.68, 0.3))):     # back plates
        ell(m["chitin"], (-0.2 - 0.02*i, 0, z), (0.09, w, 0.11), (0, math.radians(15), 0), seg=20, rings=10)
        spike(m["chitin2"], (-0.27, 0, z + 0.04), (-1, 0, 0.6), 0.1 + 0.03*i, 0.025)
    heart = V((0.17, 0, 1.42))
    ell(m["maw"], heart + V((-0.02, 0, 0)), (0.12, 0.15, 0.2))
    ell(m["ichor"], heart, (0.1, 0.1, 0.12), seg=18, rings=12)
    for k in range(8):
        a = TAU*k/8; d = V((0.0, math.cos(a), math.sin(a)))
        limb("Vein", [heart + d*0.08, heart + d*0.15 + V((0.03, 0, 0)), heart + d*0.21 + V((0.0, 0, 0))], [0.016, 0.012, 0.004], m["sinew"], sides=6, n=3)
    def ribs(s):
        for i, z in enumerate((1.25, 1.36, 1.47, 1.58)):
            w = 0.27 + 0.03*math.sin(i*0.9)
            limb("Rib", [V((-0.05, s*0.12, z + 0.03)), V((0.08, s*w, z)), V((0.26, s*(w - 0.06), z - 0.04)), V((0.33, s*0.1, z - 0.08))],
                 [0.024, 0.022, 0.017, 0.005], m["bone"], sides=8, n=4)
    sym(ribs)
    ell(m["bone"], (0.24, 0, 1.66), (0.06, 0.12, 0.04))                                      # sternum stub
    def arm(s):
        sh = V((0.02, s*0.4, 1.68)); el = V((0.02, s*0.52, 1.28)); wr = V((0.3, s*0.54, 1.1))
        ell(m["chitin"], sh + V((0, s*0.03, 0.05)), (0.16, 0.14, 0.11), (s*math.radians(20), 0, 0))
        ell(m["chitin2"], sh + V((-0.02, s*0.05, 0.11)), (0.12, 0.1, 0.05), (s*math.radians(25), 0, 0))
        for k in range(2):
            spike(m["chitin2"], sh + V((-0.05 + 0.08*k, s*0.06, 0.12)), (-0.3, s*0.4, 1), 0.22 - 0.06*k, 0.035, bend=(-0.05, 0, 0))
        limb("UpperArm", [sh, sh.lerp(el, 0.5) + V((-0.03, s*0.02, 0)), el], [0.08, 0.07, 0.055], m["sinew"], sides=10)
        limb("Forearm", [el, el.lerp(wr, 0.5), wr], [0.06, 0.07, 0.06], m["flesh"], sides=10)
        ell_along(m["chitin"], el + V((0.0, s*0.02, 0.02)), wr + V((0.0, s*0.02, 0.03)), 0.08, 0.085)
        blade(m["bone"], wr, (1, 0, -0.35), (0, 0, 1), 0.9, 0.13, 0.022, curl=0.42)
        spike(m["chitin2"], el, (-1, s*0.2, -0.2), 0.16, 0.03)
    sym(arm)
    limb("Neck", [V((0.02, 0, 1.68)), V((0.16, 0, 1.8)), V((0.28, 0, 1.84))], [0.12, 0.09, 0.08], m["sinew"], sides=10)
    hd = V((0.36, 0, 1.86))
    ell(m["chitin"], hd + V((-0.03, 0, 0.04)), (0.16, 0.13, 0.12), (0, math.radians(-10), 0))
    ell(m["chitin2"], hd + V((-0.06, 0, 0.12)), (0.14, 0.04, 0.06), (0, math.radians(-15), 0))
    for s in (1, -1):
        spike(m["chitin2"], hd + V((-0.06, s*0.08, 0.1)), (-1, s*0.3, 0.5), 0.2, 0.03, bend=(0, 0, 0.05))
        ell(m["bone"], hd + V((0.08, s*0.09, -0.03)), (0.07, 0.03, 0.07), (0, 0, s*math.radians(25)))   # cheek plates
        for dx, dy, dz in [(0.1, 0.045, 0.07), (0.08, 0.085, 0.05)]:
            ell(m["eye"], hd + V((dx, s*dy, dz)), (0.017,)*3, seg=10, rings=6)
        limb("Mandible", [hd + V((0.1, s*0.08, -0.06)), hd + V((0.18, s*0.08, -0.1)), hd + V((0.22, s*0.03, -0.16))], [0.022, 0.015, 0.003], m["bone"], sides=8, n=4)
    mo = hd + V((0.13, 0, -0.03))
    ell(m["maw"], mo, (0.05, 0.075, 0.08))
    ell(m["sinew"], mo + V((-0.012, 0, 0)), (0.04, 0.09, 0.095), seg=20, rings=12)
    teeth_ring(m, mo + V((0.01, 0, 0)), (1, 0, 0), 0.075, 10, 0.05, 0.011, inward=0.7)
    # parasite bloom: a glowing blister on the back with tendrils bursting out of it
    bl = V((-0.26, 0, 1.5))
    ell(m["ichor"], bl, (0.1, 0.16, 0.14), (0, math.radians(15), 0), seg=18, rings=12)
    for k in range(9):
        a = -math.pi*0.9 + k*(math.pi*1.8)/8
        base = bl + V((-0.02, 0.1*math.sin(a), 0.08*math.cos(a)))
        d = V((-0.6, 0.5*math.sin(a), 0.55 + 0.3*math.cos(a)))
        L = 0.5 + 0.3*((k*5) % 3)/2
        tip = base + d.normalized()*L
        limb("Tendril", [base, base + d*0.22 + V((0, 0, 0.08)), base.lerp(tip, 0.7) + V((0.06, 0, 0.05)), tip],
             [0.05, 0.04, 0.025, 0.006], m["sinew"], sides=8)
        if k % 2 == 0:
            ell(m["ichor"], base.lerp(tip, 0.55) + V((0.04, 0, 0.03)), (0.028, 0.028, 0.034), seg=10, rings=6)


# ---------------------------------------------------------------- 3. Sporemaw (artillery)
def sporemaw(m):
    """A swollen spore sack carried on four arched legs. It braces and lobs acid spores from a long
    proboscis cannon. The sack glows through a net of veins and chitin bands: shoot the sack."""
    C = V((-0.05, 0, 1.15))
    sack = ell(m["sack"], C, (0.58, 0.5, 0.48), (0, math.radians(14), 0), seg=32, rings=20)
    lumpy(sack, 0.04, 0.2, 3)
    # chitin bands over the sack (rings of plates)
    for i, a in enumerate((-0.6, -0.2, 0.2, 0.6)):
        n = 9
        for k in range(n):
            th = math.pi*0.08 + (math.pi*0.84)*k/(n - 1)               # arc over the top, side to side
            p = C + V((math.sin(a)*0.5, math.cos(th)*0.5*math.cos(a*0.8), math.sin(th)*0.48*math.cos(a*0.6)))
            ell(m["chitin"], p, (0.12, 0.11, 0.045), (math.pi/2 - th, -a, 0), seg=16, rings=8)
    # veins (projected curves on the sack)
    for k in range(9):
        a0 = R.uniform(-1.2, 1.2); b0 = R.uniform(0.2, 2.9); pts = []
        for j in range(6):
            a = a0 + j*0.18*(1 if k % 2 else -1); b = b0 + j*0.12
            d = V((math.sin(a)*math.sin(b), math.cos(b), math.cos(a)*math.sin(b)*0.95 + 0.05))
            pts.append(C + V((d.x*0.6, d.y*0.52, d.z*0.5)))
        limb("Vein", pts, [0.018, 0.022, 0.02, 0.018, 0.014, 0.006], m["sinew"], sides=6, n=3)
    # underbelly flesh and dangling spore sacs
    belly = blob("Belly", [((0.05, 0, 0.82), 0.3, (1.2, 1.0, 0.6)), ((-0.25, 0, 0.85), 0.25, (1.0, 0.9, 0.6))], m["flesh"], res=0.03)
    lumpy(belly, 0.03, 0.1, 4)
    for x, y, L in [(0.1, 0.12, 0.3), (-0.15, -0.1, 0.38), (-0.32, 0.15, 0.25), (0.25, -0.1, 0.22)]:
        top = V((x, y, 0.74)); bot = top + V((0.02, 0, -L))
        limb("Stalk", [top, top.lerp(bot, 0.5) + V((0.02, 0, 0)), bot], [0.03, 0.02, 0.018], m["sinew"], sides=6, n=3)
        ell(m["ichor"], bot + V((0, 0, -0.04)), (0.05, 0.05, 0.065), seg=12, rings=8)
    # collar + proboscis cannon
    col = V((0.48, 0, 1.18))
    ell(m["chitin"], col, (0.16, 0.26, 0.24), (0, math.radians(-20), 0))
    for k in range(6):
        a = math.pi*(0.15 + 0.7*k/5)
        spike(m["chitin2"], col + V((-0.04, 0.24*math.cos(a), 0.22*math.sin(a))), (-0.6, math.cos(a), math.sin(a)), 0.22, 0.035)
    p0, p1, p2, p3 = col + V((0.08, 0, 0)), col + V((0.32, 0, 0.06)), col + V((0.56, 0, 0.2)), col + V((0.7, 0, 0.32))
    limb("Proboscis", [p0, p1, p2, p3], [0.12, 0.09, 0.1, 0.14], m["flesh"], sides=14)
    for i, t in enumerate((0.25, 0.45, 0.65, 0.85)):                     # ringed chitin segments
        q = cr([p0, p1, p2, p3], 8)[int(t*24)]
        ell(m["chitin2"], q, (0.04, 0.12 + 0.01*i, 0.12 + 0.01*i), (0, math.radians(-25 - i*6), 0), seg=16, rings=8)
    mz = p3 + V((0.03, 0, 0.02)); nrm = (p3 - p2).normalized()
    ell(m["maw"], mz, (0.05, 0.11, 0.11), (0, -math.atan2(nrm.z, nrm.x), 0))
    ell(m["ichor"], mz - nrm*0.03, (0.04, 0.07, 0.07), (0, -math.atan2(nrm.z, nrm.x), 0), seg=14, rings=8)
    teeth_ring(m, mz, nrm, 0.11, 9, 0.07, 0.014, inward=0.6)
    for s in (1, -1):                                                     # eye clusters on the collar
        for dy, dz in [(0.17, 0.12), (0.2, 0.04), (0.14, 0.18)]:
            ell(m["eye"], col + V((0.12, s*dy, dz)), (0.022,)*3, seg=10, rings=6)
    # four arched legs
    for sx in (1, -1):
        for sy in (1, -1):
            root = C + V((sx*0.22, sy*0.36, -0.05)); knee = V((sx*0.45, sy*0.78, 1.6)); foot = V((sx*0.72, sy*0.92, 0.0))
            limb("Leg", [root, root.lerp(knee, 0.5) + V((0, sy*0.05, 0.1)), knee, knee.lerp(foot, 0.5) + V((sx*0.03, sy*0.06, 0)), foot],
                 [0.13, 0.11, 0.085, 0.06, 0.015], m["chitin"], sides=12)
            ell_along(m["chitin2"], knee.lerp(foot, 0.08), knee.lerp(foot, 0.42), 0.07, 0.075)
            spike(m["chitin2"], knee, (sx*0.2, sy*0.4, 1), 0.18, 0.03)
            ell(m["sinew"], knee, (0.06,)*3, seg=12, rings=8)
            for j in range(3):                                            # serrations on the shin
                q = knee.lerp(foot, 0.25 + 0.2*j)
                spike(m["chitin2"], q, (-sx, sy*0.3, 0.3), 0.07, 0.016)
    for k in range(5):                                                    # dorsal crown
        spike(m["bone"], C + V((-0.25 + 0.12*k, 0, 0.45 - 0.04*abs(k - 2))), (-0.4, 0, 1), 0.18 + 0.05*(2 - abs(k - 2)), 0.03, bend=(-0.05, 0, 0))


# ---------------------------------------------------------------- 4. Brood Tyrant (heavy / mini-boss)
def tyrant(m):
    """The brood's queen-guard: a hulking knuckle-walker in armoured carapace, crowned with horns, a split
    chest rift lined with teeth where its brood glows, ichor pustules along the spine and a heavy tail.
    Slow, armoured from the front; the chest rift and dorsal pustules are the weak points."""
    # hind legs (short, thick, digitigrade)
    def hind(s):
        hip = V((-0.55, s*0.42, 1.35)); knee = V((-0.25, s*0.55, 0.85)); ank = V((-0.65, s*0.55, 0.35)); ball = V((-0.48, s*0.55, 0.08))
        limb("Thigh", [hip, hip.lerp(knee, 0.5) + V((0.05, s*0.06, 0)), knee], [0.26, 0.24, 0.16], m["flesh"], sides=14)
        limb("Shin", [knee, ank, ball], [0.16, 0.12, 0.11], m["sinew"], sides=12)
        ell(m["chitin"], hip.lerp(knee, 0.45) + V((0.04, s*0.12, 0.05)), (0.24, 0.1, 0.3), (s*math.radians(-10), math.radians(-30), 0))
        ell(m["chitin"], knee.lerp(ank, 0.5) + V((0.08, 0, 0)), (0.1, 0.13, 0.3), (0, math.radians(-50), 0))
        for dy in (-0.11, 0, 0.11):
            limb("Toe", [ball, ball + V((0.22, dy*1.3, -0.02)), ball + V((0.34, dy*1.6, -0.07))], [0.07, 0.045, 0.008], m["bone"], sides=8, n=3)
    sym(hind)
    # torso: huge chest, hunched forward
    torso = blob("Torso", [((-0.6, 0, 1.55), 0.5, (1.0, 1.0, 0.9)), ((-0.1, 0, 1.85), 0.62, (1.0, 1.1, 1.0)),
                           ((0.35, 0, 1.85), 0.6, (0.85, 1.35, 0.95)), ((0.45, 0, 1.45), 0.45, (0.8, 1.1, 1.0))], m["flesh"], res=0.05)
    lumpy(torso, 0.05, 0.25, 5)
    # dorsal carapace plates, overlapping front to back
    for i in range(7):
        x = 0.55 - i*0.2; z = 2.45 - 0.05*i - 0.06*(i - 2)**2*0.4
        ell(m["chitin"], (x, 0, z), (0.3, 0.62 - 0.03*i, 0.16), (0, math.radians(-16 + i*5), 0), seg=28, rings=14)
        ell(m["chitin2"], (x - 0.12, 0, z + 0.05), (0.06, 0.5 - 0.03*i, 0.05), (0, math.radians(-16 + i*5), 0), seg=20, rings=8)
        if i % 2 == 0:                                                   # spines with ichor pustules
            for s in (1, -1):
                spike(m["bone"], (x - 0.05, s*0.28, z + 0.08), (-0.6, s*0.45, 1), 0.38 - 0.03*i, 0.06, bend=(-0.08, 0, 0))
                ell(m["ichor"], (x - 0.1, s*0.42, z - 0.02), (0.07, 0.06, 0.07), seg=14, rings=8)
    # chest rift: vertical glowing slit lined with teeth
    rc = V((0.86, 0, 1.62))
    ell(m["chitin"], rc + V((-0.08, 0, 0.1)), (0.18, 0.48, 0.42), (0, math.radians(-12), 0))
    ell(m["maw"], rc + V((0.06, 0, 0)), (0.07, 0.11, 0.33))
    ell(m["ichor"], rc + V((0.04, 0, 0)), (0.05, 0.07, 0.26), seg=16, rings=12)
    for s in (1, -1):
        ell(m["sinew"], rc + V((0.07, s*0.12, 0)), (0.05, 0.04, 0.34))
        for k in range(7):
            z = -0.26 + k*0.087
            spike(m["teeth"], rc + V((0.1, s*0.12, z)), (0.3, -s, 0), 0.09 + 0.03*math.cos(z*6), 0.02)
    # arms: massive, knuckle-walking
    def arm(s):
        sh = V((0.35, s*0.72, 2.05)); el = V((0.6, s*1.0, 1.25)); wr = V((0.95, s*0.92, 0.38))
        ell(m["chitin"], sh + V((0, s*0.08, 0.12)), (0.38, 0.32, 0.3), (s*math.radians(25), 0, 0), seg=28, rings=14)
        for k in range(3):
            spike(m["bone"], sh + V((-0.15 + 0.15*k, s*0.18, 0.36)), (-0.2, s*0.5, 1), 0.32 - 0.05*abs(k - 1), 0.06, bend=(-0.05, 0, 0))
        limb("UpperArm", [sh, sh.lerp(el, 0.5) + V((0, s*0.05, 0)), el], [0.24, 0.22, 0.17], m["flesh"], sides=14)
        limb("Forearm", [el, el.lerp(wr, 0.5) + V((0.04, 0, 0)), wr], [0.18, 0.22, 0.16], m["sinew"], sides=14)
        ell(m["chitin"], el.lerp(wr, 0.45) + V((0.1, s*0.03, 0)), (0.18, 0.2, 0.42), (0, math.radians(-25), 0))
        spike(m["chitin2"], el, (-1, s*0.3, 0.2), 0.3, 0.06)
        for dy in (-0.12, 0, 0.12):                                      # knuckle claws planted on the ground
            k0 = wr + V((0.05, dy, -0.05))
            limb("Claw", [k0, k0 + V((0.16, dy*0.4, -0.12)), k0 + V((0.28, dy*0.6, -0.3))], [0.07, 0.05, 0.008], m["bone"], sides=8, n=3)
        ell(m["flesh"], wr + V((0.02, 0, -0.06)), (0.16, 0.2, 0.12))
    sym(arm)
    # head: low between the shoulders, armoured helm, horn crown, eye cluster, mandibles
    hd = V((0.98, 0, 2.18))
    ell(m["flesh"], hd + V((-0.15, 0, -0.05)), (0.25, 0.25, 0.2))
    ell(m["chitin"], hd, (0.28, 0.27, 0.2), (0, math.radians(-12), 0))
    ell(m["chitin2"], hd + V((0.05, 0, 0.1)), (0.22, 0.06, 0.1), (0, math.radians(-12), 0))
    for s in (1, -1):
        b = hd + V((-0.05, s*0.2, 0.12))
        limb("Horn", [b, b + V((-0.1, s*0.25, 0.2)), b + V((-0.35, s*0.38, 0.28)), b + V((-0.48, s*0.3, 0.5))], [0.07, 0.055, 0.035, 0.005], m["bone"], sides=10, n=5)
        b = hd + V((0.08, s*0.16, 0.14))
        limb("Horn", [b, b + V((0.12, s*0.1, 0.16)), b + V((0.1, s*0.12, 0.34))], [0.045, 0.03, 0.004], m["bone"], sides=8, n=4)
        for dx, dy, dz in [(0.22, 0.1, 0.0), (0.2, 0.16, 0.05), (0.25, 0.06, 0.06), (0.17, 0.2, -0.03)]:
            ell(m["eye"], hd + V((dx, s*dy, dz)), (0.025,)*3, seg=10, rings=6)
        mb = hd + V((0.2, s*0.12, -0.1))
        limb("Mandible", [mb, mb + V((0.15, s*0.08, -0.04)), mb + V((0.28, s*0.02, -0.12)), mb + V((0.3, -s*0.06, -0.2))], [0.05, 0.04, 0.025, 0.004], m["bone"], sides=8, n=4)
    ell(m["maw"], hd + V((0.24, 0, -0.1)), (0.06, 0.1, 0.07))
    teeth_ring(m, hd + V((0.27, 0, -0.1)), (1, 0, -0.2), 0.08, 8, 0.06, 0.014, inward=0.7)
    # tail
    tail = [V((-0.95, 0, 1.45)), V((-1.35, 0, 1.15)), V((-1.7, 0.12, 0.6)), V((-2.0, 0.25, 0.2)), V((-2.35, 0.2, 0.12))]
    limb("Tail", tail, [0.3, 0.22, 0.15, 0.09, 0.03], m["flesh"], sides=12)
    sm = cr(tail, 6)
    for i in range(2, len(sm) - 2, 2):                                    # segment plates
        t = sm[i]; d = (sm[i+1] - sm[i-1]).normalized(); r = 0.3*(1 - i/len(sm)) + 0.04
        ell(m["chitin"], t + V((0, 0, r*0.45)), (r*0.6, r*1.0, r*0.55), (0, -math.atan2(d.z, d.x) + math.pi, 0), seg=16, rings=8)
        if i % 4 == 0: spike(m["bone"], t + V((0, 0, r*0.9)), (-0.5, 0, 1), 0.12 + r*0.4, 0.03)
    spike(m["bone"], sm[-1], (-1, 0, 0.1), 0.35, 0.05, bend=(0, 0, 0.1))


ENEMIES = [
    ("SM_Enemy_Gnawling", "Gnawling · swarmer", gnawling),
    ("SM_Enemy_Husk", "Husk · infested walker", husk),
    ("SM_Enemy_Sporemaw", "Sporemaw · spore artillery", sporemaw),
    ("SM_Enemy_BroodTyrant", "Brood Tyrant · heavy", tyrant),
]


# ---------------------------------------------------------------- build + export
def finish(name, d):
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    o = bpy.context.active_object; o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo = min((o.matrix_world @ V(c)).z for c in o.bound_box)
    o.location.z -= lo; bpy.ops.object.transform_apply(location=True)  # feet on the ground
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]
    bpy.context.scene.cursor.location = ((min(xs) + max(xs))/2, (min(ys) + max(ys))/2, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); o.location = (0, 0, 0)
    bpy.ops.object.transform_apply(location=True)
    os.makedirs(d, exist_ok=True); base = os.path.join(d, name)
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend", compress=True)
    bpy.ops.export_scene.gltf(filepath=base + ".glb", use_selection=True, export_tangents=True)
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, mesh_smooth_type='FACE')
    return dict(name=name, tris=sum(len(p.vertices) - 2 for p in o.data.polygons),
                dims_m=[round(x, 3) for x in o.dimensions], materials=[s.material.name for s in o.material_slots])


def build(name, fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fn(mats())
    return finish(name, str(ROOT/name.replace("SM_Enemy_", "")))


# ---------------------------------------------------------------- previews: dark arena studio
def append(path, name, loc):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = [name]
    o = dst.objects[0]; bpy.context.collection.objects.link(o); o.location = loc; return o


def studio(objs, path, az=-38, elev=10, res=(1280, 960), scale=1.12, samples=None):
    MATS.clear(); sc = bpy.context.scene; bpy.context.view_layer.update()
    pts = [o.matrix_world @ V(c) for o in objs for c in o.bound_box]
    lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi)/2; rad = (hi - lo).length/2
    e, a = math.radians(elev), math.radians(az)
    dv = V((math.cos(e)*math.sin(-a), -math.cos(e)*math.cos(a), math.sin(e)))
    cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = ctr + dv*max(rad*6, 8); cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'ORTHO'; cd.clip_end = 1000; bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted(); pp = [inv @ p for p in pts]
    w = max(p.x for p in pp) - min(p.x for p in pp); h = max(p.y for p in pp) - min(p.y for p in pp)
    cam.location = cam.matrix_world @ V(((max(p.x for p in pp) + min(p.x for p in pp))/2, (max(p.y for p in pp) + min(p.y for p in pp))/2, 0))
    cd.ortho_scale = max(w, h*res[0]/res[1])*scale
    k = max(rad, 0.6)
    def area(p, size, col, energy):
        ld = bpy.data.lights.new("L", 'AREA'); ld.size = size*k; ld.color = col; ld.energy = energy*k*k
        lo_ = bpy.data.objects.new("L", ld); sc.collection.objects.link(lo_); lo_.location = ctr + V(p)*k
        lo_.rotation_euler = (ctr - lo_.location).to_track_quat('-Z', 'Y').to_euler()
    area((1.4, -2.0, 2.4), 1.2, (1.0, 0.78, 0.6), 200)      # warm key, front-left
    area((-2.4, 1.6, 1.4), 1.0, (0.45, 0.65, 1.0), 260)     # cold rim, back-right
    area((-2.2, -1.8, 0.6), 0.8, (0.55, 1.0, 0.35), 160)    # sickly green kicker
    floor = prim("plane", M("M_Studio_Floor", "#050506", 0.75), size=200); floor.location = (ctr.x, ctr.y, 0)
    wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.014, 0.02, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples or int(os.getenv("SAMPLES", "48"))
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = int(os.getenv("PCT", "100"))
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def mannequin():
    """1.8 m grey capsule for scale in the line-up."""
    MATS.clear(); mm = M("M_Studio_Mannequin", "#6E6E74", 0.6)
    limb("Mannequin", [(0, 0, 0.1), (0, 0, 1.45)], [0.17, 0.17], mm, sides=16)
    ell(mm, (0, 0, 1.65), (0.12, 0.12, 0.14))
    for s in (1, -1): limb("ManLeg", [(0, s*0.09, 0.0), (0, s*0.09, 0.8)], [0.07, 0.08], mm, sides=10)
    bpy.ops.object.select_all(action='DESELECT')
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith(("Mannequin", "ManLeg", "Sphere"))]
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); return bpy.context.active_object


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    pick = [e for e in ENEMIES if not args or e[0].replace("SM_Enemy_", "").lower() in [a.lower() for a in args] or
            e[2].__name__ in args]
    report = []
    for name, label, fn in pick:
        r = build(name, fn) | {"label": label}; report.append(r); print("BUILT", r, flush=True)
    dirs = {n: ROOT/n.replace("SM_Enemy_", "") for n, _, _ in ENEMIES}
    for r in report:
        if os.getenv("NOPREVIEW"): break
        for view, az, el in (("Hero", -38, 10), ("Profile", 0, 0), ("Back", 140, 18)):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            o = append(str(dirs[r["name"]]/(r["name"] + ".blend")), r["name"], (0, 0, 0))
            studio([o], str(dirs[r["name"]]/f"{view}.png"), az=az, elev=el)
    if not args:
        json.dump(report, open(ROOT/"report.json", "w"), indent=1)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        objs = [mannequin()] + [append(str(dirs[r["name"]]/(r["name"] + ".blend")), r["name"], (0, 0, 0)) for r in report]
        # line-up along X, each turned three-quarters towards the camera, with a 1.8 m mannequin for scale
        x = 0.0
        for o in objs:
            o.rotation_euler.z = math.radians(-60); bpy.context.view_layer.update()
            w = o.dimensions.x*0.6 + o.dimensions.y*0.6; x += w/2; o.location = (x, 0, 0); x += w/2 + 0.3
        studio(objs, str(ROOT/"Lineup.png"), az=0, elev=6, res=(2000, 800), scale=1.05)
