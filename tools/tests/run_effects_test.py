#!/usr/bin/env python3
"""Build and run the upgrade rules test with any C++17 compiler (set CXX to choose one)."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Unreal" / "Source" / "PestPesto"
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "effects_test"
    subprocess.run([os.environ.get("CXX", "g++"), "-std=c++17", "-Wall", "-Wextra", "-Wshadow", "-Werror", "-fno-exceptions",
                    "-fsanitize=address,undefined", "-I", str(SRC), str(Path(__file__).with_name("effects_test.cpp")),
                    str(SRC / "Effects" / "EffectsCore.cpp"), "-o", str(exe)], check=True)
    sys.exit(subprocess.run([str(exe), str(ROOT / "Unreal" / "Content" / "Data" / "upgrades.json")]).returncode)
