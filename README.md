[![gds](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/gds.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/gds.yaml) [![docs](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/docs.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/docs.yaml)
[![Processor tests](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/processor.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/processor.yaml) [![IHP checks](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/ihp-checks.yaml/badge.svg?branch=main)](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/ihp-checks.yaml)

# OMEGA ULTRA INFINITY

Experimental IHP SG13G2 130 nm macro combining an electrically driven passive metal grid and a bounded digital Circuit-SAT processor. All external user signals are digital.

**Active candidate: reinforced 6 × 4 tiles (24 tiles).** Its 1,289.28 × 710.64 µm outline fits the SG13G2 reference empty-site placer. The previous 8 × 4 revision was not placeable. This is an engineering release, not fabrication sign-off; no compatible Tiny Tapeout SG13G2 allocation is currently announced.

## Active physical submission

- [Exact 6 × 4 mask archive (GDSII, OASIS, LEF, CDL)](reports/power/6x4-power.zip)
- [Tiny Tapeout metadata](info.yaml), [RTL](rtl/omega_core.v), [interface declaration](src/project.v)
- [Qualification report and remaining limits](reports/power/RELEASE.md) · [Updated English PDF](output/pdf/OMEGA_ULTRA_INFINITY_6x4.pdf)
- [14 IHP check logs and marker databases](reports/power/ihp-signoff-evidence.zip) · [Digest-bound artifact index](reports/power/ihp-signoff-index.json)
- [Separate filled integration fixture](reports/power/6x4-qualification.zip) (**not** a submission GDS).
- [Shuttle compatibility](config/SHUTTLE.md), [bank simulation evidence](reports/power/bank-results.json), [connected-metal improvement](reports/power/README.md)
- Use the artifact `tt_submission` from a successful [gds workflow](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/workflows/gds.yaml) for the exact revision selected in the Tiny Tapeout portal.

| Physical/electrical check | Result |
|---|---|
| Metal matrix | 1,000 × 1,000, 1,000,000 unique physical Via4 joints |
| GDSII / OASIS | 76 matching cells, 0 nm tolerance |
| Sampling connections | 1,000 distinct capture registers, isolated grid |
| Reinforced supply | 17,696 M2 straps, 59,121 Via1 cuts |
| IHP physical jobs | 14/14 passed, including main and extended DRC, antenna, LVS and density on the appropriate streams |
| Filled + upper-power fixture | Official density deck: zero markers; minimum translated M2 strip 29.429% |
| 21 banks, 1.08 V / 125 °C / 1 MHz | 2,000 correct simulated captures; maximum D transition 1.540 ns vs. 2.5074 ns |
| Scope | Simulated results, not measured silicon, EM qualification or final die sign-off |

![Measured mask overview of the active 6 × 4 macro](figures/macro.png)

[Offline mask viewer](figures/omega.html) · [Measured grid glTF](figures/grid_1000x1000.glb) · [KLayout layer style](config/omega.lyp) · [SG13G2 2.5D stack](config/omega.lyd25). The viewer is generated from the reinforced GDS; check its reported digest before using the visualization.

## Computation and protocol

The host sends a stream of variable-length postfix instructions. The controller samples 21 banks into a 1,000-bit page, supports two assignment pages and a digital mask. The digital core is unchanged by the physical power ECO.

| Mode | Capacity | Interpretation |
|---|---|---|
| Streaming | One assignment for up to 2,000 variables, 32 stack entries and 32 temporary bits | True gives SAT, false is indeterminate. |
| Exhaustive | Up to 12 variables and 64 instructions | Only exhausted enumeration gives UNSAT. |

[Protocol](docs/PROTOCOL.md) · [Bounded logic tests](reports/logic/tables.json). All million intersections form one conductive network. Time multiplexing does not establish unlimited computing or a Circuit-SAT speedup.

## Reproduce

Run `python3 tools/release6x4.py stage` to materialize the exact committed candidate archives. The ordinary GDS and docs workflows use the active 6 × 4 metadata and masks. The archived signal reference and all 21 bank waveform outputs are preserved under checkpoints/release6x4 and reports/power. Run:

```sh
python3 -m pip install -r config/verification-requirements.txt
python3 tools/release6x4.py verify
bash tools/audit_release6x4.sh
```

The previous 8 × 4 source, reports and archive are preserved in [the historical revision](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/tree/d97aaffde7e98a15298adfb88ba13b9426136abc). Older reports outside the active archive must not be used as 6 × 4 sign-off evidence.

**Before fabrication:** confirm a live SG13G2 allocation with the required outline and power configuration, repeat final die density/DRC/LVS and electrical reliability checks using real neighboring macros and assembly, then submit the exact verified artifact. [Tiny Tapeout portal](https://app.tinytapeout.com/) · [Shuttle calendar](https://www.tinytapeout.com/chips/).
