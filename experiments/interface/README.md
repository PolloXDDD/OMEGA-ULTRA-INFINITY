# SG13G2 front end for the 6 × 4 floorplan

The [standalone GDSII](../../reports/interface/frontend.gds) contains the entire passive array, 16 drive contacts, 1,000 receivers, 1,000 protection cells, 126 local select buffers and the new grounded screen. The root is `OMEGA_FRONTEND`. The signal labels on this test block are **internal** connections to the digital core. Only the assembled macro goes through Tiny Tapeout packaging.

## What was checked

- [gdstk metrology](../../reports/interface/geometry.json) expanded exactly 1,000,000 separate 190 nm Via4 cuts. The 1,000 Metal4 rows have a 630 nm pitch. The 1,000 Metal5 columns have a 480 nm pitch. The active grid spans 479.84 × 629.67 µm, excluding its feed bus and receiver extensions.
- [Polygon connectivity](../../reports/interface/connectivity.json) traced each row to two gate crossings and found 1,000 separate outputs. The 196 grounded Metal2 fingers connect to VGND. The mesh, VGND and VDPWR belong to three separate conductors.
- The [main DRC](../../reports/interface/drc.lyrdb) and [extended checks](../../reports/interface/maximal.lyrdb) produced zero markers on this block. [Strict LVS](../../reports/interface/lvs.log) matched the [reference CDL](../../reports/interface/frontend.cdl) with missing-port errors enabled. The [compressed LVS database](../../reports/interface/lvs.lvsdb.zst) can be opened in KLayout after decompression.
- [Device extraction](../../reports/interface/cells.json) maps both channels, the gate, the body and the junction dimensions to the [independent transistor schematic](../../phys/analog.cdl). `OMEGA_TX` drives the mesh. `OMEGA_RX` uses a gated analog detector followed by two gain stages. The first digital load connects to Y. The mesh itself connects to a pair of 250 nm gates at A.
- The [DC, AC and transient sweep](../../reports/interface/characterization.json) exercised five corner combinations with linear ramps of 1, 10, 100 and 400 ns in both directions. At 280 fF per Y, the longest simulated output transition between 20% and 80% of VDD was 2.120 ns rounded up. The reference digital limit is 2.5074 ns. The largest modeled Y current was 0.351 mA rounded up.

These results apply to the standalone test structure. The device runs use nominal local wire estimates, PSP models and ideal supplies. They do not assess routing to the samplers, chip-level density, power integrity, statistical yield or a specific shuttle allocation.

## Reproduce

Use the [version pins](../../config/versions.env) and [environment setup](../../docs/REPRODUCE.md). Run from the repository root. The review regenerates the block, compares GDSII and CDL bytes, repeats both geometric audits and recomputes the electrical measurements from the archived samples.

```bash
bash experiments/interface/review.sh
for kind in drc maximal lvs; do
    bash phys/check.sh "$kind" build/frontend.gds "build/interface/$kind" build/frontend.cdl
done
export OMEGA_MODELS=build/interface/cells.json
python3 electrical/frontend.py build/interface/lvs.extracted.cir
python3 electrical/characterize.py
```
## Receiver distribution experiment

A second [test layout](../../reports/interface/power/powered.gds) connects two TopMetal1 supply straps to the same receiver array. The [connectivity audit](../../reports/interface/power/connectivity.json) probes 511 complete stacks of Via1 through Via4 and 298 TopVia1 contacts. All 1,000 receiver paths retain their original mapping. The upper conductors are private power distribution and remain isolated from the grid.

The added two-cut landing rectangles measure 750 × 200 nm on Metal2, Metal3 and Metal4. Their 0.150 µm² area exceeds the 0.144 µm² minimum. Both [DRC](../../reports/interface/power/drc.lyrdb) and [extended DRC](../../reports/interface/power/maximal.lyrdb) report zero markers. The [LVS comparison](../../reports/interface/power/lvs.log) uses the same standalone schematic. Repeat the checks after the review script regenerates the layout.

```bash
for kind in drc maximal lvs; do
    bash phys/check.sh "$kind" build/pg/powered.gds "build/interface/power/$kind" build/frontend.cdl
done
```
