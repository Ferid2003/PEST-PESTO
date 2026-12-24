"""Animation for the player bodies.

Two kinds of clips, both baked onto the rig from build_player.py:
  recorded  motion capture (CMU database, see mhdata.clip): walk, run, side steps, turns, sitting
  authored  key poses solved with arm and leg IK: idle, jump, carrying, kitchen and farm work, using items

Units: cm for a 180 cm body, scaled to the character. The body faces -Y; +X is its left, Z is up.
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial.transform import Rotation as R

import build_player as B
import mhdata as mh

FPS = 30
FINGERS = B.FINGERS
SIDES = {"L": "_l", "R": "_r"}


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame(a, b):
    """Orthonormal frame with x along a and y as close to b as possible."""
    x = unit(a)
    y = unit(np.asarray(b, float) - x * np.dot(b, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def swing(a, b):
    a, b = unit(a), unit(b)
    c = np.cross(a, b)
    s, d = np.linalg.norm(c), float(np.dot(a, b))
    return R.identity() if s < 1e-8 else R.from_rotvec(c / s * math.atan2(s, d))


def euler(pitch=0, yaw=0, roll=0):
    """pitch bends forward, yaw turns to the body's left, roll leans to its left. Degrees."""
    return R.from_euler("z", yaw, degrees=True) * R.from_euler("x", pitch, degrees=True) * R.from_euler("y", roll, degrees=True)


def mix(a, b, t):
    return a * R.from_rotvec((a.inv() * b).as_rotvec() * t)


