#!/usr/bin/env bash
set -eu
for phase in "$@"; do
    PHASE="$phase" openroad -no_init -exit -threads "${THREADS:-4}" phys/pnr.tcl >build/"$phase".log 2>&1 || { tail -28 build/"$phase".log; exit 1; }
    tail -14 build/"$phase".log
done
