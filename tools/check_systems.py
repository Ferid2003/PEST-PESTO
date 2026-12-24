#!/usr/bin/env python3
"""Check that the game systems and the upgrade catalogue still fit together.

    python tools/check_systems.py

Every stat, event and action in Unreal/Content/Data/upgrades.json needs C++ code on the other side: a system that reads
the stat, sends the event or carries out the action. What is still missing on purpose is listed in WAITING. The check
fails on anything else, and on a WAITING line that is no longer true. It can't see into Blueprints.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Unreal" / "Source" / "PestPesto"

WAITING = {
    # The animal pens are a Blueprint and don't use the effects yet.
    "Animal.Speed", "Animal.HappinessDecay", "Animal.Yield", "Animal.DoubleChance", "Animal.PenSlots",
    "Animal.Collected", "Animal.Fed", "Animal.Petted",
    # Features that don't exist yet: hose, espresso machine, charms.
    "Farm.HoseLength", "Bar.Espresso", "Player.CharmSlots",
    # BP_CombatCharacter has to read this one.
    "Player.MaxHealth",
    # Sent by the wave Blueprints: Unreal/Scripts/enemy_body_blueprint.dsl and arena_rewards_blueprint.dsl.
    "Combat.WaveCleared", "Combat.BossKilled", "Combat.ArenaCleared",
}
# The effects code uses these itself.
OWN = {"Drops.Luck", "Player.EffectDuration", "Player.MealSlots", "Player.TipsEarned", "Player.XPEarned", "Player.HighFived"}


def main():
    data = json.loads((ROOT / "Unreal" / "Content" / "Data" / "upgrades.json").read_text(encoding="utf-8"))
    named = {}      # name in quotes -> systems whose code has it
    for file in SOURCE.rglob("*"):
        if file.suffix not in (".h", ".cpp") or "Tests" in file.parts:
            continue
        for name in re.findall(r'"([A-Z]\w*(?:\.[A-Z]\w*)?)"', file.read_text(encoding="utf-8", errors="replace")):
            named.setdefault(name, set()).add(file.relative_to(SOURCE).parts[0])
    # The mill and the press get their names from the setup script.
    for name in re.findall(r'"([A-Z]\w*\.[A-Z]\w*)"', (ROOT / "Unreal" / "Content" / "Python" / "farm_setup.py").read_text(encoding="utf-8")):
        named.setdefault(name, set()).add("Farm")

    actions, used = set(), set()

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("do"), str):
                actions.add(node["do"])
                if isinstance(node.get("on"), str):
                    used.add(node["on"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    used |= set(data["task_tips"]) | set(data["drop_rolls"]) | {goal["on"] for goal in data["goals"]}
    used |= {event for job in data["jobs"].values() for event in job["xp"]}

    outside = {name for name, systems in named.items() if systems - {"Effects"} or name in OWN}
    missing = {(stat, "stat that nothing reads") for stat in data["stats"] if stat not in outside}
    missing |= {(event, "event that nothing sends") for event in used if event not in outside}
    missing |= {(action, "action that nothing carries out") for action in actions if action not in named}

    names = {name for name, _ in missing}
    errors = [f"{name}: {why}" for name, why in sorted(missing) if name not in WAITING]
    errors += [f"{name}: listed in WAITING, but it is connected now. Remove the line." for name in sorted(WAITING - names)]
    for error in errors:
        print("ERROR", error)
    print(f"{len(data['stats'])} stats, {len(used)} events, {len(actions)} actions; {len(names & WAITING)} waiting, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
