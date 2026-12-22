#!/usr/bin/env python3
"""Build and run the enemy tactics simulator, and compare the squad brain with the first enemy behaviour.

Usage: python tools/tactics_sim/run.py [layout module] [--seconds 90] [--seeds 4]
Needs g++. Writes everything to build/tactics_sim/.
"""
import argparse
import importlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build" / "tactics_sim"
sys.path[:0] = [str(ROOT / "Unreal" / "Content" / "Python"), str(HERE)]

# Player habits to test on each map: a lap to run in circles, and a spot to defend. Metres.
HABITS = {
    "arena_bastion_layout": dict(loop=[(8, -12), (15, -8), (15, 4), (8, 6.5), (-8, 6.5), (-15, 4), (-15, -8), (-8, -12)], hold=[(0, 20, 4)]),
    "arena_vertical_test": dict(loop=[(10, -10), (10, 10), (-10, 10), (-10, -10)], hold=[(0, 0, 8)]),
}


def write_map(name):
    layout = importlib.import_module(name)
    cm = lambda p: " ".join(f"{c * 100:.1f}" for c in (*p, 0)[:3])
    lines = [f"box {cm(b['min'])} {cm(b['max'])}" for b in layout.boxes]
    lines += [f"ramp {cm(r['low'])} {cm(r['high'])} {r['width'] * 50:.1f} {r['thickness'] * 100:.1f}" for r in layout.ramps]
    lines += [f"spawn {cm(p)}" for p in layout.enemy_spawns] + [f"start {cm(p)}" for p in layout.player_starts]
    habit = HABITS.get(name, {})
    lines += [f"{k} {cm(p)}" for k in ("loop", "hold") for p in habit.get(k, ())]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.txt"
    path.write_text("\n".join(lines) + "\n")
    return path


def build():
    src = ROOT / "Unreal" / "Source" / "PestPesto"
    exe = OUT / "sim"
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", f"-I{src / 'Public'}", str(HERE / "sim.cpp"),
                    *map(str, sorted((src / "Private" / "Combat").glob("Tactics*.cpp"))), "-o", str(exe)], check=True)
    return exe


def run(exe, map_file, mode, policy, seconds, seed, frames=None):
    cmd = [str(exe), str(map_file), mode, policy, str(seconds), str(seed)] + ([str(frames)] if frames else [])
    return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layout", nargs="?", default="arena_bastion_layout")
    ap.add_argument("--seconds", type=float, default=90)
    ap.add_argument("--seeds", type=int, default=4)
    a = ap.parse_args()
    exe, map_file = build(), write_map(a.layout)
    jobs = [(p, m, s) for p in ("kite", "roam", "hold", "duo") for m in ("old", "brain") for s in range(1, a.seeds + 1)]
    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(jobs, pool.map(lambda j: run(exe, map_file, j[1], j[0], a.seconds, j[2]), jobs)))
    keys = ["openGapDeg", "shareInOneQuarter", "within3m", "behind", "attackingNow", "high", "attacks", "landed", "damagePerMin", "longestQuiet", "kills", "traverses", "thinkMs", "thinkMaxMs"]
    print(f"{'':12}" + "".join(f"{k[:12]:>13}" for k in keys))
    for p in ("kite", "roam", "hold", "duo"):
        for m in ("old", "brain"):
            rows = [results[p, m, s] for s in range(1, a.seeds + 1)]
            print(f"{p + ' ' + m:12}" + "".join(f"{sum(r[k] for r in rows) / len(rows):13.2f}" for k in keys))
    for p in ("kite", "roam", "hold", "duo"):
        print(p, "attacks tried/landed:", {k: v for k, v in results[p, "brain", 1]["acts"].items() if v[0]})
    r = results["kite", "brain", 1]
    print("map points", r["nodes"], "build ms", r["buildMs"], "| time per job press/flank/cutoff/ambush/shoot/escort/fallback", r["roles"])


if __name__ == "__main__":
    main()
