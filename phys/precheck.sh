#!/usr/bin/env bash
# Reconstruct the custom_gds action's precheck inputs locally.
set -euo pipefail
root=$(pwd)
top=tt_um_polloxddd_omega
export PDK=ihp-sg13g2
mkdir -p reports/tiny tt_submission
cp gds/$top.gds lef/$top.lef tt_submission/
cp src/project.v tt_submission/$top.v
"${TT_DOCS_PYTHON:-python3}" "$TT_TOOLS/tt_tool.py" --check-docs --pdk "$PDK" 2>&1 | tee reports/tiny/docs.log
cd "$TT_TOOLS/precheck"
status=0
"${TT_CHECK_PYTHON:-python3}" precheck.py --tech "$PDK" --gds "$root/tt_submission/$top.gds" >"$root/reports/tiny/precheck.log" 2>&1 || status=$?
tail -25 "$root/reports/tiny/precheck.log"
for file in reports/*.{xml,md,lyrdb}; do
    if [[ -f "$file" ]]; then cp "$file" "$root/reports/tiny/"; fi
done
exit "$status"
