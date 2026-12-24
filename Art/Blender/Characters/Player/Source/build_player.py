"""Builds the two player bodies (Marco and Lucia) with clothes, Unreal-named skeleton and face shapes.

    python build_player.py <output folder> [marco|lucia ...]

Units are centimetres, the character faces -Y in Blender (+Y in Unreal, like the mannequin), Z is up.
Look: Docs/Design/ArtDirection_SoftInk.md. Base data and licences: mhdata.py and ../README.md.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mhdata as mh  # noqa: E402
import textures  # noqa: E402

def HEAD(k):
    """Slightly larger head: reads better from across a room."""
    return {f"head/head-scale-{a}-incr": k for a in ("horiz", "vert", "depth")}


CHARACTERS = {
    "marco": {
        "sex": "male", "old": 0.32, "muscle": 0.35, "weight": 0.22, "height": 0.18, "skin": "skin_middleage_caucasian_male",
        "hair": "hair_short02", "hair_rgb": "4A2E20", "brow": "eyebrows_eyebrow008", "brow_size": 1.35, "iris": "9A6430", "moustache": True,
        "apron": "1F5E58", "scarf": "AA3931", "trousers": "7A4A30", "shirt": "F6E6C6",
        "shape": {"head/head-square": 0.25, "chin/chin-width-incr": 0.3, "nose/nose-scale-horiz-incr": 0.35,
                  "nose/nose-volume-incr": 0.3, "nose/nose-hump-incr": 0.25, "neck/neck-scale-horiz-incr": 0.2, "eyebrows/eyebrows-angle-up": 0.3, "expression/units/caucasian/mouth-corner-puller": 0.75,
                  "expression/units/caucasian/eyebrows-left-up": 0.35, "expression/units/caucasian/eyebrows-right-up": 0.35,
                  "torso/torso-vshape-decr": 0.45, "armslegs/l-upperarm-shoulder-muscle-decr": 0.7,
                  "armslegs/r-upperarm-shoulder-muscle-decr": 0.7, **HEAD(0.3)},
        "slim": 0.55, "waist": 0.0,
    },
    "lucia": {
        "sex": "female", "old": 0.12, "muscle": 0.1, "weight": 0.08, "height": 0.1, "skin": "skin_young_caucasian_female",
        "hair": "hair_braid01", "hair_tex": "hair_braid01_dye", "hair_rgb": "7A4527", "brow": "eyebrows_eyebrow001",
        "brow_size": 1.1, "iris": "7D7434", "moustache": False,
        "apron": "518476", "scarf": "E0A030", "trousers": "5F6B7A", "shirt": "FFF1D8",
        "shape": {"head/head-round": 0.3, "cheek/l-cheek-volume-incr": 0.35, "cheek/r-cheek-volume-incr": 0.35,
                  "nose/nose-scale-vert-decr": 0.2, "mouth/mouth-upperlip-volume-incr": 0.35,
                  "mouth/mouth-lowerlip-volume-incr": 0.35,
                  "torso/torso-scale-horiz-decr": 0.45, "torso/torso-vshape-decr": 0.4,
                  "armslegs/l-upperarm-shoulder-muscle-decr": 1.0, "armslegs/r-upperarm-shoulder-muscle-decr": 1.0,
                  "hip/hip-scale-horiz-incr": 0.25, **HEAD(0.3)},
        "slim": 0.8, "waist": 0.7,
    },
}
# Friendly, slightly larger eyes and hands, near-real proportions (Soft Ink character rule).
COMMON = {"eyes/l-eye-scale-incr": 1.0, "eyes/r-eye-scale-incr": 1.0, "eyes/l-eye-height2-incr": 0.45,
          "eyes/r-eye-height2-incr": 0.45, "armslegs/l-hand-scale-incr": 0.3, "armslegs/r-hand-scale-incr": 0.3,
          "mouth/mouth-angles-up": 0.5, "expression/units/caucasian/mouth-corner-puller": 0.35,
          "expression/units/caucasian/eyebrows-left-up": 0.2, "expression/units/caucasian/eyebrows-right-up": 0.2}
X = "expression/units/caucasian/"
FACES = {
    "Blink": {X + "eye-left-closure": 1.0, X + "eye-right-closure": 1.0},
    "Smile": {X + "mouth-corner-puller": 0.9, X + "mouth-elevation": 0.25, X + "eyebrows-left-up": 0.25,
              X + "eyebrows-right-up": 0.25},
    "Talk": {X + "mouth-open": 0.55},
    "Strain": {X + "eyebrows-left-down": 0.8, X + "eyebrows-right-down": 0.8, X + "mouth-compression": 0.6},
}
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]
CUFF = 0.42  # where the rolled sleeve ends, 0 at the elbow and 1 at the wrist


def body_weights(c, face=None):
    """Morph target weights for a character (MakeHuman's macro targets blended by age, muscle and weight)."""
    s, out = c["sex"], dict(COMMON)
    out.update(c["shape"])
    for age, wa in (("young", 1 - c["old"]), ("old", c["old"])):
        out[f"macrodetails/caucasian-{s}-{age}"] = wa
        for mus, wm in (("maxmuscle", c["muscle"]), ("averagemuscle", 1 - c["muscle"])):
            for fat, wf in (("maxweight", c["weight"]), ("averageweight", 1 - c["weight"])):
                out[f"macrodetails/universal-{s}-{age}-{mus}-{fat}"] = wa * wm * wf
                out[f"macrodetails/height/{s}-{age}-{mus}-{fat}-maxheight"] = wa * wm * wf * c["height"]
                out[f"macrodetails/proportions/{s}-{age}-{mus}-{fat}-idealproportions"] = wa * wm * wf * 0.4
    for k, v in (face or {}).items():
        out[k] = out.get(k, 0) + v
    return {k: v for k, v in out.items() if v and k in mh._TM["targets"]}


# ---------------------------------------------------------------- skeleton

def ue_name(b):
    """MakeHuman bone name -> Unreal mannequin bone that takes its skin weights."""
    side = {"L": "_l", "R": "_r"}.get(b[-1], "") if "." in b else ""
    n = b.split(".")[0]
    if n in ("root", "pelvis"):
        return "pelvis"
    if n.startswith("spine"):
        return {"spine05": "spine_01", "spine04": "spine_02", "spine03": "spine_03", "spine02": "spine_04", "spine01": "spine_05"}[n]
    if n == "breast":
        return "spine_04"
    if n == "neck01":
        return "neck_01"
    if n in ("neck02", "neck03"):
        return "neck_02"
    if n in ("clavicle", "shoulder01"):
        return "clavicle" + side
    if n.startswith("upperarm"):
        return "upperarm" + side
    if n == "lowerarm01":
        return "lowerarm" + side
    if n == "lowerarm02":
        return "lowerarm_twist_01" + side
    if n == "wrist":
        return "hand" + side
    if n.startswith("metacarpal"):
        return FINGERS[int(n[-1])] + "_metacarpal" + side
    if n.startswith("finger"):
        f, k = n[6:].split("-")
        return f"{FINGERS[int(f) - 1]}_0{k}{side}"
    if n.startswith("upperleg"):
        return "thigh" + side
    if n.startswith("lowerleg"):
        return "calf" + side
    if n == "foot":
        return "foot" + side
    if n.startswith("toe"):
        return "ball" + side
    return "head"


def bone_table():
    """name -> (parent, head joint, tail joint) using MakeHuman joint names."""
    t = {"root": (None, None, None), "pelvis": ("root", "root____head", "spine05____head"),
         "spine_01": ("pelvis", "spine05____head", "spine04____head"), "spine_02": ("spine_01", "spine04____head", "spine03____head"),
         "spine_03": ("spine_02", "spine03____head", "spine02____head"), "spine_04": ("spine_03", "spine02____head", "spine01____head"),
         "spine_05": ("spine_04", "spine01____head", "neck01____head"), "neck_01": ("spine_05", "neck01____head", "neck02____head"),
         "neck_02": ("neck_01", "neck02____head", "head____head"), "head": ("neck_02", "head____head", "head____tail")}
    for s, m in (("_l", ".L"), ("_r", ".R")):
        t["clavicle" + s] = ("spine_05", f"clavicle{m}____head", f"upperarm01{m}____head")
        t["upperarm" + s] = ("clavicle" + s, f"upperarm01{m}____head", f"lowerarm01{m}____head")
        t["lowerarm" + s] = ("upperarm" + s, f"lowerarm01{m}____head", f"wrist{m}____head")
        t["lowerarm_twist_01" + s] = ("lowerarm" + s, f"lowerarm02{m}____head", f"wrist{m}____head")
        t["hand" + s] = ("lowerarm" + s, f"wrist{m}____head", f"finger3-1{m}____head")
        for i, f in enumerate(FINGERS):
            up = "hand" + s
            if i:
                t[f"{f}_metacarpal{s}"] = (up, f"metacarpal{i}{m}____head", f"finger{i + 1}-1{m}____head")
                up = f"{f}_metacarpal{s}"
            for k in (1, 2, 3):
                t[f"{f}_0{k}{s}"] = (up, f"finger{i + 1}-{k}{m}____head", f"finger{i + 1}-{k}{m}____tail")
                up = f"{f}_0{k}{s}"
        t["thigh" + s] = ("pelvis", f"upperleg01{m}____head", f"lowerleg01{m}____head")
        t["calf" + s] = ("thigh" + s, f"lowerleg01{m}____head", f"foot{m}____head")
        t["foot" + s] = ("calf" + s, f"foot{m}____head", f"toe2-1{m}____head")
        t["ball" + s] = ("foot" + s, f"toe2-1{m}____head", f"toe2-3{m}____tail")
    return t


BONES = bone_table()
EXTRA = ["HandProp_R", "HandProp_L", "CarryProp", "ik_foot_root", "ik_foot_l", "ik_foot_r", "ik_hand_root", "ik_hand_gun",
         "ik_hand_l", "ik_hand_r"]
NAMES = [b for b in BONES if b != "root"]
IDX = {b: i for i, b in enumerate(NAMES)}


def to_cm(p):
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1) * 10


