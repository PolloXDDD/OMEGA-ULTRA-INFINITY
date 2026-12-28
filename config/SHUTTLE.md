# SG13G2 shuttle compatibility

Tiny Tapeout checks the uploaded GDS against a block template. The shuttle's placer then has to find a legal site on a particular die. A template can exist even when the shuttle cannot place that width.

## Reference placement

The [26b configuration](https://github.com/TinyTapeout/tinytapeout-ihp-26b/blob/5accd349a38c4c4f4c3c8c0d015daf56bca93d55/config.yaml) uses `ihp-sg13g2` and lists a closing date of September 21, 2026. Its [placement code](https://github.com/TinyTapeout/tt-multiplexer/blob/d585b9a29afb071c4e1f192d3f32a9d9e6ea3f4f/py/tt/placer.py) restricts a project to half the width of its 12-column grid. The [replay](../reports/placement.json) calls that exact code with one project and zero external analog pins.

| Requested size | Placer result | What this establishes |
| --- | --- | --- |
| 8 × 4 | Invalid width 8 | This configuration cannot take the earlier 32-tile layout. |
| 6 × 4 | Placed at slot (11, 10) with FN orientation | A 1,289.28 × 710.64 µm outline fits an otherwise empty reference floorplan. |

An empty floorplan test says nothing about slots remaining on a real shuttle. The [27a configuration](https://github.com/TinyTapeout/tinytapeout-ihp-27a/blob/3c66f7c4593b62ca7990b1f4016b801352a6e5d4/config.yaml) uses `ihp-sg13cmos5l`. Its layer stack is incompatible with the SG13G2 Metal4/Metal5 sensing grid. The version tag of a packaging action does not select a fabrication process.

Before submission, confirm a live SG13G2 allocation with the required geometry, power gate and integration flow. Never change the PDK name on a hardened layout to target another process.

## Reproduce the site test

Use Python 3.12, PyYAML and Git. From the repository root, run the following commands.

```bash
bash tools/shuttle_sources.sh
source config/integration.env
python3 tools/tt_fit.py >build/placement.json
cmp reports/placement.json build/placement.json
```

The source checkouts are sparse and pinned to the revisions listed in [integration.env](../config/integration.env). They are stored under `build/shuttle-sources` by default.

## Current availability (December 28, 2026)

The [official shuttle calendar](https://www.tinytapeout.com/chips/) lists TTIHP27a open until March 8, 2027; it uses SG13CMOS5L, not SG13G2. No next compatible TT SG13G2 shuttle is announced. Direct [IHP Open-Silicon MPW registration](https://dk.ihp-microelectronics.com/OpenSourceRequest.php) is a separate possible route (registration March 29, tape-in April 18, 2027), requiring a complete standalone chip including IO/ESD and foundry review. It is not a direct Tiny Tapeout macro submission.
