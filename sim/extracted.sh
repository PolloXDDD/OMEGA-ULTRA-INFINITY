#!/usr/bin/env bash
set -euo pipefail
sc="$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog"
work=build/extracted
mkdir -p "$work"
source_netlist=${1:-reports/physical/lvs.extracted.cir}
python3 sim/from_lvs.py "$source_netlist" "$sc/sg13g2_stdcell.v" "$work/bound.v" "$work/binding.json"
sed -E '/^[[:space:]]*wire delayed_/d;s/delayed_([A-Za-z0-9_]+)/\1/g' "$sc/sg13g2_stdcell.v" >"$work/zero_delay.v"
iverilog -g2012 -s extracted_test -o "$work/run.vvp" sim/lvs_tb.sv "$sc/sg13g2_udp.v" "$work/zero_delay.v" "$work/bound.v" 2>"$work/compile.log" || { tail -25 "$work/compile.log"; exit 1; }
python3 sim/lvs_test.py "$work/run.vvp" "$work/results.json"
