#!/usr/bin/env bash
set -euo pipefail
input=${1:-gds/tt_um_polloxddd_omega.gds}
output=${2:-build/fill_study.oas}
klayout -zz -r phys/study_fill.py -rd output_file="$(realpath -m "$output")" "$input"
test -s "$output"
