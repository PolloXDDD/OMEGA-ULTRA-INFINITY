# SG13G2 placement and density reference

The [placement experiment](../../reports/placement.json) uses the original module placer from [Tiny Tapeout IHP 26b](https://github.com/TinyTapeout/tinytapeout-ihp-26b/tree/5accd349a38c4c4f4c3c8c0d015daf56bca93d55). The 12-column die has a central routing spine. The earlier 8 × 4 request failed the width check. A 6 × 4 allocation for the same project passed on an otherwise empty die. It uses an HP4 power gate, zero analog pads, a 1,289.28 × 710.64 µm footprint and the FN orientation. The sample origin is (1,850.88, 1,942.92) µm.

**Shuttle status matters.** The reference run ended on 21 September 2026. [IHP 27a](https://github.com/TinyTapeout/tinytapeout-ihp-27a/blob/3c66f7c4593b62ca7990b1f4016b801352a6e5d4/config.yaml) lists `ihp-sg13cmos5l`. This macro uses `ihp-sg13g2`. The placement result establishes geometric feasibility on the earlier configuration. It confers no reservation, port to another process or production approval.

## Neighborhood measurement

The [historical reference](../../reports/fill/reference.json) contains only area measurements from [TT2609.oas](https://github.com/TinyTapeout/tinytapeout-ihp-26b-foundry-submission/blob/7051f47c67e9f31c6e9412aa0c93537aace6b71d/release/v.1.0.0/gds/TT2609.oas). That file belongs to a prior submission. OMEGA is absent from it. The tool verifies the source SHA-256, reads the 3.6 × 5 mm die boundary and finds the 20 full 800 × 800 µm windows on a 400 µm pitch that intersect the candidate site.

For each of six masks, the reference records the union area in each window and the part inside the rectangle. This permits a later calculation with the project's own post-fill shapes while retaining only the surrounding area. The historical wrapper itself has 55.33% TopMetal2 drawing coverage above this region. The standalone project cannot use that drawing layer. A real assembly may have a different site, different neighbors and different routing.

## Reproduction

From the project root, install the [pinned Python requirements](../../config/verification-requirements.txt). The two runs below use public sources and need network access on the first run.

```bash
bash tools/shuttle_sources.sh --context
source config/integration.env
python3 tools/tt_fit.py >build/placement.json
cmp build/placement.json reports/placement.json
python3 phys/context.py --read-reference --areas build/reference.json
cmp build/reference.json reports/fill/reference.json
```

These checks neither write to the public reference nor make a foundry submission. The sample slot may overlap several existing projects in that reference. Only the integrator can validate the actual chip boundary, all local windows, power connections, density and process-specific checks in the selected run.
