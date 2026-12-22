#!/usr/bin/env bash
set -eu
dir=${1:-reports/timing}
mkdir -p "$dir"
for c in tt ss ff; do
  f="$dir/$c.log"
  CORNER=$c openroad -no_init -exit -threads 2 phys/sta.tcl >"$f" 2>&1 || { tail -20 "$f"; exit 1; }
  echo "$c"
  grep -E 'worst slack|^tns|^[[]ERROR|[Uu]nannotated|[Pp]ower grid' "$f"
done
