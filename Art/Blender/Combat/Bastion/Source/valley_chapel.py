"""Ruined chapel around the arena portal in L_Valley, laid stone by stone like the Bastion kit.

    python valley_chapel.py build <out> [Piece ...]     .fbx files and chapel_report.json, ivy as separate <Piece>Ivy files
    python valley_chapel.py render <out.jpg> <view>     preview with the portal arch in place

Every piece shares one origin: the middle of the chapel floor, plan (68, 64), front faces -y (south).
Footprint and heights follow the first-pass chapel of the valley build. Metres.
"""

import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bastion_kit as kit  # noqa: E402
from bastion_kit import ARCH_MOULD, CORNICE, ROLL, floor_field, rail, rubble  # noqa: E402
from masonry import Mesh, arch_half_width, arch_path, voussoirs  # noqa: E402

THICK = 0.98
DOOR = (0.0, 1.86, 3.6, 5.46, -1.0)                      # centre, half width, spring, apex, sill
WEST, EAST, SOUTH, NORTH = -6.2, 6.2, -7.49, 7.49        # outer wall faces
TOWER = (3.8, 6.0, 2.06)                                 # centre and half width
FRAME = 0.34                                             # width of the dressed stone round an opening
PIECES = {}


# Hidden boxes for walking and shots, (min, max) in chapel space. The wall gaps are too high to step over.
COLLISION = {
    "Podium": ((-6.5, -8.5, -2.6), (6.5, 8.5, 0)),
    "Front left": ((-6.2, -7.49, 0), (-1.9, -6.51, 5.8)),
    "Front right": ((1.9, -7.49, 0), (6.2, -6.51, 4.7)),
    "Front arch": ((-1.9, -7.49, 5.5), (1.9, -6.51, 7.4)),
    "Front buttress left": ((-6.03, -8.11, 0), (-5.17, -7.49, 5.0)),
    "Front buttress right": ((5.17, -8.11, 0), (6.03, -7.49, 4.6)),
    "West wall south": ((-6.6, -6.55, 0), (-5.22, -1.5, 4.5)),
    "West wall gap": ((-6.2, -1.5, 0), (-5.22, 1.6, 1.5)),
    "West wall north": ((-6.6, 1.6, 0), (-5.22, 6.55, 4.5)),
    "East wall south": ((5.22, -6.55, 0), (6.6, -1.6, 4.5)),
    "East wall gap": ((5.22, -1.6, 0), (6.2, 1.0, 2.4)),
    "East wall north": ((5.22, 1.0, 0), (6.6, 4.05, 4.5)),
    "Back wall": ((-6.2, 6.51, 0), (1.8, 7.49, 6.0)),
    "Tower": ((1.74, 3.94, 0), (5.86, 8.06, 15.5)),
    "Column 1": ((-4.05, -2.95, 0), (-3.35, -2.25, 1.7)),
    "Column 2": ((-4.05, 2.05, 0), (-3.35, 2.75, 0.9)),
    "Column 3": ((3.35, -2.95, 0), (4.05, -2.25, 2.4)),
    "Fallen drums": ((-3.4, 3.5, 0), (-1.2, 5.9, 0.6)),
}


def piece(fn):
    PIECES["".join(w.title() for w in fn.__name__.split("_"))] = fn
    return fn


def sub(m):
    return Mesh(int(m.rng.integers(1 << 30)))


# --- Walls --------------------------------------------------------------------
def _runs(xs, solid):
    flips = np.flatnonzero(np.diff(np.concatenate([[0], solid.astype(int), [0]])))
    return [(xs[a], xs[b - 1]) for a, b in zip(flips[::2], flips[1::2])]


