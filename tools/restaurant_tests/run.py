#!/usr/bin/env python3
"""Build and run the restaurant rule tests, or simulate service days (argument: sim)."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE = ROOT / "Unreal/Source/PestPesto/Restaurant"
DATA = ROOT / "Unreal/Content/Data/restaurant_data.json"


def main():
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        sys.exit("Install g++ or clang++ first.")
    simulate = "sim" in sys.argv[1:]
    main_file = "simulate.cpp" if simulate else "test_rules.cpp"
    with tempfile.TemporaryDirectory() as folder:
        program = pathlib.Path(folder) / "restaurant"
        sources = [HERE / main_file, *sorted(CORE.glob("Pr*.cpp"))]
        # Unreal builds without exceptions and RTTI and treats shadowed names as errors, so the tests do too.
        flags = ["-std=c++17", "-Wall", "-Wextra", "-Wshadow", "-Werror", "-fno-exceptions", "-fno-rtti"]
        flags += ["-O2"] if simulate else ["-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
        subprocess.run([compiler, *flags, f"-I{CORE}", *map(str, sources), "-o", str(program)], check=True)
        sys.exit(subprocess.run([str(program), str(DATA), *[a for a in sys.argv[1:] if a.isdigit()]]).returncode)


if __name__ == "__main__":
    main()
