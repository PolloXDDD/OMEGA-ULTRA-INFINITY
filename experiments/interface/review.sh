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
python3 experiments/interface/power_fixture.py
cmp build/pg/powered.gds "$out/power/powered.gds"
python3 "$src/trace.py" build/pg/powered.gds "$temp/power" --standalone
cmp "$temp/power/taps.csv" "$out/taps.csv"
cmp "$temp/power/connectivity.json" "$out/power/connectivity.json"
for deck in drc maximal; do python3 phys/markers.py "$out/power/$deck.lyrdb"; done
grep -F 'Netlists match.' "$out/power/lvs.log"
sha256sum --quiet -c "$out/power/inputs.sha256"

OMEGA_MODELS="$temp/power/cells.json" python3 electrical/frontend.py "$out/power/lvs.extracted.cir"
python3 - "$temp/cells.json" "$temp/power/cells.json" <<'PY'
import json,sys
from pathlib import Path
original,reinforced=[json.loads(Path(f).read_text()) for f in sys.argv[1:]]
for dataset in (original,reinforced):
    dataset.pop('extracted_sha256')
assert original==reinforced
print('Matched all merged MOS devices and junctions with and without the two additional supply straps.')
PY