def ragged_wall(m, x0, x1, top, openings=(), thick=THICK, z0=0.0, height=0.36, length=0.72):
    """Two-faced rubble wall whose broken top follows `top`, a list of (x, z) points."""
    rng = m.rng
    px, pz = np.array(top, float).T
    xs = np.arange(x0, x1 + 0.01, 0.12)
    limit = np.interp(xs, px, pz)
    rows = int(math.ceil((limit.max() - z0) / height))
    edges = z0 + np.arange(rows + 1) * height
    edges[1:] += rng.uniform(-0.05, 0.05, rows)
    leaf = thick / 2
    for i in range(rows):
        lo, hi = edges[i], edges[i + 1]
        mid = (lo + hi) / 2
        solid = limit >= hi - 0.12
        core = solid & (xs > x0 + 0.15) & (xs < x1 - 0.15) & (limit >= hi + 0.25)
        for cx, half, spring, apex, sill in openings:
            if mid > sill:
                for mask, edge in ((solid, FRAME), (core, 0.14)):       # the mortar runs on behind the dressed stones
                    w = float(arch_half_width(max(lo, sill), half + edge, spring, apex + edge))
                    if w > 0.01:
                        mask &= ~((xs > cx - w) & (xs < cx + w))
        for a, b in _runs(xs, core):
            if b - a > 0.2:
                m.box(a, b, 0.09, thick - 0.09, lo - 0.02, hi)
        for a, b in _runs(xs, solid):
            if b - a < 0.3:
                continue
            for side in (0, 1):
                cuts = [a]
                step = length * rng.uniform(0.45, 1.1)
                while cuts[-1] + step < b - 0.28:
                    cuts.append(cuts[-1] + step)
                    step = length * rng.uniform(0.6, 1.35)
                cuts.append(b)
                c, h = [], []
                for p, q in zip(cuts, cuts[1:]):
                    out = rng.uniform(-0.02, 0.045)
                    y = leaf / 2 - out if not side else thick - leaf / 2 + out
                    c.append(((p + q) / 2, y, mid + rng.uniform(-0.008, 0.008)))
                    h.append(((q - p) / 2 - 0.007, leaf / 2, (hi - lo) / 2 - 0.006))
                m.stones(c, h, bevel=0.045, wear=0.022, detail=5, tilt=0.008)
    # Loose stones left sitting on the break.
    slope = np.abs(np.gradient(limit, xs))
    for x, z, s in zip(xs, limit, slope):
        if s > 0.25 and rng.random() < 0.22:
            size = rng.uniform((0.13, 0.16, 0.08), (0.26, 0.3, 0.14))
            m.stones([(x, rng.uniform(0.3, thick - 0.3), z - 0.02)], [size], bevel=0.06, wear=0.04, detail=7,
                     yaw=np.array([rng.uniform(0, 3)]), tilt=0.12)


