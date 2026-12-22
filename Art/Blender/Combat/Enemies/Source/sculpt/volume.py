"""Distance-field sculpting: build a creature from muscles, bones and plates, then turn it into one dense mesh.

A `Sculpt` is an ordered list of primitives. Each is blended into a voxel volume with its own smoothness `k`:
a small k leaves a crease between two muscles, a large k melts them together. Every primitive carries a material,
and swept shapes also carry a fibre direction, which the surface pass uses for muscle strands and horn grain.
Metres, Z up, facing +X, left side is +Y.
"""
import math
import numpy as np
from numba import njit, prange
from skimage.measure import marching_cubes

ADD, CUT = 0, 1
SWEEP, ELL, PLATE, BOX = 0, 1, 2, 3
NPAR = 24


def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float); return v/(np.linalg.norm(v) + 1e-12)


def curve(pts, n=6, vals=None):
    """Catmull-Rom through pts, n samples per span. `vals` (one per point) are interpolated alongside."""
    P = np.asarray(pts, float)
    if vals is not None:
        P = np.column_stack([P, np.asarray(vals, float)])
    if len(P) == 2:
        t = np.linspace(0, 1, n + 1)[:, None]; return P[0]*(1 - t) + P[1]*t
    Q = np.vstack([2*P[0] - P[1], P, 2*P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i-1:i+3]
        for t in np.arange(n)/n:
            out.append(0.5*(2*b + (c - a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t**3))
    out.append(P[-1]); return np.array(out)


def rot(fwd, up=(0, 0, 1)):
    """Local frame as rows: x = fwd, z as close to up as possible."""
    x = unit(fwd); u = np.asarray(up, float)
    if abs(np.dot(x, unit(u))) > 0.98:
        u = vec(1, 0, 0) if abs(x[0]) < 0.9 else vec(0, 1, 0)
    y = unit(np.cross(u, x)); return np.array([x, y, np.cross(x, y)])


class Sculpt:
    def __init__(self, seed=0):
        self.kind, self.par, self.mat, self.k, self.op, self.flay, self.box = [], [], [], [], [], [], []
        self.R, self.t = np.eye(3), np.zeros(3)                         # current pose frame, see pose()
        self.pts = []; self.npts = 0; self.rng = np.random.default_rng(seed)

    def pose(self, pivot=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, move=(0, 0, 0)):
        """Turn and shift everything added from now on (degrees; pitch leans forward). pose() alone resets."""
        y, p, r = np.radians([yaw, pitch, roll]); cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
        self.R = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        self.t = np.asarray(pivot, float) - self.R @ np.asarray(pivot, float) + np.asarray(move, float)

    def _add(self, kind, par, lo, hi, mat, k, op, flay):
        p = np.zeros(NPAR); p[:len(par)] = par
        self.kind.append(kind); self.par.append(p); self.mat.append(mat); self.k.append(k); self.op.append(op)
        self.flay.append(flay); self.box.append(np.r_[lo, hi])

    def sweep(self, pts, radii, mat, k=0.01, flat=None, ratio=1.0, n=6, op=ADD, flay=0.0, sym=False):
        """Tube through pts with a radius per point. flat/ratio squash it along the direction `flat`."""
        pts = np.asarray(pts, float); radii = np.broadcast_to(radii, len(pts))
        c = curve(pts @ self.R.T + self.t, n, radii); c[:, 3] = np.maximum(c[:, 3], 0.0008)
        f = self.R @ unit(flat) if flat is not None else unit(np.cross(c[-1, :3] - c[0, :3], (0.31, 0.77, 0.55)))
        seg = np.linalg.norm(np.diff(c[:, :3], axis=0), axis=1); along = np.r_[0, np.cumsum(seg)]
        self.pts.append(np.column_stack([c, along])); R = c[:, 3].max()*max(1, 1.0)
        self._add(SWEEP, [self.npts, len(c), *f, ratio, along[-1]], c[:, :3].min(0) - R, c[:, :3].max(0) + R, mat, k, op, flay)
        self.npts += len(c)
        if sym:
            m = vec(1, -1, 1)
            self.sweep(pts*m, radii, mat, k, None if flat is None else np.asarray(flat, float)*m, ratio, n, op, flay)

    def ell(self, c, r, mat, k=0.01, fwd=(1, 0, 0), up=(0, 0, 1), op=ADD, flay=0.0, sym=False):
        c = np.asarray(c, float); r = np.broadcast_to(np.asarray(r, float), 3); Q = rot(self.R @ np.asarray(fwd, float), self.R @ np.asarray(up, float)); R = r.max(); w = self.R @ c + self.t
        self._add(ELL, [*w, *Q.ravel(), *r], w - R, w + R, mat, k, op, flay)
        if sym:
            m = vec(1, -1, 1); self.ell(c*m, r, mat, k, np.asarray(fwd)*m, np.asarray(up)*m, op, flay)

    def plate(self, c, out, up, size, mat, bulge=0.5, th=0.012, taper=0.0, chip=0.15, k=0.004, power=2.6, ridge=0.0, sym=False):
        """Curved armour plate facing `out`; size = (half width, half height). taper narrows it towards `up`."""
        c = np.asarray(c, float); Q = rot(self.R @ np.asarray(out, float), self.R @ np.asarray(up, float)); w = self.R @ c + self.t; hw, hh = size; depth = bulge*min(hw, hh)
        R = 1.5*max(hw, hh) + depth + th
        self._add(PLATE, [*w, *Q.ravel(), hw, hh, depth, th, taper, chip, power, ridge, self.rng.uniform(0, 50)],
                  w - R, w + R, mat, k, ADD, 0.0)
        if sym:
            m = vec(1, -1, 1); self.plate(c*m, np.asarray(out)*m, np.asarray(up)*m, size, mat, bulge, th, taper, chip, k, power, ridge)

    def slab(self, c, fwd, up, half, mat, round_=0.004, edge=0.0, k=0.002, op=ADD):
        """Rounded box; half = (length, thickness, height). edge>0 grinds the lower side (-up) down to a blade."""
        c = self.R @ np.asarray(c, float) + self.t; Q = rot(self.R @ np.asarray(fwd, float), self.R @ np.asarray(up, float)); R = float(np.linalg.norm(half)) + round_
        self._add(BOX, [*c, *Q.ravel(), *half, round_, edge], c - R, c + R, mat, k, op, 0.0)

    def pack(self):
        return (np.array(self.kind, np.int64), np.array(self.par), np.array(self.mat, np.int64), np.array(self.k),
                np.array(self.op, np.int64), np.array(self.flay), np.array(self.box),
                np.vstack(self.pts) if self.pts else np.zeros((1, 5)))

    def mesh(self, voxel, pad=0.05):
        """Evaluate the volume and extract the surface. Returns (vertices, triangles, volume, origin)."""
        D = self.pack(); lo = D[6][:, :3].min(0) - pad; hi = D[6][:, 3:].max(0) + pad
        lo[2] = max(lo[2], -0.03)
        shape = np.ceil((hi - lo)/voxel).astype(int) + 1
        vol = np.full(tuple(shape), 0.2, np.float32)
        fill(vol, lo, voxel, *D)
        v, f, _, _ = marching_cubes(vol, 0.0, spacing=(voxel,)*3, gradient_direction='ascent')
        return v + lo, f.astype(np.int64), vol, lo


@njit(cache=True)
def _sweep(p, P, x, y, z):
    i0 = int(p[0]); n = int(p[1]); fx, fy, fz, ratio = p[2], p[3], p[4], p[5]
    inv = 1.0/ratio - 1.0
    best = 1e9; bu = bv = ba = br = 0.0
    for i in range(i0, i0 + n - 1):
        ax, ay, az, ar, al = P[i, 0], P[i, 1], P[i, 2], P[i, 3], P[i, 4]
        dx, dy, dz = P[i+1, 0] - ax, P[i+1, 1] - ay, P[i+1, 2] - az
        px, py, pz = x - ax, y - ay, z - az
        L2 = dx*dx + dy*dy + dz*dz + 1e-14
        t = (px*dx + py*dy + pz*dz)/L2
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        ox, oy, oz = px - t*dx, py - t*dy, pz - t*dz
        r = ar + (P[i+1, 3] - ar)*t
        if inv != 0.0:
            u = ox*fx + oy*fy + oz*fz
            ox += fx*u*inv; oy += fy*u*inv; oz += fz*u*inv
        d = math.sqrt(ox*ox + oy*oy + oz*oz) - r
        if d < best:
            best = d; ba = al + t*(P[i+1, 4] - al); br = r
            L = math.sqrt(L2); tx, ty, tz = dx/L, dy/L, dz/L
            bu = ox*fx + oy*fy + oz*fz
            bv = ox*(ty*fz - tz*fy) + oy*(tz*fx - tx*fz) + oz*(tx*fy - ty*fx)
    if inv != 0.0 and best > -br:
        best *= min(1.0, 0.5*(1.0 + ratio)) if ratio < 1 else 1.0
    return best, bu, bv, ba, br


@njit(cache=True)
def _wob(a, b, s):
    return (math.sin(a*2.1 + s) + math.sin(b*2.7 + 1.7*s + a) + 0.6*math.sin(a*5.3 - b*4.1 + s*3) + 0.4*math.sin(b*11.0 + a*7.0 + s))/3.0


@njit(cache=True)
def dist(kind, p, P, x, y, z):
    """Distance to one primitive plus its local coordinates (u, v across, a along, r size)."""
    if kind == SWEEP:
        return _sweep(p, P, x, y, z)
    dx, dy, dz = x - p[0], y - p[1], z - p[2]
    lx = p[3]*dx + p[4]*dy + p[5]*dz
    ly = p[6]*dx + p[7]*dy + p[8]*dz
    lz = p[9]*dx + p[10]*dy + p[11]*dz
    if kind == ELL:
        a, b, c = p[12], p[13], p[14]
        k0 = math.sqrt((lx/a)**2 + (ly/b)**2 + (lz/c)**2)
        k1 = math.sqrt((lx/(a*a))**2 + (ly/(b*b))**2 + (lz/(c*c))**2) + 1e-9
        return (k0*(k0 - 1.0)/k1 if k0 > 1e-4 else -min(a, b, c)), ly, lz, lx, min(a, b, c)
    if kind == PLATE:
        hw, hh, dep, th, tap, chip, pw, ridge, sd = p[12], p[13], p[14], p[15], p[16], p[17], p[18], p[19], p[20]
        v = lz/hh; w = hw*max(0.08, 1.0 - tap*(0.5 + 0.5*v)); u = ly/w
        rr = (abs(u)**pw + abs(v)**pw)**(1.0/pw)
        edge = (rr - 1.0 + chip*_wob(u*3, v*3, sd))*min(w, hh)*0.8
        q = min(1.6, (ly/hw)**2 + v*v)
        h = lx - dep*(1.0 - q) - ridge*max(0.0, 1.0 - abs(u)*2.2)
        slope = 1.0/math.sqrt(1.0 + (2*dep/min(hw, hh))**2*min(q, 1.0))
        d1 = abs(h)*slope - th*(1.0 - 0.45*min(1.0, rr*rr))
        return max(d1, edge), ly, lx, lz, hw
    hx, hy, hz, rd, eg = p[12], p[13], p[14], p[15], p[16]
    if eg > 0:
        t = min(1.0, max(0.0, (lz + hz)/(2*hz*eg))); hy = hy*(0.22 + 0.78*t); rd = min(rd, hy)
    qx, qy, qz = abs(lx) - hx + rd, abs(ly) - hy + rd, abs(lz) - hz + rd
    d = math.sqrt(max(qx, 0.0)**2 + max(qy, 0.0)**2 + max(qz, 0.0)**2) + min(max(qx, max(qy, qz)), 0.0) - rd
    return d, ly, lz, lx, hy


@njit(cache=True, parallel=True)
def fill(vol, lo, vx, kind, par, mat, K, op, flay, box, P):
    nx, ny, nz = vol.shape
    for i in range(len(kind)):
        m = 0.035 + K[i]
        a0 = max(0, int((box[i, 0] - m - lo[0])/vx)); a1 = min(nx, int((box[i, 3] + m - lo[0])/vx) + 2)
        b0 = max(0, int((box[i, 1] - m - lo[1])/vx)); b1 = min(ny, int((box[i, 4] + m - lo[1])/vx) + 2)
        c0 = max(0, int((box[i, 2] - m - lo[2])/vx)); c1 = min(nz, int((box[i, 5] + m - lo[2])/vx) + 2)
        k = K[i]
        for a in prange(a0, a1):
            for b in range(b0, b1):
                for c in range(c0, c1):
                    d = dist(kind[i], par[i], P, lo[0] + a*vx, lo[1] + b*vx, lo[2] + c*vx)[0]
                    o = float(vol[a, b, c])
                    if op[i] == ADD:
                        h = max(k - abs(o - d), 0.0)/k
                        vol[a, b, c] = min(o, d) - h*h*k*0.25
                    else:
                        d = -d; h = max(k - abs(o - d), 0.0)/k
                        vol[a, b, c] = max(o, d) + h*h*k*0.25


@njit(cache=True, parallel=True)
def locate(V, kind, par, mat, K, op, flay, box, P):
    """For every vertex: the owning primitive, the runner-up of another material, and the owner's local coordinates."""
    n = len(V); own = np.empty(n, np.int32); second = np.empty(n, np.int32)
    gap = np.empty(n, np.float32); loc = np.empty((n, 4), np.float32); cut = np.zeros(n, np.float32)
    fl = np.zeros(n, np.float32)
    for q in prange(n):
        x, y, z = V[q, 0], V[q, 1], V[q, 2]; d1 = d2 = 1e9; o1 = o2 = 0
        l0 = l1 = l2 = l3 = 0.0; ws = 1e-9; fs = 0.0
        for i in range(len(kind)):
            m = 0.045
            if (x < box[i, 0] - m or x > box[i, 3] + m or y < box[i, 1] - m or y > box[i, 4] + m
                    or z < box[i, 2] - m or z > box[i, 5] + m):
                continue
            d, u, v, a, r = dist(kind[i], par[i], P, x, y, z)
            if op[i] == CUT:
                if mat[i] < 0:
                    continue
                if abs(d) > 0.004:
                    continue
                d1 = abs(d) - 0.006; d2 = 0.0; o2 = o1; o1 = i; l0, l1, l2, l3 = u, v, a, r        # the wall this cut left behind
                continue
            w = math.exp(-max(d, 0.0)*45.0)*r; ws += w; fs += w*flay[i]
            if d < d1:
                if mat[i] != mat[o1] or d1 > 1e8:
                    d2 = d1; o2 = o1
                d1 = d; o1 = i; l0, l1, l2, l3 = u, v, a, r
            elif d < d2 and mat[i] != mat[o1]:
                d2 = d; o2 = i
        own[q] = o1; second[q] = o2; gap[q] = d2 - d1; fl[q] = fs/ws
        loc[q, 0] = l0; loc[q, 1] = l1; loc[q, 2] = l2; loc[q, 3] = l3
    return own, second, gap, loc, fl
