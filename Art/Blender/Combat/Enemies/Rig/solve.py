"""Skeleton maths for the monsters, in plain numpy: forward kinematics, leg solving and skin weights.

Model space, metres: X forward, Y left, Z up. Every bone carries one 4x4 "delta" that takes it from the bind pose to
the posed position, so rotations are given in model axes: +pitch tips forward and down, +yaw turns left, +roll
drops the right side.
"""
import numpy as np


def vec(*a):
    return np.array(a if len(a) > 1 else a[0], float)


def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v/n if n > 1e-9 else v*0


def rot(pitch=0, yaw=0, roll=0):
    """Degrees. Roll first, then pitch, then yaw."""
    p, y, r = np.radians([pitch, yaw, roll]); c, s = np.cos, np.sin
    P = np.array([[c(p), 0, s(p)], [0, 1, 0], [-s(p), 0, c(p)]]); Y = np.array([[c(y), -s(y), 0], [s(y), c(y), 0], [0, 0, 1]]); R = np.array([[1, 0, 0], [0, c(r), -s(r)], [0, s(r), c(r)]])
    return Y @ P @ R


def about(R, pivot, move=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = pivot - R @ pivot + np.asarray(move, float); return M


def put(M, p):
    return M[:3, :3] @ p + M[:3, 3]


def frame(d, n):
    """Axes from a bone direction and the normal of the plane it bends in."""
    d = unit(d); n = unit(n - d*np.dot(n, d)); return np.column_stack([d, n, np.cross(d, n)])


class Rig:
    """bones: name -> (parent, head, tail). legs: name -> dict(chain=[upper, lower, foot, toe], stretch)."""

    def __init__(self, bones, legs):
        self.bones = {k: (p, vec(h), vec(t)) for k, (p, h, t) in bones.items()}; self.legs = legs
        for L in legs.values():
            u, l, f = L["chain"][:3]; a, b, c, e = self.bones[u][1], self.bones[l][1], self.bones[f][1], self.bones[f][2]
            L["rest"] = (a, b, c, e); n = np.cross(b - a, c - b); L["n"] = unit(n) if np.linalg.norm(n) > 1e-6 else vec(0, 1, 0)

    def solve(self, body=None, fk=None, feet=None, body_bone="pelvis"):
        """body: (move, (pitch, yaw, roll)). fk: bone -> (pitch, yaw, roll) or ((pitch, yaw, roll), move), relative to its parent.
        feet: leg -> dict(at=position of the ball of the foot, pitch, yaw, toe). Returns bone -> delta matrix."""
        fk, feet, D = fk or {}, feet or {}, {}; ik = {b: k for k, L in self.legs.items() if k in feet for b in L["chain"]}
        for name, (parent, h, t) in self.bones.items():
            if name in ik:
                k = ik[name]
                if name == self.legs[k]["chain"][0]:
                    self.leg(D, k, D[parent], **feet[k])
                continue
            M = D[parent] if parent else np.eye(4)
            if name == body_bone and body:
                M = M @ about(rot(*body[1]), h, body[0])
            if name in fk:
                a = fk[name]; a, mv = a if np.ndim(a[0]) else (a, (0, 0, 0)); M = M @ about(rot(*a), h, mv)
            D[name] = M
        return D

    def leg(self, D, k, P, at, pitch=0, yaw=0, toe=0, bend=0.0):
        L = self.legs[k]; u, l, f = L["chain"][:3]; a, b, c, e = L["rest"]; RF = rot(pitch, yaw); at = np.asarray(at, float)
        A = put(P, a); C = at - RF @ (e - c); l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
        d = C - A; r = np.linalg.norm(d); lim = (l1 + l2)*0.996
        if r > lim:                                                   # too far: the heel comes along instead of the leg stretching
            C = A + d/r*lim; d = C - A; r = lim
        short = abs(l1 - l2)*1.004
        if r < short:                                                 # folded tighter than the bones allow, only happens in the air
            C = A + d/r*short; d = C - A; r = short
        # bend plane: the bind pose plane, carried by the body, turned to contain the new hip to ankle line
        n = P[:3, :3] @ L["n"]; h0 = unit(c - a); h1 = unit(d); n = unit(turn(P[:3, :3] @ h0, h1) @ n); n = unit(n - h1*np.dot(n, h1))
        cosa = np.clip((l1*l1 + r*r - l2*l2)/(2*l1*r), -1, 1); s = np.sqrt(1 - cosa*cosa); side = np.cross(n, h1)
        q = np.dot(b - a, np.cross(L["n"], h0)); B = A + h1*l1*cosa + side*l1*s*np.sign(q)
        for bone, p0, p1, q0, q1 in ((u, a, b, A, B), (l, b, c, B, C)):
            R = frame(q1 - q0, n) @ frame(p1 - p0, L["n"]).T; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = q0 - R @ p0; D[bone] = M
        M = np.eye(4); M[:3, :3] = RF; M[:3, 3] = C - RF @ c; D[f] = M
        for t in L["chain"][3:]:
            h = self.bones[t][1]; D[t] = D[self.bones[t][0]] @ about(rot(toe), h)


def turn(a, b):
    """Smallest rotation from direction a to b."""
    v = np.cross(a, b); c = np.dot(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K/(1 + c) if c > -0.9999 else np.diag([1, -1, -1.0])


def seg_dist(P, a, b):
    a, b = vec(a), vec(b); d = b - a; t = np.clip(((P - a) @ d)/max(d @ d, 1e-12), 0, 1); return np.linalg.norm(P - a - t[:, None]*d, axis=1)


def weights(V, edges, shapes, names, smooth=14, sharp=7.0, apart=()):
    """shapes: list of (bone, a, b, radius, side, rigid). A vertex follows the bone whose flesh it sits in: distance
    counts in units of the bone's own radius. Soft parts are then smoothed along the surface; rigid ones stay whole.
    apart: pairs of bone groups that only touch because of the bind pose. Nothing is shared between them, and the edges
    that join them come back as `torn`, so the caller can cut the mesh there."""
    W = np.full((len(V), len(names)), 9.0); idx = {n: i for i, n in enumerate(names)}; hard = np.full(len(V), 9.0); hard_of = np.zeros(len(V), int); every = np.full(len(V), 9.0)
    for bone, a, b, r, side, rigid in shapes:
        d = seg_dist(V, a, b)/r
        if side:
            d = d + np.clip(-side*V[:, 1]/r, 0, None)*2.5
        i = idx[bone]
        if rigid:
            m = d < hard; hard[m] = d[m]; hard_of[m] = i
        W[:, i] = np.minimum(W[:, i], d); every = np.minimum(every, d)
    torn = np.zeros(len(edges), bool); label = W.argmin(1)
    for A, B in apart:
        a, b = np.isin(label, [idx[n] for n in A]), np.isin(label, [idx[n] for n in B]); torn |= (a[edges[:, 0]] & b[edges[:, 1]]) | (b[edges[:, 0]] & a[edges[:, 1]])
        ia, ib = [idx[n] for n in A], [idx[n] for n in B]; W[np.ix_(a, ib)] = 99; W[np.ix_(b, ia)] = 99
    keep = edges[~torn]
    W = np.exp(-sharp*(W - W.min(1, keepdims=True))); W /= W.sum(1, keepdims=True)
    lock = hard <= every + 1e-6; W[lock] = 0; W[lock, hard_of[lock]] = 1
    from scipy.sparse import coo_matrix
    n = len(V); i = np.r_[keep[:, 0], keep[:, 1]]; j = np.r_[keep[:, 1], keep[:, 0]]; A = coo_matrix((np.ones(len(i)), (i, j)), (n, n)).tocsr(); deg = np.maximum(A.sum(1).A1 if hasattr(A.sum(1), "A1") else np.asarray(A.sum(1)).ravel(), 1)
    for _ in range(smooth):
        S = np.asarray(A @ W)/deg[:, None]; W[~lock] = 0.4*W[~lock] + 0.6*S[~lock]
    drop = np.argsort(W, 1)[:, :-4]; np.put_along_axis(W, drop, 0, 1); W[W < 0.01] = 0; return W/W.sum(1, keepdims=True), torn
