#!/usr/bin/env python3
"""Check a night-arena layout (its hidden collision) without opening Unreal.

Walks the layout on a 0.25 m grid as two characters: a player-sized one, and the
Brood Tyrant (1.2 m radius, 2.8 m tall), the largest enemy. They step up 0.45 m,
never jump, and can drop any height. Fails if a spawn point is blocked, or if a
spawn can't walk to the players' start and back.

Usage: python tools/check_arena.py [arena_bastion_layout]
"""
import importlib
import math
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Unreal" / "Content" / "Python"))
CELL, STEP = 0.25, 0.45
WALKERS = {"player": (0.5, 1.9), "boss": (1.2, 2.8)}   # radius, height
MAX_SLOPE = 35.0


def build(layout):
    solids = {}   # cell -> [(bottom, top)]

    def add(x0, x1, y0, y1, span):
        for i in range(math.ceil(x0 / CELL - 0.5), math.ceil(x1 / CELL - 0.5)):
            for j in range(math.ceil(y0 / CELL - 0.5), math.ceil(y1 / CELL - 0.5)):
                solids.setdefault((i, j), []).append(span((i + 0.5) * CELL, (j + 0.5) * CELL))

    for b in layout.boxes:
        (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
        add(x0, x1, y0, y1, lambda x, y, s=(z0, z1): s)
    for r in layout.ramps:
        low, high, half = r["low"], r["high"], r["width"] / 2
        axis = 0 if low[0] != high[0] else 1
        run = high[axis] - low[axis]

        def span(x, y, low=low, high=high, axis=axis, run=run, t=r["thickness"]):
            top = low[2] + (high[2] - low[2]) * ((x, y)[axis] - low[axis]) / run
            return top - t, top
        lo, hi = sorted((low[axis], high[axis]))
        if axis == 0:
            add(lo, hi, low[1] - half, low[1] + half, span)
        else:
            add(low[0] - half, low[0] + half, lo, hi, span)
    return solids


def walkable(solids, radius, tall):
    """cell -> floor heights where the whole character fits."""
    reach = int(radius / CELL)
    around = [(a, b) for a in range(-reach, reach + 1) for b in range(-reach, reach + 1)
              if math.hypot(a, b) * CELL <= radius]
    result = {}
    for (i, j), spans in solids.items():
        for _, top in spans:
            fits = all(not (bottom < top + tall and other > top + STEP)
                       for a, b in around for bottom, other in solids.get((i + a, j + b), ()))
            if fits:
                result.setdefault((i, j), set()).add(round(top, 3))
    return result


def flood(floors, starts, downhill=True):
    """Every standing spot reachable from starts. downhill=False walks the paths in reverse."""
    seen, queue = set(starts), deque(starts)
    while queue:
        i, j, z = queue.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for z2 in floors.get((i + a, j + b), ()):
                rise = z2 - z if downhill else z - z2
                node = (i + a, j + b, z2)
                if rise <= STEP and node not in seen:
                    seen.add(node)
                    queue.append(node)
    return seen


def check_walker(who, solids, layout, points, errors):
    """Append problems for one character size and return the area it can reach."""
    floors = walkable(solids, *WALKERS[who])

    def node(label, p):
        i, j = math.floor(p[0] / CELL), math.floor(p[1] / CELL)
        z = min(floors.get((i, j), ()), key=lambda h: abs(h - p[2]), default=None)
        if z is None or abs(z - p[2]) > 0.1:
            errors.append(f"{who}: {label} at {p} is blocked or not on a floor")
            return None
        return i, j, z

    starts = [n for k, p in enumerate(layout.player_starts) if (n := node(f"player start {k}", p))]
    nodes = [(label, n) for label, p in points if (n := node(label, p))]
    out, back = flood(floors, starts[:1]), flood(floors, starts[:1], downhill=False)
    for label, n in nodes:
        if n not in out:
            errors.append(f"{who}: can't walk from the start to {label}")
        if n not in back:
            errors.append(f"{who}: can't walk from {label} to the start")
    trapped = {(i, j) for i, j, z in out - back}
    if trapped:
        i, j = min(trapped)
        errors.append(f"{who}: {len(trapped)} cells can be entered but not left, e.g. ({i * CELL}, {j * CELL})")
    return len(out) * CELL * CELL


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "arena_bastion_layout"
    layout = importlib.import_module(name)
    solids, errors = build(layout), []
    spawns = [(f"enemy spawn {k}", p) for k, p in enumerate(layout.enemy_spawns)]
    boss = [("boss spawn", layout.boss_spawn)]
    area = check_walker("player", solids, layout, spawns + boss, errors)
    check_walker("boss", solids, layout, boss, errors)
    for r in layout.ramps:
        rise, run = r["high"][2] - r["low"][2], math.dist(r["low"][:2], r["high"][:2])
        if math.degrees(math.atan2(rise, run)) > MAX_SLOPE:
            errors.append(f"{r['name']} is steeper than {MAX_SLOPE} degrees")
    names = [d["name"] for d in layout.boxes + layout.ramps + layout.lights]
    for dup in {n for n in names if names.count(n) > 1}:
        errors.append(f"duplicate name {dup}")

    for e in errors:
        print("ERROR", e)
    print(f"{name}: {len(names)} hidden parts and lights, {len(layout.kit)} kit pieces, {area:.0f} m2 reachable, {len(errors)} error(s)")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
