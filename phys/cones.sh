#!/usr/bin/env bash
set -euo pipefail
folder=${2:-build}
mkdir -p "$folder"
lib="$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib"
for part in core route;do
    yosys -Q -T -p "read_liberty -lib -ignore_miss_func $lib; read_verilog $folder/$part.v; hierarchy -check -top omega_core; write_json $folder/${part}_read.json" >"$folder/${part}_parse.log"
done
python3 phys/cones.py "$folder" "${1:-build/cones.json}"
