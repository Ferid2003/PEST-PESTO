"""Bastion arena kit: a ruined gothic fortress in modular pieces.

    python bastion_kit.py build <out> [Piece ...]     .fbx files and report.json
    python bastion_kit.py scene <out.jpg> <view>      the assembled arena, from the Unreal placement data

Layout and placements come from Unreal/Content/Python/arena_bastion_layout.py, so
the preview and the game level always match. With an installed Blender instead of
the bpy package:  blender -b --python bastion_kit.py -- build <out> Metres, 4 m grid, front faces -y.
"""

import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, *[".."] * 5, "Unreal", "Content", "Python"))

from masonry import Mesh, arch_half_width, arch_path, courses, voussoirs  # noqa: E402
from sculpt import add_field, sentinel, skull, spires  # noqa: E402

CORNICE = [(0, -0.22), (0.05, -0.2), (0.07, -0.12), (0.16, -0.05), (0.2, 0.03), (0.2, 0.12), (0.1, 0.17), (0, 0.2)]
ROLL = [(0, -0.1), (0.05, -0.09), (0.1, -0.04), (0.11, 0.02), (0.08, 0.08), (0, 0.1)]
ARCH_MOULD = [(0, -0.02), (0.05, 0), (0.07, 0.05), (0.03, 0.09), (0.08, 0.13), (0.12, 0.2), (0.06, 0.27), (0, 0.29)]
DOOR = (1.85, 2.2, 3.35)        # half width, spring, apex: just inside the 4 x 3.4 m collision opening
BAY = (1.6, 1.95, 3.25)
GATE = (3.8, 3.0, 5.9)

PIECES = {}


def piece(fn):
    PIECES["SM_BA_" + "".join(w.capitalize() for w in fn.__name__.split("_"))] = fn
    return fn


def pilaster(m, x, z0, z1, width=0.7, y=0.0, depth=0.5):
    courses(m, x - width / 2, x + width / 2, z0, z1, y=y, depth=depth, height=0.5, length=2, jitter=0.01, mat="Trim", bed=False)


def rail(m, x0, x1, z, profile=CORNICE, y=0.0, scale=1.0, mat="Trim"):
    xs = np.linspace(x0, x1, max(2, int((x1 - x0) / 0.25) + 1))
    m.sweep([(a * scale, b * scale) for a, b in profile], [(x, y, z) for x in xs], mat)


def corbels(m, x0, x1, z, count, y=0.0):
    xs = x0 + (np.arange(count) + 0.5) * (x1 - x0) / count
    for k, (out, h) in enumerate(((0.10, 0.14), (0.2, 0.14))):
        m.stones([(x, y + 0.15 - out / 2, z + k * 0.15) for x in xs], [(0.11, 0.15 + out / 2, h / 2)] * count, bevel=0.03, mat="Trim")


def wall_field(m, z1, openings=(), missing=0.0, piers=True):
    """Shared 4 m wall: battered plinth, recessed panel, pilasters on the grid line, cornice."""
    gaps = [(cx - w, cx + w) for cx, w, _, _, sill in openings if sill < 0.9]     # doors cut the plinth

    def runs(x0, x1):
        spans = [(x0, x1)]
        for a, b in gaps:
            spans = [s for p, q in spans for s in ((p, min(q, a)), (max(p, b), q)) if s[1] - s[0] > 0.05]
        return spans
    for a, b in runs(-2, 2):
        courses(m, a, b, 0, 0.9, y=0.0, depth=0.5, height=0.45, length=1.1, jitter=0.02, detail=7)
        rail(m, a, b, 0.95, ROLL, y=0.12, scale=1.2)
    courses(m, -2, 2, 0.95, z1 - 0.7, y=0.24, depth=0.4, height=0.43, length=0.85, opening=openings, jitter=0.06, missing=missing)
    if piers:
        for s in (-1, 1):
            pilaster(m, s * 1.83, 0.95, z1 - 0.7, 0.34, y=0.05)
    # Mortar core: closes the band behind the corbels and the joint with the floor.
    m.box(-2, 2, 0.26, 0.66, z1 - 0.8, z1 - 0.25)
    for a, b in runs(-2, 2):
        m.box(a, b, -0.25, 0.7, -0.4, -0.03)
    if not gaps:
        m.box(-2, 2, 0.86, 0.95, 0, z1 - 0.3)
    corbels(m, -2, 2, z1 - 0.78, 6, y=0.2)
    rail(m, -2, 2, z1 - 0.3, y=0.12, scale=1.3)
    courses(m, -2, 2, z1 - 0.32, z1, y=0.1, depth=0.6, height=0.32, length=1.0, jitter=0.03)


def blind_arch(m, cx, half, sill, spring, apex, y=0.24, deep=0.3, glow=False, bars=0):
    """Recessed lancet niche with a moulded edge."""
    voussoirs(m, half, spring, apex, y=y, depth=0.35, thick=0.22, cx=cx, proud=0.06)
    path = arch_path(half, spring, apex, y=y - 0.06, base=sill, cx=cx)
    m.sweep([(a * 0.7, b * 0.7) for a, b in ARCH_MOULD], path)
    rail(m, cx - half - 0.15, cx + half + 0.15, sill, ROLL, y=y, scale=1.1)
    zs = np.linspace(sill, apex, 14)
    w = arch_half_width(zs, half, spring, apex)
    v = [(cx + s * a, y + deep, z) for a, z in zip(w, zs) for s in (-1, 1)]
    m.add(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zs) - 1)], "Glow" if glow else "Stone", 0.5, 0.0)
    # Stone cheeks, so the depth of the niche is solid from every angle.
    edge = arch_path(half + 0.02, spring, apex + 0.02, y=0, base=sill, cx=cx)
    cheek = np.concatenate([edge + (0, d, 0) for d in (y + 0.05, y + deep)])
    n = len(edge)
    m.add(cheek, [(j, n + j, n + j + 1, j + 1) for j in range(n - 1)], "Stone", 0.4, 0.15)
    for x in np.linspace(cx - half, cx + half, bars + 2)[1:-1] if bars else ():
        top = max(z for z in np.linspace(spring, apex, 40) if arch_half_width(z, half, spring, apex) >= abs(x - cx) - 1e-6)
        m.lathe([(0.03, sill), (0.03, top)], (x, y + 0.12), 8, "Iron", wear=0.01)
    if bars:
        for z in np.linspace(sill, spring, 4)[1:]:
            m.stones([(cx, y + 0.12, z)], [(half, 0.018, 0.04)], bevel=0.01, wear=0.004, mat="Iron")
    if glow:        # iron tracery in front of the light
        m.sweep([(0, -0.05), (0.06, 0), (0, 0.05)], [(cx, y + 0.12, z) for z in np.linspace(sill, apex, 8)], "Iron")
        for z in np.arange(sill + 0.8, spring + 0.3, 0.9):
            m.sweep([(0, -0.035), (0.05, 0), (0, 0.035)], [(cx - half, y + 0.12, z), (cx, y + 0.12, z), (cx + half, y + 0.12, z)], "Iron")


@piece
def wall_a(m):
    wall_field(m, 10)
    rail(m, -2, 2, 4.35, scale=1.1, y=0.18)


