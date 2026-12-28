#!/usr/bin/env bash
# The unchanged routed checkpoint goes in build/before.
set -euo pipefail
python3 phys/stitch.py plan
openroad -no_init -exit -threads 1 phys/stitch.tcl
python3 phys/stitch.py check
