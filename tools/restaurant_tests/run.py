#!/usr/bin/env python3
"""Build and run the restaurant tests: the rules and a scripted player. Argument sim: simulate service days, with an area level and stats if you like: sim 2 Dining.GuestRate=1.5"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE = ROOT / "Unreal/Source/PestPesto/Restaurant"
DATA = ROOT / "Unreal/Content/Data/restaurant_data.json"


def build(compiler, main_file, program, simulate):
    sources = [HERE / main_file, *sorted(CORE.glob("Pr*.cpp"))]
    # Unreal builds without exceptions and RTTI and treats shadowed names as errors, so the tests do too.
    flags = ["-std=c++20", "-Wall", "-Wextra", "-Wshadow", "-Werror", "-fno-exceptions", "-fno-rtti"]
    flags += ["-O2"] if simulate else ["-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    return subprocess.Popen([compiler, *flags, f"-I{CORE}", *map(str, sources), "-o", str(program)])


def check_snacks():
    """The snacks cooked in the kitchen are consumables of the upgrade catalogue. Both files must agree on them."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    upgrades = json.loads((DATA.parent / "upgrades.json").read_text(encoding="utf-8"))
    wanted = {c["id"]: c["recipe"] for c in upgrades["consumables"] if c["source"] == "Kitchen"}
    snacks = {item["id"] for item in data["items"] if item["kind"] == "snack"}
    cooked = {op["output"]: op["inputs"] for op in data["ops"] if op["output"] in snacks}
    if cooked != wanted or snacks != set(wanted):
        sys.exit(f"Snacks in restaurant_data.json and Kitchen consumables in upgrades.json differ: {sorted(snacks ^ set(wanted)) or cooked}")


def main():
    check_snacks()
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        sys.exit("Install g++ or clang++ first.")
    simulate = "sim" in sys.argv[1:]
    names = ["simulate.cpp"] if simulate else ["test_rules.cpp", "test_player.cpp"]
    with tempfile.TemporaryDirectory() as folder:
        programs = [pathlib.Path(folder) / pathlib.Path(name).stem for name in names]
        jobs = [build(compiler, name, program, simulate) for name, program in zip(names, programs)]
        if shutil.which("clang++") and not compiler.endswith("clang++"):
            # A second opinion on the shared code. It is stricter about templates, like the compiler on the PC.
            jobs.append(subprocess.Popen(["clang++", "-std=c++20", "-Wall", "-Wextra", "-Wshadow", "-Werror", "-fsyntax-only", *map(str, sorted(CORE.glob("Pr*.cpp")))]))
        if any([job.wait() for job in jobs]):
            sys.exit("The build failed.")
        tiers = [a for a in sys.argv[1:] if a.isdigit() or "=" in a]
        sys.exit(max(subprocess.run([str(program), str(DATA), *tiers]).returncode != 0 for program in programs))


if __name__ == "__main__":
    main()
