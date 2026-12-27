#!/usr/bin/env bash
# Rebuild the 6 x 4 stand-alone analog front end and inspect it separately.
set -euo pipefail
export PYTHONPATH="$PWD/phys"
src=experiments/interface
out=reports/interface
temp=build/interface
mkdir -p "$temp"
python3 "$src/frontend.py"
python3 "$src/netlist.py"
for suffix in gds cdl; do cmp "build/frontend.$suffix" "$out/frontend.$suffix"; done
python3 "$src/metrology.py" build/frontend.gds --standalone --output "$temp/geometry.json"
python3 "$src/trace.py" build/frontend.gds "$temp" --standalone
for name in geometry.json taps.csv connectivity.json; do cmp "$temp/$name" "$out/$name"; done
for deck in drc maximal; do python3 phys/markers.py "$out/$deck.lyrdb"; done
grep -F 'Netlists match.' "$out/lvs.log"
export OMEGA_MODELS="$temp/cells.json"
python3 electrical/frontend.py "$out/lvs.extracted.cir"
cmp "$temp/cells.json" "$out/cells.json"
OMEGA_MODELS="$out/cells.json" python3 electrical/characterize.py --review