@piece
def wall_b(m):
    lancets = [(s * 0.72, 0.42, 7.2, 8.0, 5.4) for s in (-1, 1)]
    wall_field(m, 10, lancets)
    for cx, half, spring, apex, sill in lancets:
        blind_arch(m, cx, half, sill, spring, apex, deep=0.55, bars=2)
    rail(m, -2, 2, 4.35, scale=1.1, y=0.18)


@piece
def wall_c(m):
    """Damaged: stones have fallen out of the panel."""
    wall_field(m, 10, missing=0.09)
    rail(m, -2, 2, 4.35, scale=1.1, y=0.18)
    rubble(m, 14, 1.5, 0.5, y=-0.35)


@piece
def wall_low(m):
    niche = [(0, 0.8, 3.2, 4.6, 1.3)]
    wall_field(m, 7, niche)
    blind_arch(m, *(0, 0.8, 1.3, 3.2, 4.6), deep=0.6, bars=5)


@piece
def wall_ruin(m):
    """Collapsed bay: solid to 7 m, then a broken edge. The rest of the kit's 10 m is open sky."""
    courses(m, -2, 2, 0, 0.9, y=0.0, depth=0.5, height=0.45, length=1.1, jitter=0.02, detail=7)
    rail(m, -2, 2, 0.95, ROLL, y=0.12, scale=1.2)
    rail(m, -2, 2, 4.35, scale=1.1, y=0.18)
    m.box(-2, 2, -0.25, 0.7, -0.4, -0.03)
    m.box(-2, 2, 0.86, 1.2, 0, 6.2)
    courses(m, -2, 2, 0.95, 6.2, y=0.24, depth=0.8, height=0.43, length=0.85, jitter=0.08, missing=0.05)
    edge = np.interp(np.arange(-1.75, 2, 0.5), [-2, -1.2, -0.2, 0.7, 1.3, 2], [9.7, 8.3, 6.7, 6.9, 8.4, 9.8])
    for x, top in zip(np.arange(-1.75, 2, 0.5), edge):          # stubs step down to the hole, front and back
        top += m.rng.uniform(-0.25, 0.25)
        for y in (0.24, 0.75):
            courses(m, x - 0.25, x + 0.25, 6.2, top - m.rng.uniform(0, 0.4), y=y, depth=0.5, height=0.4, length=0.5, jitter=0.1, bed=False, detail=7)
    m.stones([(x, 0.6, z) for x, z in ((-0.5, 6.95), (0.35, 7.0), (0.9, 7.35))], [(0.3, 0.3, 0.16), (0.26, 0.35, 0.15), (0.2, 0.24, 0.13)],
             bevel=0.06, wear=0.05, detail=7, yaw=np.array([0.3, 1.1, 0.6]), tilt=0.2)
    rubble(m, 60, 2.6, 0.9, y=-0.55, size=(0.08, 0.38))

def door_reveal(m, half, spring, apex, thick, wide=0.5):
    """Voussoirs on both faces plus the stone tunnel between them."""
    for s in (-1, 1):
        for y in (-0.02, 0.5):
            courses(m, min(s * half, s * (half + wide)), max(s * half, s * (half + wide)), 0, spring, y=y, depth=thick - 0.52,
                    height=0.4, length=2, jitter=0.01, mat="Trim", free=True)
    voussoirs(m, half, spring, apex, y=0, depth=0.55, thick=0.46, proud=0.04)
    m.sweep(ARCH_MOULD, arch_path(half + 0.46, spring, apex + 0.5, y=0.02))
    path = arch_path(half + 0.03, spring, apex + 0.03, n=16)
    rows = np.arange(0.45, thick + 0.01, 0.28)
    v = np.concatenate([path + (0, y, 0) for y in rows])
    v += np.stack([noise3(v, k) for k in range(3)], 1) * 0.02
    n = len(path)
    m.add(v, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)
              for i in range(len(rows) - 1) for j in range(n - 1)], "Stone", 0.4, 0.2)


def noise3(v, k):
    from masonry import noise
    return noise(v, 2.7, 40 + k)


def corner_pier(m, z1):
    """Square pier that closes the inner corner where two walls meet."""
    courses(m, -0.42, 0.42, -0.1, z1 - 0.1, y=-0.42, depth=0.84, height=0.5, length=2, jitter=0.01, mat="Trim", free=True, detail=7)
    for z, w, h in ((0.2, 0.5, 0.2), (z1 - 0.75, 0.47, 0.09), (z1 + 0.02, 0.52, 0.13)):
        m.stones([(0, 0, z)], [(w, w, h)], bevel=0.06, mat="Trim", detail=7)


@piece
def corner(m):
    corner_pier(m, 10)


@piece
def corner_low(m):
    corner_pier(m, 7)


@piece
def door_wall(m):
    half, spring, apex = DOOR
    wall_field(m, 10, [(0, half + 0.1, spring, apex + 0.1, 0)], piers=False)
    door_reveal(m, half, spring, apex, 1.05, 0.15)
    rail(m, -2, 2, 4.35, scale=1.1, y=0.18)
    blind_arch(m, 0, 0.5, 5.6, 7.4, 8.3)


