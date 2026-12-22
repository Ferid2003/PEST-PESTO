"""Sculpted Bastion pieces: solid shapes described as distance fields, turned into quads.

Only numpy, so the same script runs in an installed Blender. A field takes (N, 3) points in
metres and returns the distance to the surface, negative inside.
"""

import math

import numpy as np

from masonry import noise


# --- Field helpers -------------------------------------------------------------
def ellipsoid(p, centre, radii):
    q = (p - centre) / radii
    k = np.linalg.norm(q, axis=1)
    return (k - 1) * min(radii)


def capsule(p, a, b, r0, r1=None):
    """Rounded limb from a to b, with its own radius at each end."""
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (r0 + ((r0 if r1 is None else r1) - r0) * t)


def slab(p, centre, half, r=0.02):
    q = np.abs(p - centre) - np.array(half) + r
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r


def join(a, b, k=0.08):
    """Smooth union."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def carve(a, b, k=0.04):
    """Take b out of a, with a soft edge."""
    return -join(-a, b, k)


def layered(p, scale, seed, octaves=4):
    return sum(noise(p, scale * 2 ** i, seed + 7 * i) / 2 ** i for i in range(octaves))


# --- Field to mesh (surface nets) ------------------------------------------------
def polygonise(field, lo, hi, cell):
    """One vertex per crossed cell, one quad per crossed grid edge."""
    axes = [np.arange(a, b + cell, cell) for a, b in zip(lo, hi)]
    shape = tuple(len(a) for a in axes)
    d = np.empty(shape, np.float32)
    yz = np.stack(np.meshgrid(axes[1], axes[2], indexing="ij"), -1).reshape(-1, 2)
    for i in range(0, shape[0], 8):
        xs = axes[0][i:i + 8]
        pts = np.concatenate([np.column_stack([np.full(len(yz), x), yz]) for x in xs])
        d[i:i + 8] = field(pts).reshape(len(xs), *shape[1:])
    inside = d < 0
    corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    cells = tuple(n - 1 for n in shape)

    def at(grid, o):
        return grid[tuple(slice(k, k + n) for k, n in zip(o, cells))]
    count = sum(at(inside, o).astype(np.int8) for o in corners)
    live = np.argwhere((count > 0) & (count < 8))
    total, hits = np.zeros((len(live), 3)), np.zeros(len(live))
    for o in corners:
        for axis in range(3):
            if o[axis]:
                continue
            e = np.array(o)
            e[axis] = 1
            da, db = d[tuple((live + o).T)], d[tuple((live + e).T)]
            cross = (da < 0) != (db < 0)
            t = np.where(cross, da / np.where(cross, da - db, 1), 0)
            point = np.array(o, float) + t[:, None] * (e - np.array(o))
            total += point * cross[:, None]
            hits += cross
    verts = np.array(lo) + (live + total / hits[:, None]) * cell
    index = np.full(cells, -1, np.int64)
    index[tuple(live.T)] = np.arange(len(live))
    quads = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        a = inside[tuple(slice(0, -1) if k == axis else slice(1, -1) for k in range(3))]
        b = inside[tuple(slice(1, None) if k == axis else slice(1, -1) for k in range(3))]
        for flip, mask in ((False, a & ~b), (True, ~a & b)):
            g = np.argwhere(mask)
            g[:, u] += 1
            g[:, w] += 1
            ring = []
            for du, dw in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = g.copy()
                c[:, u] += du
                c[:, w] += dw
                ring.append(index[tuple(c.T)])
            q = np.stack(ring, 1)
            quads.append(q[:, ::-1] if flip else q)
    return verts, np.concatenate(quads)


def add_field(m, field, lo, hi, cell, mat="Trim", reach=0.15, tone=0.35):
    """Mesh a field into m. Vertex colour: slow tone change, and how open the surface is."""
    v, q = polygonise(field, lo, hi, cell)
    e = cell * 0.5
    grad = np.stack([field(v + np.eye(3)[k] * e) - field(v - np.eye(3)[k] * e) for k in range(3)], 1)
    grad /= np.maximum(np.linalg.norm(grad, axis=1, keepdims=True), 1e-9)
    openness = np.clip(field(v + grad * reach) / reach, 0, 1)
    m.add(v, q, mat, np.clip(0.5 + tone * noise(v, 0.35 / reach, 3), 0, 1), openness)


# --- Pieces ------------------------------------------------------------------------
def skull(p):
    """Carved skull, about 0.75 m high, facing -y, centred on the cheekbones."""
    x, y, z = p.T
    side = np.stack([np.abs(x), y, z], 1)
    d = join(ellipsoid(p, (0, 0.04, 0.1), (0.29, 0.34, 0.29)), ellipsoid(side, (0.0, -0.1, -0.22), (0.18, 0.2, 0.2)), 0.07)
    d = join(d, capsule(side, (0.03, -0.29, 0.09), (0.23, -0.18, 0.14), 0.05), 0.03)
    d = join(d, capsule(side, (0.15, -0.23, -0.09), (0.27, -0.05, -0.04), 0.05), 0.04)
    d = carve(d, ellipsoid(side, (0.125, -0.3, 0.0), (0.09, 0.17, 0.08)), 0.02)
    d = carve(d, ellipsoid(p, (0, -0.31, -0.13), (0.045, 0.1, 0.075)), 0.015)
    d = carve(d, ellipsoid(side, (0.27, -0.12, -0.24), (0.07, 0.14, 0.12)), 0.03)
    teeth = 0.022 * (np.abs(np.sin(x * 48)) < 0.35) + 0.035 * (np.abs(z + 0.26) < 0.012)
    d = np.where(np.abs(z + 0.26) < 0.075, d + teeth, d)
    return d + 0.006 * layered(p, 7, 3)


def sentinel(p):
    """Hooded skeletal knight, 5.6 m tall, both hands on a great sword. Faces -y, feet at z = 0."""
    x, y, z = p.T
    side = np.stack([np.abs(x), y, z], 1)          # the figure is symmetric; wear breaks it up
    # Robe: an oval that narrows to the belt, with deep folds opening towards the hem.
    a = np.interp(z, [0, 0.5, 1.6, 2.75, 3.3, 3.9, 4.4], [1.12, 1.0, 0.8, 0.56, 0.68, 0.74, 0.4])
    b = np.interp(z, [0, 0.5, 1.6, 2.75, 3.3, 3.9, 4.4], [0.95, 0.82, 0.6, 0.42, 0.48, 0.46, 0.3])
    ang = np.arctan2(x / a, -y / b)
    drop = np.clip((2.8 - z) / 2.8, 0, 1)
    wave = np.sin(ang * 11 + 0.9 * np.sin(z * 1.3 + ang * 2)) + 0.45 * np.sin(ang * 19 + z * 0.8)
    folds = (0.02 + 0.12 * drop ** 0.8) * (np.sqrt(wave ** 2 + 0.06) - 0.75)
    body = (np.sqrt((x / a) ** 2 + (y / b) ** 2) - 1) * np.minimum(a, b) * 0.8 + folds * (z < 2.85)
    body = np.maximum(body, np.maximum(-z, z - 4.4))
    # Open coat over the robe: a front slit with raised borders.
    slit = np.abs(x) - (0.1 + 0.16 * drop)
    body = np.where(y < 0, np.maximum(body, -np.maximum(np.maximum(slit, z - 2.6), -(y + b * 0.86))), body)
    # Breastplate, ribs and belt.
    chest = ellipsoid(p, (0, -0.06, 3.75), (0.64, 0.44, 0.6)) - 0.05 * np.exp(-(x / 0.06) ** 2)
    bands = ellipsoid(p, (0, -0.04, 3.2), (0.55, 0.42, 0.6)) - 0.035 * np.abs(np.sin((z + 0.5 * np.abs(x)) * 14))
    chest = np.minimum(np.maximum(chest, 3.42 + 0.35 * np.abs(x) - z), bands)
    d = join(body, chest, 0.1)
    belt = np.abs(z - 2.8) - 0.11
    d = np.minimum(d, np.maximum((np.sqrt((x / 0.66) ** 2 + (y / 0.52) ** 2) - 1) * 0.52, belt))
    d = np.minimum(d, ellipsoid(p, (0, -0.53, 2.8), (0.17, 0.09, 0.17)))
    # Three overlapping shoulder plates per side.
    for k in range(3):
        cut = 4.02 - 0.22 * k - 0.25 * (side[:, 0] - 0.75)
        plate = ellipsoid(side, (0.76 + 0.09 * k, 0.0, 4.12 - 0.22 * k), (0.47 - 0.02 * k, 0.52 - 0.03 * k, 0.4))
        plate = np.maximum(plate - 0.03 * (z < cut + 0.07), cut - z)
        d = np.minimum(d, plate)
    # Arms with hanging sleeves, meeting at the sword.
    d = join(d, capsule(side, (0.86, 0.02, 3.95), (1.0, -0.34, 3.05), 0.17, 0.17), 0.04)
    sleeve = capsule(side, (1.0, -0.34, 3.05), (0.3, -0.84, 2.95), 0.17, 0.22)
    drape = ellipsoid(side, (0.66, -0.58, 2.62), (0.26, 0.2, 0.62)) + 0.03 * np.sin(side[:, 0] * 30 + z * 3)
    d = join(d, join(sleeve, drape, 0.12), 0.05)
    d = carve(d, ellipsoid(side, (0.24, -0.88, 2.95), (0.1, 0.17, 0.17)), 0.03)
    d = np.minimum(d, capsule(side, (0.4, -0.78, 2.97), (0.1, -0.94, 2.98), 0.095, 0.1))
    for k in range(4):
        d = np.minimum(d, capsule(side, (0.13, -1.0, 3.12 - 0.085 * k), (0.0, -1.08, 3.12 - 0.085 * k), 0.045))
    # Sword: ridged blade, guard, grip, pommel.
    blade = np.maximum(np.abs(x) * 0.42 + np.abs(y + 0.96) - 0.075, np.maximum(-z, z - 2.62))
    d = np.minimum(d, blade)
    d = np.minimum(d, capsule(side, (0, -0.96, 2.62), (0.52, -0.96, 2.5), 0.085, 0.06))
    d = np.minimum(d, ellipsoid(side, (0.55, -0.96, 2.5), (0.1, 0.09, 0.1)))
    d = np.minimum(d, capsule(p, (0, -0.96, 2.6), (0, -0.96, 3.3), 0.06))
    d = np.minimum(d, ellipsoid(p, (0, -0.96, 3.4), (0.12, 0.12, 0.13)))
    # Hood with a folded collar, hollow in front, and a skull inside it.
    hood = join(ellipsoid(p, (0, 0.02, 4.92), (0.43, 0.5, 0.58)), ellipsoid(p, (0, 0.28, 5.2), (0.2, 0.36, 0.32)), 0.18)
    hood = join(hood, ellipsoid(p, (0, 0.02, 4.42), (0.66, 0.5, 0.26)), 0.14)
    hood += 0.02 * np.sin(12 * np.arctan2(x, 0.4 - y) + z * 3)
    hood = carve(hood, ellipsoid(p, (0, -0.42, 4.84), (0.27, 0.44, 0.42)), 0.05)
    d = np.minimum(d, hood)
    skull = join(ellipsoid(p, (0, -0.14, 4.94), (0.23, 0.27, 0.27)), ellipsoid(p, (0, -0.22, 4.68), (0.15, 0.17, 0.17)), 0.06)
    skull = join(skull, capsule(side, (0.03, -0.385, 5.0), (0.17, -0.3, 5.03), 0.035), 0.03)
    skull = carve(skull, ellipsoid(side, (0.092, -0.39, 4.92), (0.07, 0.12, 0.062)), 0.02)
    skull = carve(skull, ellipsoid(p, (0, -0.4, 4.8), (0.035, 0.08, 0.06)), 0.015)
    skull = np.where(np.abs(z - 4.68) < 0.05, skull + 0.012 * (np.sin(x * 95) > 0.2), skull)
    d = np.minimum(d, skull)
    return d + 0.012 * layered(p, 2.2, 11) + 0.03 * np.clip(noise(p, 1.3, 30) - 0.45, 0, 1)


def spires(m, peaks, seed, turns=220, rows=190):
    """Cliff made of rock spires with gullies running down them. peaks: (x, y, height, base radius)."""
    for k, (x, y, height, radius) in enumerate(peaks):
        t = np.linspace(-0.05, 1, rows)[:, None]
        a = np.linspace(0, math.tau, turns, endpoint=False)[None]
        core = radius * (np.clip(1 - t, 0, 1) ** 1.25 * 0.86 + 0.13 * np.clip(1 - t, 0, 1) ** 0.35)
        z = np.broadcast_to(t * height, (rows, turns))
        r = np.broadcast_to(core, z.shape)
        c, s = np.broadcast_to(np.cos(a), z.shape), np.broadcast_to(np.sin(a), z.shape)
        q = np.stack([c * radius + 0.12 * z, s * radius, z * 0.09], -1).reshape(-1, 3)
        sd = seed + 10 * k

        def ribs(scale, stretch, n):
            return (1 - 2 * np.abs(noise(q * (1, 1, stretch), scale, sd + n))).reshape(z.shape)
        bed = z * 0.11 + 1.5 * noise(q, 0.03, sd + 8).reshape(z.shape)
        ledge = np.minimum(bed % 1, 0.8) / 0.8 - 0.5
        size = radius / 26 * (0.35 + 0.65 * np.clip(r / radius, 0, 1))
        out = r + size * (6.5 * ribs(0.055, 1, 1) + 3.2 * ribs(0.13, 1.6, 2) + 1.3 * ribs(0.31, 3, 3) + 0.6 * ribs(0.8, 5, 4) + 1.5 * ledge)
        out = np.maximum(out, 0.15) * np.clip((1 - t) * 14, 0, 1)
        lean = 0.12 * height * t ** 2
        v = np.stack([x + out * c + lean * math.cos(sd), y + out * s + lean * math.sin(sd) * 0.4, z + 1.5 * ribs(0.09, 1, 5) * (1 - t)], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(rows - 1), np.arange(turns), indexing="ij")
        n = (j + 1) % turns
        quads = np.stack([i * turns + j, i * turns + n, (i + 1) * turns + n, (i + 1) * turns + j], -1).reshape(-1, 4)
        open_ = np.clip(0.5 + 0.35 * (ribs(0.13, 1.6, 2) + 0.5 * ribs(0.055, 1, 1)), 0, 1)
        m.add(v, quads, "Stone", np.clip(0.5 + 0.4 * noise(q, 0.05, sd + 9), 0, 1), open_.reshape(-1))
