#!/usr/bin/env python3
"""Check the upgrade catalogue and write the files made from it.

    python tools/check_upgrades.py          # check, and fail if the generated files are out of date
    python tools/check_upgrades.py --write  # check, then write them

Source: Unreal/Content/Python/upgrade_catalog.py
Writes: Unreal/Content/Data/upgrades.json (read by the game) and Docs/Design/Upgrades_Catalogue.md
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Unreal" / "Content" / "Python"))
import upgrade_catalog as c  # noqa: E402

JSON_OUT = ROOT / "Unreal" / "Content" / "Data" / "upgrades.json"
DOC_OUT = ROOT / "Docs" / "Design" / "Upgrades_Catalogue.md"
errors = []


def number(stat, v):
    v = abs(v)
    if c.STATS[stat]["kind"] == "pct" or "chance" in c.STATS[stat]["meaning"]:
        return f"{round(v * 100, 1):g}%"
    return f"{v:g}"


def join(values):
    values = [str(v) for v in values]
    return values[0] if len(set(values)) == 1 else ", ".join(values[:-1]) + " or " + values[-1]


def text(entry):
    """Fill the placeholders of a description."""
    fill = {}
    for i, mod in enumerate(entry["mods"]):
        if not isinstance(mod["value"], list):
            fill[str(i)] = number(mod["stat"], mod["value"])
    for trig in entry.get("triggers", []):
        for key in ("every", "chance", "cooldown", *trig["args"]):
            v = trig[key] if key in trig else trig["args"][key]
            v = v if isinstance(v, list) else [v]
            if key in ("chance", "percent"):
                v = [f"{round(x * 100):g}%" for x in v]
            if key == "power":
                v = [f"{round(x * c.STATUSES[trig['args']['status']]['mods'][0]['value'] * 100):g}%" for x in v]
            fill[key] = join(v)
    return re.sub(r"\{(\w+)\}", lambda g: fill.get(g[1], g[0]), entry["desc"])


def check_mods(where, mods, levels=1, personal=False):
    for mod in mods:
        if personal and mod["stat"] in c.TEAM_ONLY:
            errors.append(f"{where}: {mod['stat']} is read for the whole team, so one player can't change it")
        if mod["stat"] not in c.STATS:
            errors.append(f"{where}: unknown stat {mod['stat']}")
            continue
        if mod["when"] and mod["when"] not in c.CONDITIONS:
            errors.append(f"{where}: unknown condition {mod['when']}")
        if isinstance(mod["value"], list) and len(mod["value"]) != levels:
            errors.append(f"{where}: {mod['stat']} needs {levels} values")


def check_triggers(where, triggers, levels=1):
    for trig in triggers:
        if trig["on"] not in c.EVENTS:
            errors.append(f"{where}: unknown event {trig['on']}")
        if trig["do"] not in c.ACTIONS:
            errors.append(f"{where}: unknown action {trig['do']}")
        for key, v in {**{k: trig[k] for k in ("every", "chance", "cooldown")}, **trig["args"]}.items():
            if isinstance(v, list) and len(v) != levels:
                errors.append(f"{where}: {key} needs {levels} values")
        if "status" in trig["args"] and trig["args"]["status"] not in c.STATUSES:
            errors.append(f"{where}: unknown status {trig['args']['status']}")
        if "item" in trig["args"] and trig["args"]["item"] not in ITEMS:
            errors.append(f"{where}: unknown item {trig['args']['item']}")


ITEMS = {x["id"] for x in c.CONSUMABLES} | set(c.SPECIAL_ITEMS)


def check():
    ids = [u["id"] for u in c.UPGRADES] + [x["id"] for x in c.CONSUMABLES]
    names = [u["name"] for u in c.UPGRADES] + [x["name"] for x in c.CONSUMABLES]
    for group in (ids, names):
        errors.extend(f"used twice: {x}" for x in sorted({x for x in group if group.count(x) > 1}))
    for u in c.UPGRADES:
        check_mods(u["id"], u["mods"], u["levels"], u["area"] == "player")
        check_triggers(u["id"], u["triggers"], u["levels"])
        if u["area"] not in c.AREAS or not 1 <= u["tier"] <= 5:
            errors.append(f"{u['id']}: bad area or tier")
        before = None
        for level in range(1, u["levels"] + 1):
            now = [m["value"][level - 1] if isinstance(m["value"], list) else m["value"] * level for m in u["mods"]]
            now += [v[min(level, len(v)) - 1] if isinstance(v, list) else v for tr in u["triggers"]
                    for v in (tr["on"], tr["every"], tr["chance"], tr["cooldown"], *tr["args"].values())]
            if now == before or not (now or u["paths"]):
                errors.append(f"{u['id']}: level {level} changes nothing")
            before = now
        for need in u["requires"]:
            if need not in ids:
                errors.append(f"{u['id']}: unknown requirement {need}")
        for p in u["paths"]:
            check_mods(f"{u['id']}/{p['name']}", p["mods"])
            check_triggers(f"{u['id']}/{p['name']}", p["triggers"])
        if "{" in text(u):
            errors.append(f"{u['id']}: unfilled text: {text(u)}")
    for lost in sorted(c.COMING_LATER - {u["id"] for u in c.UPGRADES}):
        errors.append(f"COMING_LATER: unknown upgrade {lost}")
    on_sale = [u for u in c.UPGRADES if not u["coming_later"]]
    for u in on_sale:
        for need in set(u["requires"]) & c.COMING_LATER:
            errors.append(f"{u['id']}: needs {need}, which is not on sale")
    for area in {u["area"] for u in on_sale} - {"player"}:
        top = max(u["tier"] for u in on_sale if u["area"] == area)
        for level in range(1, top):
            have, need = sum(u["area"] == area and u["tier"] <= level for u in on_sale), c.UPGRADES_PER_LEVEL * level
            if have < need:
                errors.append(f"{area}: level {level + 1} can't be reached, {have} of {need} upgrades are on sale before it")
    for s in c.STATUSES.values():
        check_mods(s["id"], s["mods"], personal=s["scope"] == "player")
    for job, j in c.JOBS.items():
        check_mods(job, [j["passive"]], personal=True)
        for e in j["xp"]:
            if e not in c.EVENTS:
                errors.append(f"{job}: unknown event {e}")
        for level, perks in j["perks"].items():
            if len(perks) != 2:
                errors.append(f"{job} {level}: needs two perks")
            for p in perks:
                check_mods(p["name"], p["mods"], personal=True)
                check_triggers(p["name"], p["triggers"])
    for e in c.TASK_TIPS:
        if e not in c.EVENTS:
            errors.append(f"Tips: unknown event {e}")
    for x in c.CONSUMABLES:
        check_mods(x["id"], x["mods"], personal=x["scope"] == "player")
        for a in x["actions"]:
            if a["do"] not in c.ACTIONS:
                errors.append(f"{x['id']}: unknown action {a['do']}")
        # D-16: rare things are never sold.
        if x["source"] == "Market" and c.RARITIES.index(x["rarity"]) > 1:
            errors.append(f"{x['id']}: {x['rarity']} can't be sold at the Market")
        if (x["source"] == "Kitchen") != bool(x["recipe"]):
            errors.append(f"{x['id']}: recipe and source disagree")
        if x["mods"] and not x["lasts"]:
            errors.append(f"{x['id']}: has effects but no duration")
    sources = {x["id"]: x["source"] for x in c.CONSUMABLES}
    for x in c.CONSUMABLES:
        if x["source"] == "Drop" and x["rarity"] not in c.DROP_TIERS:
            errors.append(f"{x['id']}: {x['rarity']} is not in the drop table")
        if x["source"] == "Achievement" and x["id"] not in {g["item"] for g in c.GOALS}:
            errors.append(f"{x['id']}: no achievement gives it")
    tiers = list(c.DROP_TIERS)
    if tiers != [r for r in c.RARITIES if r in tiers] or tiers[0] != "Common" or c.DROP_LUCKY_FROM not in tiers:
        errors.append("DROP_TIERS: rarities must go up from Common and include DROP_LUCKY_FROM")
    for event, (_, lowest) in c.DROP_ROLLS.items():
        if event not in c.EVENTS or lowest not in tiers:
            errors.append(f"{event}: unknown event or rarity in the drop rolls")
        elif not any(x["source"] == "Drop" and x["rarity"] == lowest for x in c.CONSUMABLES) and not c.DROP_TIERS[lowest][1]:
            errors.append(f"{event}: a roll of {lowest} would give nothing")
    for g in c.GOALS:
        if g["on"] not in c.EVENTS or sources.get(g["item"]) != "Achievement":
            errors.append(f"{g['id']}: unknown event, or the item is not an achievement reward")
        if not g["steps"] or g["steps"][0] < 1 or g["steps"] != sorted(set(g["steps"])):
            errors.append(f"{g['id']}: steps must go up")
    # Each area level must be reachable with the upgrades open before it.
    for area, levels in c.AREA_LEVELS.items():
        for level in range(1, len(levels)):
            open_now = sum(u["area"] == area and u["tier"] <= level for u in c.UPGRADES)
            if open_now < c.UPGRADES_PER_LEVEL * level:
                errors.append(f"{area}: level {level + 1} needs {c.UPGRADES_PER_LEVEL * level} upgrades, {open_now} are open")
        for name, mod, _ in levels:
            check_mods(name, [mod] if mod else [])


def duration(x):
    if x["lasts"] == "day":
        return "Until tomorrow"
    return f"{x['lasts']} s" if x["lasts"] else "Instant"


def doc():
    o = ["# Upgrades, levels and consumables: full list", "",
         "Generated by `python tools/check_upgrades.py --write` from `Unreal/Content/Python/upgrade_catalog.py`. Do not edit by hand.", "",
         "> **Status:** Proposed target, waiting for the owner's review. Prices and rates come from the first balancing pass ([Balance](Balance.md)).", "",
         f"{len(c.UPGRADES)} upgrades with {sum(u['levels'] for u in c.UPGRADES)} levels, {len(c.CONSUMABLES)} consumables, "
         f"{len(c.AREA_LEVELS)} areas with 5 levels, and {len(c.JOBS)} jobs with {c.JOB_MAX_LEVEL} levels. "
         "How they work together: [Tycoon_Economy](Tycoon_Economy.md) and [Upgrades system](../Systems/Upgrades.md).", ""]
    for area, title in c.AREAS.items():
        ups = [u for u in c.UPGRADES if u["area"] == area]
        o += [f"## {title} upgrades ({len(ups)})", ""]
        o.append("Personal: each player buys their own." if area == "player" else "Shared: paid from the team bank.")
        head = "First price" if area == "player" else "Area level"
        o += ["", f"| Upgrade | Levels | {head} | What it does (per level) | How it looks |", "| --- | --- | --- | --- | --- |"]
        for u in sorted(ups, key=lambda u: u["tier"]):
            first = f"{u['base']} {u['currency']}" if area == "player" else str(u["tier"])
            o.append(f"| **{u['name']}**{' (coming later)' if u['coming_later'] else ''} | {u['levels']} | {first} | {text(u)} | {u['look']} |")
        o.append("")
        for u in ups:
            if u["paths"]:
                o += [f"**{u['name']}: choose one" + (" at the last level" if u["levels"] > 1 else "") + "** (free to change once a day)"]
                o += [f"- *{p['name']}*: {p['desc']}" for p in u["paths"]] + [""]
    o += ["## Area levels", "", f"An area levels up by itself once the team has enough Reputation and owns {c.UPGRADES_PER_LEVEL} of its upgrades per level reached so far. "
          "Each level opens more upgrades and gives a gift.", "", "| Level | Reputation | " + " | ".join(c.AREAS[a] for a in c.AREA_LEVELS) + " |", "| --- " * (2 + len(c.AREA_LEVELS)) + "|"]
    for i, rep in enumerate(c.REPUTATION_GATES):
        o.append(f"| {i + 1} | {rep} | " + " | ".join(f"**{v[i][0]}**: {v[i][2]}" for v in c.AREA_LEVELS.values()) + " |")
    o += ["", "## Job levels", "", "Every player levels every job by doing it, so nobody is locked into a role. Each level gives a small bonus. Levels 5, 10, 15 and 20 offer one of two perks, and you can change your choice for free.", ""]
    for job, j in c.JOBS.items():
        o += [f"**{job}** (each level: {j['passive_text']})", "", "| Level | One perk | Or this one |", "| --- | --- | --- |"]
        o += [f"| {lv} | *{a['name']}*: {a['desc']} | *{b['name']}*: {b['desc']} |" for lv, (a, b) in j["perks"].items()] + [""]
    for title, test in (("Consumables for you", ("player",)), ("Consumables for a table or a spot", ("target",)), ("Consumables for the whole team", ("team",))):
        rows = [x for x in c.CONSUMABLES if x["scope"] in test]
        o += [f"## {title} ({len(rows)})", "", "| Consumable | Rarity | What it does | Lasts | Where from |", "| --- | --- | --- | --- | --- |"]
        for x in rows:
            src = "Cooked: " + ", ".join(f"{n} {i}" for i, n in x["recipe"].items()) if x["recipe"] else \
                {"Drop": "Arena drops", "Upgrade": "Burnt Offerings upgrade"}.get(x["source"], x["source"])
            if x["source"] == "Achievement":
                src += ": " + ", ".join(g["name"] for g in c.GOALS if g["item"] == x["id"])
            o.append(f"| **{x['name']}** | {x['rarity']} | {x['desc']} | {duration(x)} | {src} |")
        o.append("")
    names = {x["id"]: x["name"] for x in c.CONSUMABLES}
    o += ["## Arena drops", "", "Ordinary kills drop nothing. Every player rolls once for each of these:", ""]
    o += [f"- **{title}**: " + ("any rarity." if lowest == "Common" else f"at least {lowest}.") for title, lowest in c.DROP_ROLLS.values()]
    o += ["", "| Rarity | Weight | What you get |", "| --- | --- | --- |"]
    for rarity, (weight, essence) in c.DROP_TIERS.items():
        items = [x["name"] for x in c.CONSUMABLES if x["source"] == "Drop" and x["rarity"] == rarity]
        o.append(f"| {rarity} | {weight:g} | " + (", ".join(items) or (f"{essence} Essence" if essence else "Nothing yet, so the next rarity below")) + " |")
    o += ["", f"Luck multiplies the weights of {c.DROP_LUCKY_FROM} and above. Common keeps a share of at least {c.DROP_COMMON_FLOOR:.0%}. "
          "Items won in the arena wait in the save and are in the backpack at home.", "",
          "## Achievements", "", "The whole team counts together. At each step every player gets the reward, and after the last step again each time that number is added.", "",
          "| Achievement | What to do | Reward |", "| --- | --- | --- |"]
    o += [f"| **{g['name']}** | {g['desc'].format(n=join(g['steps']))} | {names[g['item']]} |" for g in c.GOALS]
    o += ["", "Special ingredient: " + " ".join(f"**{k}**. {v}" for k, v in c.SPECIAL_ITEMS.items()), "",
          "## Ideas that need extra building", "", "Everything else runs from the data alone, once the other systems read the stats.", "", "| Idea | What has to be built |", "| --- | --- |"]
    o += [f"| {x['name']} | {x['custom']} |" for x in c.UPGRADES + c.CONSUMABLES if x["custom"]]
    return "\n".join(o) + "\n"


def game_data():
    data = c.runtime()
    data["upgrades"] = [{**u, "text": text(u)} for u in c.UPGRADES]
    return data


def main():
    check()
    for e in errors:
        print("ERROR  ", e)
    if errors:
        return 1
    outputs = {JSON_OUT: json.dumps(game_data(), indent=1, ensure_ascii=False) + "\n", DOC_OUT: doc()}
    for path, content in outputs.items():
        if "--write" in sys.argv:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != content:
            errors.append(path)
            print("ERROR   out of date, run with --write:", path.relative_to(ROOT))
    print(f"{len(c.UPGRADES)} upgrades, {len(c.CONSUMABLES)} consumables, {len(errors)} errors")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