def joints(p):
    return {k: to_cm(p[v].mean(0, keepdims=True))[0] for k, v in mh.BASE_META["joints"].items()}


def base_weight_matrix():
    n = len(mh.REST)
    w = np.zeros((n, len(NAMES)))
    off, bone, val = mh.BASE["wOff"], mh.BASE["wBone"], mh.BASE["wVal"]
    to = np.array([IDX[ue_name(b["name"])] for b in mh.BASE_META["bones"]])
    rows = np.repeat(np.arange(n), np.diff(off))
    np.add.at(w, (rows, to[bone]), val)
    s = w.sum(1, keepdims=True)
    return w / np.where(s > 0, s, 1)


# ---------------------------------------------------------------- mesh parts

class Part:
    def __init__(self, name, v, f, uv, mat, w, group="Body", shapes=None, smooth=True):
        self.name, self.v, self.f, self.uv, self.mat, self.w = name, np.asarray(v, float), [list(map(int, q)) for q in f], uv, mat, w
        self.group, self.shapes, self.smooth = group, shapes or {}, smooth

    def keep(self, mask):
        """Drop faces where mask is False, then unused vertices."""
        self.uv = [u for u, k in zip(self.uv, mask) if k]
        self.f = [q for q, k in zip(self.f, mask) if k]
        used = np.zeros(len(self.v), bool)
        for q in self.f:
            used[q] = True
        new = np.cumsum(used) - 1
        self.f = [[int(new[i]) for i in q] for q in self.f]
        self.v, self.w = self.v[used], self.w[used]
        self.shapes = {k: d[used] for k, d in self.shapes.items()}
        return self


def proxy(name, rel, mat, p, faces_p, bw, group="Body"):
    meta, a = mh.load(rel)
    v = to_cm(mh.fit(meta, a, p))
    sizes = a["faceSizes"].astype(int)
    start = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    uvs = a["uvs"].reshape(-1, 2)
    f = [a["faceVerts"][s:s + n] for s, n in zip(start, sizes)]
    uv = [uvs[a["faceUVs"][s:s + n]] for s, n in zip(start, sizes)]
    ref, rw = a["refs"].reshape(-1, 3), np.clip(a["weights"].reshape(-1, 3), 0, None)
    w = (bw[ref] * rw[..., None]).sum(1)
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    shapes = {k: to_cm(mh.fit(meta, a, q)) - v for k, q in faces_p.items()} if group == "Head" else {}
    return Part(name, v, f, uv, mat, w, group, shapes), set(a["deleteVerts"].tolist())


def grid_part(name, rows, mat, uv_rect=(0, 0, 1, 1), closed=False, **kw):
    """Sheet from a (rows, cols, 3) array of points."""
    r, c, _ = rows.shape
    f, uv = [], []
    u0, v0, u1, v1 = uv_rect
    for i in range(r - 1):
        for j in range(c if closed else c - 1):
            k = (j + 1) % c
            f.append([i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j])
            div = c if closed else c - 1
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            uv.append(np.array([[u0 + (u1 - u0) * b / div, v1 - (v1 - v0) * a / (r - 1)] for a, b in q]))
    return Part(name, rows.reshape(-1, 3), f, uv, mat, None, **kw)


def thicken(part, t):
    """Give a sheet a back side and closed edges."""
    n = len(part.v)
    nor = normals(part.v, part.f)
    edges = {}
    for q in part.f:
        for a, b in zip(q, q[1:] + q[:1]):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    rim = [(a, b) for a, b in edges if (b, a) not in edges]
    uvv = {}
    for q, u in zip(part.f, part.uv):
        for i, x in zip(q, u):
            uvv[i] = x
    part.v = np.concatenate([part.v + nor * t / 2, part.v - nor * t / 2])
    part.uv = part.uv + [u[::-1] for u in part.uv] + [np.array([uvv[b], uvv[a], uvv[a], uvv[b]]) for a, b in rim]
    part.f = part.f + [[i + n for i in q[::-1]] for q in part.f] + [[b, a, a + n, b + n] for a, b in rim]
    if part.w is not None:
        part.w = np.concatenate([part.w, part.w])
    return part