class Body:
    """Bind pose of one character plus a small world-space pose solver."""

    def __init__(self, rig, j):
        self.rig, self.j = rig, j
        self.bones = [b.name for b in rig.data.bones]
        self.parent = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
        self.head = {b.name: np.array(b.head_local) for b in rig.data.bones}
        self.tail = {b.name: np.array(b.tail_local) for b in rig.data.bones}
        self.mat = {b.name: np.array(b.matrix_local.to_3x3()) for b in rig.data.bones}
        self.k = self.head["head"][2] / 159.0
        self.hand, self.flex = {}, {}
        for s, n in SIDES.items():
            wr, mid = self.head["hand" + n], self.head["middle_01" + n]
            out = unit(self.head["index_01" + n] - self.head["pinky_01" + n])
            along = unit(mid - wr)
            palm = unit(np.cross(along, out) * (1 if s == "L" else -1))
            self.hand[s] = (along, palm, out)
            for f in FINGERS:
                d = unit(self.tail[f + "_02" + n] - self.head[f + "_01" + n])
                toward = palm if f != "thumb" else unit(palm * 0.55 - out * 0.85)
                self.flex[f + n] = unit(np.cross(d, toward))
        self.sole = {s: (self.head["foot" + n] * [1, 1, 0] + [0, 5.5 * self.k, 0], self.head["ball" + n] * [1, 1, 0]) for s, n in SIDES.items()}

    def fk(self, d, pelvis):
        """World joint positions from world rotation deltas."""
        pos = {}
        for b in self.bones:
            p = self.parent[b]
            if p is None:
                pos[b] = np.zeros(3)
            elif b == "pelvis":
                pos[b] = np.asarray(pelvis, float)
            else:
                pos[b] = pos[p] + d.get(p, R.identity()).apply(self.head[b] - self.head[p])
        return pos

    def limb(self, d, pos, up, low, end, target, pole, hinge_bind):
        """Two-bone IK. Returns the new middle joint."""
        a, b = np.linalg.norm(self.head[low] - self.head[up]), np.linalg.norm(self.head[end] - self.head[low])
        s = pos[up]
        v = np.asarray(target, float) - s
        ln = np.clip(np.linalg.norm(v), abs(a - b) + 0.5, (a + b) * 0.9985)
        x = unit(v)
        p = unit(np.asarray(pole, float) - x * np.dot(pole, x))
        c = np.clip((a * a + ln * ln - b * b) / (2 * a * ln), -1, 1)
        mid = s + x * a * c + p * a * math.sqrt(1 - c * c)
        e = s + x * ln
        hinge = unit(np.cross(mid - s, e - mid)) if c < 0.9999 else unit(np.cross(x, -p))
        du, dl = self.head[low] - self.head[up], self.head[end] - self.head[low]
        d[up] = R.from_matrix(frame(mid - s, hinge) @ frame(du, hinge_bind).T)
        d[low] = R.from_matrix(frame(e - mid, hinge) @ frame(dl, hinge_bind).T)
        return e

    def fingers(self, d, side, curl, spread=0.0, thumb=None):
        n = SIDES[side]
        for i, f in enumerate(FINGERS):
            c = (curl if thumb is None or f != "thumb" else thumb)
            up = d["hand" + n]
            if f != "thumb":
                up = up * R.from_rotvec(self.flex[f + n] * math.radians(c * 0.05 * max(0, i - 1)))
                d[f + "_metacarpal" + n] = up
            angles = (0.22 * c, 0.42 * c, 0.42 * c) if f == "thumb" else (c * (0.86 + 0.05 * i), c * 1.05, c * 0.7)
            if f != "thumb" and spread:
                up = up * R.from_rotvec(self.hand[side][1] * math.radians(spread * (i - 2.5) * (1 if side == "L" else -1)))
            for k, a in enumerate(angles):
                up = up * R.from_rotvec(self.flex[f + n] * math.radians(a))
                d[f"{f}_0{k + 1}{n}"] = up

    def finish(self, d):
        """Bones that follow others: forearm twist, IK targets and prop sockets."""
        for n in SIDES.values():
            ax = unit(self.head["hand" + n] - self.head["lowerarm" + n])
            rel = d["lowerarm" + n].inv() * d["hand" + n]
            q = rel.as_quat()
            tw = 2 * math.atan2(np.dot(q[:3], ax), q[3])
            tw = (tw + math.pi) % (2 * math.pi) - math.pi
            d["lowerarm_twist_01" + n] = d["lowerarm" + n] * R.from_rotvec(ax * tw * 0.6)
        for b in self.bones:
            if b not in d:
                p = self.parent[b]
                d[b] = d.get(p, R.identity()) if p and not b.startswith("ik_") else R.identity()

    def lowest(self, d, pos, s):
        n = SIDES[s]
        heel, ball = self.sole[s]
        f = pos["foot" + n] + d["foot" + n].apply(heel - self.head["foot" + n])
        t = pos["foot" + n] + d["foot" + n].apply(ball - self.head["foot" + n])
        return min(f[2], t[2])


# ---------------------------------------------------------------- recorded clips

def C(v):
    """Recording axes (Y up, Z forward) to Blender axes."""
    v = np.asarray(v, float)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def Cq(q):
    q = np.asarray(q, float)
    return R.from_quat(np.concatenate([C(q[..., :3]), q[..., 3:]], -1))


MOCAP = {"Hips": "pelvis", "Neck": "neck_01", "Head": "head"}
for _s, _n in (("Left", "_l"), ("Right", "_r")):
    MOCAP.update({_s + "Shoulder": "clavicle" + _n, _s + "Arm": "upperarm" + _n, _s + "ForeArm": "lowerarm" + _n, _s + "Hand": "hand" + _n,
                  _s + "UpLeg": "thigh" + _n, _s + "Leg": "calf" + _n, _s + "Foot": "foot" + _n})
NEXT = {"upperarm": "lowerarm", "lowerarm": "hand", "hand": "middle_01", "thigh": "calf", "calf": "foot"}