def frame(m, opening, thick=THICK, mould=True, base=None):
    """Dressed jambs and arch on both faces of an opening through the wall."""
    cx, half, spring, apex, sill = opening
    base = max(sill, 0) if base is None else base
    for flip in (0, 1):
        f = sub(m)
        x = -cx if flip else cx
        zs = np.linspace(base, spring, max(2, round((spring - base) / 0.42)) + 1)
        for s in (-1, 1):
            c, h = [], []
            for i, (lo, hi) in enumerate(zip(zs, zs[1:])):
                w = FRAME + (0.16 if (i + flip) % 2 else 0.0)
                c.append((x + s * (half + w / 2), thick / 4 - 0.03, (lo + hi) / 2))
                h.append((w / 2, thick / 4 + 0.03, (hi - lo) / 2 - 0.006))
            f.stones(c, h, bevel=0.05, wear=0.018, mat="Trim", detail=7)
        voussoirs(f, half, spring, apex, y=0, depth=thick / 2, thick=FRAME + 0.06, cx=x, proud=0.05,
                  count=max(7, round(math.pi * half / 0.38) // 2 * 2 + 1))
        if mould:
            f.sweep([(a * 0.8, b * 0.8) for a, b in ARCH_MOULD], arch_path(half + FRAME, spring, apex + FRAME, y=0.0, cx=x))
        m.extend(f, offset=(0, thick if flip else 0, 0), yaw=math.pi if flip else 0)
    if sill > 0:
        m.stones([(cx, thick / 2, sill - 0.09)], [(half + FRAME + 0.12, thick / 2 + 0.1, 0.1)], bevel=0.05, mat="Trim", detail=7)


def buttress(m, x, top, width=0.85, out=0.62):
    """Stepped buttress against the outer face (y = 0), with sloped weathering stones."""
    z, reach = -0.02, out
    while z < top - 0.2:
        h = min(m.rng.uniform(0.34, 0.44), top - z)
        if z > top * 0.55:
            reach = out * 0.62
        m.stones([(x, -reach / 2 + 0.06, z + h / 2)], [(width / 2 + m.rng.uniform(-0.02, 0.03), reach / 2 + 0.06, h / 2 - 0.006)],
                 bevel=0.06, wear=0.022, mat="Trim", detail=7)
        z += h
    for zz, r in ((top * 0.55 + 0.12, out), (top + 0.05, out * 0.62)):
        start = len(m.parts)
        m.stones([(0, 0, 0)], [(width / 2 + 0.06, r / 2 + 0.1, 0.09)], bevel=0.05, mat="Trim", detail=7)
        a = math.radians(32)

        def lean(v, zz=zz, r=r, a=a):
            return np.stack([v[:, 0] + x, v[:, 1] * math.cos(a) - v[:, 2] * math.sin(a) - r / 2 + 0.04,
                             v[:, 1] * math.sin(a) + v[:, 2] * math.cos(a) + zz], 1)
        m.transform(lean, start)


def quoins(m, x, y, z0, z1, sx, sy, size=0.42):
    """Big alternating corner stones. sx, sy: direction from the corner into the wall."""
    z, i = z0, 0
    while z < z1 - 0.1:
        h = min(size, z1 - z)
        a, b = ((0.44, 0.27) if i % 2 else (0.27, 0.44))
        m.stones([(x + sx * (a - 0.05), y + sy * (b - 0.05), z + h / 2)], [(a, b, h / 2 - 0.006)], bevel=0.055, wear=0.02, mat="Trim", detail=7)
        z, i = z + h, i + 1


def ivy(m, seeds, top, ends, y=-0.06, density=1.0):
    """Climbing ivy on a wall face at y = 0. seeds: x positions at the foot; top(x) and `ends` keep it on the wall."""
    rng, pos, ang = m.rng, [], []
    for x0 in seeds:
        for _ in range(int(9 * density)):
            x, z, a = x0 + rng.normal(0, 0.25), 0.0, rng.normal(0, 0.35)
            for step in range(int(rng.uniform(25, 95))):
                a = a * 0.93 + rng.normal(0, 0.2)
                x, z = x + math.sin(a) * 0.075, z + abs(math.cos(a)) * 0.075
                if z > top(x) - 0.1 or not ends[0] < x < ends[1]:
                    break
                for _ in range(3):
                    pos.append((x + rng.normal(0, 0.075), y - abs(rng.normal(0, 0.055)), z + rng.normal(0, 0.06)))
                    ang.append((rng.normal(0, 0.6), rng.uniform(0.15, 0.95), rng.normal(0, 0.45)))
    if not pos:
        return
    pos, ang = np.array(pos), np.array(ang)
    n = len(pos)
    size = rng.uniform(0.045, 0.095, n)[:, None]
    # Three-lobed leaf hanging down, folded along the midrib: 4 quads.
    leaf = np.array([(0, 0, 0), (0.55, 0.12, 0.25), (0.85, 0.2, -0.35), (0.4, 0.08, -0.55), (0, 0, -0.6), (0, 0.05, -1.35),
                     (-0.55, 0.12, 0.25), (-0.85, 0.2, -0.35), (-0.4, 0.08, -0.55)])
    quads = np.array([(0, 4, 2, 1), (4, 5, 3, 2), (0, 6, 7, 4), (4, 7, 8, 5)])
    p = leaf[None] * size[..., None]
    roll, lift, turn = ang.T
    c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
    p = np.stack([p[..., 0] * c - p[..., 2] * s, p[..., 1], p[..., 0] * s + p[..., 2] * c], -1)
    c, s = np.cos(lift)[:, None], np.sin(lift)[:, None]
    p = np.stack([p[..., 0], p[..., 1] * c + p[..., 2] * s, p[..., 2] * c - p[..., 1] * s], -1)
    c, s = np.cos(turn)[:, None], np.sin(turn)[:, None]
    p = np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)
    v = (p + pos[:, None]).reshape(-1, 3)
    k = len(leaf)
    m.add(v, (quads[None] + np.arange(n)[:, None, None] * k).reshape(-1, 4), "Leaf", np.repeat(rng.random(n), k), 0.8)


def tiles(m, half, z0, rise, missing=0.05):
    """Hipped roof of overlapping barrel tiles on a boarded deck."""
    rng = m.rng
    run = math.hypot(half, rise)
    pitch, length = 0.2, 0.4
    arc = np.linspace(0, math.pi, 8)
    for k in range(4):
        side = sub(m)
        rows = int(run / 0.31)
        for i in range(rows):
            d = i * 0.31
            w = half * (1 - d / run)
            n = int(w / pitch)
            for j in range(-n, n + 1):
                if rng.random() < missing:
                    continue
                r0, r1 = 0.105 * rng.uniform(0.94, 1.06), 0.088
                rows_v = []
                for t, r in ((0.0, r0), (length, r1)):
                    for shell in (1.0, 0.8):
                        rows_v.append(np.stack([np.cos(arc) * r * shell, np.full(8, t), np.sin(arc) * r * shell], 1))
                v = np.concatenate(rows_v)
                a = rng.normal(0, 0.03)
                v = np.stack([v[:, 0] * math.cos(a) - v[:, 1] * math.sin(a), v[:, 0] * math.sin(a) + v[:, 1] * math.cos(a),
                              v[:, 2] + 0.045 * (1 - v[:, 1] / length) + rng.uniform(0, 0.012)], 1)
                v += (j * pitch, d - 0.12, 0.02)
                q = [(b + e, b + e + 1, c + e + 1, c + e) for b, c in ((0, 16), (8, 0)) for e in range(7)]
                side.add(v, q, "Slate", None, 0.8)
        sl, cl = rise / run, half / run
        side.transform(lambda v: np.stack([v[:, 0], -half + v[:, 1] * cl - v[:, 2] * sl, z0 + v[:, 1] * sl + v[:, 2] * cl], 1))
        side.add([(-half, -half, z0), (half, -half, z0), (0.01, 0, z0 + rise), (-0.01, 0, z0 + rise)], [(0, 1, 2, 3)], "Slate", 0.3, 0.1)
        ridge = []
        for t in np.arange(0.02, 0.97, 0.3 / math.hypot(run, half)):
            ridge.append((-half * (1 - t), -half * (1 - t), z0 + rise * t + 0.09))
        d = np.array([half, half, rise]) / math.hypot(half, half, rise)
        for q0 in ridge:
            side.lathe([(0.12, 0), (0.1, 0.36)], sides=10, mat="Slate", wear=0.004)
            u = np.cross(d, (0, 0, 1))
            u /= np.linalg.norm(u)
            w = np.cross(u, d)
            side.transform(lambda v, q0=q0: np.array(q0) + v[:, :1] * u + v[:, 1:2] * w + v[:, 2:] * d, len(side.parts) - 1)
        m.extend(side, yaw=k * math.pi / 2)


# --- Pieces -------------------------------------------------------------------
@piece
def podium(m):
    """Stone platform with a moulded edge and broken paving. Solid down to 2.6 m below the floor."""
    x, y = 6.5, 8.5
    for k, (half, reach) in enumerate(((x, y), (y, x), (x, y), (y, x))):
        side = sub(m)
        ragged_wall(side, -half, half, [(-half, -0.14), (half, -0.14)], thick=0.6, z0=-2.6, height=0.4, length=0.95)
        rail(side, -half - 0.13, half + 0.13, -0.16, ROLL, scale=1.3)     # meets the next side at the corner
        xs = np.linspace(-half, half, round(half * 2 / 0.95) + 1)
        side.stones([((a + b) / 2, 0.28, -0.05) for a, b in zip(xs, xs[1:])], [((b - a) / 2 - 0.007, 0.36, 0.07) for a, b in zip(xs, xs[1:])],
                    bevel=0.05, wear=0.02, mat="Trim", detail=7, tilt=0.006)
        m.extend(side, offset=[(0, -reach, 0), (reach, 0, 0), (0, reach, 0), (-reach, 0, 0)][k], yaw=k * math.pi / 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            quoins(m, sx * (x + 0.03), sy * (y + 0.03), -2.6, -0.3, -sx, -sy)
    floor_field(m, -5.95, 5.95, -7.95, 7.95, z=0.0, size=0.85, lift=0.03, tilt=0.012, missing=0.05)


FRONT_TOP = [(-5.9, 6.0), (-4.6, 6.9), (-1.6, 8.95), (-1.1, 8.9), (-0.5, 8.0), (0.5, 7.6), (1.3, 6.9), (2.3, 6.75), (2.8, 5.7), (3.6, 4.9), (4.4, 4.7), (5.0, 5.5), (5.9, 5.9)]


@piece
def front(m):
    """West-front of the chapel: round doorway, two niches, half of the gable still standing."""
    f = sub(m)
    niches = [(s * 3.95, 0.5, 2.7, 3.2, 1.25) for s in (-1, 1)]
    ragged_wall(f, WEST, EAST, FRONT_TOP, [DOOR, *niches])
    frame(f, DOOR)
    for n in niches:
        frame(f, n, mould=False)
        cx, half, spring, apex, sill = n
        zs = np.linspace(sill, apex + 0.24, 12)                 # reaches in behind the arch stones, so no gap shows
        w = np.maximum(arch_half_width(zs, half + 0.24, spring, apex + 0.24), 0.02)
        f.add([(cx + s * a, 0.62, z) for a, z in zip(w, zs) for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(11)], "Stone", 0.5, 0.35)
    a, b = np.array((-5.95, 6.05)), np.array((-1.55, 9.05))      # surviving gable coping
    d = b - a
    ang, count = math.atan2(d[1], d[0]), 7
    for i in range(count):
        p = a + d * (i + 0.5) / count
        start = len(f.parts)
        f.stones([(0, 0, 0)], [(np.linalg.norm(d) / count / 2 - 0.01, THICK / 2 + 0.1, 0.1)], bevel=0.05, mat="Trim", detail=7, tilt=0.012)
        f.transform(lambda v, p=p: np.stack([p[0] + v[:, 0] * math.cos(ang) - v[:, 2] * math.sin(ang), v[:, 1] + THICK / 2,
                                             p[1] + v[:, 0] * math.sin(ang) + v[:, 2] * math.cos(ang)], 1), start)
    for x0, x1 in ((-5.9, -2.5), (2.5, 5.9)):
        rail(f, x0, x1, 4.0, ROLL, y=0.02, scale=1.1)
    for x, top in ((-5.6, 5.0), (5.6, 4.6)):
        buttress(f, x, top)
    ivy(f, (3.0, 4.6, 5.3), lambda x: np.interp(x, *zip(*FRONT_TOP)), (2.3, 5.9), density=1.3)
    ivy(f, (-5.1,), lambda x: 3.4, (-5.9, -4.6), density=0.8)
    m.extend(f, offset=(0, SOUTH, 0))


def side_wall(m, top, yaw, x, x0, x1, windows, piers, vines):
    f = sub(m)
    openings = [(cx, 0.48, 3.0, 3.48, 1.5) for cx in windows]
    ragged_wall(f, x0, x1, top, openings)
    for o in openings:
        frame(f, o, mould=False)
    for bx, h in piers:
        buttress(f, bx, h, out=0.4)          # stays on the platform
    ivy(f, vines, lambda v: np.interp(v, *zip(*top)), (x0, x1))
    m.extend(f, offset=(x, 0, 0), yaw=yaw)


@piece
def west_wall(m):      # local x runs north to south
    top = [(-6.55, 6.6), (-5.4, 6.3), (-4.4, 4.9), (-3.2, 4.5), (-2.3, 4.6), (-1.6, 2.6), (-0.6, 1.5), (0.6, 1.2), (1.5, 2.2), (2.2, 4.4), (3.6, 4.7), (4.6, 5.0), (6.55, 5.9)]
    side_wall(m, top, -math.pi / 2, WEST, -6.55, 6.55, (-3.3, 3.2), ((-5.0, 4.6), (-1.75, 2.5), (1.7, 2.2), (4.9, 4.4)), (-4.3, 4.2, 5.6))


@piece
def east_wall(m):      # local x runs south to north, up to the tower
    top = [(-6.55, 5.9), (-5.2, 5.4), (-4.4, 4.7), (-2.4, 4.5), (-1.6, 3.1), (-0.8, 2.4), (0.2, 2.9), (1.0, 4.4), (2.4, 5.4), (4.05, 6.4)]
    side_wall(m, top, math.pi / 2, EAST, -6.55, 4.05, (-3.3, 1.9), ((-5.0, 4.4), (-0.7, 2.2), (3.2, 5.2)), (-4.6, 0.6))


@piece
def back_wall(m):      # local x runs east to west
    top = [(-1.8, 7.6), (-0.6, 7.3), (0.6, 7.5), (1.6, 7.0), (2.4, 6.0), (3.2, 5.8), (4.2, 6.9), (5.0, 6.8), (5.9, 6.6)]
    f = sub(m)
    window = (0.0, 0.95, 4.2, 5.15, 1.7)
    ragged_wall(f, -1.8, EAST, top, [window])
    frame(f, window)
    for x, z in ((3.0, 4.2), (5.6, 4.9)):
        buttress(f, x, z)
    ivy(f, (3.6, 4.6), lambda x: np.interp(x, *zip(*top)), (1.5, 5.9))
    m.extend(f, offset=(0, NORTH, 0), yaw=math.pi)


@piece
def bell_tower(m):
    """Square tower with string courses, an open belfry with its bell, and a barrel-tiled roof."""
    t, h = sub(m), TOWER[2]
    base, belfry, eaves = 10.4, 10.62, 13.7
    for k in range(4):
        f = sub(m)
        slit = (0.0, 0.2, 7.6, 7.8, 6.6)
        ragged_wall(f, -h + 0.16, h - 0.16, [(-h, base), (h, base)], [slit], thick=0.7, height=0.38)
        frame(f, slit, thick=0.7, mould=False)
        f.box(-0.3, 0.3, 0.5, 0.6, 6.5, 8.0, exposure=0.0)
        for z in (5.3, base + 0.04):
            rail(f, -h - 0.12, h + 0.12, z, CORNICE if z > 6 else ROLL, scale=1.0 if z > 6 else 1.2)
        arch = (0.0, 0.92, belfry + 1.55, belfry + 2.47, 0)
        ragged_wall(f, -h + 0.16, h - 0.16, [(-h, eaves), (h, eaves)], [arch], thick=0.62, z0=belfry, height=0.34, length=0.6)
        frame(f, arch, thick=0.62, base=belfry, mould=False)
        f.stones([(0, 0.3, belfry + 0.05)], [(h, 0.42, 0.09)], bevel=0.05, mat="Trim", detail=7)
        rail(f, -h - 0.2, h + 0.2, eaves + 0.05, CORNICE, scale=1.35)
        xs = np.linspace(-h, h, 6)
        f.stones([((a + b) / 2, 0.26, eaves + 0.14) for a, b in zip(xs, xs[1:])], [((b - a) / 2 - 0.006, 0.5, 0.1) for a, b in zip(xs, xs[1:])], bevel=0.04, mat="Trim", detail=7)
        t.extend(f, offset=[(0, -h, 0), (h, 0, 0), (0, h, 0), (-h, 0, 0)][k], yaw=k * math.pi / 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            quoins(t, sx * h, sy * h, 0, base, -sx, -sy)
            quoins(t, sx * h, sy * h, belfry + 0.1, eaves, -sx, -sy, size=0.36)
    t.box(-h + 0.3, h - 0.3, -h + 0.3, h - 0.3, belfry - 0.2, belfry + 0.02, exposure=0.5)
    tiles(t, h + 0.42, eaves + 0.2, 1.75)
    t.lathe([(0.16, eaves + 1.85), (0.2, eaves + 2.0), (0.09, eaves + 2.1), (0.12, eaves + 2.2), (0.02, eaves + 2.32)], sides=14)
    for a, b in (((0, 0, eaves + 2.2), (0.022, 0.022, 0.62)), ((0, 0, eaves + 2.98), (0.24, 0.022, 0.022))):
        t.stones([(a[0], a[1], a[2] + (b[2] if b[2] > 0.1 else 0))], [b], bevel=0.008, wear=0.003, mat="Iron")
    z = belfry + 0.75
    t.lathe([(0.0, z + 0.86), (0.16, z + 0.84), (0.23, z + 0.72), (0.27, z + 0.4), (0.36, z + 0.14), (0.45, z), (0.41, z + 0.01), (0.32, z + 0.16), (0.2, z + 0.7)], sides=28, mat="Iron", wear=0.003)
    t.lathe([(0.03, z + 0.7), (0.03, z + 0.05), (0.07, z), (0.06, z - 0.08), (0.0, z - 0.1)], sides=10, mat="Iron", wear=0.002)
    t.stones([(0, 0, z + 0.98)], [(1.6, 0.11, 0.12)], bevel=0.03, mat="Iron", detail=7)
    m.extend(t, offset=(TOWER[0], TOWER[1], 0))
    f = sub(m)
    ivy(f, (-1.4, 1.2), lambda x: 6.5, (-h, h), density=1.2)
    m.extend(f, offset=(TOWER[0] + h, TOWER[1], 0), yaw=math.pi / 2)


@piece
def debris(m):
    """Fallen stone in the nave and round the walls, two broken columns and a toppled one."""
    for x, y, h in ((-3.7, -2.6, 1.7), (-3.7, 2.4, 0.9), (3.7, -2.6, 2.4)):
        c = sub(m)
        c.stones([(0, 0, 0.12)], [(0.5, 0.5, 0.13)], bevel=0.05, mat="Trim", detail=7)
        c.lathe([(0.44, 0.24), (0.46, 0.32), (0.38, 0.4), (0.4, 0.47), (0.33, 0.55)], sides=28)
        z = 0.55
        while z < h:
            d = min(0.62, h - z + 0.08)
            c.lathe([(0.0, z), (0.31, z + 0.01), (0.335, z + 0.04), (0.33, z + d - 0.05), (0.305, z + d - 0.01), (0.0, z + d + c.rng.uniform(-0.05, 0.08))], sides=28, wear=0.014)
            z += d
        m.extend(c, offset=(x, y, 0))
    for i, (x, y, a) in enumerate(((-2.2, 4.6, 0.5), (-1.6, 5.5, 0.9), (-3.0, 3.9, 0.35))):     # toppled drums
        c = sub(m)
        c.lathe([(0.0, -0.33), (0.31, -0.32), (0.33, -0.28), (0.33, 0.28), (0.31, 0.32), (0.0, 0.33)], sides=28, wear=0.014)
        c.transform(lambda v: np.stack([v[:, 2], v[:, 1], v[:, 0] + 0.31], 1))
        m.extend(c, offset=(x, y, 0), yaw=a)
    for x, y, n, sx, sy, size in ((-4.6, 0.4, 70, 1.6, 2.6, 0.36), (4.4, 0.0, 50, 1.4, 2.4, 0.33), (4.0, -5.4, 45, 2.0, 1.4, 0.3),
                                  (-1.0, 5.8, 35, 3.5, 1.0, 0.24), (-4.6, -5.6, 22, 1.2, 1.2, 0.2)):
        c = sub(m)
        rubble(c, n, sx, sy, size=(0.05, size))
        c.transform(lambda v, x=x, y=y: np.clip(v + (x, y, 0), (-6.0, -8.0, -9), (6.0, 8.0, 99)))
        m.extend(c)


# --- Preview ------------------------------------------------------------------
VIEWS = {   # camera (chapel space), target, field of view
    "far": ((-9, -31, 0.6), (0.4, 0, 5.2), 62),
    "near": ((-1.2, -14.5, 0.9), (0.3, 0, 4.4), 82),
    "nave": ((-0.4, -6.0, 1.7), (0.5, 4, 3.4), 90),
    "west": ((-19, -9, 1.2), (0, 1, 4.6), 66),
}


def _tint(materials):
    """Valley limestone, terracotta and leaf green instead of the Bastion's dark stone."""
    for name, gain in (("Stone", (3.1, 2.75, 2.25)), ("Trim", (2.75, 2.5, 2.05)), ("Slate", (6.0, 2.5, 1.35))):
        tree = materials[name].node_tree
        bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type, mix.inputs[0].default_value, mix.inputs[2].default_value = "MULTIPLY", 1.0, (*gain, 1)
        tree.links.new(bsdf.inputs["Base Color"].links[0].from_socket, mix.inputs[1])
        tree.links.new(mix.outputs[0], bsdf.inputs["Base Color"])


def materials():
    out = kit.make_materials()
    leaf = bpy.data.materials.new("M_BA_Leaf")
    leaf.use_nodes = True
    tree = leaf.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    vc, sep, ramp = tree.nodes.new("ShaderNodeVertexColor"), tree.nodes.new("ShaderNodeSeparateColor"), tree.nodes.new("ShaderNodeValToRGB")
    vc.layer_name = "Col"
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.018, 0.05, 0.012, 1), (0.10, 0.17, 0.035, 1)
    tree.links.new(vc.outputs[0], sep.inputs[0])
    tree.links.new(sep.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.5
    out["Leaf"] = leaf
    return out


def make(name, mats):
    mesh = Mesh(sum(map(ord, name)))
    PIECES[name](mesh)
    return mesh.to_object("SM_VC_" + name, mats)


def split_ivy(name, obj):
    """Ivy gets its own mesh, <Piece>Ivy: Nanite merges loose leaves into a few big triangles, so it must stay outside Nanite."""
    if "M_BA_Leaf" not in [m.name for m in obj.data.materials]:
        return [(name, obj)]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.mesh.separate(type="MATERIAL")
    parts = list(bpy.context.selected_objects)
    leaves = [o for o in parts if o.data.materials[0].name == "M_BA_Leaf"]
    stone = [o for o in parts if o not in leaves]
    bpy.ops.object.select_all(action="DESELECT")
    for o in stone:
        o.select_set(True)
    bpy.context.view_layer.objects.active = stone[0]
    bpy.ops.object.join()
    return [(name, stone[0]), (name + "Ivy", leaves[0])]


def build(out, only):
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, report = materials(), {}
    for name in only or PIECES:
        for part, obj in split_ivy(name, make(name, mats)):
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.export_scene.fbx(filepath=os.path.join(out, "SM_VC_" + part + ".fbx"), use_selection=True, mesh_smooth_type="FACE",
                                     colors_type="LINEAR", add_leaf_bones=False, bake_anim=False)
            lo, hi = np.array(obj.bound_box).min(0), np.array(obj.bound_box).max(0)
            report[part] = dict(triangles=len(obj.data.polygons) * 2, min=lo.round(2).tolist(), max=hi.round(2).tolist(),
                                materials=[mat.name for mat in obj.data.materials])
            print(part, report[part])
    if not only:
        json.dump(report, open(os.path.join(out, "chapel_report.json"), "w"), indent=1)


def render(path, view, size=(1600, 900), samples=32):
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, mats = bpy.context.scene, materials()
    _tint(mats)
    for name in PIECES:
        make(name, mats)
    for name, pos, scale in (("PortalArch", (0, -2, -0.02), (1, 1, 1)), ("StairsAltar", (0, -10.52, -1.2), (0.93, 0.5, 1))):
        obj = kit.make("SM_BA_" + name, mats)
        obj.location, obj.scale = pos, scale
    bpy.ops.mesh.primitive_plane_add(size=3.4, location=(0, -2, 2.2), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.scale = (0.98, 1.27, 1)
    bpy.context.object.data.materials.append(mats["Blight"])
    n = 160                                             # stand-in hillside, only for this preview
    g = np.linspace(-90, 90, n)
    gx, gy = np.meshgrid(g, g)
    out = np.clip(np.hypot(np.clip(np.abs(gx) - 6.5, 0, None), np.clip(np.abs(gy) - 9, 0, None)) / 12, 0, 1)
    gz = -1.2 + 0.03 * (gy + 9) * (gy < 40) + out * (np.sin(gx * 0.11) * np.cos(gy * 0.09) * 0.7) + np.clip(gy - 14, 0, None) * 0.25
    me = bpy.data.meshes.new("Hill")
    me.from_pydata(np.stack([gx, gy, gz], -1).reshape(-1, 3).tolist(), [], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)])
    grass = bpy.data.materials.new("Grass")
    grass.use_nodes = True
    grass.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.15, 0.03, 1)
    me.materials.append(grass)
    scene.collection.objects.link(bpy.data.objects.new("Hill", me))
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 4.2, (1.0, 0.87, 0.7), 0.012
    obj = bpy.data.objects.new("Sun", sun)
    obj.rotation_euler = (math.radians(50), 0, math.radians(-42))
    scene.collection.objects.link(obj)
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.62, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    eye, target, fov = VIEWS[view]
    cam = bpy.data.cameras.new("Cam")
    cam.angle = math.radians(fov)
    obj = bpy.data.objects.new("Cam", cam)
    obj.location = eye
    obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 4
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 92
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if args[0] == "build":
        build(os.path.abspath(args[1]), args[2:])
    else:
        render(os.path.abspath(args[1]), args[2])
