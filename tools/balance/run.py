#!/usr/bin/env python3
"""Plays whole campaigns with 1 to 4 players and compares them with the pacing targets.

    python tools/balance/run.py            # everything, about a minute; fails when a target is missed
    python tools/balance/run.py --days 20  # a shorter look, without the checks that need the full length
    python tools/balance/run.py --players 2 --diary   # one line per day
    python tools/balance/run.py --skip 0.5            # a team that stays out of the arena every other night

It uses the game's own rules and data: the restaurant (PrSim), the upgrades (EffectsCore), the farm (FarmRules) and the
files in Unreal/Content/Data. So after changing a number there, run this again. What it assumes is in ASSUME below.
Method and results: Docs/Design/Balance.md
"""
import argparse
import csv
import json
import os
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "Unreal/Source/PestPesto"
DATA = ROOT / "Unreal/Content/Data"
ECONOMY = json.loads((DATA / "economy.json").read_text(encoding="utf-8"))

# How people play. Real minutes of one game day: farming in the morning, service, an evening round, the arena.
ASSUME = dict(
    morning=240, service=760, evening=120, night=600,       # seconds. Menu writing and cooking ahead come on top of the morning
    skill=72, pace=1.25,                                     # an average cook, 25% slower than the restaurant tests assume
    farmers={1: .1, 2: .4, 3: .8, 4: 1.2},                   # people on the farm during service
    plots={1: 1, 2: 2, 3: 3, 4: 3, 5: 3},                    # fields a team owns at each farm level
    visits=5,                                                # times a day somebody looks after the pens, trees and forage
    collections=6,                                           # animal pens emptied per player and day
    extra_minutes=5,                                         # menu, cooking ahead, shopping, walking
)
DAY_MINUTES = (ASSUME["morning"] + ASSUME["service"] + ASSUME["evening"] + ASSUME["night"]) / 60 + ASSUME["extra_minutes"]
# When each area level should open, in game days, for a team of two.
LEVEL_DAY = {2: 4, 3: 10, 4: 20, 5: 32}
SPREAD = (.45, 2.1)         # other team sizes may be this much faster or slower than a team of two
FULL_DAY = (38, 60)         # a team of two owns every shared upgrade between these days
MAX_LOST = .12              # share of guests who walk out
FEED = (1.3, 5)             # harvest compared with what guests and animals use. A level 5 farm may grow more
SPOTS = {"Lemon": 2, "Olive": 2, "Grape": 4, "Cocoa": 1, "Mushroom": 3, "Truffle": 2}      # in L_Valley: farm_setup.py. One pen of each animal
BLIGHT_PLOTS, BLIGHT_ANIMALS = .1, .35      # share of plots and of each pen that stands still after a skipped night. Designed, not built yet
KITCHEN_FROM_FARM = {"Flour": ("Wheat", 2), "OliveOil": ("Olive", 3)}
SEEDS = 3
SOURCE = {i["id"]: i.get("source") for i in json.loads((DATA / "restaurant_data.json").read_text(encoding="utf-8"))["items"]}