@piece
def sealed_door(m):
    """Huge iron-bound door above the grand stair, 6 m wide and 5.7 m high. Stands against a wall."""
    half, spring, apex = 2.1, 2.4, 4.7
    for s in (-1, 1):
        x0, x1 = sorted((s * half, s * (half + 0.8)))
        courses(m, x0, x1, 0.3, spring, y=-0.3, depth=0.6, height=0.42, length=2, jitter=0.02, mat="Trim", free=True, detail=7)
        m.stones([(s * (half + 0.4), -0.05, 0.16)], [(0.52, 0.36, 0.16)], bevel=0.05, mat="Trim", detail=7)
        for k in range(2):
            m.lathe([(0.15, 0.32), (0.1, 0.45), (0.09, spring - 0.3), (0.13, spring - 0.22), (0.18, spring - 0.02)], (s * (half + 0.1 + 0.5 * k), -0.36), 14)
    voussoirs(m, half, spring, apex, y=-0.3, depth=0.6, thick=0.55, proud=0.05)
    voussoirs(m, half + 0.55, spring, apex + 0.7, y=-0.18, depth=0.45, thick=0.35, proud=0.0, mat="Stone")
    m.sweep(ARCH_MOULD, arch_path(half + 0.08, spring, apex + 0.1, y=-0.34))
    m.sweep([(a * 1.2, b * 1.2) for a, b in ARCH_MOULD], arch_path(half + 0.9, spring, apex + 1.08, y=-0.2))
    zs = np.linspace(0, apex + 0.05, 30)              # light that leaks around the planks
    w = arch_half_width(zs, half + 0.05, spring, apex + 0.05)
    m.add([(k * a, 0.12, z) for a, z in zip(w, zs) for k in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(29)], "Glow", 0.5, 0.3)
    edges = np.linspace(-half, half, 13)
    for a, b in zip(edges, edges[1:]):
        gap = m.rng.uniform(0.008, 0.03)
        inner = max(abs(a), abs(b))
        top = max([z for z in np.linspace(spring, apex, 60) if arch_half_width(z, half, spring, apex) >= inner - 0.12] or [spring])
        for z0, z1 in ((0.02, top),):
            if z1 - z0 > 0.1:
                m.stones([((a + b) / 2, 0.02 + m.rng.uniform(-0.015, 0.015), (z0 + z1) / 2)], [((b - a) / 2 - gap / 2, 0.06, (z1 - z0) / 2)], bevel=0.02, wear=0.01, mat="Iron", detail=7)
    for z in (0.55, 1.75, 2.95, 3.8):
        reach = float(arch_half_width(z, half, spring, apex))
        for s in (-1, 1):
            m.stones([(s * reach / 2, -0.07, z)], [(reach / 2 - 0.05, 0.03, 0.11)], bevel=0.015, wear=0.006, mat="Iron", detail=7)
            for x in np.arange(0.25, reach - 0.1, 0.36):
                m.crystal((s * x, -0.09, z), (s * x, -0.2, z), 0.055, "Iron", 6)
    ring = [(0.62 * math.sin(t), -0.16, 2.35 + 0.62 * math.cos(t)) for t in np.linspace(0, math.tau, 41)[:-1]]
    m.sweep([(0, -0.09), (0.07, -0.06), (0.1, 0), (0.07, 0.06), (0, 0.09)], ring, "Iron", closed=True)
    m.sweep([(0, -0.015), (0.015, 0), (0, 0.015)], [(x * 0.8, y, 2.35 + (z - 2.35) * 0.8) for x, y, z in ring], "Blight", closed=True)
    for k in range(5):                                # horned seal
        t = math.tau * k / 5
        m.horn([((0.6 + 0.65 * u) * math.sin(t + 0.5 * u * u), -0.16 - 0.25 * u * (1 - u), 2.35 + (0.6 + 0.65 * u) * math.cos(t + 0.5 * u * u)) for u in np.linspace(0, 1, 24)], 0.1)
    for s in (-1, 1):                                 # skull keystones at the springing
        head = Mesh(int(m.rng.integers(1 << 30)))
        add_field(head, skull, (-0.36, -0.42, -0.5), (0.36, 0.36, 0.42), 0.02, reach=0.06)
        m.extend(head, offset=(s * (half + 0.4), -0.42, spring + 0.22), scale=1.05)
    head = Mesh(int(m.rng.integers(1 << 30)))
    add_field(head, skull, (-0.36, -0.42, -0.5), (0.36, 0.36, 0.42), 0.02, reach=0.06)
    m.extend(head, offset=(0, -0.5, apex + 0.42), scale=1.7)
    for s in (-1, 1):
        m.horn([(s * (0.42 + 0.95 * math.sin(t * 1.7)), -0.42 - 0.1 * t, apex + 0.75 + 0.95 * t * t) for t in np.linspace(0, 1, 40)], 0.17)


@piece
def gate_wall(m):
    """12 m wide: the way out of the gatehouse, big enough for the boss."""
    half, spring, apex = GATE
    courses(m, -6, 6, 0, 9.3, y=0.12, depth=0.45, height=0.45, length=0.95, opening=[(0, half + 0.15, spring, apex + 0.15, 0)], jitter=0.06)
    door_reveal(m, half, spring, apex, 1.05, 0.75)
    for s in (-1, 1):
        pilaster(m, s * 5.4, 0, 9.3, 0.9, y=0.0)
        blind_arch(m, s * 4.6, 0.36, 6.2, 7.6, 8.4, y=0.12)
    for i in range(3):
        blind_arch(m, (i - 1) * 1.5, 0.45, 7.0, 7.9, 8.7, y=0.12, glow=True)
    m.box(-6, 6, 0.16, 0.6, 9.2, 9.75)
    corbels(m, -6, 6, 9.22, 18, y=0.1)
    rail(m, -6, 6, 9.7, scale=1.3)
    courses(m, -6, 6, 9.68, 10, y=0.0, depth=0.6, height=0.32, length=1.0)
    for i in range(11):                      # the raised portcullis
        x = -3.4 + i * 0.68
        top, bottom = 6.0, max(4.0, float(6.0 - 1.9 + abs(x) * 0.12))
        limit = [z for z in np.linspace(spring, apex, 40) if arch_half_width(z, half, spring, apex) > abs(x)]
        if limit and max(limit) > 4.4:
            m.lathe([(0.004, bottom), (0.07, bottom + 0.28), (0.05, bottom + 0.32), (0.05, top)], (x, 0.75), 8, "Iron")
    for z in (4.7, 5.3):
        w = float(arch_half_width(z, half, spring, apex))
        m.stones([(0, 0.75, z)], [(w, 0.035, 0.05)], bevel=0.015, wear=0.004, mat="Iron")


@piece
def merlon(m):
    courses(m, -1.0, 1.0, 0, 1.15, y=-0.1, depth=0.9, height=0.4, length=0.8, jitter=0.03, free=True)
    m.stones([(0, 0.35, 1.27)], [(1.12, 0.58, 0.12)], bevel=0.05, mat="Trim", detail=7)
    m.stones([(0, 0.35, 1.46)], [(0.8, 0.36, 0.1)], bevel=0.08, mat="Trim", detail=7)


@piece
def merlon_broken(m):
    courses(m, -1.0, 1.0, 0, 0.42, y=-0.1, depth=0.9, height=0.4, length=0.8, jitter=0.05, free=True, detail=7)
    courses(m, -1.0, 0.1, 0.42, 0.85, y=-0.1, depth=0.9, height=0.4, length=0.7, jitter=0.08, bed=False, detail=7)
    m.stones([(-0.55, 0.3, 1.0), (0.55, 0.2, 0.55)], [(0.35, 0.36, 0.15), (0.3, 0.3, 0.14)], bevel=0.06, wear=0.05, detail=7, tilt=0.15)
    m.stones([(0.3, 0.5, 0.5), (0.72, 0.55, 0.49), (-0.1, 0.1, 0.92)], [(0.1, 0.12, 0.08), (0.08, 0.07, 0.06), (0.12, 0.1, 0.07)], bevel=0.04, wear=0.04, detail=7, tilt=0.25)


def floor_field(m, x0, x1, y0, y1, z=0.0, size=0.78, lift=0.02, tilt=0.006, missing=0.0):
    rows = round((y1 - y0) / (size * 0.8))
    ys = np.linspace(y0, y1, rows + 1)
    c, h = [], []
    for i in range(rows):
        cuts = [x0]
        while cuts[-1] + size * 1.5 < x1:
            cuts.append(cuts[-1] + size * m.rng.uniform(0.7, 1.45))
        cuts.append(x1)
        for a, b in zip(cuts, cuts[1:]):
            if missing and m.rng.random() < missing:
                continue
            c.append(((a + b) / 2, (ys[i] + ys[i + 1]) / 2, z - 0.12 + m.rng.uniform(-lift, lift * 0.3)))
            h.append(((b - a) / 2 - 0.012, (ys[i + 1] - ys[i]) / 2 - 0.012, 0.12))
    m.stones(c, h, bevel=0.028, wear=0.012, detail=7, tilt=tilt)
    m.box(x0, x1, y0, y1, z - 0.3, z - 0.07)


@piece
def floor_a(m):
    floor_field(m, -2, 2, -2, 2)


@piece
def floor_b(m):
    floor_field(m, -2, 2, -2, 2, size=0.62, lift=0.035)


