# OMEGA ULTRA INFINITY — reinforced 6 × 4 engineering release

**Status: submission candidate for a compatible IHP SG13G2 shuttle, not a fabrication approval.** The active design is the exact 6 × 4 (24 tiles) macro in the two power archives, not the former 8 × 4 macro. There is no reservation, order or measured silicon.

| Item | Verified result |
|---|---|
| Process and size | IHP SG13G2, 130 nm; 1,289.28 × 710.64 µm; zero analog user pins |
| Experimental metal network | 1,000 physical M4 rows × 1,000 physical M5 columns; 1,000,000 unique Via4 joints; 16 separate feed cuts |
| Geometry and connectivity | Two different streams, 76 cells, zero coordinate tolerance; 1,000 distinct receivers and capture registers; no connection to external pins, VDPWR or VGND |
| Reinforcement | 17,696 same-polarity M2 straps, 59,121 Via1 cuts; signal netlist and placements preserved |
| Density | Official deck: zero markers on the synthetic filled upper-power fixture; worst translated full-height M2 strip 29.429% (25% minimum); historical 800 × 800 µm context minimum M2 25.224% |
| Timing | 2,000 correct simulated register captures over 21 banks at slow corner 1.08 V, 125 °C and 1 MHz; maximum D transition 1.540321 ns vs. 2.5074 ns library limit |
| Current | Revised modeled discharge-contact peak 0.259734 mA vs. 0.300 mA reference at 105 °C, for the modeled grid component. Not a full-chip EM or 125 °C reliability guarantee. |

## Evidence

- [Unfilled submission masks and layout reports](6x4-power.zip) (SHA-256 `80bbb1352fef6701f59019f26dbe5005da639ec30929c264f6c1833f2d9759a0`).
- [Qualification models including the separate filled upper-power fixture](6x4-qualification.zip) (SHA-256 `40bda5bcf90ba4301de889c0cc28515cc5dc8e20b5130a729188b03c1455e2b9`). Do not submit either study layout.
- [Independent main DRC, LVS, antenna, maximal and density jobs](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52361528175). The initial study-only DRC job was blocked by HTTP 403 downloading KLayout; the retry passed. All 14 jobs now passed. The [preserved original log/marker evidence](ihp-signoff-evidence.zip) and [artifact index](ihp-signoff-index.json) bind every result to the exact input streams, CDL and PDK revision.
- [Updated technical PDF](../../output/pdf/OMEGA_ULTRA_INFINITY_6x4.pdf).
- [All 21 bank simulations and waveform coverage](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52361523708), [summary](bank-results.json). The summary is bound to the reinforced GDS SHA and the extracted SPEF SHA. Models use ideal rails, a common clock and conservative external-bank lumped coupling; no device variation or package model.
- [Geometry delta](geometry_delta.json), [DEF-only power ECO](stitch.json), [shuttle compatibility](../../config/SHUTTLE.md). The baseline route DEF preserved for the independent receiver trace records the identical pre-ECO signal placement; the reinforced GDS and SPEF are the qualified physical inputs.

## Fabrication hold

Tiny Tapeout's reference 26b placer allows the 6 × 4 footprint on an empty SG13G2 floorplan. 26b is closed. TTIHP27a uses SG13CMOS5L, with an incompatible metal stack. Do not relabel an existing GDS to a different PDK. As of December 28, 2026 no future SG13G2 Tiny Tapeout shuttle is announced.

The official density result applies only to the synthetic integration fixture. Tiny Tapeout must place the block, add TopMetal2 and fill, and repeat full die density, DRC, LVS and electrical checks with actual neighbors and supply infrastructure. Final EM/IR, thermal and package validation remain separate. Start silicon testing at 1 MHz with a stable precharged drive and only the approved voltage/temperature envelope. No silicon evidence demonstrates a Circuit-SAT speedup or independent random bits.