def normals(v, faces):
    n = np.zeros_like(v)
    for q in faces:
        p = v[q]
        c = np.cross(p[2] - p[0], p[-1] - p[1] if len(q) > 3 else p[2] - p[1])
        for i in q:
            n[i] += c
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def tube(path, radius, seg=12, flat=1.0, up=(0, 0, 1), closed=False):
    """Swept tube; radius may vary per point, flat squashes it along `up`."""
    path = np.asarray(path, float)
    r = np.broadcast_to(radius, len(path))
    t = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t, np.broadcast_to(np.asarray(up, float), t.shape))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    top = np.cross(side, t)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    return path[:, None] + (side[:, None] * np.cos(a)[None, :, None] + top[:, None] * np.sin(a)[None, :, None] * flat) * r[:, None, None]


def smooth_curve(points, n):
    """Catmull-Rom through the points, n samples evenly by parameter."""
    p = np.asarray(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for u in np.linspace(0, len(p) - 3 - 1e-6, n):
        i, t = int(u), u % 1
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


class Surface:
    """Ray casts and nearest-weight lookups on already built parts."""

    def __init__(self, parts):
        v, f, w = [], [], []
        for p in parts:
            o = sum(len(q) for q in v)
            v.append(p.v)
            f += [[i + o for i in q] for q in p.f]
            w.append(p.w)
        self.v, self.w = np.concatenate(v), np.concatenate(w)
        self.bvh = BVHTree.FromPolygons([Vector(x) for x in self.v], f)
        self.tree = cKDTree(self.v)

    def ring(self, centre, z, angles, far=70.0):
        """Outer radius at height z around `centre`; angle 0 is the front (-Y), positive to the character's left."""
        out = []
        for a in angles:
            d = Vector((math.sin(a), -math.cos(a), 0))
            hit = self.bvh.ray_cast(Vector((centre[0], centre[1], z)) + d * far, -d, far)
            out.append(far - hit[3] if hit[0] is not None else np.nan)
        return np.array(out)

    def push_out(self, pts, gap):
        """Move points that are closer than `gap` to the surface outward."""
        out = np.array(pts, float)
        for i, p in enumerate(out):
            hit = self.bvh.find_nearest(Vector(p))
            d = (Vector(p) - hit[0]).dot(hit[1])
            if d < gap:
                out[i] = np.array(hit[0] + hit[1] * gap)
        return out

    def weights(self, pts, k=10):
        d, i = self.tree.query(pts, k=k)
        g = 1 / np.maximum(d, 0.3) ** 2
        w = (self.w[i] * g[..., None]).sum(1)
        return w / w.sum(1, keepdims=True)


def ring_points(centre, z, angles, r):
    return np.stack([centre[0] + np.sin(angles) * r, centre[1] - np.cos(angles) * r, np.broadcast_to(z, np.shape(angles))], -1)


def blur(a, n=1, axis=0, wrap=False):
    for _ in range(n):
        if wrap:
            a = (np.roll(a, 1, axis) + 2 * a + np.roll(a, -1, axis)) / 4
        else:
            b = np.concatenate([a.take([0], axis), a, a.take([-1], axis)], axis)
            a = (b.take(range(0, a.shape[axis]), axis) + 2 * a + b.take(range(2, a.shape[axis] + 2), axis)) / 4
    return a


# ---------------------------------------------------------------- clothes made here

def neighbours(n, faces):
    """Row-normalised vertex adjacency for smoothing."""
    e = np.array([(a, b) for q in faces for a, b in zip(q, q[1:] + q[:1])])
    m = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    m.data[:] = 1
    return diags(1 / np.maximum(np.asarray(m.sum(1)).ravel(), 1)) @ m


def tailor(shirt, body, j, slim, waist):
    """Take in puffed shoulders and sleeves, shape the waist and calm the armpits, where the arm folds the cloth."""
    near = neighbours(len(shirt.v), shirt.f)
    arm = shirt.w[:, [IDX[b] for b in ("upperarm_l", "upperarm_r")]].sum(1)
    cap = np.clip(shirt.w[:, [IDX[b] for b in ("upperarm_l", "upperarm_r", "clavicle_l", "clavicle_r", "lowerarm_l", "lowerarm_r")]].sum(1) * 1.4, 0, 1)
    wz = j["spine04____head"][2] + 5
    belt = np.exp(-((shirt.v[:, 2] - wz) / 9) ** 2) * (arm < 0.05) * waist
    pull = np.maximum(cap * slim, belt)
    for i, p in enumerate(shirt.v):
        if pull[i] > 0.01:
            hit = body.bvh.find_nearest(Vector(p))
            d = (Vector(p) - hit[0]).dot(hit[1])
            if d > 0.7:
                shirt.v[i] -= np.array(hit[1]) * (d - 0.7) * pull[i]
    pit = np.zeros(len(shirt.v))
    for s in (".L", ".R"):
        a = j[f"upperarm01{s}____head"]
        q = a + np.array([-np.sign(a[0]) * 1.0, 0, -9.0])
        pit = np.maximum(pit, np.exp(-(np.linalg.norm((shirt.v - q) * [1, 0.7, 1], axis=1) / 7.5) ** 4))
    for _ in range(14):
        shirt.v += (near @ shirt.v - shirt.v) * (0.5 * pit)[:, None]
    for k in range(10):
        m = (0.5 * np.maximum(pit, 0.25 * (k < 5)))[:, None]
        shirt.w += (near @ shirt.w - shirt.w) * m
    shirt.w /= shirt.w.sum(1, keepdims=True)


def rolled_cuff(shirt, j, side):
    """Cut the sleeve above mid forearm and finish it with a soft rolled cuff."""
    s = ".L" if side > 0 else ".R"
    e, wr = j[f"lowerarm01{s}____head"], j[f"wrist{s}____head"]
    ax = (wr - e) / np.linalg.norm(wr - e)
    ln = np.linalg.norm(wr - e)
    t = (shirt.v - e) @ ax / ln
    arm = (shirt.v[:, 0] * side > abs(e[0]) - 6) & (np.linalg.norm(shirt.v - e - np.outer((shirt.v - e) @ ax, ax), axis=1) < 14)
    cut = arm & (t > CUFF)
    shirt.keep([not cut[q].any() for q in shirt.f])
    t = (shirt.v - e) @ ax / ln
    near = (shirt.v[:, 0] * side > abs(e[0]) - 6) & (t > CUFF - 0.16)
    ref = np.array([0, 0, 1.0])
    a1 = np.cross(ax, ref)
    a1 /= np.linalg.norm(a1)
    a2 = np.cross(ax, a1)
    rel = shirt.v[near] - e
    ang, rad = np.arctan2(rel @ a2, rel @ a1), np.linalg.norm(rel - np.outer(rel @ ax, ax), axis=1)
    centre_off = (rel - np.outer(rel @ ax, ax)).mean(0)
    rel = rel - centre_off
    ang, rad = np.arctan2(rel @ a2, rel @ a1), np.linalg.norm(rel - np.outer(rel @ ax, ax), axis=1)
    n = 40
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r0 = np.array([np.average(rad, weights=np.exp(-((np.angle(np.exp(1j * (ang - x)))) / 0.3) ** 2)) for x in th])
    r0 = blur(r0, 4, wrap=True)
    prof = [(-0.4, -0.2), (0.2, 1.0), (1.0, 1.35), (3.2, 1.3), (4.6, 1.15), (5.0, 0.6), (4.7, 0.1), (3.5, -0.35)]
    z0 = CUFF * ln - 4.6
    rows = []
    for k, (dz, dr) in enumerate(prof):
        wob = 0.18 * np.sin(3 * th + side + k * 0.35) + 0.12 * np.sin(5 * th + 1.3 * k)
        r = r0 + dr + wob * (dr > 0.5)
        pts = e + centre_off + np.outer(z0 + dz + 0.25 * np.sin(2 * th + side), ax) if False else None
        base = e + centre_off + ax * (z0 + dz) + 0
        rows.append(base + (np.cos(th)[:, None] * a1 + np.sin(th)[:, None] * a2) * r[:, None] + ax * (0.3 * np.sin(2 * th + side))[:, None])
    part = grid_part("Cuff" + s[1], np.array(rows), "Shirt", (0.80, 0.80, 0.86, 0.84), closed=True)
    if side < 0:
        part.f = [q[::-1] for q in part.f]
        part.uv = [u[::-1] for u in part.uv]
    return orient_out(part, e + centre_off + ax * z0, ax)


def orient_out(part, centre, axis):
    """Flip faces so that they point away from an axis."""
    nor = normals(part.v, part.f)
    rel = part.v - centre
    rel -= np.outer(rel @ axis, axis)
    if (nor * rel).sum() < 0:
        part.f = [q[::-1] for q in part.f]
        part.uv = [u[::-1] for u in part.uv]
    return part


def apron(surf, j, female):
    """Bib apron: sheet draped on the front, waist tie with a bow at the back, neck strap and a pocket."""
    waist_z = j["spine04____head"][2] + 1.0
    hip_z = j["upperleg01.L____head"][2]
    chest_z = j["spine01____head"][2] - 3.0
    knee_z = j["lowerleg01.L____head"][2]
    c = np.array([0.0, j["spine04____head"][1], 0])
    cols, bib, skirt = 37, 16, 26
    zs = np.concatenate([np.linspace(chest_z, waist_z, bib, endpoint=False), np.linspace(waist_z, knee_z + 5, skirt)])
    u = np.linspace(-1, 1, cols)
    pts = np.zeros((len(zs), cols, 3))
    hang = None
    for i, z in enumerate(zs):
        if z > waist_z:
            k = (chest_z - z) / (chest_z - waist_z)
            half = 0.62 + 0.5 * k ** 1.6
        else:
            k = (waist_z - z) / (waist_z - knee_z)
            half = 1.12 + 0.12 * min(1, k * 2)
        ang = u * half
        r = surf.ring(c, z, ang)
        if hang is not None:
            r = np.where(np.isnan(r), 0, r)
            if z < waist_z - 2:
                r = np.maximum(r, hang - (0.0 if z > hip_z - 6 else 0.10))
        r = np.where(np.isnan(r), np.nanmean(r), r)
        r = blur(r, 3)
        hang = r
        fold = 0.0
        if z < waist_z:
            drop = waist_z - z
            wave = np.cos(u * 10.5 + 0.7 + 0.012 * drop)
            fold = min(1, drop / 34) * (1.15 * np.sign(wave) * np.abs(wave) ** 1.4 + 0.3 * np.cos(u * 25 + 2)) + 0.024 * drop
            fold += 0.35 * np.exp(-((drop - 3) / 3) ** 2) * np.cos(u * 34)
        pts[i] = ring_points(c, z, ang, r + 0.9 + fold)
    pts = blur(pts, 2, 0)
    pts[-1, :, 2] += 0.6 * np.cos(u * 9)
    front = grid_part("Apron", pts, "Apron", (0.0, 0.0, 0.75, 1.0))
    front.v = surf.push_out(front.v, 0.55)
    if (normals(front.v, front.f)[:, 1]).mean() > 0:
        front.f, front.uv = [q[::-1] for q in front.f], [q[::-1] for q in front.uv]
    grid = front.v.reshape(len(zs), cols, 3).copy()
    # weights: move exactly like the trousers underneath, but bridge between the thighs in the middle
    w = surf.weights(front.v, 6)
    mid = np.zeros(len(NAMES))
    mid[[IDX["thigh_l"], IDX["thigh_r"], IDX["pelvis"]]] = 0.44, 0.44, 0.12
    low = np.clip((hip_z + 2 - front.v[:, 2]) / 14, 0, 1)
    m = (low * np.exp(-(front.v[:, 0] / 6.5) ** 2))[:, None]
    w = (w * (1 - m) + mid * m).reshape(len(zs), cols, -1)
    soft = blur(blur(w, 2, 0), 3, 1)
    front.w = soft.reshape(-1, len(NAMES))
    front.w = front.w / front.w.sum(1, keepdims=True)
    parts = [thicken(front, 0.24)]

    # pocket across the belly
    r0, r1, c0, c1 = bib + 4, bib + 13, 10, 26
    patch = grid[r0:r1 + 1, c0:c1 + 1].copy()
    nor = np.stack([patch[..., 0] - c[0], patch[..., 1] - c[1] - 6, patch[..., 2] * 0], -1)
    nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
    lift = np.full(patch.shape[:2], 0.55)
    lift[0] = 0.95 + 0.25 * np.sin(np.linspace(0, np.pi, patch.shape[1]))
    lift[:, 0] = lift[:, -1] = lift[-1] = 0.3
    pocket = grid_part("Pocket", patch + nor * lift[..., None], "Apron", (0.77, 0.02, 0.99, 0.30))
    pocket.f, pocket.uv = ([q[::-1] for q in pocket.f], [q[::-1] for q in pocket.uv]) if normals(pocket.v, pocket.f)[:, 1].mean() > 0 else (pocket.f, pocket.uv)
    pocket.w = soft[r0:r1 + 1, c0:c1 + 1].reshape(-1, len(NAMES))
    pocket.w /= pocket.w.sum(1, keepdims=True)
    parts.append(thicken(pocket, 0.35))

    # waist tie, all the way round
    th = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    band = []
    for dz, dr in ((1.9, 0.75), (1.5, 1.2), (0, 1.35), (-1.5, 1.2), (-1.9, 0.75)):
        r = blur(surf.ring(c, waist_z + dz * 0.5, th), 6, wrap=True)
        band.append(ring_points(c, waist_z + dz + 0.25 * np.sin(4 * th), th, r + dr + 0.25))
    tie = grid_part("WaistTie", np.array(band), "Apron", (0.77, 0.34, 0.99, 0.38), closed=True)
    orient_out(tie, np.array([c[0], c[1], 0]), np.array([0, 0, 1.0]))
    tie.w = surf.weights(tie.v)
    parts.append(tie)

    # bow at the back
    back = c + np.array([0, surf.ring(c, waist_z, np.array([np.pi]))[0] + 1.9, waist_z])
    soft = lambda q, rad, fl=0.32: tube(q, rad, 10, fl, up=(0, 1, 0))
    for s in (-1, 1):
        loop = smooth_curve(back + np.array([[0, 0, 0], [s * 4, 1.2, 1.9], [s * 8.2, 1.4, 1.2], [s * 8.6, 1.5, -1.2], [s * 4.5, 1.2, -1.2], [0, 0.4, 0]]), 26)
        tail = smooth_curve(back + np.array([[0, 0.4, -0.2], [s * 2.2, 0.9, -4], [s * 3.4, 1.6, -9.5], [s * 4.2, 2.0, -15]]), 14)
        for q, rad in ((loop, np.interp(np.linspace(0, 1, 26), [0, 0.2, 0.5, 0.8, 1], [0.6, 1.3, 1.5, 1.3, 0.6])),
                       (tail, np.linspace(0.7, 1.7, 14))):
            b = grid_part("Bow", soft(q, rad, 0.22), "Apron", (0.77, 0.40, 0.99, 0.48), closed=True)
            b.v = surf.push_out(b.v, 0.5)
            b.w = np.zeros((len(b.v), len(NAMES)))
            b.w[:, IDX["spine_01"]] = 0.55
            b.w[:, IDX["pelvis"]] = 0.45
            fix_tube(b, len(q), 10)
            parts.append(b)
    knot = grid_part("Knot", soft(back + np.array([[0, 0.5, z] for z in (1.5, 1.2, 0, -1.2, -1.5)]), np.array([0.2, 1.3, 1.6, 1.3, 0.2]), 0.7), "Apron", (0.77, 0.40, 0.99, 0.44), closed=True)
    knot.w = np.zeros((len(knot.v), len(NAMES)))
    knot.w[:, IDX["spine_01"]], knot.w[:, IDX["pelvis"]] = 0.55, 0.45
    fix_tube(knot, 5, 10)
    parts.append(knot)

    # straps: up from the bib, over the shoulders, crossed on the back and down to the waist tie
    neck = j["neck01____head"]

    def cast(x, z, d):
        h = surf.bvh.ray_cast(Vector((x, -70 * d, z)), Vector((0, d, 0)))
        return np.array(h[0])

    top_y = neck[1] - 1.0
    for corner, lift in ((grid[0, 1], 0.0), (grid[0, -2], 0.32)):
        sg = np.sign(corner[0])
        up = np.array(surf.bvh.ray_cast(Vector((sg * 9.6, top_y, neck[2] + 40)), Vector((0, 0, -1)))[0])
        cross_z = (up[2] + waist_z) / 2 + 5
        keys = [corner - [0, 0, 1.5], cast(sg * 9.0, (corner[2] + up[2]) / 2, 1), cast(sg * 9.5, up[2] - 5.0, 1), up,
                cast(sg * 8.8, up[2] - 5.5, -1), cast(sg * 5.2, (up[2] + cross_z) / 2, -1), cast(0, cross_z, -1),
                cast(-sg * 5.4, (cross_z + waist_z) / 2, -1), cast(-sg * 9.0, waist_z + 0.5, -1)]
        n = 72
        path = smooth_curve(keys, n)
        out = np.clip((np.linspace(0, 1, n) - 0.03) / 0.07, 0, 1)
        for _ in range(3):
            path = blur(path * (1 - out[:, None]) + surf.push_out(path, 0.55) * out[:, None], 2)
        nrm = np.array([np.array(surf.bvh.find_nearest(Vector(p))[1]) for p in path])
        nrm = blur(nrm, 8)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        path = path + nrm * (lift * np.exp(-((path[:, 2] - cross_z) / 7) ** 2) * (path[:, 1] > top_y))[:, None]
        side = np.cross(np.gradient(path, axis=0), nrm)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        strap = np.stack([path + side * q + nrm * h for q, h in ((-1.45, 0), (-0.75, 0.16), (0, 0.2), (0.75, 0.16), (1.45, 0))])
        st = grid_part("Strap", strap, "Apron", (0.77, 0.34, 0.99, 0.38))
        if (normals(st.v, st.f) * np.tile(nrm, (5, 1))).sum() < 0:
            st.f, st.uv = [q[::-1] for q in st.f], [q[::-1] for q in st.uv]
        st.w = surf.weights(st.v)
        parts.append(thicken(st, 0.3))
    return parts


def fix_tube(part, n, seg):
    """Point a swept tube's faces outward."""
    rows = part.v.reshape(n, seg, 3)
    c = np.repeat(rows.mean(1), seg, 0)
    if (normals(part.v, part.f) * (part.v - c)).sum() < 0:
        part.f = [q[::-1] for q in part.f]
        part.uv = [u[::-1] for u in part.uv]


def neckerchief(surf, dressed, j):
    """Rolled kerchief around the neck with a knot and two short tails."""
    n0, n1 = j["neck01____head"], j["neck02____head"]
    c = np.array([0, n0[1] - 0.8, 0])
    th = np.linspace(-np.pi, np.pi, 64, endpoint=False)
    z = n0[2] + 1.6 + 2.6 * (1 - np.cos(th)) / 2 - 1.6 * np.exp(-(th / 0.5) ** 2)
    r = np.array([surf.ring(c, zz, [t], 22)[0] for t, zz in zip(th, z)])
    r = blur(np.where(np.isnan(r), np.nanmean(r), np.minimum(r, np.nanmedian(r) * 1.25)), 6, wrap=True)
    ring = ring_points(c, z, th, r + 0.75)
    rings = tube(ring, 1.25, 14, 1.35, closed=True)
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    out = rings - ring[:, None]
    rings = ring[:, None] + out * (1 + 0.13 * np.sin(4 * a[None] + 3 * th[:, None]) + 0.09 * np.sin(7 * a[None] - 5 * th[:, None]))[..., None]
    rings = np.concatenate([rings, rings[:1]])
    roll = grid_part("ScarfRoll", rings, "Scarf", (0, 0, 0.5, 3.0), closed=True)
    fix_tube(roll, 65, 14)
    parts = [roll]
    front = ring_points(c, z[32], np.array([0.0]), r[32] + 1.7)[0]
    k = tube(front + np.array([[0.2, 0.3, 1.7], [0.1, -0.2, 1.1], [0, -0.45, 0], [-0.1, -0.2, -1.1], [-0.2, 0.3, -1.7]]), np.array([0.3, 1.45, 1.8, 1.45, 0.3]), 14, 0.75, up=(0, 1, 0))
    knot = grid_part("ScarfKnot", k, "Scarf", (0, 0, 0.3, 0.3), closed=True)
    fix_tube(knot, 5, 14)
    parts.append(knot)
    for s in (-1, 1):
        rows = []
        for t in np.linspace(0, 1, 12):
            half = 0.7 + 2.5 * math.sin(min(1, t * 1.25) * math.pi / 2) * (1 if t < 0.72 else (1 - t) / 0.28 * 0.93 + 0.07)
            m = front + np.array([s * (0.6 + 4.6 * t), -0.3 - 0.5 * t, -0.8 - 8.6 * t])
            across = np.array([math.cos(0.55 * s), 0, math.sin(0.55 * s)])
            rows.append([m + across * half * u + np.array([0, -0.45 * math.cos(u * 2.6 + s) * (0.4 + t), 0]) for u in np.linspace(-1, 1, 9)])
        tail = grid_part("ScarfTail", np.array(rows), "Scarf", (0, 0.4, 0.4, 0.9))
        tail.v = dressed.push_out(tail.v, 1.0)
        tail.v = blur(blur(tail.v.reshape(12, 9, 3), 3, 0), 2, 1).reshape(-1, 3)
        # clear the collar and placket along the line of sight, not only at the vertices
        for i, q in enumerate(tail.v):
            hit = dressed.bvh.ray_cast(Vector((q[0], q[1] - 12, q[2])), Vector((0, 1, 0)), 14)
            if hit[0] is not None and q[1] > hit[0][1] - 0.9:
                tail.v[i, 1] = hit[0][1] - 0.9
        g = tail.v.reshape(12, 9, 3)
        g[..., 1] = np.minimum(g[..., 1], blur(blur(np.minimum(g[..., 1], np.roll(g[..., 1], 1, 1)), 2, 0), 2, 1))
        if normals(tail.v, tail.f)[:, 1].mean() > 0:
            tail.f, tail.uv = [q[::-1] for q in tail.f], [q[::-1] for q in tail.uv]
        parts.append(thicken(tail, 0.3))
    for p in parts:
        p.w = np.zeros((len(p.v), len(NAMES)))
        low = np.clip((n0[2] + 2.5 - p.v[:, 2]) / 5, 0, 1)
        p.w[:, IDX["neck_01"]] = 1 - low
        p.w[:, IDX["spine_05"]] = low
    return parts


def straw_hat(head, j, hair_top):
    """Woven straw hat with a soft, slightly drooping brim and a cloth band."""
    crown = head[head[:, 2] > hair_top - 11.5]
    c = np.array([0, (crown[:, 1].min() + crown[:, 1].max()) / 2 + 0.4, hair_top - 8.2])
    rx, ry = np.abs(crown[:, 0]).max() + 1.3, (crown[:, 1].max() - crown[:, 1].min()) / 2 + 1.5
    prof = [(0.02, 10.6), (0.3, 10.8), (0.55, 10.6), (0.74, 10.0), (0.86, 8.7), (0.93, 6.5), (0.97, 4.0), (1.0, 1.6), (1.03, 0.4), (1.12, 0.0),
            (1.3, -0.25), (1.5, -0.6), (1.7, -1.0), (1.87, -1.25), (1.96, -1.15), (1.99, -0.95)]
    fine = smooth_curve([(a, b, 0) for a, b in prof], 44)[:, :2]
    inner = [(a - 0.05 if a < 1.05 else a, b - 0.45) for a, b in fine[::-1] if a > 0.5]
    prof = list(fine) + inner
    th = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    rows = []
    for a, b in prof:
        over = max(0, a - 1.05)
        # the brim adds the same width all round instead of scaling the oval
        ex, ey = (rx * a, ry * a) if a <= 1.05 else (rx * 1.05 + over * 9.4, ry * 1.05 + over * 9.4)
        dip = over * (1.5 * np.cos(2 * th) - 0.5 * np.cos(th + 0.4) + 0.25 * np.sin(5 * th))
        pinch = -1.2 * np.exp(-((a - 0.15) / 0.3) ** 2) if a < 0.8 else 0
        rows.append(np.stack([c[0] + ex * np.sin(th), c[1] - ey * np.cos(th), c[2] + b + dip + pinch], 1))
    rows = np.array(rows)
    tilt = math.radians(-7)
    rel = rows - c
    rows = c + np.stack([rel[..., 0], rel[..., 1] * math.cos(tilt) - rel[..., 2] * math.sin(tilt), rel[..., 1] * math.sin(tilt) + rel[..., 2] * math.cos(tilt)], -1)
    hat = grid_part("Hat", rows, "Straw", (0, 0, 1, 1), closed=True, group="Head")
    ln = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof) * [12, 1], axis=0).T))])
    ln /= 26.0
    hat.uv = [np.array([[(j2 + d) / 64 * 1.0, ln[i + e]] for d, e in ((0, 0), (1, 0), (1, 1), (0, 1))]) for i in range(len(prof) - 1) for j2 in range(64)]
    nor = normals(hat.v, hat.f)
    if nor[:64 * 10, 2].mean() < 0:
        hat.f, hat.uv = [q[::-1] for q in hat.f], [q[::-1] for q in hat.uv]
    k = [i for i, (a, b) in enumerate(prof[:44]) if 0.945 < a < 1.035 and b < 5.6]
    out = np.stack([np.sin(th), -np.cos(th), 0 * th], 1)
    band = rows[k] + out[None] * 0.35
    band = np.concatenate([rows[k[0]][None] + out[None] * 0.05, band, rows[k[-1]][None] + out[None] * 0.05])
    b = grid_part("HatBand", band, "Apron", (0.77, 0.50, 0.99, 0.54), closed=True, group="Head")
    orient_out(b, c, np.array([0, 0, 1.0]))
    for p in (hat, b):
        p.w = np.zeros((len(p.v), len(NAMES)))
        p.w[:, IDX["head"]] = 1
    return [hat, b], c, tilt


