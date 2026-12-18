"""Portable, standard-library decoder for the two original stage meshes."""
from pathlib import Path
from math import sqrt, isfinite
from struct import Struct
from functools import lru_cache

FACE = Struct("<9fI")
# Origin offsets in cm. Both sets live in the same editor level.
OFFSETS = {"Bistro": 0.0, "Foundry": 18000.0}


def position(shot, xyz):
    x, y, z = xyz
    return (100.0*y, 100.0*x + OFFSETS[shot], 100.0*z)


def linear(byte):
    t = byte/255.0
    return t/12.92 if t <= 0.04045 else ((t+0.055)/1.055)**2.4


@lru_cache(maxsize=2048)
def color(packed):
    return tuple(linear((packed >> i) & 255) for i in (16, 8, 0)) + (1.0,)


def unpack(shot, record):
    points = [position(shot, record[i:i+3]) for i in (0, 3, 6)]
    a, b, c = points
    ax, ay, az = (t-u for t, u in zip(c, a))
    bx, by, bz = (t-u for t, u in zip(b, a))
    # Swapping X and Y changes handedness. Keep clockwise UE winding.
    n = (ay*bz-az*by, az*bx-ax*bz, ax*by-ay*bx)
    length = sqrt(sum(i*i for i in n))
    if not isfinite(length) or length < 1e-10 or record[9] >> 25:
        raise ValueError(f"{shot} has an invalid triangle or colour")
    return points, tuple(i/length for i in n), color(record[9]), (record[9] >> 24)


def read_set(folder, shot):
    folder = Path(folder)
    lines = (folder / (shot + ".txt")).read_text(encoding="utf-8").splitlines()
    eye, aim = (position(shot, tuple(map(float, s.split()))) for s in lines[:2])
    fov = float(lines[2])
    if not all(map(isfinite, eye + aim)) or not 10 < fov < 160 or eye == aim:
        raise ValueError("Invalid camera")
    groups = []
    data = (folder / (shot + ".mesh")).read_bytes()
    offset = 0
    labels = set()
    for line in lines[3:]:
        count, label = line.split(" ", 1)
        end = offset + int(count)*FACE.size
        if not label or label in labels or not offset < end <= len(data):
            raise ValueError(f"Bad mesh group {shot}/{label}")
        labels.add(label)
        groups.append((label, memoryview(data)[offset:end]))
        offset = end
    if offset != len(data):
        raise ValueError("Manifest and mesh lengths differ")
    return eye, aim, fov, groups


def geometry(shot, raw):
    slots = [[], []]
    lo = [float("inf")]*3
    hi = [-float("inf")]*3
    for row in FACE.iter_unpack(raw):
        verts, normal, rgba, slot = unpack(shot, row)
        for v in verts:
            for i, t in enumerate(v):
                lo[i] = min(lo[i], t)
                hi[i] = max(hi[i], t)
        slots[slot].append((verts, normal, rgba))
    pivot = tuple((x+y)/2 for x, y in zip(lo, hi))
    return pivot, slots


if __name__ == "__main__":
    for shot in OFFSETS:
        eye, aim, fov, groups = read_set(Path(__file__).resolve().parents[2]/"SourceArt", shot)
        total = [0, 0]
        for name, raw in groups:
            pivot, slots = geometry(shot, raw)
            assert all(map(isfinite, pivot))
            assert sum(map(len, slots)) * FACE.size == len(raw)
            for i, slot in enumerate(slots):
                total[i] += len(slot)
                for verts, normal, rgba in slot:
                    assert abs(sum(v*v for v in normal)-1) < 1e-5
                    assert all(0 <= v <= 1 for v in rgba)
        print(f"{shot}: {len(groups)} groups, {sum(total):,} triangles "
              f"({total[1]:,} emissive), horizontal FOV {fov:g}")
