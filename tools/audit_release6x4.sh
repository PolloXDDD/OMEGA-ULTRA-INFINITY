#!/usr/bin/env bash
# Audit the active engineering candidate, not the legacy 8 x 4 layout.
set -euo pipefail
top=tt_um_polloxddd_omega
work=build/audit6x4
mkdir -p "$work"
python3 tools/release6x4.py restore-route --directory "$work"
python3 experiments/interface/metrology.py "gds/$top.gds" "oasis/$top.oas" --output "$work/geometry.json"
python3 phys/compare.py "gds/$top.gds" "oasis/$top.oas" "$work/streams.json"
for file in "gds/$top.gds" "oasis/$top.oas"; do
  ext=${file##*.}
  python3 experiments/drive/physical/trace.py "$file" "$work/$ext" --net-dir "$work"
  cmp reports/taps.csv "$work/$ext/taps.csv"
done
python3 phys/markers.py reports/fill/upper/density.lyrdb
python3 tools/release6x4.py verify