def recorded(body, name, loop=True, reverse=False, ground="clip", curl=24, arms_in=0.0, cut=None):
    c = mh.clip(name)
    n = c["rot"].shape[0]
    rate = (n - 1) / c["duration"]
    t0, t1 = cut or (0, c["duration"])
    count = max(2, int(round((t1 - t0) * FPS)))
    times = t0 + np.arange(count + (0 if loop else 1)) / count * (t1 - t0)
    at = {b: i for i, b in enumerate(c["bones"])}
    leg = np.linalg.norm(body.head["thigh_l"] - body.head["calf_l"]) + np.linalg.norm(body.head["calf_l"] - body.head["foot_l"])
    pre = {}
    for src, dst in MOCAP.items():
        q = R.identity()
        if src in c["dir"]:
            nxt = NEXT[dst[:-2]] + dst[-2:]
            q = swing(body.head[nxt] - body.head[dst], C(c["dir"][src]))
        if src in c["bias"]:
            q = Cq(c["bias"][src]) * q
        pre[src] = q
    out = []
    for t in times:
        x = min(t * rate, n - 1)
        i, u = int(x), x - int(x)
        i2 = min(i + 1, n - 1)
        r = {}
        for src in c["bones"]:
            a, b = Cq(c["rot"][i, at[src]]), Cq(c["rot"][i2, at[src]])
            r[src] = mix(a, b, u)
        d = {MOCAP[s]: r[s] * pre[s] for s in MOCAP}
        sp = [r["Spine"], mix(r["Spine"], r["Spine1"], 0.5), r["Spine1"], mix(r["Spine1"], r["Spine2"], 0.5), r["Spine2"]]
        for k, q in enumerate(sp):
            d[f"spine_0{k + 1}"] = q
        d["neck_02"] = mix(d["neck_01"], d["head"], 0.5)
        # keep the elbows and hands clear of the apron
        for s, sg in (("L", 1), ("R", -1)):
            if arms_in:
                q = R.from_euler("y", sg * arms_in, degrees=True)
                up = d["spine_05"]
                for b in ("upperarm", "lowerarm", "hand"):
                    d[b + SIDES[s]] = up * q * up.inv() * d[b + SIDES[s]]
            body.fingers(d, s, curl)
        hips = C(c["hips"][i] * (1 - u) + c["hips"][i2] * u) * leg
        out.append((d, hips))
    if reverse:
        out = out[::-1]
    # stand on the floor: the lowest sole over the clip touches it
    low = [min(body.lowest(d, body.fk(d, h), s) for s in "LR") for d, h in out]
    lift = -np.percentile(low, 8) if ground == "clip" else -np.array(low)
    res = []
    for k, (d, h) in enumerate(out):
        h = h + [0, 0, lift if np.isscalar(lift) else lift[k]]
        toes(body, d, h)
        body.finish(d)
        res.append((d, h))
    return res


def ground_speed(body, frames):
    """Speed (cm/s) at which the planted foot slides back in place: the pace at which feet don't skate."""
    pos = [body.fk(d, h) for d, h in frames]
    v = []
    for i in range(len(frames) - 1):
        low = {s: (body.lowest(frames[i][0], pos[i], s) + body.lowest(frames[i + 1][0], pos[i + 1], s)) / 2 for s in "LR"}
        s = min(low, key=low.get)
        if low[s] < 2.0 * body.k:
            a, b = pos[i]["foot" + SIDES[s]], pos[i + 1]["foot" + SIDES[s]]
            v.append(math.hypot(*(b - a)[:2]) * FPS)
    return float(np.median(v)) if v else 0.0


def toes(body, d, pelvis):
    """Toes stay flat while the heel lifts, and never dip under the floor."""
    pos = body.fk(d, pelvis)
    for n in SIDES.values():
        f = d["foot" + n]
        fwd = f.apply([0, -1, 0])
        yaw = R.from_euler("z", math.degrees(math.atan2(fwd[0], -fwd[1])), degrees=True)
        down = np.clip(-fwd[2] * 3, 0, 1)
        near = np.clip(1 - (pos["ball" + n][2] - body.head["ball" + n][2]) / (7 * body.k), 0, 1)
        d["ball" + n] = mix(f, yaw, down * near)