@piece
def floor_c(m):
    """Heaved and broken paving. Stays within 7 cm of flat, so the hidden floor still fits."""
    floor_field(m, -2, 2, -2, 2, size=0.7, lift=0.05, tilt=0.03, missing=0.14)
    rubble(m, 22, 2.6, 2.6, size=(0.03, 0.09))


@piece
def floor_seal(m):
    """12 x 12 m ring floor around the altar, laid in circles with blight-filled runes."""
    c, h, yaw = [], [], []
    for r0, r1 in ((4.2, 4.9), (5.15, 5.95)):
        n = round(math.tau * r0 / 0.9)
        for i in range(n):
            a = math.tau * (i + 0.5) / n
            r = (r0 + r1) / 2
            if abs(r * math.cos(a)) > 5.98 or abs(r * math.sin(a)) > 5.98:
                continue
            c.append((r * math.cos(a), r * math.sin(a), -0.07))
            h.append(((r1 - r0) / 2 - 0.01, math.tau * r / n / 2 - 0.014, 0.1))
            yaw.append(a)
    m.stones(c, h, bevel=0.03, wear=0.01, detail=7, yaw=np.array(yaw), mat="Trim")
    n = 40                                  # engraved runes instead of a closed band of light
    for i in range(n):
        a, wide = math.tau * i / n, math.tau / n * m.rng.uniform(0.3, 0.42)
        strokes = [((4.9, a - wide), (4.9, a + wide))] if i % 3 else [((5.15, a - wide), (5.15, a + wide))]
        for _ in range(m.rng.integers(2, 4)):
            strokes.append(((4.9, a + m.rng.uniform(-wide, wide)), (5.15, a + m.rng.uniform(-wide, wide))))
        for ends in strokes:
            p, q = (np.array([r * math.cos(t), r * math.sin(t)]) for r, t in ends)
            along = (q - p) / np.linalg.norm(q - p)
            side = np.array([-along[1], along[0]]) * m.rng.uniform(0.014, 0.024)
            m.add([(*(e + k), 0.012) for e, k in ((p, -side), (q, -side * 0.4), (q, side * 0.4), (p, side))], [(0, 1, 2, 3)], "Blight", m.rng.random(), 0.4)
    m.lathe([(4.86, -0.06), (4.9, 0.004), (5.15, 0.004), (5.19, -0.06)], sides=96, mat="Stone")


@piece
def arcade_bay(m):
    """4 m rampart front: pointed arch, half pier on each side, moulded walkway edge. Top at z = 4."""
    half, spring, apex = BAY
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.62, s * 2.0))
        courses(m, x0, x1, 0.35, spring, y=0.02, depth=0.76, height=0.42, length=2, jitter=0.008, mat="Trim", free=True)
        m.stones([(s * 1.8, 0.4, 0.17)], [(0.27, 0.48, 0.18)], bevel=0.05, mat="Trim", detail=7)
        m.stones([(s * 1.8, 0.4, spring)], [(0.27, 0.47, 0.09)], bevel=0.04, mat="Trim", detail=7)
        m.lathe([(0.1, 0.35), (0.075, 0.45), (0.07, spring - 0.25), (0.09, spring - 0.2), (0.13, spring - 0.05)], (s * 1.62, 0.0), 12)
    courses(m, -2, 2, spring, 3.72, y=0.08, depth=0.6, height=0.36, length=0.8, opening=[(0, half + 0.1, spring, apex + 0.1, spring)], jitter=0.03)
    voussoirs(m, half, spring, apex, y=0.04, depth=0.66, thick=0.27)
    m.sweep([(a * 0.8, b * 0.8) for a, b in ARCH_MOULD], arch_path(half + 0.27, spring, apex + 0.3, y=0.05))
    corbels(m, -2, 2, 3.5, 8, y=0.06)
    rail(m, -2, 2, 3.82, scale=0.85)
    m.stones([(x, 0.4, 3.85) for x in (-1.5, -0.5, 0.5, 1.5)], [(0.49, 0.44, 0.1)] * 4, bevel=0.03, mat="Trim", detail=7)


@piece
def vault_bay(m):
    """Groin vault under a 4 x 4 m piece of walkway, with moulded ribs."""
    _, spring, apex = BAY
    n = 25
    g = np.linspace(-2, 2, n)
    zs = np.linspace(spring, apex, 200)
    w = arch_half_width(zs, 2.0, spring, apex)

    def height(d):
        return np.interp(np.abs(d), w[::-1], zs[::-1])
    x, y = np.meshgrid(g, g, indexing="ij")
    v = np.stack([x, y, np.maximum(height(x), height(y))], -1).reshape(-1, 3)
    v[:, 2] += noise3(v, 3) * 0.02
    m.add(v, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)],
          "Stone", 0.45, 0.25)
    rib = [(0, -0.12), (0.09, -0.1), (0.15, 0), (0.09, 0.1), (0, 0.12)]
    for s in (-1, 1):
        m.sweep(rib, [(t, s * t, float(height(t)) + 0.02) for t in np.linspace(-1.72, 1.72, 25)], normal=(0, 0, -1))
        for t in (-1.72, 1.72):
            z = float(height(t))
            m.lathe([(0.02, z - 0.42), (0.09, z - 0.34), (0.1, z - 0.2), (0.17, z - 0.08), (0.18, z + 0.04), (0.1, z + 0.1)], (t, s * t), 14)
    m.lathe([(0.02, apex - 0.28), (0.13, apex - 0.24), (0.2, apex - 0.12), (0.22, apex + 0.05)], sides=12)


@piece
def parapet(m):
    """1 m of rampart parapet, 0.8 m high and 0.4 m deep."""
    for y in (0.02, 0.2):
        courses(m, -0.5, 0.5, 0, 0.66, y=y, depth=0.18, height=0.22, length=0.42, jitter=0.0, bed=False)
    m.box(-0.44, 0.44, 0.08, 0.32, 0, 0.64)
    m.stones([(0, 0.2, 0.73)], [(0.503, 0.25, 0.075)], bevel=0.045, mat="Trim", detail=7)


def flight(m, width, run, rise, steps):
    """Stairs climbing towards +y from the origin."""
    c, h = [], []
    for i in range(steps):
        y0, z1 = run * i / steps, rise * (i + 1) / steps
        cut = m.rng.uniform(-0.25, 0.25) * width
        for a, b in ((-width / 2, cut), (cut, width / 2)):
            c.append(((a + b) / 2, y0 + run / steps / 2 + 0.06, z1 - 0.13))
            h.append(((b - a) / 2 - 0.008, run / steps / 2 + 0.07, 0.13))
    m.stones(c, h, bevel=0.03, wear=0.014, detail=7, mat="Trim")
    m.add([(-width / 2, 0, -0.1), (width / 2, 0, -0.1), (width / 2, run, rise - 0.1), (-width / 2, run, rise - 0.1)], [(0, 1, 2, 3)], "Stone", 0.5, 0)


@piece
def stairs(m):
    flight(m, 2, 10, 4, 24)


@piece
def stairs_altar(m):
    flight(m, 4, 4, 1.2, 8)


