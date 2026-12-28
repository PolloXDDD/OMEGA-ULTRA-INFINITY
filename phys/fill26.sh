#!/usr/bin/env bash
# Execute the unedited 26b scripts in independent temporary wrappers.
set -euo pipefail
source config/integration.env
work=$1
output=$2
shift 2
args=("$@")
export PDK=ihp-sg13g2 PDK_ROOT="$TT_INTEGRATION_DIR/pdk26"
tt="$TT_INTEGRATION_DIR/tt26"
for p in "$tt" "$PDK_ROOT"; do git -C "$p" diff --exit-code HEAD; done
test "$(git -C "$tt" rev-parse HEAD)" = "$TT_ASSEMBLY_REV"
test "$(git -C "$PDK_ROOT" rev-parse HEAD)" = "$TT_FILL_PDK_REV"
fill="$tt/fill"
script="$PDK_ROOT/$PDK/libs.tech/klayout/tech/scripts/filler.py"
mkdir -p "$work"
python3 phys/fixture.py prepare "$work" "$output" "${args[@]}"
python3 "$fill/ihp_fill_simplify.py" "$work/wrapper.gds" "$work/simple.gds"
klayout -b -zz -r "$script" -rd output_file="$work/active.gds" -rd no_metal -rd no_topmetal "$work/simple.gds"
klayout -b -zz -r "$script" -rd output_file="$work/metal.gds" -rd no_activ "$work/wrapper.gds"
klayout -b -zz -r "$fill/ihp_fill_m2_boost.lym" -rd output_file="$work/boost.gds" "$work/metal.gds"
python3 "$fill/ihp_fill_combine.py" "$work/boost.gds" "$work/active.gds" "$work/combined.gds"
python3 phys/fixture.py transfer "$work" "$output" "${args[@]}"
