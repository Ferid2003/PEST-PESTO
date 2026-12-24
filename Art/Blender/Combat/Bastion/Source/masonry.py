"""Stone-building helpers for the Bastion kit: numpy mesh batches, no Blender operators.

Every stone is its own bevelled, worn block. A piece collects parts in a `Mesh`,
then `Mesh.to_object()` makes a Blender object with area-weighted normals,
world-scale UVs and a vertex colour that the Unreal material reads:
  R  random value per stone (tint and roughness variation)
  G  exposure: 1 on worn edges, 0 deep in the joints
  B  1 near the ground, 0 from 2.5 m up (dirt and moss)

Local axes for wall parts: x along the wall, front faces -y, z up. Metres.
"""

import math

import bpy
import numpy as np

MATERIALS = ("Stone", "Trim", "Slate", "Iron", "Blight", "Glow", "Leaf")


def noise(p, scale=1.0, seed=0):
    """Smooth value noise in [-1, 1] for an (N, 3) array."""
    p = np.asarray(p, float) * scale + 1000.0 + seed * 17.31
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    total = np.zeros(len(p))
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = (i[:, 0] + a) * 374761393 + (i[:, 1] + b) * 668265263 + (i[:, 2] + c) * 2147483647
                h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF
                h = (h ^ (h >> 16)) & 0xFFFF
                w = ((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1])
                     * (f[:, 2] if c else 1 - f[:, 2]))
                total += w * h
    return total / 32767.5 - 1


def _template(n):
    """Surface grid of a cube with n stops per axis: index triples and quads."""
    index, points, quads = {}, [], []

    def vid(t):
        if t not in index:
            index[t] = len(points)
            points.append(t)
        return index[t]
    m = n - 1
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, m):
            for a in range(m):
                for b in range(m):
                    corners = []
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        t = [0, 0, 0]
                        t[axis], t[u], t[v] = side, a + da, b + db
                        corners.append(vid(tuple(t)))
                    quads.append(corners if side else corners[::-1])
    return np.array(points), np.array(quads)


_TEMPLATES = {n: _template(n) for n in (4, 5, 7)}


