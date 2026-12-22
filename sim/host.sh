#!/usr/bin/env bash
set -euo pipefail
mkdir -p build reports/logic
stage=${1:-rtl}
if [[ $stage == rtl ]]; then
  hdl=(rtl/omega_core.v)
elif [[ $stage == route ]]; then
  sc="$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog"
  sed -E '/^[[:space:]]*wire delayed_/d;s/delayed_([A-Za-z0-9_]+)/\1/g' "$sc/sg13g2_stdcell.v" >build/sg13g2_zero_delay.v
  hdl=("$sc/sg13g2_udp.v" build/sg13g2_zero_delay.v build/route.v)
else
  exit 2
fi
iverilog -g2012 -s link_test -o "build/link_$stage.vvp" sim/link.sv "${hdl[@]}" 2>build/link_"$stage".compile
python3 sim/host_test.py "${2:-build/transient_heavy}" "build/link_$stage.vvp" "reports/logic/host_$stage.json"
