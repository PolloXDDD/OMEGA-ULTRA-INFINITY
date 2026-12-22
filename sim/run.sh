#!/usr/bin/env bash
set -eu
mkdir -p build
case $1 in
rtl) python3 sim/vectors.py; files=rtl/omega_core.v; vectors=full;;
synth|route)
  python3 sim/vectors.py --quick
  sc=$PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog
  # Icarus does not produce the optional delayed arguments of $setuphold.
  # Bind them to their undelayed inputs, while keeping the IHP UDP truth tables.
  sed -E '/^[[:space:]]*wire delayed_/d;s/delayed_([A-Za-z0-9_]+)/\1/g' "$sc/sg13g2_stdcell.v" > build/sg13g2_zero_delay.v
  net=core
  if [[ $1 == route ]]; then net=route; fi
  files="$sc/sg13g2_udp.v build/sg13g2_zero_delay.v build/$net.v"
  vectors=quick;;
*) exit 2;;
esac
iverilog -g2012 -s tb -o build/"$1".vvp sim/tb.sv $files 2>build/"$1".compile || { tail -30 build/"$1".compile; exit 1; }
vvp build/"$1".vvp +vectors=build/"$vectors".vec