@piece
def stair_cheek(m):
    """Stepped side wall for a 10 m stair, 0.5 m thick, finished on both faces. Climbs towards +x."""
    for i in range(5):
        top, x = 4 * (i + 1) / 5, -4 + i * 2
        for y in (0, 0.25):
            courses(m, x - 1, x + 1, 0, top - 0.02, y=y, depth=0.25, height=0.4, length=0.9, jitter=0.0, bed=False)
        m.box(x - 1, x + 1, 0.1, 0.4, 0, top - 0.05)
        m.stones([(x, 0.25, top + 0.08)], [(1.03, 0.34, 0.1)], bevel=0.05, mat="Trim", detail=7)


@piece
def arcade_blind(m):
    """4 m of closed arcade: the back of the grand stair, seen from the vaulted passage."""
    half, spring, apex = 1.2, 1.9, 2.9
    courses(m, -2, 2, 0, 3.6, y=0.0, depth=0.35, height=0.4, length=0.85, opening=[(0, half, spring, apex, 0.5)])
    blind_arch(m, 0, half, 0.5, spring, apex, y=0.0, deep=0.25)
    for s in (-1, 1):
        pilaster(m, s * 1.8, 0, 2.0, 0.4, y=-0.08)


@piece
def pedestal(m):
    """2 x 2 x 4 m block beside the grand stair, with a horned gargoyle brazier bowl on top."""
    for k in range(4):
        side = Mesh(int(m.rng.integers(1 << 30)))
        courses(side, -0.95, 0.95, 0.5, 3.6, y=-0.95, depth=0.35, height=0.44, length=0.8, opening=[(0, 0.5, 2.3, 3.0, 1.0)], free=True)
        blind_arch(side, 0, 0.5, 1.0, 2.3, 3.0, y=-0.95, deep=0.2)
        m.extend(side, yaw=k * math.pi / 2)
    m.stones([(0, 0, 0.25), (0, 0, 3.72), (0, 0, 3.9)], [(1.0, 1.0, 0.25), (0.98, 0.98, 0.12), (1.0, 1.0, 0.1)], bevel=0.07, mat="Trim", detail=7)


def compound_shaft(m, z0, z1, core=0.55, broken=False):
    m.lathe([(core, z0), (core, z1)], sides=24, mat="Stone", wear=0.012)
    for k in range(8):
        a = k * math.pi / 4
        top = z1 - (m.rng.uniform(0, 0.9) if broken else 0)
        r = 0.16 if k % 2 else 0.2
        m.lathe([(r * 1.5, z0), (r * 1.5, z0 + 0.08), (r * 1.1, z0 + 0.16), (r, z0 + 0.25), (r, (z0 + top) / 2 - 0.1),
                 (r * 1.3, (z0 + top) / 2 - 0.05), (r * 1.3, (z0 + top) / 2 + 0.05), (r, (z0 + top) / 2 + 0.1), (r, top - 0.05), (r * 0.6, top)],
                (core * math.cos(a), core * math.sin(a)), 14)


@piece
def pillar(m):
    """1.8 m square, 6 m high clustered pier with a leafed capital and a broken vault springer."""
    m.stones([(0, 0, 0.2), (0, 0, 0.5)], [(0.9, 0.9, 0.2), (0.84, 0.84, 0.12)], bevel=0.06, mat="Trim", detail=7)
    compound_shaft(m, 0.6, 4.6)
    m.lathe([(0.7, 4.5), (0.72, 4.58), (0.66, 4.66), (0.72, 4.85), (0.86, 5.05), (0.88, 5.12)], sides=48, flutes=16, depth=0.12)
    for k in range(16):
        a = k * math.tau / 16
        c, s = math.cos(a), math.sin(a)
        m.sweep([(0, -0.09), (0.05, 0), (0, 0.09)], [(c * r, s * r, z) for r, z in ((0.68, 4.6), (0.75, 4.78), (0.87, 4.95), (0.95, 4.97), (0.93, 4.9))], normal=(c, s, 0.01))
    m.stones([(0, 0, 5.2)], [(0.9, 0.9, 0.1)], bevel=0.05, mat="Trim", detail=7)
    c, h = [], []
    for z in (5.4, 5.62, 5.82):
        for x in (-0.4, 0.1, 0.5):
            for y in (-0.4, 0.05, 0.45):
                if m.rng.random() < 1.25 - (z - 5.3) * 1.3:
                    c.append((x + m.rng.uniform(-0.08, 0.08), y + m.rng.uniform(-0.08, 0.08), z))
                    h.append(m.rng.uniform((0.18, 0.18, 0.09), (0.3, 0.28, 0.13)))
    m.stones(c, h, bevel=0.05, wear=0.04, detail=7, tilt=0.08)


def rubble(m, count, spread_x, spread_y, x=0.0, y=0.0, size=(0.08, 0.3)):
    s = m.rng.uniform(size[0], size[1], (count, 1)) * m.rng.uniform(0.6, 1.0, (count, 3))
    c = np.stack([x + m.rng.normal(0, spread_x / 2, count), y + m.rng.normal(0, spread_y / 2, count), s[:, 2] * 0.75], 1)
    m.stones(c, s, bevel=0.06, wear=0.05, detail=7, yaw=m.rng.uniform(0, 3.1, count), tilt=0.25)


def low_wall_piece(m, length):
    """Broken cover wall, 0.8 m thick, at least 1.1 m high across its middle."""
    half = length / 2
    for flip in (1, -1):
        side = Mesh(int(m.rng.integers(1 << 30)))
        courses(side, -half, half, 0, 0.98, y=-0.38, depth=0.38, height=0.33, length=0.6, jitter=0.03, detail=7, free=True)
        m.extend(side, yaw=0 if flip > 0 else math.pi)
    xs = np.arange(-half + 0.3, half - 0.1, 0.6)
    m.stones([(x, 0, 1.06) for x in xs], [(0.29, 0.42, 0.09)] * len(xs), bevel=0.05, wear=0.03, mat="Trim", detail=7, tilt=0.03)
    for s in (-1, 1):
        rubble(m, 9, 0.5, 0.7, x=s * (half + 0.05))


@piece
def low_wall4(m):
    low_wall_piece(m, 4)


@piece
def low_wall3(m):
    low_wall_piece(m, 3)