def moustache(head_part):
    """One combed moustache: a tapered, grooved roll that sits in the upper lip and turns up at the tips."""
    v = head_part.v
    front = v[(np.abs(v[:, 0]) < 0.6)]
    nose = front[np.argmin(front[:, 1])]
    tree = BVHTree.FromPolygons([Vector(x) for x in v], head_part.f)
    n, seg = 41, 28
    u = np.linspace(-1, 1, n)
    t = np.abs(u)
    x = 3.15 * u
    z = nose[2] - 2.05 - 0.75 * np.sin(np.clip(t * 1.35, 0, 1) * np.pi / 2) ** 2 + 2.3 * np.clip(t - 0.70, 0, 1) ** 1.3
    y = []
    for a, b in zip(x, z):
        h = tree.ray_cast(Vector((a, nose[1] - 8, b)), Vector((0, 1, 0)))
        y.append(h[0][1] if h[0] is not None else np.nan)
    y = blur(np.array(y), 5)
    tall = np.interp(t, [0, 0.10, 0.35, 0.65, 0.88, 1], [0.42, 0.62, 0.78, 0.52, 0.20, 0.03])
    deep = np.interp(t, [0, 0.10, 0.35, 0.65, 0.88, 1], [0.30, 0.48, 0.60, 0.42, 0.18, 0.03])
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rows = []
    for i in range(n):
        # strands start at the middle parting and sweep down and out
        groove = 1 + 0.07 * np.cos(9 * a + 5.0 * t[i] * np.sign(u[i] + 1e-9)) + 0.03 * np.cos(17 * a - 7 * u[i])
        rows.append(np.stack([np.full(seg, x[i]), y[i] - 0.12 - deep[i] * np.cos(a) * groove, z[i] + tall[i] * np.sin(a) * groove], 1))
    p = grid_part("Moustache", np.array(rows), "Moustache", (0, 0, 1, 1), closed=True, group="Head")
    fix_tube(p, n, seg)
    p.w = np.zeros((len(p.v), len(NAMES)))
    p.w[:, IDX["head"]] = 1
    # follow the lip in the face shapes
    d, i = cKDTree(v).query(p.v, k=6)
    g = 1 / np.maximum(d, 0.1)
    g /= g.sum(1, keepdims=True)
    p.shapes = {k: (q[i] * g[..., None]).sum(1) * [1, 1, 0.6] for k, q in head_part.shapes.items()}
    return [p]


