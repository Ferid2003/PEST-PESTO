"""Pest & Pesto - crop growth stages. Run: python crops.py <crop> <outdir>   (crop: tomato)"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import M, MATS, leaf, place, prim, jitter, new_obj, TAU

def cmats():
    MATS.clear()
    return dict(
        soil=M("M_Soil_Tilled", "#5A3B26", 0.95), soil_dark=M("M_Soil", "#4A3324", 0.95),
        oak=M("M_Wood_Oak", "#B57140", 0.55), twine=M("M_Fabric_Twine", "#D8C090", 0.9),
        stem=M("M_Plant_Stem", "#5E8A3A", 0.6), leaf=M("M_Plant_Leaf", "#2F6B3A", 0.55, sss=0.1),
        seedleaf=M("M_Plant_LeafYoung", "#6FA043", 0.5, sss=0.1),
        flower=M("M_Plant_FlowerYellow", "#F2C531", 0.5, sss=0.2),
        tomato=M("M_Food_Tomato", "#C9372A", 0.25, sss=0.1), tomato_o=M("M_Food_TomatoTurning", "#E0782F", 0.3),
        tomato_g=M("M_Food_TomatoUnripe", "#8FA83A", 0.3),
        cab=M("M_Plant_CabbageLeaf", "#4F8A63", 0.5, sss=0.1), cab_light=M("M_Plant_CabbageLeafLight", "#7FAF6A", 0.45, sss=0.1),
        head_out=M("M_Food_CabbageOuter", "#A6CC72", 0.4, sss=0.15), head_in=M("M_Food_CabbageInner", "#CBE292", 0.4, sss=0.15),
        rib=M("M_Plant_CabbageRib", "#D3E6B0", 0.45),
        beet_leaf=M("M_Plant_BeetLeaf", "#2E5E3A", 0.35, sss=0.1), beet_stem=M("M_Plant_BeetStem", "#A3273F", 0.4),
        beet_root=M("M_Food_BeetRoot", "#9B2348", 0.4),
    )

# ---------- plant parts ----------
def tube(name, pts, radii, mat, sides=6):
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        a = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        u = t.cross(a).normalized(); v = t.cross(u)
        rings.append([bm.verts.new(p + (u*math.cos(TAU*k/sides) + v*math.sin(TAU*k/sides))*radii[i]) for k in range(sides)])
    for i in range(len(pts)-1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k+1) % sides], rings[i+1][(k+1) % sides], rings[i+1][k])); f.smooth = True
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def card(L, W, mat, pos, yaw, elev, roll=0.0, segs=4, curl=0.25, fold=0.25):
    return place(leaf("Leaf", L, W, mat, segs=segs, curl=curl, fold=fold), tuple(pos), (roll, -elev, yaw))

def compound_leaf(m, base, yaw, elev, L, rnd, droop=0.35):
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    P = lambda t: base + d*L*t + Vector((0, 0, -droop*L*t*t))
    tube("Rachis", [P(i/4) for i in range(5)], [0.0032*L/0.12]*4 + [0.0012], m['stem'], 4)
    for t, s in ((0.3, 0.3), (0.55, 0.38), (0.78, 0.4)):
        tang = (P(t+0.05) - P(t)).normalized(); e = math.asin(max(-1, min(1, tang.z)))
        for side in (-1, 1):
            card(s*L, s*L*0.62, m['leaf'], P(t), yaw + side*rnd.uniform(0.9, 1.25), e - 0.15, side*0.35)
    tang = (P(1) - P(0.9)).normalized()
    card(0.5*L, 0.32*L, m['leaf'], P(1), yaw, math.asin(tang.z) - 0.1)

def flower_cluster(m, node, yaw, n, rnd):
    tip = node + Vector((0.05*math.cos(yaw), 0.05*math.sin(yaw), 0.015))
    tube("Peduncle", [node, (node+tip)/2 + Vector((0, 0, 0.012)), tip], [0.0022, 0.0018, 0.0015], m['stem'], 4)
    for i in range(n):
        a = yaw + (i - n/2)*0.55
        c = tip + Vector((0.022*math.cos(a), 0.022*math.sin(a), -0.012 - 0.006*(i % 2)))
        tube("Pedicel", [tip, c], [0.0012, 0.001], m['stem'], 3)
        for k in range(5):
            card(0.019, 0.009, m['flower'], c, TAU*k/5 + i, -0.9, segs=2, curl=-0.4, fold=0)
        prim("cone", m['flower'], vertices=5, radius1=0.003, radius2=0.0005, depth=0.009, location=tuple(c - Vector((0, 0, 0.004))), rotation=(math.pi, 0, 0))

def fruit(m, c, r, mat, seg=12, rings=8):
    s = prim("uv_sphere", mat, radius=r, segments=seg, ring_count=rings); place(s, tuple(c), scale=(1, 1, 0.86))
    top = c + Vector((0, 0, r*0.83))
    for k in range(5):
        card(r*0.55, r*0.22, m['stem'], top, TAU*k/5, -0.15, segs=2, curl=0.3, fold=0)

def truss(m, node, yaw, rnd, colors, r=0.036):
    pts = [node, node + Vector((0.07*math.cos(yaw), 0.07*math.sin(yaw), 0.0)),
           node + Vector((0.11*math.cos(yaw), 0.11*math.sin(yaw), -0.05))]
    tube("Truss", pts, [0.003, 0.0025, 0.002], m['stem'], 4)
    for i, col in enumerate(colors):
        a = yaw + rnd.uniform(-1.2, 1.2); rr = r*rnd.uniform(0.85, 1.05) * (1 - 0.06*i)
        c = pts[min(i, 2)] + Vector((0.045*math.cos(a), 0.045*math.sin(a), -0.03 - rr - 0.015*i))
        tube("Pedicel", [pts[min(i, 2)], c + Vector((0, 0, rr*0.8))], [0.0018, 0.0015], m['stem'], 3)
        fruit(m, c, rr, m[col])

def vine_path(H, n, rnd, x0=0.04):
    return [Vector((x0*(0.3 if i == 0 else 1) + 0.012*math.sin(i*1.7), 0.015*math.sin(i*1.1), H*i/n)) for i in range(n+1)]

def ties(m, zs):
    for z in zs:
        t = prim("torus", m['twine'], major_radius=0.034, minor_radius=0.0028, major_segments=12, minor_segments=4)
        place(t, (0.05, 0, z), (0, 0.15, 0), (1.1, 0.65, 1))

# ---------- tomato ----------
def tomato_stage01(m, rnd):  # sprout
    pts = [Vector((0, 0, 0)), Vector((0.003, 0, 0.04)), Vector((0, 0.003, 0.08))]
    tube("Stem", pts, [0.004, 0.0035, 0.003], m['stem'], 5)
    for side in (0, math.pi):
        card(0.055, 0.016, m['seedleaf'], pts[-1], side + 0.3, 0.25, segs=4, curl=0.2, fold=0.2)
    compound_leaf(m, pts[-1], 1.9, 0.9, 0.06, rnd, droop=0.1)
    compound_leaf(m, pts[-1], 5.0, 1.0, 0.045, rnd, droop=0.05)

def tomato_stage02(m, rnd):  # young bush, no support
    n = 6; pts = [Vector((0.01*math.sin(i), 0.008*math.cos(i*1.3), 0.38*i/n)) for i in range(n+1)]
    tube("Stem", pts, [0.009 - 0.0011*i for i in range(n+1)], m['stem'], 6)
    for side in (0, math.pi):
        card(0.035, 0.01, m['seedleaf'], pts[0] + Vector((0, 0, 0.04)), side + 0.3, -0.1)
    for i in range(1, n+1):
        yaw = i*2.4; L = 0.27 - 0.022*i
        compound_leaf(m, pts[i], yaw, 0.4, L, rnd)
    compound_leaf(m, pts[-1], 1.0, 1.2, 0.1, rnd, droop=0.1)

def vine_plant(m, rnd, H, nodes, flowers, trusses, branch=True):
    pts = vine_path(H, nodes, rnd)
    tube("Stem", pts, [0.014 - 0.008*i/nodes for i in range(nodes+1)], m['stem'], 6)
    for i in range(1, nodes+1):
        yaw = i*2.4 + 0.6
        if abs(math.atan2(math.sin(yaw), math.cos(yaw))) < 0.5: yaw += 1.2  # keep leaves off the stake side
        compound_leaf(m, pts[i], yaw, 0.3, 0.34 - 0.14*i/nodes, rnd)
        if i in flowers: flower_cluster(m, pts[i], yaw + math.pi, flowers[i], rnd)
        if i in trusses: truss(m, pts[i], yaw + math.pi, rnd, trusses[i])
    compound_leaf(m, pts[-1], 2.0, 1.1, 0.13, rnd, droop=0.1)
    if branch:  # two side shoots for bushiness
        for j, (k, yaw) in enumerate(((2, 2.2), (3, 4.3), (nodes//2 + 1, 1.0))):
            b0 = pts[k]; d = Vector((math.cos(yaw), math.sin(yaw), 1.4)).normalized()
            bp = [b0 + d*0.11*s + Vector((0, 0, -0.012*s*s)) for s in range(4)]
            tube("Shoot", bp, [0.008, 0.006, 0.0045, 0.003], m['stem'], 5)
            compound_leaf(m, bp[1], yaw + 1.3, 0.25, 0.22, rnd)
            compound_leaf(m, bp[2], yaw - 0.6, 0.3, 0.24, rnd)
            compound_leaf(m, bp[3], yaw + 0.3, 0.45, 0.18, rnd)
    ties(m, [H*f for f in (0.3, 0.55, 0.8)])

def tomato_stage03(m, rnd):  # on stake, flowering, first green fruit
    vine_plant(m, rnd, 0.82, 7, flowers={3: 4, 5: 4, 7: 3}, trusses={2: ['tomato_g', 'tomato_g', 'tomato_g']})

def tomato_stage04(m, rnd):  # ripe, harvest-ready
    vine_plant(m, rnd, 1.08, 9,
               flowers={9: 3},
               trusses={2: ['tomato', 'tomato', 'tomato', 'tomato'], 4: ['tomato', 'tomato', 'tomato_o', 'tomato'],
                        6: ['tomato', 'tomato_o', 'tomato', 'tomato_g'], 8: ['tomato_o', 'tomato_g', 'tomato_g']})

def tomato_harvest(m, rnd):  # harvested item
    fruit(m, Vector((0, 0, 0.03)), 0.035, m['tomato'], seg=28, rings=16)
    tube("Stalk", [Vector((0, 0, 0.058)), Vector((0.002, 0, 0.068)), Vector((0.006, 0, 0.074))], [0.002, 0.0018, 0.0015], m['stem'], 4)

def stake(m, rnd):  # player-placed support, pivot at ground level
    s = prim("cube", m['oak'], smooth=False, size=1); place(s, (0.07, 0, 0.56), scale=(0.026, 0.026, 1.28))
    jitter(s, 0.0015, 7)
    tip = prim("cone", m['oak'], smooth=False, vertices=4, radius1=0.017, radius2=0.0, depth=0.05, location=(0.07, 0, -0.105), rotation=(math.pi, 0, math.pi/4))

def soil_plot(m, rnd):  # 1 x 1 m raised tilled bed with furrows, top centre at z = 0.10
    bm = bmesh.new(); N = 30
    def h(x, y):
        e = min(1.0, (0.5 - max(abs(x), abs(y))) / 0.09); e = max(0.0, e)
        e = e*e*(3 - 2*e)
        fur = 0.011*math.cos(x*TAU*3.5)
        mound = 0.004*math.exp(-(x*x + y*y)/0.01)
        return (0.085 + fur + mound)*e + rnd.uniform(-0.003, 0.003)*e
    vs = [[bm.verts.new((i/N - 0.5, j/N - 0.5, 0)) for j in range(N+1)] for i in range(N+1)]
    for i in range(N+1):
        for j in range(N+1):
            v = vs[i][j]; v.co.z = h(v.co.x, v.co.y)
    for i in range(N):
        for j in range(N):
            f = bm.faces.new((vs[i][j], vs[i+1][j], vs[i+1][j+1], vs[i][j+1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    new_obj("Bed", bm, [m['soil']])
    for i in range(14):  # a few clods
        a = rnd.uniform(0, TAU); d = rnd.uniform(0.12, 0.4)
        x, y = d*math.cos(a), d*math.sin(a)
        c = prim("ico_sphere", m['soil'], subdivisions=1, radius=rnd.uniform(0.018, 0.03))
        place(c, (x, y, h(x, y)), (0, 0, rnd.uniform(0, TAU)), (1.2, 1, 0.7)); jitter(c, 0.004, i)

# ---------- cabbage ----------
def broad_leaf(name, L, W, mat, nl=6, nw=3, cup=0.3, curl=0.2, wave=0.0, seed=0):
    """Broad rounded leaf along +X: zero width at the petiole, rounded tip, edges cupped up, optional wavy edge."""
    bm = bmesh.new(); rows = []
    for s_ in range(nl+1):
        t = s_/nl; w = W*0.5*(math.sin(math.pi*t)**0.45)
        row = []
        for k in range(-nw, nw+1):
            u = k/nw
            z = -curl*L*t*t + cup*W*u*u + wave*W*math.sin(t*9 + u*3 + seed)*abs(u)**1.5
            row.append(bm.verts.new((t*L, u*w, z)))
        rows.append(row)
    for i in range(nl):
        for k in range(2*nw):
            f = bm.faces.new((rows[i][k], rows[i+1][k], rows[i+1][k+1], rows[i][k+1])); f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def cabbage_leaf(m, pos, yaw, elev, L, W, mat, cup=0.3, curl=0.2, wave=0.0, rib=True, seed=0, rib_mat='rib'):
    o = broad_leaf("CLeaf", L, W, mat, cup=cup, curl=curl, wave=wave, seed=seed)
    place(o, tuple(pos), (0, -elev, yaw))
    if rib:  # pale midrib along the leaf, follows the same bend
        R = Euler((0, -elev, yaw), 'XYZ').to_matrix()
        pts = [pos + R @ Vector((t*L*0.85, 0, -curl*L*(t*0.85)**2 + 0.002)) for t in (0, 0.3, 0.6, 1.0)]
        tube("Rib", pts, [0.0065*L/0.3, 0.005*L/0.3, 0.0035*L/0.3, 0.001], m[rib_mat], 4)

def shell(name, c, r, mat, th0, th1, ph0, span, n_th=6, n_ph=9, sz=0.9, wave=0.06):
    """Part of a sphere surface: one wrapped leaf of the head (theta from the top)."""
    bm = bmesh.new(); g = []
    for i in range(n_th+1):
        th = th0 + (th1-th0)*i/n_th; row = []
        for j in range(n_ph+1):
            ph = ph0 + span*j/n_ph
            rr = r*(1 + (wave*math.sin(j/n_ph*math.pi*3) if i == 0 else 0))
            row.append(bm.verts.new(c + Vector((rr*math.sin(th)*math.cos(ph), rr*math.sin(th)*math.sin(ph), rr*math.cos(th)*sz))))
        g.append(row)
    for i in range(n_th):
        for j in range(n_ph):
            f = bm.faces.new((g[i][j], g[i+1][j], g[i+1][j+1], g[i][j+1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, [mat])

def cabbage_head(m, c, r, layers, rnd):
    s = prim("uv_sphere", m['head_in'], radius=r*0.97, segments=20, ring_count=12); place(s, tuple(c), scale=(1, 1, 0.9))
    for i in range(layers):
        rr = r*(0.97 + 0.035*i); a = i*2.4 + rnd.uniform(-.2, .2)
        th0 = math.pi*(0.05 + 0.07*i); span = math.radians(170 + 15*i)
        shell("HeadLeaf", c, rr, m['head_out'] if i >= layers - 2 else m['head_in'], th0, math.pi*0.9, a - span/2, span, wave=0.05)

def cabbage_rosette(m, rnd, n, L0, L1, e0, e1, z=0.02, cup=0.3, curl=0.2, wave=0.0, mat='cab'):
    for i in range(n):
        f = i/max(1, n-1)  # 0 = innermost (young, upright), 1 = outer (big, open)
        L = L0 + (L1-L0)*f; yaw = i*2.4 + rnd.uniform(-.15, .15)
        cabbage_leaf(m, Vector((0, 0, z + 0.01*(1-f))), yaw, e0 + (e1-e0)*f, L, L*0.85, m[mat],
                     cup=cup, curl=curl, wave=wave, seed=i)

def cabbage_stage01(m, rnd):  # seedling
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0, 0.05))], [0.004, 0.0035, 0.003], m['rib'], 5)
    for side in (0, math.pi):
        cabbage_leaf(m, Vector((0, 0, 0.05)), side, 0.25, 0.04, 0.042, m['seedleaf'], cup=0.15, curl=0.1, rib=False)
    for side in (math.pi/2, 3*math.pi/2):
        cabbage_leaf(m, Vector((0, 0, 0.05)), side, 0.8, 0.065, 0.055, m['cab'], cup=0.25, curl=0.15)

def cabbage_stage02(m, rnd):  # young rosette
    cabbage_rosette(m, rnd, 8, 0.12, 0.22, 1.1, 0.45, cup=0.3, curl=0.25)

def cabbage_stage03(m, rnd):  # head forming
    cabbage_rosette(m, rnd, 11, 0.24, 0.32, 0.6, 0.2, cup=0.32, curl=0.35, wave=0.04)
    cabbage_head(m, Vector((0, 0, 0.09)), 0.075, 3, rnd)
    for i in range(3):
        cabbage_leaf(m, Vector((0, 0, 0.03)), i*2.1 + 0.5, 1.25, 0.13, 0.15, m['cab'], cup=0.6, curl=0.5, seed=i+20)

def cabbage_stage04(m, rnd):  # mature head, ready
    cabbage_rosette(m, rnd, 12, 0.3, 0.36, 0.45, 0.05, cup=0.3, curl=0.45, wave=0.06)
    cabbage_head(m, Vector((0, 0, 0.135)), 0.125, 5, rnd)
    for i in range(4):
        cabbage_leaf(m, Vector((0, 0, 0.03)), i*1.57 + 0.4, 1.2, 0.19, 0.22, m['cab_light'], cup=0.7, curl=0.55, wave=0.03, seed=i+30)

def cabbage_harvest(m, rnd):  # trimmed head with loose wrapper leaves hugging the lower half
    tube("Stalk", [Vector((0, 0, 0)), Vector((0, 0, 0.03))], [0.018, 0.02], m['rib'], 8)
    c = Vector((0, 0, 0.115)); cabbage_head(m, c, 0.11, 4, rnd)
    for i in range(3):
        span = math.radians(150); a = i*2.1 + 0.3
        shell("Wrapper", c, 0.11*(1.12 + 0.03*i), m['cab_light'], math.pi*(0.32 + 0.05*i), math.pi*0.86, a - span/2, span, wave=0.09)

# ---------- beet ----------
def beet_leaf(m, crown, yaw, elev, pet, L, seed=0):
    """Red petiole rising from the crown, then a glossy oval leaf with a red midrib."""
    d = Vector((math.cos(elev)*math.cos(yaw), math.cos(elev)*math.sin(yaw), math.sin(elev)))
    pts = [crown + d*pet*t + Vector((0, 0, -0.15*pet*t*t)) for t in (0, 0.35, 0.7, 1.0)]
    tube("Petiole", pts, [0.0055*pet/0.1 + 0.002, 0.005*pet/0.1 + 0.0015, 0.004*pet/0.1 + 0.001, 0.003], m['beet_stem'], 5)
    t = (pts[-1] - pts[-2]).normalized()
    cabbage_leaf(m, pts[-1], yaw, math.asin(max(-1, min(1, t.z))) - 0.15, L, L*0.6, m['beet_leaf'],
                 cup=0.18, curl=0.3, wave=0.07, seed=seed, rib_mat='beet_stem')

def beet_root(m, c, r):
    s = prim("uv_sphere", m['beet_root'], radius=r, segments=16, ring_count=10); place(s, tuple(c), scale=(1, 1, 0.9))
    tail = [c + Vector((0, 0, -r*0.6)), c + Vector((0.004, 0, -r*1.3)), c + Vector((0.01, 0.004, -r*2.0)), c + Vector((0.012, 0.006, -r*2.6))]
    tube("Taproot", tail, [r*0.55, r*0.25, r*0.08, r*0.02], m['beet_root'], 8)
    top = prim("uv_sphere", m['beet_root'], radius=r*0.42, segments=10, ring_count=6); place(top, tuple(c + Vector((0, 0, r*0.72))), scale=(1, 1, 0.45))

def beet_rosette(m, rnd, crown, n, pet0, pet1, L0, L1, e0, e1):
    for i in range(n):
        f = i/max(1, n-1)
        beet_leaf(m, crown, i*2.4 + rnd.uniform(-.15, .15), e0 + (e1-e0)*f, pet0 + (pet1-pet0)*f, L0 + (L1-L0)*f, seed=i)

def beet_stage01(m, rnd):  # sprout: two strap-shaped seed leaves on a red stem
    tube("Stem", [Vector((0, 0, 0)), Vector((0.002, 0, 0.03)), Vector((0, 0.002, 0.055))], [0.0035, 0.003, 0.0028], m['beet_stem'], 5)
    for side in (0.4, 0.4 + math.pi):
        cabbage_leaf(m, Vector((0, 0, 0.055)), side, 0.35, 0.05, 0.016, m['seedleaf'], cup=0.2, curl=0.15, rib=False)
    beet_leaf(m, Vector((0, 0, 0.055)), 2.0, 1.1, 0.02, 0.035)

def beet_stage02(m, rnd):  # young tuft, root still underground
    beet_root(m, Vector((0, 0, -0.03)), 0.016)
    beet_rosette(m, rnd, Vector((0, 0, -0.012)), 6, 0.05, 0.07, 0.09, 0.12, 1.25, 0.8)

def beet_stage03(m, rnd):  # full tuft, red shoulder just showing
    beet_root(m, Vector((0, 0, 0.008)), 0.04)
    beet_rosette(m, rnd, Vector((0, 0, 0.044)), 10, 0.07, 0.12, 0.13, 0.19, 1.25, 0.6)

def beet_stage04(m, rnd):  # mature: big red shoulder above the soil
    beet_root(m, Vector((0, 0, 0.04)), 0.062)
    beet_rosette(m, rnd, Vector((0, 0, 0.096)), 13, 0.09, 0.15, 0.16, 0.24, 1.25, 0.4)

def beet_harvest(m, rnd):  # pulled beet with trimmed tops
    r = 0.045; beet_root(m, Vector((0, 0, r*2.6 + 0.0)), r)
    crown = Vector((0, 0, r*2.6 + r*0.85))
    for i in range(5):
        beet_leaf(m, crown, i*2.4, 1.2 - 0.08*i, 0.06, 0.09 - 0.008*i, seed=i+50)

CROPS = {
    "tomato": [
        ("SM_Farm_Tomato_Stage01", "Stage 1 · Sprout", tomato_stage01, "plot"),
        ("SM_Farm_Tomato_Stage02", "Stage 2 · Young plant", tomato_stage02, "plot"),
        ("SM_Farm_Tomato_Stage03", "Stage 3 · Flowering, on stake", tomato_stage03, "plot+stake"),
        ("SM_Farm_Tomato_Stage04", "Stage 4 · Ripe, ready to pick", tomato_stage04, "plot+stake"),
        ("SM_Farm_Tomato_Harvest", "Harvested tomato", tomato_harvest, ""),
    ],
    "cabbage": [
        ("SM_Farm_Cabbage_Stage01", "Stage 1 · Seedling", cabbage_stage01, "plot"),
        ("SM_Farm_Cabbage_Stage02", "Stage 2 · Leafy rosette", cabbage_stage02, "plot"),
        ("SM_Farm_Cabbage_Stage03", "Stage 3 · Head forming", cabbage_stage03, "plot"),
        ("SM_Farm_Cabbage_Stage04", "Stage 4 · Mature, ready to cut", cabbage_stage04, "plot"),
        ("SM_Farm_Cabbage_Harvest", "Harvested cabbage", cabbage_harvest, ""),
    ],
    "beet": [
        ("SM_Farm_Beet_Stage01", "Stage 1 · Sprout", beet_stage01, "plot"),
        ("SM_Farm_Beet_Stage02", "Stage 2 · Young tuft", beet_stage02, "plot"),
        ("SM_Farm_Beet_Stage03", "Stage 3 · Root swelling", beet_stage03, "plot"),
        ("SM_Farm_Beet_Stage04", "Stage 4 · Mature, ready to pull", beet_stage04, "plot"),
        ("SM_Farm_Beet_Harvest", "Harvested beet", beet_harvest, ""),
    ],
}
VIEW = {"tomato": (14, 12, False), "cabbage": (30, 24, True), "beet": (24, 20, True)}  # close-up elev, line-up elev, frame close-ups on the plant only
SHARED = [("SM_Farm_SoilPlot", "Soil plot 1x1 m", soil_plot), ("SM_Farm_CropStake", "Crop stake", stake)]

def finish(name, d):
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, name)
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend")
    bpy.ops.export_scene.gltf(filepath=base + ".glb", use_selection=True)
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, mesh_smooth_type='FACE')
    return dict(name=name, tris=sum(len(p.vertices)-2 for p in o.data.polygons),
                dims_m=[round(x, 3) for x in o.dimensions])

def make(name, fn, d, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = cmats(); fn(m, random.Random(seed)); return finish(name, d)

def append(path, name, loc):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = [name]
    o = dst.objects[0]; bpy.context.collection.objects.link(o); o.location = loc; return o

def render(objs, path, elev=14, az=-28, res=(640, 640), scale=1.08):
    sc = bpy.context.scene; bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (lo+hi)/2; rad = (hi-lo).length/2
    e, a = math.radians(elev), math.radians(az)
    dv = Vector((math.cos(e)*math.sin(-a), -math.cos(e)*math.cos(a), math.sin(e)))
    cam_d = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cam_d); sc.collection.objects.link(cam)
    cam.location = ctr + dv*max(rad*6, 5); cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    cam_d.type = 'ORTHO'; cam_d.clip_start = 0.01; cam_d.clip_end = 1000; sc.camera = cam
    # fit ortho scale to the projected bounding box
    inv = cam.matrix_world.inverted(); bpy.context.view_layer.update(); inv = cam.matrix_world.inverted()
    pp = [inv @ p for p in pts]
    w = max(p.x for p in pp) - min(p.x for p in pp); h = max(p.y for p in pp) - min(p.y for p in pp)
    cx = (max(p.x for p in pp) + min(p.x for p in pp))/2; cy = (max(p.y for p in pp) + min(p.y for p in pp))/2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    aspect = res[0]/res[1]; cam_d.ortho_scale = max(w, h*aspect)*scale
    sun_d = bpy.data.lights.new("S", 'SUN'); sun = bpy.data.objects.new("S", sun_d); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(45), math.radians(-10), math.radians(-40)); sun_d.energy = 3.5; sun_d.angle = math.radians(12)
    ground = min((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box)
    bpy.ops.mesh.primitive_plane_add(size=50, location=(ctr.x, ctr.y, ground - 0.001)); bpy.context.active_object.is_shadow_catcher = True
    wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 1.0, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
    sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    crop, OUT = sys.argv[-2], sys.argv[-1]
    cdir = os.path.join(OUT, crop.capitalize()); sdir = os.path.join(OUT, "Shared"); pdir = os.path.join(cdir, "Previews")
    os.makedirs(pdir, exist_ok=True)
    report = {"shared": [make(n, fn, sdir, 11) | {"label": l} for n, l, fn in SHARED], crop: []}
    for i, (n, l, fn, plot) in enumerate(CROPS[crop]):
        report[crop].append(make(n, fn, cdir, 100 + i) | {"label": l, "on_plot": plot})
    json.dump(report, open(os.path.join(cdir, "report.json"), "w"), indent=1)
    blend = lambda d, n: os.path.join(d, n + ".blend")
    stages = [r for r in report[crop] if r["on_plot"]]
    needs_stake = lambda r: "stake" in r["on_plot"]
    # close-ups
    for k, r in enumerate(report[crop]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        small = "Stage01" in r["name"]
        objs = [append(blend(cdir, r["name"]), r["name"], (0, 0, 0.1 if r["on_plot"] and not small else 0))]
        if r["on_plot"] and not small:
            objs.append(append(blend(sdir, "SM_Farm_SoilPlot"), "SM_Farm_SoilPlot", (0, 0, 0)))
            if needs_stake(r): objs.append(append(blend(sdir, "SM_Farm_CropStake"), "SM_Farm_CropStake", (0, 0, 0.1)))
        frame = objs[:1] if VIEW.get(crop, (0, 0, False))[2] else objs
        render(frame, os.path.join(pdir, f"{k+1}_{r['name']}.png"), scale=1.08 if frame is objs else 1.4, elev=25 if small else VIEW.get(crop, (14, 12))[0])
    # growth line-up at true scale
    bpy.ops.wm.read_factory_settings(use_empty=True); objs = []
    for k, r in enumerate(stages):
        x = k*1.15
        objs.append(append(blend(cdir, r["name"]), r["name"], (x, 0, 0.1)))
        objs.append(append(blend(sdir, "SM_Farm_SoilPlot"), "SM_Farm_SoilPlot", (x, 0, 0)))
        if needs_stake(r): objs.append(append(blend(sdir, "SM_Farm_CropStake"), "SM_Farm_CropStake", (x, 0, 0.1)))
    render(objs, os.path.join(pdir, "0_lineup.png"), elev=VIEW.get(crop, (14, 12))[1], az=-12, res=(1600, 640), scale=1.05)
    print(json.dumps(report, indent=1))
