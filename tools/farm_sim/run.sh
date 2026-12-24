#!/bin/sh
# Builds and runs the farming rule tests, then the play simulation. Needs any C++17 compiler, not Unreal, and Python 3.
set -e
cd "$(dirname "$0")"
OUT=$(mktemp -d); trap 'rm -rf "$OUT"' EXIT
CSV=$OUT/crops.csv
python3 -c '
import csv, json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))["Crops"]
w = csv.DictWriter(open(sys.argv[2], "w", newline=""), [*rows[0], "Reputation", "bWild"], restval=False); w.writeheader()
for r in rows: w.writerow({**r, "Companions": ",".join(r["Companions"])})
' ../../Unreal/Content/Data/farm_crops.json "$CSV"
for t in test_rules test_animals play_sim; do
	"${CXX:-c++}" -std=c++17 -O2 -Wall -Wextra -o "$OUT/$t" "$t.cpp"
	"$OUT/$t" "$CSV"
done
