#!/usr/bin/env python3
"""Check Content/Data/settings.json and test the rules of the settings menu.

    python tools/settings/check_settings.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Unreal" / "Source" / "PestPesto"
DATA = ROOT / "Unreal" / "Content" / "Data" / "settings.json"


def problems(data):
    rows = [row for tab in data["tabs"] for row in tab["rows"]]
    code = "".join(p.read_text(encoding="utf-8") for p in (SOURCE / "Settings").glob("Pest*.cpp"))
    if len({row["id"] for row in rows}) != len(rows):
        yield "two rows have the same id"
    owner = {}
    for row in rows:
        name = row["id"]
        choices = row.get("choices", [])
        # Going from one choice to another must undo everything the first one did.
        if len({frozenset(c["set"]) for c in choices}) > 1:
            yield f"{name}: every choice has to name the same console variables (null gives one back)"
        for var in {v for c in choices for v in c["set"]} | ({row["cvar"]} if "cvar" in row else set()):
            if owner.setdefault(var, name) != name:
                yield f"{var} is set by {owner[var]} and {name}"
        if not any(c["set"] for c in choices) and "cvar" not in row:
            if not row.get("use"):
                yield f"{name} does nothing"
            elif f'"{row["use"]}"' not in code and f'"{name}"' not in code:
                yield f"{name}: the code doesn't know it"
        if len(row["name"]) > 28:
            yield f"{name}: the name is too long for the menu"
    wanted = {row["id"] for row in rows if row.get("preset")}
    for preset in data["presets"]:
        if set(preset["values"]) != wanted:
            yield f"preset {preset['id']} has to set exactly the preset rows: {sorted(wanted ^ set(preset['values']))}"
        for name, value in preset["values"].items():
            row = next((r for r in rows if r["id"] == name), {})
            allowed = [c["id"] for c in row.get("choices", [])]
            if (allowed and value not in allowed) or (not allowed and not row.get("min", 0) <= value <= row.get("max", 0)):
                yield f"preset {preset['id']}: {name} can't be {value}"
    normal = next((p for p in data["presets"] if p["id"] == data["defaultPreset"]), None)
    if not normal or any(next(r for r in rows if r["id"] == n)["default"] != v for n, v in normal["values"].items()):
        yield "the rows' defaults differ from the default preset"
    # Keys the C++ listens to directly must be in the list, or stay fixed.
    known = {k["key"] for g in data["keys"] for k in g["keys"]} | {k for v in data["fixedKeys"].values() for k in v}
    for file in [*SOURCE.glob("Player/*.cpp"), SOURCE / "Restaurant" / "PestChefComponent.cpp"]:
        for key in set(re.findall(r"EKeys::(\w+)", file.read_text(encoding="utf-8"))):
            if key not in known and key not in {"Up", "Down", "Left", "Right", "BackSpace", "I"} and not key.startswith("NumPad"):
                yield f"{file.name} listens to {key}, which is not in the key list"


def main():
    found = list(problems(json.loads(DATA.read_text(encoding="utf-8"))))
    for line in found:
        print("settings.json:", line)
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / "test_settings"
        subprocess.run([os.environ.get("CXX", "g++"), "-std=c++20", "-Wall", "-Wextra", "-Wshadow", "-Werror", "-fno-exceptions", "-fno-rtti",
                        "-fsanitize=address,undefined", "-I", str(SOURCE), str(Path(__file__).with_name("test_settings.cpp")),
                        str(SOURCE / "Settings" / "SettingsCore.cpp"), "-o", str(program)], check=True)
        failed = subprocess.run([str(program), str(DATA)]).returncode
    sys.exit(bool(found) or failed)


if __name__ == "__main__":
    main()