class Mesh:
    def __init__(self, seed=1):
        self.rng = np.random.default_rng(seed)
        self.parts = []          # (verts, quads, material index, rand, exposure)

    def add(self, verts, quads, mat="Stone", rand=None, exposure=None):
        verts = np.asarray(verts, float)
        n = len(verts)
        rand = np.full(n, self.rng.random()) if rand is None else np.broadcast_to(rand, n)
        exposure = np.full(n, 0.6) if exposure is None else np.broadcast_to(exposure, n)
        self.parts.append((verts, np.asarray(quads, int), MATERIALS.index(mat), rand, exposure))

    def transform(self, fn, start=0):
        self.parts[start:] = [(fn(v), *rest) for v, *rest in self.parts[start:]]

    def extend(self, other, offset=(0, 0, 0), yaw=0.0, scale=1.0):
        c, s = math.cos(yaw), math.sin(yaw)
        rot = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        for v, *rest in other.parts:
            self.parts.append((v @ rot * scale + np.array(offset), *rest))

    def stones(self, centres, halves, bevel=0.035, wear=0.018, mat="Stone", detail=5, yaw=None, tilt=0.0):
        """Batch of worn blocks. centres and halves are (N, 3)."""
        centres, halves = np.atleast_2d(centres).astype(float), np.atleast_2d(halves).astype(float)
        count = len(centres)
        if not count:
            return
        grid, quads = _TEMPLATES[detail]
        if mat == "Trim":            # dressed stone: crisp arrises, broken here and there
            bevel, wear = bevel * 0.5, wear * 0.7
        r = np.minimum(bevel, halves.min(axis=1) * 0.6)[:, None]
        r = r * self.rng.uniform(0.7, 1.4, (count, 1))
        r = np.minimum(r, halves.min(axis=1, keepdims=True) * 0.8)
        inner = halves - r
        stops = {4: (-1, -1, 1, 1), 5: (-1, -1, 0, 1, 1), 7: (-1, -1, -0.5, 0, 0.5, 1, 1)}[detail]
        stops = np.array(stops, float)
        p = stops[grid][None] * inner[:, None, :]
        outer = np.where(grid == 0, -1.0, np.where(grid == detail - 1, 1.0, 0.0))
        length = np.linalg.norm(outer, axis=1, keepdims=True)
        p = p + (outer / length)[None] * r[:, None, :]
        corner = (np.abs(outer).sum(axis=1) > 1)[None, :]
        if tilt:
            p = p + np.cross(self.rng.normal(0, tilt, (count, 1, 3)), p)
        if yaw is not None:
            c, s = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
            p = np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c, p[..., 2]], -1)
        flat = (p + centres[:, None, :]).reshape(-1, 3)
        seed = int(self.rng.integers(1000))
        push = np.stack([noise(flat, 2.3, seed + k) + 0.6 * noise(flat, 6.1, seed + k + 9) for k in range(3)], 1)
        chips = np.clip(noise(flat, 3.7, seed + 5) - (0.25 if mat == "Trim" else 0.35), 0, 1)[:, None] * corner.repeat(count, 0).reshape(-1, 1)
        towards = -p.reshape(-1, 3)
        flat = flat + push * wear + towards * chips * 0.16
        k = len(grid)
        faces = (quads[None] + (np.arange(count) * k)[:, None, None]).reshape(-1, 4)
        self.add(flat, faces, mat, np.repeat(self.rng.random(count), k),
                 np.where(corner.repeat(count, 0).reshape(-1), 1.0, 0.55))

    def box(self, x0, x1, y0, y1, z0, z1, mat="Stone", exposure=0.0):
        """Plain filler behind the stonework (the mortar bed). Never a visible surface on its own."""
        v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, q, mat, 0.5, exposure)

    def sweep(self, profile, path, mat="Trim", closed=False, normal=(0, -1, 0), wear=0.008):
        """Sweep a moulding. profile: (out, up) pairs. `out` follows `normal`, `up` is the
        path's left side when seen from the front, so arches get their moulding outside."""
        path, n = np.asarray(path, float), np.array(normal, float)
        t = np.roll(path, -1, 0) - np.roll(path, 1, 0)
        if not closed:
            t[0], t[-1] = path[1] - path[0], path[-1] - path[-2]
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        up = np.cross(n, t)
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        prof = np.asarray(profile, float)
        v = path[:, None] + n * prof[None, :, :1] + up[:, None] * prof[None, :, 1:]
        rows, cols = len(path), len(prof)
        v = v.reshape(-1, 3)
        v = v + np.stack([noise(v, 3.1, k) for k in range(3)], 1) * wear
        q = []
        for i in range(rows if closed else rows - 1):
            for j in range(cols - 1):
                a, b = i * cols + j, ((i + 1) % rows) * cols + j
                q.append((a, a + 1, b + 1, b))
        q = np.array(q)
        face = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
        if (face @ n).sum() < 0:
            q = q[:, ::-1]
        peak = prof[:, 0].max() or 1
        self.add(v, q, mat, None, np.tile(np.clip(prof[:, 0] / peak, 0, 1), rows))

    def lathe(self, profile, centre=(0, 0), sides=16, mat="Trim", wear=0.006, flutes=0, depth=0.0, turn=0.0):
        """Turned shape from (radius, z) pairs. `flutes` cuts ribs around it."""
        a = np.arange(sides) / sides * math.tau + turn
        prof = np.asarray(profile, float)
        ring = 1 - depth * (0.5 + 0.5 * np.cos(a * flutes)) if flutes else np.ones(sides)
        r = prof[:, :1] * ring[None]
        v = np.stack([centre[0] + r * np.cos(a), centre[1] + r * np.sin(a),
                      np.repeat(prof[:, 1:], sides, 1)], -1).reshape(-1, 3)
        v = v + np.stack([noise(v, 3.3, k) for k in range(3)], 1) * wear
        q = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j)
             for i in range(len(prof) - 1) for j in range(sides)]
        self.add(v, q, mat, None, 0.7)

    def horn(self, path, radius, mat="Iron", sides=14, ridges=9):
        """Curved, ridged horn that tapers to a point along `path`."""
        path = np.asarray(path, float)
        t = np.gradient(path, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        side = np.cross(t, np.cross(t[0], t[-1]) + 1e-6)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        other = np.cross(t, side)
        u = np.linspace(0, 1, len(path))
        r = radius * (1 - u) ** 0.8 * (1 + 0.09 * np.abs(np.sin(u * ridges * math.pi))) + 0.004
        a = np.arange(sides) / sides * math.tau
        v = path[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * other[:, None])
        n = sides
        q = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(path) - 1) for j in range(n)]
        v = v.reshape(-1, 3)
        self.add(v + noise(v, 5.0, 3)[:, None] * 0.006, q, mat, None, 0.8)

    def crystal(self, base, tip, radius, mat="Blight", sides=6):
        """Faceted crystal shard with a chiselled point."""
        base, tip = np.array(base, float), np.array(tip, float)
        axis = tip - base
        side = np.cross(axis, (0.3, 0.9, 0.1))
        side /= np.linalg.norm(side)
        other = np.cross(axis, side) / np.linalg.norm(axis)
        a = np.arange(sides) / sides * math.tau
        rows = []
        for t, r in ((0, 0.75), (0.35, 1.0), (0.72, 0.8), (1.0, 0.04)):
            rr = radius * r * self.rng.uniform(0.82, 1.15, sides)
            shift = self.rng.uniform(-0.06, 0.06, sides) if 0 < t < 1 else np.zeros(sides)
            rows.append(base + axis * (t + shift)[:, None] + (np.cos(a) * rr)[:, None] * side
                        + (np.sin(a) * rr)[:, None] * other)
        v = np.concatenate(rows)
        faces, flat = [], []
        for i in range(3):
            for j in range(sides):
                faces.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
        for f in faces:                      # split vertices: crystals keep hard facets
            flat.extend(v[list(f)])
        self.add(flat, np.arange(len(flat)).reshape(-1, 4), mat, None, np.tile([0.3, 0.3, 0.9, 0.9], len(faces)))

    # --- Output ---------------------------------------------------------------
    def to_object(self, name, materials):
        counts = np.cumsum([0] + [len(p[0]) for p in self.parts])
        v = np.concatenate([p[0] for p in self.parts])
        q = np.concatenate([p[1] + o for p, o in zip(self.parts, counts)])
        mat = np.concatenate([np.full(len(p[1]), p[2]) for p in self.parts])
        rand = np.concatenate([p[3] for p in self.parts])
        exposure = np.concatenate([p[4] for p in self.parts])

        face_n = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
        vert_n = np.zeros_like(v)
        for k in range(4):
            np.add.at(vert_n, q[:, k], face_n)      # area weighted, so big faces stay flat
        vert_n /= np.maximum(np.linalg.norm(vert_n, axis=1, keepdims=True), 1e-9)

        me = bpy.data.meshes.new(name)
        me.from_pydata(v.tolist(), [], q.tolist())
        used = sorted(set(mat.tolist()))
        for m in used:
            me.materials.append(materials[MATERIALS[m]])
        me.polygons.foreach_set("material_index", np.searchsorted(used, mat).astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))

        # Box-projected UVs, 1 UV unit = 2 m, shifted per stone so neighbours never match.
        axis = np.abs(face_n).argmax(1)
        loops = q.reshape(-1)
        ax = np.repeat(axis, 4)
        p = v[loops]
        uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])) / 2.0
        shift = rand[q[:, 0]]
        uv = uv + np.repeat(np.stack([shift * 7.13, shift * 3.77], 1), 4, 0)
        me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv.astype(np.float32).ravel())
        ground = np.clip(1 - v[:, 2] / 2.5, 0, 1)
        colour = np.stack([rand, exposure, ground, np.ones(len(v))], 1).astype(np.float32)
        me.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color", colour.ravel())
        me.update()
        me.validate()
        me.normals_split_custom_set_from_vertices(vert_n.tolist())
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# --- Pointed arches -----------------------------------------------------------
def arch_half_width(z, half, spring, apex):
    """Half width of a pointed-arch opening at height z (0 above the apex)."""
    z = np.asarray(z, float)
    rise = apex - spring
    radius = (rise * rise + half * half) / (2 * half)
    lift = np.clip(z - spring, 0, None)
    w = np.sqrt(np.clip(radius ** 2 - lift ** 2, 0, None)) - (radius - half)
    return np.where(z <= spring, half, np.where(z >= apex, 0, np.clip(w, 0, half)))