def lay_braid(hair, dressed, j):
    """A long braid rests on the back instead of swinging with the head like a stick."""
    neck, chest = j["neck01____head"][2], j["spine02____head"][2]
    low = (hair.v[:, 2] < neck + 3) & (hair.v[:, 1] > j["neck01____head"][1])
    if not low.any():
        return
    zs = np.linspace(hair.v[low, 2].min(), neck + 3, 24)
    shift = []
    for z in zs:
        m = low & (np.abs(hair.v[:, 2] - z) < 2.5)
        x = np.median(hair.v[m, 0])
        back = max((h[0][1] for h in (dressed.bvh.ray_cast(Vector((x + d, 80, z)), Vector((0, -1, 0))) for d in (-2, 0, 2)) if h[0] is not None), default=-99)
        shift.append(back + 0.5 - hair.v[m, 1].min())
    shift = blur(np.array(shift), 4)
    f = np.interp(hair.v[:, 2], zs, shift) * np.clip((neck + 6 - hair.v[:, 2]) / 5, 0, 1)
    hair.v[:, 1] += np.where(hair.v[:, 1] > j["neck01____head"][1], f, 0)
    k = np.clip((neck + 5 - hair.v[:, 2]) / 9, 0, 1) * (hair.v[:, 1] > j["neck01____head"][1])
    m = np.clip((neck - 6 - hair.v[:, 2]) / (neck - 6 - chest), 0, 1)
    hair.w[:] = 0
    hair.w[:, IDX["head"]] = 1 - k
    hair.w[:, IDX["spine_05"]] = k * (1 - m)
    hair.w[:, IDX["spine_04"]] = k * m


