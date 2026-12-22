#!/usr/bin/env bash
# Read the released streams directly. Fail on count, via position, net, bus or FF errors.
set -euo pipefail
work=build/audit
mkdir -p "$work"
top=tt_um_polloxddd_omega
gds=gds/$top.gds
oas=oasis/$top.oas
for f in core.v route.def; do gzip -dc "checkpoints/$f.gz" > "$work/$f"; done
python3 phys/metrology.py "$gds" "$oas" --output "$work/geometry.json"
python3 phys/compare.py "$gds" "$oas" "$work/streams.json"
for file in "$gds" "$oas"; do
  ext=${file##*.}
  python3 phys/trace.py "$file" "$work/$ext" --net-dir "$work"
  cmp reports/taps.csv "$work/$ext/taps.csv"
done
python3 phys/controls.py "$gds" "$work/negative_controls.json" --net-dir "$work"
