[![gds](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/gds.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/gds.yaml) [![docs](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/docs.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/docs.yaml)

# OMEGA ULTRA INFINITY

> **6 × 4 power update.** [Review the reinforced layout and timing reports](reports/power/README.md). The new GDSII measures 28.69% connected Metal2 in the left strip before filler. The 1,000 receiver destinations agree in GDSII and OASIS. The [upper-power study](reports/power/README.md#qualification-inputs) passed the IHP density deck with zero markers. Full physical review and bank simulations are in progress. The files at the repository root still describe the previous 8 × 4 version.

> **Updated 6 × 4 layout.** [Download the revised GDSII, OASIS, LEF, CDL and geometry checks](reports/drive/revised/6x4-revised.zip). The [exciter comparison](experiments/drive/README.md) measures 39–45% less peak discharge current in matched simulations. The [physical build workflow](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/route.yaml) now starts from the RTL. Full chip validation is in progress. This archive is for review only.
>
> **6 × 4 routing complete.** The [first complete 6 × 4 physical build](reports/routing/README.md) contains the full grid, routed core, transistor schematic and all 1,000 destinations. [OpenROAD and the independent assembly checks passed](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52193307421). Electrical and density review continues. The submission files and results below still describe the previous revision.
>
> **Submission hold.** The [official SG13G2 reference placer](config/SHUTTLE.md) rejected the 8 × 4 layout below. The 6 × 4 outline passed the empty-site test. The 27a shuttle uses a different process.

OMEGA ULTRA INFINITY is an experimental 130 nm IHP SG13G2 macro built with the Tiny Tapeout analog template. It combines a driven passive metal grid with a digital Circuit-SAT processor. All external user signals are digital.

[Project guide](docs/info.md) · [Tiny Tapeout datasheet](output/pdf/TT_datasheet.pdf) · [Design report](output/pdf/OMEGA_ULTRA_INFINITY.pdf) · [Verification results](reports/validation.json) · [File checksums](SHA256SUMS)

[Tiny Tapeout submission ZIP](reports/actions/delivery/tt_submission.zip) · [GDSII](gds/tt_um_polloxddd_omega.gds) · [OASIS](oasis/tt_um_polloxddd_omega.oas) · [RTL](rtl/omega_core.v) · [Offline 2D and 3D viewer](figures/omega.html) · [Full grid model](figures/grid_1000x1000.glb)

![Full macro and an enlarged view of the Metal4, Via4 and Metal5 intersections](figures/layout.png)

## What is in the layout

The grid occupies **599.72 × 629.67 µm**. The template's original 1 × 2 footprint is too small. The implementation uses an 8 × 4 Tiny Tapeout outline measuring 1,724.16 × 710.64 µm. This preserves the full grid and requires 32 tiles on a compatible shuttle.

- [Independent metrology](reports/geometry.json) found 1,000 Metal4 rows, 1,000 Metal5 columns and 1,000,000 unique Via4 joints in both streams. The 16 drive contacts are counted separately.
- [Physical connectivity extraction](reports/connectivity.json) traced the grid to 1,000 protected receivers and [1,000 different sampling registers](reports/taps.csv). The grid is separate from the VDPWR and VGND conductors. It has no external pin.
- [GDSII and OASIS comparison](reports/streams.json) matched all 74 cells at zero coordinate tolerance. [Negative controls](reports/negative_controls.json) detected a missing and duplicated joint, a power short and a broken tap.

Download and open [omega.html](figures/omega.html) locally to select a row and column, isolate each layer and find the destination register. For a direct inspection, open the GDSII in KLayout with the [layer colors](config/omega.lyp) and [3D process stack](config/omega.lyd25).

## Circuit-SAT and sampling

The controller samples 21 banks into a 1,000-bit page. It can copy the page, acquire another one and evaluate a stream of variable-length postfix instructions. A host can also load a digital mask or assignment. The [synthesizable processor](rtl/omega_core.v) is separate from the [Tiny Tapeout interface declaration](src/project.v).

| Mode | Capacity | Interpretation |
|---|---|---|
| Streaming | One assignment for up to 2,000 variables, 32 stack entries and 32 temporary bits | A true output gives SAT. A false output is indeterminate. |
| Exhaustive | Up to 12 variables and 64 instructions | A satisfying assignment gives SAT. Only an exhausted search gives UNSAT. |

The [capacity test](reports/logic/bounds.json) verified a 2,000-bit witness across 76,492 instructions. The [truth-table test](reports/logic/tables.json) checked all 256 three-input Boolean functions at every seed in both modes. The [interruption test](reports/logic/interruptions.json) checked that aborted searches discard their state.

The million intersections form **one electrical network**. The modeled rows settled to the same bit at each drive level. These measurements provide no evidence of independent random bits or a speedup for Circuit-SAT. Some receiver transitions exceeded the digital library limit even when the register captured the expected bit.

![IHP PSP103 simulations of grid voltage and receiver response](figures/response.png)

## Verification and submission status

[![Processor tests](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/processor.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/processor.yaml) [![IHP checks](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/ihp-checks.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/ihp-checks.yaml)

| Check | Evidence |
|---|---|
| Tiny Tapeout | All ten [local](reports/tiny/results.md) and [remote](reports/actions/51249898904/results.md) prechecks passed. |
| Physical rules | Zero markers in the [main DRC](reports/physical/drc.log), [extended DRC](reports/physical/maximal.log) and [antenna check](reports/physical/antenna_repeat/antenna.lyrdb). |
| Connectivity | [Strict LVS](reports/physical/lvs.log) matched the schematic. The [extracted circuit](reports/logic/lvs_results.json) exercised all 21 banks. |
| Independent runs | The [seven IHP artifacts](reports/actions/ihp/index.json) include the compressed OASIS LVS and the separate fill study. |
| Density | The pre-fill macro has [nine global density violations](reports/physical/density_status.log). The [separate fill study](study/README.md) has zero density markers. Its nine added layer pairs are [excluded from individual TT submissions](reports/fill/layer_policy.json). |

The [archived package](reports/actions/delivery/tt_submission.zip), [datasheet](output/pdf/TT_datasheet.pdf) and [synthesis results](reports/actions/delivery/omega-sg13g2-synthesis.zip) come from [revision b9ec028](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/commit/b9ec028d6c725d4b51d8a89623a55eaa2995db90). The [artifact index](reports/actions/delivery/index.json) records the GitHub run IDs and SHA-256 digests. Run `make verify` to compare the archived files with this checkout. For any new submission, use the successful `gds` run for the exact commit selected in Tiny Tapeout.

**Before fabrication**, confirm the shuttle, available area and final fill procedure with Tiny Tapeout. Repeat density, DRC, LVS and mixed-signal timing checks in the integrated chip. No wafer has been fabricated or measured. A successful workflow does not reserve space or submit an order.

[Architecture and KLayout inspection](docs/ARCHITECTURE.md) · [Digital protocol](docs/PROTOCOL.md) · [Validation and limitations](docs/VALIDATION.md) · [Build instructions](docs/REPRODUCE.md) · [Tiny Tapeout submission portal](https://app.tinytapeout.com/)

## Quick checks

From the repository root with Python 3.12, GNU Make and Icarus Verilog installed, run the integrity and RTL checks. The layout audit additionally needs the Python packages below.

```bash
make verify test bounds tables
python3 -m pip install -r config/verification-requirements.txt
make review-sequence audit
```

The audit reads the mask geometry directly from the two layout files. The verification reports distinguish mask geometry, modeled electrical behavior and digital test results.