# ---------------------------------------------------------------- assembly

def build_parts(c):
    p = mh.morph(body_weights(c))
    faces_p = {k: mh.morph(body_weights(c, f)) for k, f in FACES.items()}
    bw = base_weight_matrix()
    j = joints(p)
    parts, hidden = [], set()

    outfit, d = proxy("Outfit", "proxies/outfit_male_casualsuit01.pack", "Outfit", p, {}, bw)
    hidden |= d
    # shirt and trousers share one mesh and texture; split them by their place in the texture
    u = np.array([q.mean(0) for q in outfit.uv])
    legs = (u[:, 0] > 0.355) & (u[:, 0] < 0.715)
    shirt = Part("Shirt", outfit.v, outfit.f, list(outfit.uv), "Shirt", outfit.w).keep(~legs)
    trousers = Part("Trousers", outfit.v, outfit.f, list(outfit.uv), "Trousers", outfit.w).keep(legs)
    fv = mh.BASE["faceVerts"].reshape(-1, 4)
    real = mh.BASE["regions"] != 255
    pos = to_cm(p)
    tailor(shirt, Surface([Part("Bare", pos, fv[real[fv].all(1)], [], "Skin", bw)]), j, c["slim"], c["waist"])
    cuffs = [rolled_cuff(shirt, j, s) for s in (1, -1)]
    shoes, d = proxy("Boots", "proxies/shoes_shoes01.pack", "Leather", p, {}, bw)
    hidden |= d
    sock = np.array([q.mean(0)[0] > 0.83 and q.mean(0)[1] > 0.735 for q in shoes.uv])
    shoes.keep(~sock)

    # body: keep the head, open collar, forearms and hands
    show = np.ones(len(pos), bool)
    show[list(hidden)] = False
    for s, m in ((1, ".L"), (-1, ".R")):
        e, wr = j[f"lowerarm01{m}____head"], j[f"wrist{m}____head"]
        ax = (wr - e) / np.linalg.norm(wr - e) ** 2
        show |= (pos[:, 0] * s > abs(e[0]) - 8) & ((pos - e) @ ax > CUFF - 0.3)
    fu = mh.BASE["uvs"].reshape(-1, 2)[mh.BASE["faceUVs"].reshape(-1, 4)]
    shapes = {k: to_cm(q) - pos for k, q in faces_p.items()}
    skin = Part("Skin", pos, fv, list(fu), "Skin", bw, "Body", shapes)
    skin.keep([real[q].all() and show[q].all() for q in fv])
    neck_z = j["neck02____head"][2]
    is_head = np.array([skin.v[q][:, 2].mean() > neck_z - 1.5 and abs(skin.v[q][:, 0].mean()) < 14 for q in skin.f])
    head = Part("Head", skin.v, skin.f, list(skin.uv), "Skin", skin.w, "Head", skin.shapes).keep(is_head)
    full = Part("SkinAll", skin.v, skin.f, list(skin.uv), "Skin", skin.w)
    skin.keep(~is_head)
    skin.shapes = {}
    for part in cuffs:
        part.w = Surface([shirt, full]).weights(part.v)
    eyes, _ = proxy("Eyes", "proxies/eyes_low-poly.pack", "Eyes", p, faces_p, bw, "Head")
    eyes.shapes = {}
    brows, _ = proxy("Brows", f"proxies/{c['brow']}.pack", "Brows", p, faces_p, bw, "Head")
    lashes, _ = proxy("Lashes", "proxies/eyelashes_eyelashes02.pack", "Lashes", p, faces_p, bw, "Head")
    hair, _ = proxy("Hair", f"proxies/{c['hair']}.pack", "Hair", p, faces_p, bw, "Head")
    hair.shapes = {}
    for q in (eyes, brows, lashes, hair):
        q.w[:] = 0
        q.w[:, IDX["head"]] = 1
    for side in (-1, 1):       # fuller brows
        m = brows.v[:, 0] * side > 0
        mid = brows.v[m, 2].mean()
        brows.v[m, 2] = mid + (brows.v[m, 2] - mid) * c["brow_size"] + 0.12
        brows.v[m, 1] -= 0.05

    # the apron hangs on the torso and legs, so leave the arms out of its ray casts
    arms = [IDX[b] for b in NAMES if b[:-2] in ("upperarm", "lowerarm", "lowerarm_twist_01", "hand") or b.startswith(tuple(FINGERS))]
    torso = [Part(q.name, q.v, q.f, list(q.uv), q.mat, q.w).keep([q.w[f][:, arms].sum(1).max() < 0.45 for f in q.f]) for q in (shirt, trousers, full)]
    cloth = Surface(torso)
    top = head.v[:, 2].max()
    hat, hc, tilt = straw_hat(np.concatenate([head.v, hair.v[(hair.v[:, 2] < top - 3) & (hair.v[:, 1] < head.v[:, 1].max() + 1.0)]]), j, top + 1.4)
    # hair under the crown would poke through, so tuck it in
    rel = hair.v - hc
    zz = rel[:, 2] * math.cos(tilt) - rel[:, 1] * math.sin(tilt) if False else rel[:, 2] + rel[:, 1] * math.sin(-tilt)
    hair.keep([not (zz[q] > 1.6).all() for q in hair.f])
    if c["moustache"]:
        lashes.keep([False] * len(lashes.f))      # full lashes read as make-up on him
    parts += [q for q in (shirt, trousers, *cuffs, shoes, skin, head, eyes, brows, lashes, hair, *hat) if q.f]
    parts += apron(cloth, j, c["sex"] == "female")
    # thin the trousers under the apron so that they never show through it
    waist, knee = j["spine04____head"][2] + 1, j["lowerleg01.L____head"][2]
    nor = normals(trousers.v, trousers.f)
    under = np.clip(1.25 - np.abs(np.arctan2(trousers.v[:, 0], -(trousers.v[:, 1] - 3))), 0, 0.25) * 4
    under *= np.clip((trousers.v[:, 2] - knee - 7) / 6, 0, 1) * np.clip((waist + 2 - trousers.v[:, 2]) / 3, 0, 1) * (nor[:, 1] < 0.3)
    trousers.v -= nor * (under * 1.1)[:, None]
    scarf = neckerchief(Surface([full]), Surface([full, torso[0]]), j)
    for q in scarf:
        q.f = [list(f) for f in q.f]
    parts += scarf
    lay_braid(hair, Surface([torso[0], *[q for q in parts if q.name == "Strap"], *scarf]), j)
    if c["moustache"]:
        parts += moustache(head)
    floor = shoes.v[:, 2].min()
    for q in parts:
        q.v[:, 2] -= floor
    return parts, {k: v - np.array([0, 0, floor]) for k, v in j.items()}