def arch_path(half, spring, apex, y=0.0, base=None, n=14, cx=0.0):
    """Points up the left jamb, over the point and down the right one."""
    zs = spring + (apex - spring) * np.sin(np.linspace(0, math.pi / 2, n))
    w = arch_half_width(zs, half, spring, apex)
    left = [(cx - a, y, z) for a, z in zip(w, zs)]
    right = [(cx + a, y, z) for a, z in zip(w[::-1], zs[::-1])][1:]
    legs = ([(cx - half, y, base)], [(cx + half, y, base)]) if base is not None else ([], [])
    return np.array(legs[0] + left + right + legs[1])


def courses(mesh, x0, x1, z0, z1, y=0.0, depth=0.35, height=0.42, length=0.85, opening=None,
            jitter=0.03, mat="Stone", detail=5, missing=0.0, bed=True, free=False):
    """Running-bond stonework filling a rectangle, leaving `opening` = [(cx, half, spring, apex, sill)].

    free: the ends and the back can be seen, so the mortar bed stays inside the stones."""
    rng = mesh.rng
    rows = max(1, round((z1 - z0) / height))
    edges = np.linspace(z0, z1, rows + 1)
    if rows > 2:
        edges[1:-1] += rng.uniform(-0.06, 0.06, rows - 1) * height
    centres, halves = [], []
    for i in range(rows):
        lo, hi = edges[i], edges[i + 1]
        mid = (lo + hi) / 2
        spans = [(x0, x1)]
        for cx, half, spring, apex, sill in opening or ():
            w = float(arch_half_width(max(lo, sill), half, spring, apex)) if mid > sill else 0
            if w > 0:
                spans = [s for a, b in spans for s in ((a, min(b, cx - w)), (max(a, cx + w), b)) if s[1] - s[0] > 0.02]
        for a, b in spans:
            if bed:
                inset = 0.06 if free else 0
                mesh.box(a + inset, b - inset, y + max(0.07, jitter + 0.04), y + depth + (-inset or 0.05), lo, hi)
            cuts = [a]
            step = length * (0.5 if i % 2 else 1.0)
            while cuts[-1] + step < b - length * 0.4:
                cuts.append(cuts[-1] + step * rng.uniform(0.75, 1.25))
                step = length
            cuts.append(b)
            for c, d in zip(cuts, cuts[1:]):
                if d - c < 0.04 or rng.random() < missing:
                    continue
                out = rng.uniform(0, jitter)
                centres.append(((c + d) / 2, y + out + depth / 2, mid))
                halves.append(((d - c) / 2 - 0.008, depth / 2, (hi - lo) / 2 - 0.008))
    if centres:
        mesh.stones(centres, halves, mat=mat, detail=detail)


