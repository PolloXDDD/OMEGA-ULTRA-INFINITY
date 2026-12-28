# Reproduce the active candidate

The exact release archive is `reports/power/6x4-power.zip`. The separate qualification archive contains study-only fill and top-power geometry, extracted signal parasitics and electrical inputs.

```sh
python3 -m venv build/venv
. build/venv/bin/activate
python3 -m pip install -r config/verification-requirements.txt
python3 tools/release6x4.py stage
python3 tools/release6x4.py verify
bash tools/audit_release6x4.sh
```

The [6 × 4 RTL rebuild workflow](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52351407802) generated the pre-power-ECO signal route. The pinned archived reference route is used only for the placement and logical-net comparisons. The power ECO used [phys/stitch.py](../phys/stitch.py), [phys/stitch.tcl](../phys/stitch.tcl) and re-extraction; see [the M2 plan and results](../reports/power/README.md). The full reinforced GDSII and OASIS are the actual active mask inputs, not regenerated abstractions.

Re-run the `gds`, `docs`, physical checks and bank transients workflows using the exact commit. Their artifacts distinguish masks, fill studies and electrical tests. The [historical 8 × 4 reproduction guide](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/blob/d97aaffde7e98a15298adfb88ba13b9426136abc/docs/REPRODUCE.md) remains available for that revision only.