def armature(name, j):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new("Armature", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    for n, (parent, h, t) in BONES.items():
        b = eb.new(n)
        if n == "root":
            b.head, b.tail = (0, 0, 0), (0, 0, 10)
            continue
        b.head, b.tail = Vector(j[h]), Vector(j[t])
        b.parent = eb[parent]
        b.roll = 0
    # stable rolls: knees and elbows bend about local X
    for n in BONES:
        b = eb[n]
        if n[:-2] in ("upperarm", "lowerarm", "lowerarm_twist_01", "hand", "clavicle") or any(n.startswith(f) for f in FINGERS):
            b.align_roll(Vector((0, 0, 1)))
        elif n != "root":
            b.align_roll(Vector((0, -1, 0)))

    def add(n, parent, head, tail):
        b = eb.new(n)
        b.head, b.tail, b.use_deform = Vector(head), Vector(tail), False
        b.parent = eb[parent]

    for s, m, prop in (("_r", ".R", "HandProp_R"), ("_l", ".L", "HandProp_L")):
        # grip point in the palm; the prop bone points out of the thumb side of the fist
        wr, mid, idx, pin = j[f"wrist{m}____head"], j[f"finger3-1{m}____head"], j[f"finger2-1{m}____head"], j[f"finger5-1{m}____head"]
        out = (idx - pin) / np.linalg.norm(idx - pin)
        along = (mid - wr) / np.linalg.norm(mid - wr)
        palm = np.cross(along, out) * (1 if s == "_l" else -1)
        grip = wr + (mid - wr) * 0.85 + palm * 3.0
        add(prop, "hand" + s, grip, grip + out * 8)
    add("CarryProp", "spine_04", (0, -38, j["spine03____head"][2]), (0, -38, j["spine03____head"][2] + 10))
    add("ik_foot_root", "root", (0, 0, 0), (0, 0, 8))
    add("ik_hand_root", "root", (0, 0, 0), (0, 0, 8))
    add("ik_hand_gun", "ik_hand_root", eb["hand_r"].head, eb["hand_r"].tail)
    for s in ("_l", "_r"):
        add("ik_foot" + s, "ik_foot_root", eb["foot" + s].head, eb["foot" + s].tail)
        add("ik_hand" + s, "ik_hand_gun", eb["hand" + s].head, eb["hand" + s].tail)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def make_object(name, parts, mats, rig):
    v = np.concatenate([p.v for p in parts])
    faces, uv, mi, order, o = [], [], [], [], 0
    for p in parts:
        if p.mat not in order:
            order.append(p.mat)
        faces += [[i + o for i in q] for q in p.f]
        uv += p.uv
        mi += [order.index(p.mat)] * len(p.f)
        o += len(p.v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uv).astype("f4").ravel())
    me.polygons.foreach_set("material_index", mi)
    for m in order:
        me.materials.append(mats[m])
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    w = np.concatenate([p.w for p in parts])
    top = np.argsort(-w, 1)[:, :6]
    val = np.take_along_axis(w, top, 1)
    val = np.where(val < 0.004, 0, val)
    val /= val.sum(1, keepdims=True)
    groups = [ob.vertex_groups.new(name=n) for n in NAMES]
    for i in range(len(v)):
        for g, x in zip(top[i], val[i]):
            if x:
                groups[g].add([i], float(x), "REPLACE")
    keys = sorted({k for p in parts for k in p.shapes})
    if keys:
        ob.shape_key_add(name="Basis")
        for k in keys:
            d = np.concatenate([p.shapes.get(k, np.zeros_like(p.v)) for p in parts])
            sk = ob.shape_key_add(name=k)
            sk.data.foreach_set("co", (v + d).astype("f4").ravel())
            sk.value = 0
    ob.parent = rig
    ob.modifiers.new("Armature", "ARMATURE").object = rig
    return ob


def build(name, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length = 0.01
    c = CHARACTERS[name]
    parts, j = build_parts(c)
    mats = textures.materials(name, c, os.path.join(out, "Textures"))
    rig = armature("PlayerRig", j)
    body = make_object(f"SK_Player_{name.title()}_Body", [p for p in parts if p.group == "Body"], mats, rig)
    head = make_object(f"SK_Player_{name.title()}_Head", [p for p in parts if p.group == "Head"], mats, rig)
    tris = {o.name: sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (body, head)}
    print(name, tris, "height", round(max(p.v[:, 2].max() for p in parts), 1))
    return rig, body, head, j


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    for n in sys.argv[2:] or list(CHARACTERS):
        os.makedirs(os.path.join(out, "Textures"), exist_ok=True)
        build(n, out)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"Player_{n.title()}.blend"), compress=True)