@piece
def altar(m):
    """8 x 8 x 1.2 m dais with a horned obelisk that the blight has split open."""
    for k in range(4):
        side = Mesh(int(m.rng.integers(1 << 30)))
        courses(side, -4, 4, 0, 1.0, y=-3.94, depth=0.5, height=0.33, length=0.9, jitter=0.03, detail=7, free=True)
        rail(side, -4, 4, 0.98, y=-3.94, scale=0.7)
        for x in np.arange(-3.5, 3.6, 1.0):
            side.stones([(x, -3.97, 0.5)], [(0.1, 0.09, 0.44)], bevel=0.04, mat="Trim", detail=7)
            if x < 3:
                blind_arch(side, x + 0.5, 0.28, 0.16, 0.52, 0.86, y=-3.98, deep=0.02)
        m.extend(side, yaw=k * math.pi / 2)
    floor_field(m, -3.98, 3.98, -3.98, 3.98, z=1.2, size=1.0, lift=0.01)
    for k in range(4):                    # four leaning ribs hold the crystal heart
        rib = Mesh(int(m.rng.integers(1 << 30)))
        path = [(0, -1.0 + 0.55 * math.sin(t * 1.9), 1.2 + t * 5.4) for t in np.linspace(0, 1, 14)]
        for i, (p, q) in enumerate(zip(path, path[1:])):
            w = 0.42 * (1 - i / 16)
            rib.stones([((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2)], [(w, w * 0.62, (q[2] - p[2]) / 2 + 0.02)], bevel=0.06, mat="Trim", detail=7)
            rib.stones([(p[0] + side * w * 0.72, (p[1] + q[1]) / 2 - w * 0.6, (p[2] + q[2]) / 2) for side in (-1, 1)],
                       [(w * 0.2, 0.07, (q[2] - p[2]) / 2 + 0.03)] * 2, bevel=0.04, mat="Trim")
            if i % 2:
                mid, up = (p[1] + q[1]) / 2 - w * 0.62 - 0.012, (p[2] + q[2]) / 2
                r = w * 0.42
                loop = [(r * math.sin(t), mid, up + r * 0.8 * math.cos(t)) for t in np.linspace(0, math.tau, 5 + i % 4)[:-1]]
                rib.sweep([(0, -0.03), (0.02, 0), (0, 0.03)], loop, "Blight", closed=True)
        rib.horn([(0, -0.72 - 0.9 * math.sin(t * 2.3) * t, 5.5 + 2.5 * t) for t in np.linspace(0, 1, 48)], 0.23)
        m.extend(rib, yaw=k * math.pi / 2)
    m.crystal((0, 0, 1.1), (0.1, 0.05, 6.4), 0.62)
    for i in range(26):
        a, r = m.rng.uniform(0, math.tau), m.rng.uniform(0.35, 1.5)
        tall = m.rng.uniform(0.5, 2.6) * (1.25 - r / 2)
        base = np.array([r * math.cos(a), r * math.sin(a), 1.1])
        lean = 0.35 + r * 0.25
        m.crystal(base, base + (math.cos(a) * tall * lean, math.sin(a) * tall * lean, tall), m.rng.uniform(0.08, 0.24))
    m.lathe([(1.9, 1.2), (1.85, 1.32), (1.6, 1.36), (1.55, 1.5), (1.3, 1.54)], sides=32)


@piece
def blight_cluster(m):
    for i in range(18):
        a, r = m.rng.uniform(0, math.tau), abs(m.rng.normal(0, 0.45))
        tall = m.rng.uniform(0.25, 1.5) * max(0.3, 1.1 - r)
        base = np.array([r * math.cos(a), r * math.sin(a), -0.08])
        m.crystal(base, base + (math.cos(a) * tall * 0.45, math.sin(a) * tall * 0.45, tall), m.rng.uniform(0.05, 0.17))
    rubble(m, 14, 1.0, 1.0, size=(0.05, 0.16))


@piece
def tomb(m):
    """2.4 x 5 x 1.2 m sarcophagus with a cracked, glowing lid."""
    m.stones([(0, 0, 0.12)], [(1.2, 2.5, 0.12)], bevel=0.05, mat="Trim", detail=7)
    for s in (-1, 1):
        for k, length in ((0, 4.5), (1, 1.9)):
            side = Mesh(int(m.rng.integers(1 << 30)))
            count = 5 if k == 0 else 2
            d = 0.95 if k == 0 else 2.25
            courses(side, -length / 2, length / 2, 0.24, 0.98, y=-d, depth=0.2, height=0.74, length=length / count, jitter=0.01, detail=7, free=True)
            for i in range(count):
                blind_arch(side, -length / 2 + (i + 0.5) * length / count, length / count * 0.3, 0.32, 0.62, 0.88, y=-d - 0.03, deep=0.02)
            m.extend(side, yaw=(math.pi / 2 if k == 0 else 0) + (math.pi if s < 0 else 0))
    m.stones([(-0.52, 0.05, 1.08), (0.55, -0.08, 1.07)], [(0.5, 2.42, 0.1), (0.5, 2.38, 0.1)], bevel=0.06, mat="Trim", detail=7, tilt=0.012)
    m.box(-0.8, 0.8, -2.1, 2.1, 0.9, 0.985, "Blight", 0.4)


@piece
def brazier(m):
    """Wall torch bracket. The flame effect sits at z = 0.62, y = -0.55."""
    m.stones([(0, -0.03, 0)], [(0.11, 0.05, 0.32)], bevel=0.025, wear=0.004, mat="Iron")
    m.sweep([(0, -0.03), (0.035, 0), (0, 0.03)], [(0, -0.05 - 0.5 * math.sin(t), -0.22 + 0.42 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 10)], "Iron", normal=(1, 0, 0))
    m.sweep([(0, 0.03), (0.035, 0), (0, -0.03)], [(0, -0.05 - 0.5 * math.sin(t), -0.22 + 0.42 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 10)], "Iron", normal=(-1, 0, 0))
    m.lathe([(0.03, 0.12), (0.1, 0.17), (0.19, 0.3), (0.22, 0.42), (0.24, 0.43), (0.24, 0.46), (0.2, 0.46), (0.17, 0.38)], (0, -0.55), 20, "Iron", wear=0.003)
    for k in range(6):
        a = k * math.tau / 6
        c, s = math.cos(a), math.sin(a)
        m.crystal((0.21 * c, -0.55 + 0.21 * s, 0.4), (0.27 * c, -0.55 + 0.27 * s, 0.72), 0.03, "Iron", 5)
    coals = m.rng.uniform(-0.12, 0.12, (16, 2))
    m.stones([(x, -0.55 + y, 0.43) for x, y in coals], [(0.045, 0.04, 0.035)] * 16, bevel=0.02, mat="Glow", tilt=0.4)


def spire(m, base_z, radius, height, sides=8):
    """Slate spire with crocketed ribs and an iron finial."""
    rows = round(height / 0.45)
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        r0, r1 = (radius * (1 - t) ** 1.12 + 0.05 for t in (t0, t1))
        z0, z1 = base_z + height * t0, base_z + height * t1
        m.lathe([(r0 * 1.035, z0 - 0.05), (r0 * 1.035 + 0.01, z0 + 0.02), (r1 * 1.0, z1)], sides=sides, mat="Slate", wear=0.03, turn=math.pi / sides)
    for k in range(sides):
        a = k * math.tau / sides + math.pi / sides
        c, s = math.cos(a), math.sin(a)
        ts = np.linspace(0, 0.93, 11)
        for t in ts:
            r = radius * (1 - t) ** 1.12 + 0.1
            m.crystal((c * r, s * r, base_z + height * t), (c * (r + 0.42 * (1.2 - t)), s * (r + 0.42 * (1.2 - t)), base_z + height * t + 0.5), 0.13 * (1.3 - t), "Trim", 5)
    m.lathe([(0.12, base_z + height * 0.97), (0.05, base_z + height), (0.16, base_z + height + 0.25), (0.05, base_z + height + 0.5), (0.005, base_z + height + 2.2)], sides=10, mat="Iron")


@piece
def tower(m):
    """8 m octagonal corner tower, 18 m to the battlements, with a slate spire."""
    apothem, count = 3.7, 8
    wide = 2 * apothem * math.tan(math.pi / count)
    for k in range(count):
        side = Mesh(int(m.rng.integers(1 << 30)))
        x = wide / 2
        win = [(0, 0.5, 13.6, 14.8, 11.0)]
        courses(side, -x, x, -1, 16.8, y=-apothem, depth=0.4, height=0.55, length=1.15, opening=win, jitter=0.07)
        blind_arch(side, 0, 0.5, 11.0, 13.6, 14.8, y=-apothem, glow=True)
        for z in (4, 10):
            rail(side, -x - 0.06, x + 0.06, z, y=-apothem, scale=1.5)
        corbels(side, -x, x, 16.5, 5, y=-apothem - 0.05)
        rail(side, -x - 0.12, x + 0.12, 17, y=-apothem - 0.15, scale=1.8)
        courses(side, -x - 0.1, x + 0.1, 17.1, 18, y=-apothem - 0.3, depth=0.5, height=0.45, length=0.9)
        courses(side, -0.75, 0.75, 18, 18.9, y=-apothem - 0.3, depth=0.5, height=0.45, length=0.8, free=True)
        m.extend(side, yaw=k * math.tau / count)
        a = (k + 0.5) * math.tau / count
        r = apothem / math.cos(math.pi / count)
        c, s = math.cos(a), math.sin(a)
        n = 18
        zs = np.linspace(-1, 15.5, n + 1)
        reach = np.where(zs[:-1] < 5, 0.75, np.where(zs[:-1] < 11, 0.5, 0.3))
        m.stones([((r + q / 2 - 0.25) * c, (r + q / 2 - 0.25) * s, (z0 + z1) / 2) for q, z0, z1 in zip(reach, zs, zs[1:])],
                 [(q / 2 + 0.3, 0.4, (z1 - z0) / 2 - 0.01) for q, z0, z1 in zip(reach, zs, zs[1:])], bevel=0.05, mat="Trim", yaw=np.full(n, a))
    spire(m, 18, 3.5, 13)


@piece
def keep(m):
    """26 m wide fortress front behind the north wall, with a glowing rose window and twin spires."""
    rose = (0, 20.2, 3.6)
    openings = [(0, 3.7, 20.2, 24.4, 16)]
    courses(m, -7.5, 7.5, 6, 26, y=0, depth=0.5, height=0.62, length=1.3, opening=openings, jitter=0.09)
    voussoirs(m, 3.6, 20.2, 24.3, y=0, depth=0.6, thick=0.7, proud=0.15)
    m.sweep([(a * 2, b * 2) for a, b in ARCH_MOULD], arch_path(4.3, 20.2, 25.1, y=-0.1, base=16))
    zs = np.linspace(16, 24.3, 24)
    w = arch_half_width(zs, 3.6, 20.2, 24.3)
    m.add([(s * a, 0.55, z) for a, z in zip(w, zs) for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(23)], "Glow", 0.5, 0.5)
    tracery = [(0, -0.14), (0.16, -0.1), (0.24, 0), (0.16, 0.1), (0, 0.14)]
    a = np.linspace(0, math.tau, 49)[:-1]
    for r in (1.0, 2.3):
        m.sweep(tracery, [(r * math.sin(t), 0.45, 20.4 + r * math.cos(t)) for t in a], closed=True)
    for k in range(12):
        t = k * math.tau / 12
        m.sweep(tracery, [(r * math.sin(t), 0.45, 20.4 + r * math.cos(t)) for r in (1.0, 1.6, 2.3)])
    for x in (-2.4, -1.2, 0, 1.2, 2.4):
        m.sweep(tracery, [(x, 0.45, z) for z in np.linspace(16, 18.2 + abs(x) * 0.3, 6)])
    for x in (-6.3, 6.3):
        n = 16
        z = np.linspace(6, 27, n + 1)
        m.stones([(x, -0.35, (p + q) / 2) for p, q in zip(z, z[1:])], [(0.8, 0.9 - i * 0.03, (q - p) / 2 - 0.01) for i, (p, q) in enumerate(zip(z, z[1:]))], bevel=0.07, mat="Trim", detail=7)
        for i in range(5):
            m.crystal((x, -0.35, 27 + i * 0.7), (x, -0.35, 28.6 + i * 0.9), 0.55 - i * 0.09, "Trim", 8)
    for z in (11, 15.4, 26):
        rail(m, -7.6, 7.6, z, y=-0.05, scale=2.0)
    for x in np.arange(-6, 6.1, 2.4):
        courses(m, x - 0.75, x + 0.75, 26.3, 27.7, y=-0.1, depth=0.7, height=0.47, length=0.9, free=True)
    for s in (-1, 1):
        side = Mesh(int(m.rng.integers(1 << 30)))
        tower(side)
        side.parts = [(v * (0.95, 0.95, 1.42) + (s * 10.2, 1.5, 0), *rest) for v, *rest in side.parts]
        m.extend(side)


@piece
def statue(m):
    """Horned sentinel leaning on its sword, 7 m with the plinth, 2.6 m square at the foot."""
    m.stones([(0, 0, 0.22), (0, 0, 0.58), (0, 0, 0.9)], [(1.3, 1.3, 0.22), (1.16, 1.16, 0.16), (1.24, 1.24, 0.12)], bevel=0.07, mat="Trim", detail=7)
    figure = Mesh(int(m.rng.integers(1 << 30)))
    add_field(figure, sentinel, (-1.5, -1.35, -0.06), (1.5, 1.2, 5.75), 0.034)
    m.extend(figure, offset=(0, 0.08, 1.0))
    for s in (-1, 1):
        m.horn([(s * (0.36 + 0.62 * math.sin(t * 2.0)), 0.1 + 0.25 * t, 6.05 + 1.15 * t * t + 0.1 * t) for t in np.linspace(0, 1, 40)], 0.13, mat="Trim")


@piece
def crag_ridge(m):
    """Backdrop cliff, about 170 m wide and 105 m high. Out of reach; never used close up."""
    spires(m, [(-66, 4, 46, 24), (-40, -4, 82, 25), (-13, 5, 66, 22), (8, 0, 105, 28), (33, -4, 62, 23), (54, 4, 88, 22), (76, 0, 40, 22)], 5)


@piece
def crag_spire(m):
    """Backdrop spires, about 80 m wide and 130 m high."""
    spires(m, [(-22, 3, 62, 17), (0, 0, 130, 23), (19, -3, 92, 16), (34, 2, 44, 15)], 21)


@piece
def rubble_pile(m):
    rubble(m, 46, 1.4, 1.2, size=(0.08, 0.34))
    for i in range(7):
        c = m.rng.uniform(-0.5, 0.5, 2)
        m.stones([(c[0], c[1], 0.25 + i * 0.05)], [m.rng.uniform((0.2, 0.16, 0.12), (0.45, 0.3, 0.22))], bevel=0.05, wear=0.04, detail=7, yaw=m.rng.uniform(0, 3, 1), tilt=0.3)


@piece
def portal_arch(m):
    """Free-standing stone portal for the valley's ruined chapel. Opening 3.2 m wide, 4.3 m high."""
    half, spring, apex = 1.6, 2.5, 4.3
    for flip in (0, math.pi):
        face = Mesh(int(m.rng.integers(1 << 30)))
        for s in (-1, 1):
            x0, x1 = sorted((s * half, s * (half + 0.75)))
            courses(face, x0, x1, 0.4, spring, y=-0.55, depth=0.55, height=0.42, length=0.8, jitter=0.02, mat="Trim", detail=7, free=True)
            face.lathe([(0.17, 0.4), (0.12, 0.55), (0.1, spring - 0.3), (0.13, spring - 0.25), (0.2, spring - 0.05)], (s * (half + 0.05), -0.62), 14)
        voussoirs(face, half, spring, apex, y=-0.55, depth=0.55, thick=0.6, proud=0.05)
        voussoirs(face, half + 0.6, spring, apex + 0.75, y=-0.45, depth=0.45, thick=0.4, proud=0.0, mat="Stone")
        face.sweep(ARCH_MOULD, arch_path(half + 0.1, spring, apex + 0.12, y=-0.58))
        m.extend(face, yaw=flip)
    for s in (-1, 1):
        m.stones([(s * (half + 0.38), 0, 0.2)], [(0.62, 0.8, 0.2)], bevel=0.06, mat="Trim", detail=7)
        z = np.linspace(0.4, 4.7, 11)                  # stepped buttress, tied into the jamb
        reach = np.where(z[:-1] < 1.6, 0.62, np.where(z[:-1] < 3.2, 0.48, 0.36))
        m.stones([(s * (half + 0.7 + r / 2), 0, (p + q) / 2) for r, p, q in zip(reach, z, z[1:])],
                 [(r / 2 + 0.06, 0.62 - i * 0.02, (q - p) / 2 - 0.006) for i, (r, p, q) in enumerate(zip(reach, z, z[1:]))], bevel=0.05, detail=7)
        cap = s * (half + 0.88)
        m.stones([(cap, 0, 4.76), (cap, 0, 4.92)], [(0.36, 0.56, 0.08), (0.27, 0.42, 0.1)], bevel=0.05, mat="Trim", detail=7)
        m.horn([(cap + s * 0.75 * math.sin(t * 2.2) - s * 1.15 * t * t, 0, 4.92 + 2.0 * t) for t in np.linspace(0, 1, 48)], 0.25)
        for y in (-0.36, 0.36):
            m.horn([(cap + s * 0.25 * t, y + y * t * 0.6, 4.9 + 0.8 * t) for t in np.linspace(0, 1, 20)], 0.1, ridges=5)
        for i in range(6):
            base = np.array([s * (half + m.rng.uniform(0.3, 1.2)), m.rng.uniform(-0.8, 0.8), 0])
            m.crystal(base, base + (s * 0.25, m.rng.uniform(-0.3, 0.3), m.rng.uniform(0.4, 1.3)), m.rng.uniform(0.07, 0.17))
        rubble(m, 16, 0.9, 1.2, x=s * (half + 0.9))


# --- Blender materials for previews. Unreal uses its own PBR stone materials. ---
def make_materials():
    spec = dict(Stone=((0.20, 0.18, 0.165), 0.88, 0), Trim=((0.27, 0.245, 0.215), 0.8, 0), Slate=((0.055, 0.06, 0.075), 0.55, 0),
                Iron=((0.045, 0.04, 0.038), 0.45, 0), Blight=((0.16, 0.9, 0.10), 0.12, 1.3), Glow=((1.0, 0.085, 0.012), 0.5, 5.0))
    out = {}
    for name, (colour, rough, emit) in spec.items():
        mat = bpy.data.materials.new(f"M_BA_{name}")
        mat.use_nodes = True
        t = mat.node_tree
        t.nodes.clear()
        new, link = t.nodes.new, t.links.new
        bsdf, end = new("ShaderNodeBsdfPrincipled"), new("ShaderNodeOutputMaterial")
        link(bsdf.outputs[0], end.inputs[0])
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.85 if name == "Iron" else 0
        bsdf.inputs["Base Color"].default_value = (*colour, 1)
        if emit:
            bsdf.inputs["Emission Color"].default_value = (*colour, 1)
            bsdf.inputs["Emission Strength"].default_value = emit
        else:
            vc, sep = new("ShaderNodeVertexColor"), new("ShaderNodeSeparateColor")
            vc.layer_name = "Col"
            link(vc.outputs[0], sep.inputs[0])
            coord, big, fine = new("ShaderNodeNewGeometry"), new("ShaderNodeTexNoise"), new("ShaderNodeTexNoise")
            for n, scale, detail in ((big, 1.1, 4), (fine, 17, 8)):
                n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
                n.inputs["Roughness"].default_value = 0.65
                link(coord.outputs["Position"], n.inputs["Vector"])

            def mix(kind, fac, a, b):
                n = new("ShaderNodeMixRGB")
                n.blend_type = kind
                for sock, val in zip(n.inputs, (fac, a, b)):
                    if hasattr(val, "links"):
                        link(val, sock)
                    else:
                        sock.default_value = val
                return n.outputs[0]

            def ramp(src, lo, hi):
                n = new("ShaderNodeMapRange")
                n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
                link(src, n.inputs[0])
                return n.outputs[0]
            dark, pale = tuple(c * 0.45 for c in colour), tuple(min(1, c * 1.65) for c in colour)
            col = mix("MIX", ramp(big.outputs[0], 0.36, 0.66), (*dark, 1), (*pale, 1))
            col = mix("MULTIPLY", 0.55, col, mix("MIX", sep.outputs[0], (0.45, 0.42, 0.42, 1), (1.25, 1.15, 1.02, 1)))
            col = mix("MULTIPLY", 0.6, col, mix("MIX", ramp(fine.outputs[0], 0.3, 0.7), (0.45, 0.43, 0.4, 1), (1.2, 1.2, 1.2, 1)))
            col = mix("MULTIPLY", 1.0, col, mix("MIX", ramp(sep.outputs[1], 0, 0.8), (0.12, 0.11, 0.1, 1), (1, 1, 1, 1)))
            if name in ("Stone", "Trim"):
                m2 = new("ShaderNodeMath")
                m2.operation = "MULTIPLY"
                link(ramp(big.outputs[0], 0.5, 0.62), m2.inputs[0])
                link(sep.outputs[2], m2.inputs[1])
                col = mix("MIX", m2.outputs[0], col, (0.028, 0.04, 0.016, 1))
            link(col, bsdf.inputs["Base Color"])
            bump = new("ShaderNodeBump")
            bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.55, 0.03
            link(fine.outputs[0], bump.inputs["Height"])
            link(bump.outputs[0], bsdf.inputs["Normal"])
        out[name] = mat
    return out


def make(name, materials):
    mesh = Mesh(sum(map(ord, name)))
    PIECES[name](mesh)
    return mesh.to_object(name, materials)


def build(out, only):
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials, report = make_materials(), {}
    for i, name in enumerate(only or PIECES):
        obj = make(name, materials)
        for other in bpy.context.selected_objects:
            other.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=os.path.join(out, name + ".fbx"), use_selection=True, mesh_smooth_type="FACE",
                                 colors_type="LINEAR", add_leaf_bones=False, bake_anim=False)
        lo, hi = np.array(obj.bound_box).min(0), np.array(obj.bound_box).max(0)
        report[name] = dict(triangles=len(obj.data.polygons) * 2, min=lo.round(2).tolist(), max=hi.round(2).tolist(),
                            materials=[m.name for m in obj.data.materials])
        print(name, report[name])
    if not only:
        json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=1)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if args[0] == "build":
        build(os.path.abspath(args[1]), args[2:])
    else:
        import bastion_scene
        bastion_scene.render(os.path.abspath(args[1]), args[2])