def voussoirs(mesh, half, spring, apex, y=0.0, depth=0.5, thick=0.38, count=None, cx=0.0, proud=0.05, mat="Trim"):
    """Wedge stones around a pointed arch."""
    pts = arch_path(half, spring, apex, n=40, cx=cx)[:, [0, 2]]
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    count = count or max(6, round(s[-1] / 0.42) // 2 * 2)
    for i in range(count):
        t0, t1 = s[-1] * i / count, s[-1] * (i + 1) / count
        a, b = (np.array([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])]) for t in (t0, t1))
        mid, along = (a + b) / 2, b - a
        width = np.linalg.norm(along)
        along /= width
        out = np.array([-along[1], along[0]])
        big = thick * (1.0 if i % 2 else 1.18)
        start = len(mesh.parts)
        mesh.stones([(0, 0, 0)], [(width / 2 + 0.03, depth / 2, big / 2)], bevel=0.03, mat=mat)
        centre = mid + out * big / 2

        def place(v, along=along, out=out, centre=centre, big=big, width=width):
            flare = 1 + (v[:, 2] / big) * 0.5 * min(1.0, big / width * 0.35)
            x = v[:, 0] * flare
            return np.stack([centre[0] + along[0] * x + out[0] * v[:, 2],
                             y - proud + depth / 2 + v[:, 1],
                             centre[1] + along[1] * x + out[1] * v[:, 2]], 1)
        mesh.transform(place, start)