# ---------------------------------------------------------------- authored clips

def curve(keys, loop, kind="smooth"):
    """keys: a constant or [(time 0..1, value), ...]."""
    if not isinstance(keys, list):
        v = np.asarray(keys, float)
        return lambda t: v
    t = np.array([k[0] for k in keys], float)
    v = np.array([k[1] for k in keys], float)
    if loop:
        t = np.concatenate([t - 1, t, t + 1])
        v = np.concatenate([v, v, v])
    f = PchipInterpolator(t, v, axis=0) if kind == "smooth" else CubicSpline(t, v, axis=0)
    lo, hi = t[0], t[-1]
    return lambda x: f(np.clip(x, lo, hi))


STANCE = {"L": (11, 2.5, 0, 9), "R": (-11, -2.5, 0, -9)}   # x, y, z, yaw
HANG = {
    "L": dict(pos=(24.5, -5, 92), dir=(0.05, -0.2, -1), palm=(-1, 0.1, -0.1), pole=(0.5, 1, 0.1), curl=26),
    "R": dict(pos=(-24.5, -5, 92), dir=(-0.05, -0.2, -1), palm=(1, 0.1, -0.1), pole=(-0.5, 1, 0.1), curl=26),
}


def authored(body, spec):
    loop = spec.get("loop", True)
    count = int(round(spec["dur"] * FPS))
    ch = lambda key, default: curve(spec.get(key, default), loop)
    hip, hrot = ch("hip", (0, 0, 0)), ch("hrot", (0, 0, 0))
    spine, head = ch("spine", (3, 0, 0)), ch("head", (0, 0, 0))
    feet = {s: ch("foot" + s, STANCE[s]) for s in "LR"}
    fpitch = {s: ch("pitch" + s, 0.0) for s in "LR"}
    knee = {s: ch("knee" + s, (0.18 if s == "L" else -0.18, -1, 0)) for s in "LR"}
    hands = {}
    for s in "LR":
        h = {**HANG[s], **spec.get(s, {})}
        hands[s] = {k: curve(v, loop) for k, v in h.items() if k != "space"}
        hands[s]["space"] = h.get("space", "hang" if "pos" not in spec.get(s, {}) else "world")
    shrug = {s: ch("shoulder" + s, (0, 0)) for s in "LR"}
    real = spec.get("real", False)      # hand heights are real centimetres (counters, soil), not scaled to the body
    two = curve(spec["two"], loop) if "two" in spec else None      # left hand this far along the tool held in the right
    carry = curve(spec["carry"], loop) if "carry" in spec else None
    k = body.k
    base = body.head["pelvis"] + [0, 0, -1.2 * k]
    out = []
    for i in range(count + (0 if loop else 1)):
        t = i / count
        d = {}
        p, y, r = hrot(t)
        pelvis = base + np.asarray(hip(t)) * k
        d["pelvis"] = euler(p, y, r)
        sp, sy, sr = spine(t)
        cum = d["pelvis"]
        for b, w in zip(range(1, 6), (0.16, 0.22, 0.24, 0.22, 0.16)):
            cum = cum * euler(sp * w, sy * w, sr * w)
            d[f"spine_0{b}"] = cum
        hp, hy, hr = head(t)
        d["neck_01"] = cum * euler(hp * 0.3 - sp * 0.12, hy * 0.25, hr * 0.3)
        d["neck_02"] = d["neck_01"] * euler(hp * 0.3 - sp * 0.12, hy * 0.3, hr * 0.3)
        d["head"] = d["neck_02"] * euler(hp * 0.4 - sp * 0.12, hy * 0.45, hr * 0.4)
        tool = None
        for s, n in SIDES.items():
            sg = 1 if s == "L" else -1
            up, fw = shrug[s](t)
            d["clavicle" + n] = cum * R.from_euler("y", -sg * up, degrees=True) * R.from_euler("z", -sg * fw, degrees=True)
        pos = body.fk(d, pelvis)
        for s, n in reversed(SIDES.items()):
            fx, fy, fz, fyaw = feet[s](t)
            q = euler(float(fpitch[s](t)), fyaw)
            heel, ball = body.sole[s]
            ank = body.head["foot" + n]
            piv = ball if fpitch[s](t) > 0 else heel      # roll over the ball or the heel
            at = np.array([fx, fy, fz]) * k + [0, ank[1], 0]
            foot = R.from_euler("z", fyaw, degrees=True).apply(piv - ank * [1, 1, 0]) + at + q.apply(ank - piv)
            kp = R.from_euler("z", y * 0.5 + fyaw * 0.5, degrees=True).apply(knee[s](t))
            body.limb(d, pos, "thigh" + n, "calf" + n, "foot" + n, foot, kp, unit(np.array([1.0, 0, 0])))
            d["foot" + n] = q
            d["ball" + n] = R.from_euler("z", fyaw, degrees=True) if fpitch[s](t) > 0 else q
            h = hands[s]
            tgt = np.asarray(h["pos"](t), float) * ([k, k, 1] if real and h["space"] == "world" else k)
            hd, hpalm, pole = np.asarray(h["dir"](t)), np.asarray(h["palm"](t)), np.asarray(h["pole"](t))
            if "grip" in h:
                # fist round a handle: the thumb side points along `grip`, the palm follows
                u = unit(h["grip"](t))
                a = unit(hd - u * np.dot(hd, u))
                hd, hpalm = a, np.cross(a, u) * (1 if s == "L" else -1)
            to_grip = np.zeros(3)
            if "grip" in h and two is not None:
                # both hands on one handle: line up the palms, not the wrists
                turn = R.from_matrix(frame(hd, hpalm) @ frame(*body.hand[s][:2]).T)
                to_grip = turn.apply(body.head["HandProp_" + s] - body.head["hand" + n])
                if s == "L":
                    m5 = cum if h["space"] == "chest" else R.identity()
                    tgt = tool[0] + tool[1] * two(t) * k - m5.apply(to_grip)
            if h["space"] in ("hang", "chest"):
                # follow the upper body: offsets are measured on a standing body
                q5 = cum
                ref = body.head["spine_05"]
                if s == "L" and two is not None:
                    pass
                else:
                    tgt = pos["spine_05"] + q5.apply(tgt - ref) if h["space"] == "chest" else pos["spine_05"] + mix(R.identity(), q5, 0.55).apply(tgt - ref)
                m = q5 if h["space"] == "chest" else mix(R.identity(), q5, 0.55)
                hd, hpalm, pole = m.apply(hd), m.apply(hpalm), m.apply(pole)
            elif h["space"] == "head":
                qh = d["head"]
                tgt = pos["head"] + qh.apply(tgt - body.head["head"])
                hd, hpalm = qh.apply(hd), qh.apply(hpalm)
            bend = unit(np.cross(body.head["lowerarm" + n] - body.head["upperarm" + n], body.head["hand" + n] - body.head["lowerarm" + n]))
            wrist = body.limb(d, pos, "upperarm" + n, "lowerarm" + n, "hand" + n, tgt, pole, bend)
            al, pa, _ = body.hand[s]
            d["hand" + n] = R.from_matrix(frame(hd, hpalm) @ frame(al, pa).T)
            if s == "R" and two is not None:
                tool = (wrist + d["hand_r"].apply(body.head["HandProp_R"] - body.head["hand_r"]), d["hand_r"].apply(body.hand["R"][2]))
            body.fingers(d, s, float(h["curl"](t)), spread=float(h["spread"](t)) if "spread" in h else 0,
                         thumb=float(h["thumb"](t)) if "thumb" in h else None)
        body.finish(d)
        if carry is not None:
            ref = body.head["spine_05"]
            d["CarryProp"] = R.from_euler("z", y + sy, degrees=True)
            d["carry_at"] = pos["spine_05"] + cum.apply(np.asarray(carry(t), float) * k - ref)
        out.append((d, pelvis))
    return out