def build(out):
    """Compiles the two simulators next to each other."""
    flags = [os.environ.get("CXX", "g++"), "-std=c++20", "-O2", f"-I{SRC}", f"-I{SRC / 'Restaurant'}"]
    rules = [*sorted((SRC / "Restaurant").glob("Pr*.cpp")), SRC / "Effects/EffectsCore.cpp", HERE / "campaign.cpp"]
    rules = [f for f in rules if f.name not in ("PrHud.cpp", "PrChef.cpp", "PrView.cpp")]
    jobs = [(f, out / (f.stem + ".o")) for f in rules]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        done = [pool.submit(subprocess.run, [*flags, "-c", str(f), "-o", str(o)], check=True) for f, o in jobs]
        done += [pool.submit(subprocess.run, [*flags, str(HERE / f"{name}.cpp"), "-o", str(out / name)], check=True) for name in ("farm_day", "yard")]
        for d in done:
            d.result()
    subprocess.run([flags[0], *(str(o) for _, o in jobs), "-o", str(out / "campaign")], check=True)
    rows = json.loads((DATA / "farm_crops.json").read_text(encoding="utf-8"))["Crops"]
    gates = json.loads((DATA / "upgrades.json").read_text(encoding="utf-8"))["reputation_gates"]
    for level, gate in enumerate(gates, 1):         # one table per area level, with the crops whose seeds are out by then
        with open(out / f"crops{level}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, [*rows[0], "Reputation", "bWild"], restval=False)
            w.writeheader()
            w.writerows({**r, "Companions": ",".join(r["Companions"])} for r in rows if r.get("Reputation", 0) <= gate)


def essence(players, won=True):
    """What one player earns in a five-wave run. Enemies as in GDD 05, +60% for each extra player, one boss."""
    e = ECONOMY["essence"]
    more = 1 + .6 * (players - 1)
    kills = sum(n * e["kill"][kind] for wave in e["waves"] for kind, n in wave.items())
    total = kills * more + e["kill"]["BroodTyrant"] + sum(e["waveBonus"] * (i + 1) for i in range(len(e["waves"]) + 1))
    return round(total if won else total / 2 * .5)


def yard(out):
    """Pens, trees, vines and forage, per game day."""
    a = ASSUME
    pens = [",".join(str(x) for x in ("Pen", p["Seconds"], *(v for g in p["Products"] for v in (g["Item"], g["Count"]))))
            for p in json.loads((DATA / "farm_animals.json").read_text(encoding="utf-8"))["Animals"]]
    args = [out / "yard", out / "crops5.csv", a["morning"] + a["service"] + a["evening"] + a["night"], a["night"], a["visits"], *pens, *(f"{k},{v}" for k, v in SPOTS.items())]
    lines = subprocess.run([str(x) for x in args], capture_output=True, text=True, check=True).stdout.splitlines()
    return {k: float(v) for k, v in (l.split("\t") for l in lines)}


def farm(out, players, plots, level=1, sprinklers=False):
    a = ASSUME
    args = [out / "farm_day", out / f"crops{level}.csv", plots, players, int(sprinklers), a["morning"], a["service"], a["evening"], a["night"], a["pace"], a["farmers"][players]]
    lines = subprocess.run([str(x) for x in args], capture_output=True, text=True, check=True).stdout.splitlines()
    head = [float(x) for x in lines[0].split("\t")[1:]]
    return dict(food=head[0], plain=head[1], fine=head[2], superb=head[3], harvests=head[4], chores=head[5],
                per_plot={k: float(v) for k, v in (l.split("\t") for l in lines[1:])})


def missing():
    """Ingredients that nothing in the game gives yet."""
    grown = {c["Name"] for c in json.loads((DATA / "farm_crops.json").read_text(encoding="utf-8"))["Crops"]}
    return [i for i, s in SOURCE.items() if s in ("forage", "vineyard", "crop", "tree") and i not in grown]


def campaign(out, players, days, seed, work, without, spots, today, skip):
    a = ASSUME
    land = ",".join(str(f["price"]) for f in ECONOMY["fields"] if f["price"])
    args = [out / "campaign", DATA / "restaurant_data.json", DATA / "upgrades.json", players, days, seed, a["skill"], a["pace"],
            round(work["harvests"]), round(work["chores"]), a["collections"], essence(players), land or "-", ECONOMY["startCoins"], ",".join(without) or "-",
            ",".join(f"{k}:{v:.0f}" for k, v in spots.items() if k in SOURCE), skip, *(["today"] if today else [])]
    text = subprocess.run([str(x) for x in args], capture_output=True, text=True, check=True).stdout
    rows = [l for l in text.splitlines() if not l.startswith("#")]
    out_rows = []
    for r in csv.DictReader(rows, delimiter="\t"):
        used = {k: int(v) for k, v in (x.split(":") for x in r.pop("used").split())}
        out_rows.append({k: float(v) for k, v in r.items()} | {"used": used})
    extra = {l.split("\t")[0]: dict((k, int(v)) for k, v in (x.split(":") for x in l.split("\t")[1:])) for l in text.splitlines() if l.startswith("#")}
    return out_rows, extra


def level_days(rows):
    """First day each area level is open, as the average of the three areas."""
    found = {}
    for level in LEVEL_DAY:
        days = [next((r["day"] for r in rows if r[area] >= level), None) for area in ("farm", "kitchen", "dining")]
        found[level] = None if None in days else statistics.mean(days)
    return found


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--days", type=int, default=60)
    p.add_argument("--players", type=int)
    p.add_argument("--diary", action="store_true")
    p.add_argument("--today", action="store_true", help="only upgrades that are for sale now, without those marked as coming later")
    p.add_argument("--skip", type=float, default=0, help="share of nights on which the team stays out of the arena, 0 to 1")
    o = p.parse_args()
    # A skipped night is slept through, so nothing grows in it, and the blight takes its part of the farm (GDD 05).
    ASSUME["night"] = round(ASSUME["night"] * (1 - o.skip))
    healthy, sound = 1 - BLIGHT_PLOTS * o.skip, 1 - BLIGHT_ANIMALS * o.skip
    sizes = [o.players] if o.players else [1, 2, 3, 4]
    problems = []

    def check(ok, text):
        if not ok:
            problems.append(text)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(os.cpu_count()) as pool:
        out = Path(tmp)
        build(out)
        fields = ECONOMY["fields"]
        work = {n: farm(out, n, fields[0]["plots"]) for n in sizes}
        animals = {i for i, s in SOURCE.items() if s == "animal"}
        spots = {k: v * (1 if k == "Meals" else sound if k in animals else healthy) for k, v in yard(out).items()}
        jobs = {(n, s): pool.submit(campaign, out, n, o.days, s, work[n], missing(), spots, o.today, o.skip) for n in sizes for s in range(1, SEEDS + 1)}
        runs = {n: [jobs[n, s].result() for s in range(1, SEEDS + 1)] for n in sizes}
        # Farm supply for the fields owned at each level.
        supply = {(n, lv): pool.submit(farm, out, n, sum(f["plots"] for f in fields[:min(count, len(fields))]), lv, lv >= 4) for n in sizes for lv, count in ASSUME["plots"].items()}
        supply = {k: v.result() for k, v in supply.items()}
        for grown in supply.values():
            grown["food"] *= healthy

    if o.diary:
        for n in sizes:
            print("  ".join(k for k in runs[n][0][0][0] if k != "used"))
            for r in runs[n][0][0]:
                print("  ".join(f"{v:g}" for k, v in r.items() if k != "used"))

    total = sum(round(u["base"] * u["growth"] ** i) for u in json.loads((DATA / "upgrades.json").read_text(encoding="utf-8"))["upgrades"] if u["currency"] == "Coins" for i in range(u["levels"]))
    total += sum(f["price"] for f in fields)
    print(f"One game day is about {DAY_MINUTES - 10 * o.skip:.0f} real minutes. All shared upgrades and land together cost {total} coins.\n")
    print("players | area level 2, 3, 4, 5 on day | all bought | coins per day at level 1, 2, 3, 4, 5 | days without a purchase | walked out | stars | Tips a day | own upgrades a day | all own ones, Tips and Essence | best job level on day 10, 20, 40")
    mean = {}
    for n in sizes:
        days = [level_days(rows) for rows, _ in runs[n]]
        reach = {lv: statistics.mean(d[lv] for d in days) if all(d[lv] for d in days) else None for lv in LEVEL_DAY}
        flat = [r for rows, _ in runs[n] for r in rows]
        full = [first_day(rows, "left") for rows, _ in runs[n]]
        full = statistics.mean(full) if all(full) else None
        mean[n] = dict(reach=reach, full=full)
        coins = [statistics.mean([r["earned"] for r in flat if r["tier"] == t] or [0]) for t in range(1, 6)]
        busy = [r for rows, _ in runs[n] for r in rows if not full or r["day"] < full]
        idle = sum(r["bought"] == 0 for r in busy) / len(busy)
        lost = sum(r["lost"] for r in flat) / max(1, sum(r["lost"] + r["guests"] for r in flat))
        stars = statistics.mean(r["stars"] for r in flat)
        tips = statistics.mean(r["tips"] for r in flat)
        own = statistics.mean(r["pboughtT"] for r in flat if r["day"] <= 40)
        job = [statistics.mean(r["job"] for r in flat if r["day"] == d) if d <= o.days else 0 for d in (10, 20, 40)]
        show = lambda v: f"{v:.0f}" if v else "never"
        own_full = ", ".join(show(first_day(runs[n][0][0], key)) for key in ("leftT", "leftE"))
        print(f"{n} | {', '.join(show(reach[lv]) for lv in LEVEL_DAY)} | {show(full)} | {', '.join(f'{c:.0f}' for c in coins)} | {idle:.0%} | {lost:.0%} | {stars:.2f} | {tips:.0f} | {own:.1f} | {own_full} | {', '.join(f'{j:.0f}' for j in job)}")
        first = statistics.mean(r["bought"] for r in flat if r["day"] == 1)
        check(first >= 1, f"{n} players buy nothing on the first day")
        check(lost <= MAX_LOST, f"{n} players: {lost:.0%} of guests walk out")
        check(idle <= .25, f"{n} players: no purchase on {idle:.0%} of days")

    print("\nKitchen use against harvest, crops per day (area level: used by guests and animals / grown on the fields owned by then, share superb)")
    for n in sizes:
        cells = []
        for lv in range(1, 6):
            day_rows = [r for rows, _ in runs[n] for r in rows if r["tier"] == lv]
            if not day_rows:
                continue
            grown = supply[n, lv]
            need, plots = 0, 0
            for r in day_rows:
                for item, count in r["used"].items():
                    crop, times = KITCHEN_FROM_FARM.get(item, (item, 1))
                    if crop in grown["per_plot"]:
                        need += count * times
            need = need / len(day_rows) + spots["Meals"]
            ratio = grown["food"] / max(1, need)
            cells.append(f"{lv}: {need:.0f} / {grown['food']:.0f} ({grown['superb']:.0%})")
            check(FEED[0] <= ratio and (ratio <= FEED[1] or lv == 5), f"{n} players, level {lv}: the farm grows {ratio:.1f} times what the kitchen uses")
        print(f"{n} | " + " | ".join(cells))

    print("\nPens, trees, vines and forage: used per day at area level 1 to 5, by team size, against what they give in a day with " + f"{ASSUME['visits']} visits")
    for item, given in spots.items():
        if item == "Meals":
            continue
        names = {item: 1} | {k: times for k, (crop, times) in KITCHEN_FROM_FARM.items() if crop == item}
        use = {n: [sum(r["used"].get(k, 0) * t for r in rows_at for k, t in names.items()) / len(rows_at) if (rows_at := [r for rows, _ in runs[n] for r in rows if r["tier"] == lv]) else None
                   for lv in range(1, 6)] for n in sizes}
        print(f"{item} {given:.0f} | " + " | ".join(f"{n}: " + ", ".join("-" if v is None else f"{v:.0f}" for v in row) for n, row in use.items()))
        if item == "Olive":         # the others run out in the simulated kitchen too, oil doesn't
            most = max(v for row in use.values() for v in row if v is not None)
            check(given >= .9 * most, f"olives: {given:.0f} a day, but the kitchen presses up to {most:.0f}")
    print(f"The animals eat {spots['Meals']:.0f} crops a day.")

    print("\nAchievements: day on which each step is reached")
    goals = json.loads((DATA / "upgrades.json").read_text(encoding="utf-8"))["goals"]
    for n in sizes:
        rate = {k: v / o.days for k, v in runs[n][0][1]["#goals"].items()}
        print(f"{n} | " + " | ".join(f"{g['name']} {', '.join(f'{step / rate[g_id]:.0f}' for step in g['steps'])}" for g in goals for g_id in [g["id"]]))
    print("\nEssence for one player in a won run: " + ", ".join(f"{n} players {essence(n)}" for n in sizes))
    if o.days >= 60:
        for n in sizes:
            two = mean.get(2, mean[n])
            for lv, want in LEVEL_DAY.items():
                got = mean[n]["reach"][lv]
                goal = want if n == 2 else two["reach"][lv]
                if goal and goal * SPREAD[1] > o.days and not got:
                    continue        # later than this simulation looks
                low, high = (.75, 1.3) if n == 2 else SPREAD
                check(got and goal and goal * low - 1 <= got <= goal * high + 1, f"{n} players reach level {lv} on day {got and round(got)}, wanted about {goal and round(goal)}")
        if 2 in mean:
            check(mean[2]["full"] and FULL_DAY[0] <= mean[2]["full"] <= FULL_DAY[1], f"a team of two owns everything on day {mean[2]['full']}")
    for text in problems:
        print("MISSED: " + text)
    print("\nAll targets are met." if not problems else f"\n{len(problems)} targets missed.")
    sys.exit(bool(problems))


def first_day(rows, key):
    """The day nothing is left to buy: "left" shared, "leftT" own ones for Tips, "leftE" own ones for Essence."""
    return next((r["day"] for r in rows if r[key] == 0), None)


if __name__ == "__main__":
    main()
