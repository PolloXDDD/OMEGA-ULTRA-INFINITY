#!/usr/bin/env bash
# Recreate both stream files, the abstract and the schematic from the frozen DEF.
set -euo pipefail
repo=$(pwd)
verify_dir=${1:-build/rebuilt}
mkdir -p "$verify_dir/build"
def="$verify_dir/build/route.def"
gzip -dc checkpoints/route.def.gz >"$def"
top=tt_um_polloxddd_omega
(
cd "$verify_dir"
python3 "$repo/phys/assemble.py"
python3 "$repo/phys/netlist.py" build/route.def "netlist/$top.cdl"
for name in "gds/$top.gds" "oasis/$top.oas" "lef/$top.lef" "netlist/$top.cdl"; do
  cmp "$repo/$name" "$name"
  sha256sum "$name"
done
)