def aim_tool(body, frames, along, other, toward, moment):
    """Turn the right prop bone so that a tool (working end -Z, face +X) sits in the fist the way the clip needs it."""
    d = frames[int(moment * (len(frames) - 1))][0]
    rest = body.mat["HandProp_R"]
    bone = d["hand_r"].as_matrix() @ rest
    axis = {"x": 0, "y": 1, "z": 2}
    a = bone[:, 1] * (-1 if along[0] == "-" else 1)
    b = np.asarray(toward, float)
    b = unit(b - a * np.dot(a, b))
    i, j = axis[along[-1]], axis[other]
    k = 3 - i - j
    tool = np.zeros((3, 3))
    tool[:, i], tool[:, j] = a, b
    tool[:, k] = np.cross(tool[:, (k + 1) % 3], tool[:, (k + 2) % 3])
    upright = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # the game stands meshes up on the bone: Z along bone Y
    turn = R.from_matrix(rest @ bone.T @ tool @ upright.T @ rest.T)
    return [({**d, "HandProp_R": d["hand_r"] * turn}, p) for d, p in frames]


def bake(body, name, frames, loop):
    """Write the frames to an action on the rig; loops repeat their first frame at the end."""
    import bpy
    import clips
    rig = body.rig
    if name in clips.TOOLS:
        frames = aim_tool(body, frames, *clips.TOOLS[name])
    if loop:
        frames = frames + frames[:1]
    act = bpy.data.actions.new(name)
    rig.animation_data_create()
    rig.animation_data.action = act
    prev = {}
    for f, (d, pelvis) in enumerate(frames):
        pos = body.fk(d, pelvis)
        for b in body.bones:
            pb = rig.pose.bones[b]
            p = body.parent[b]
            m = body.mat[b]
            if b.startswith("ik_foot_") and b[-2:] in ("_l", "_r") or b in ("ik_hand_gun", "ik_hand_l", "ik_hand_r"):
                src = {"ik_foot_l": "foot_l", "ik_foot_r": "foot_r", "ik_hand_l": "hand_l"}.get(b, "hand_r")
                want = (d[src].as_matrix() @ body.mat[src], pos[src])
                if b in ("ik_hand_l", "ik_hand_r"):
                    pw = (d["hand_r"].as_matrix() @ body.mat["hand_r"], pos["hand_r"])
                    pb0, ph0 = body.mat["ik_hand_gun"], body.head["ik_hand_gun"]
                else:
                    pw, pb0, ph0 = (np.eye(3), np.zeros(3)), np.eye(3), np.zeros(3)
                rest = pb0.T @ m
                rest_t = pb0.T @ (body.head[b] - ph0)
                loc_m = pw[0].T @ want[0]
                loc_t = pw[0].T @ (want[1] - pw[1])
                q = Matrix((rest.T @ loc_m).tolist()).to_quaternion()
                pb.location = rest.T @ (loc_t - rest_t)
            else:
                dp = d[p].as_matrix() if p else np.eye(3)
                q = Matrix((m.T @ dp.T @ d[b].as_matrix() @ m).tolist()).to_quaternion()
                if b == "pelvis":
                    pb.location = m.T @ (np.asarray(pelvis) - body.head[b])
                if b == "CarryProp":
                    at = d.get("carry_at", pos[b])
                    pb.location = m.T @ dp.T @ (at - pos[b])
            if b in prev and prev[b].dot(q) < 0:
                q.negate()
            prev[b] = Quaternion(q)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
            if b in ("pelvis", "CarryProp") or b.startswith("ik_"):
                pb.keyframe_insert("location", frame=f, group=b)
    act.use_fake_user = True
    return act, len(frames)
