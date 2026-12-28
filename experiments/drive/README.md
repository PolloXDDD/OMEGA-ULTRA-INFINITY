# Mesh discharge experiment

A first [routed build](../../reports/routing/README.md) used an eight-finger, 230 nm long nMOS transistor to pull the mesh low. Its fastest simulated discharge concentrated about 0.427 mA at one drain contact. The revised [transistor schematic](physical/analog.cdl) increases the nMOS length to 600 nm and retains the 230 nm pMOS. The physical drain comb and pickups were widened to accommodate the new pitch. The receiver cells, digital core and one million grid junctions are unchanged.

![Original and revised output devices and simulated discharge](../../figures/drive.png)

## Measured changes in the model

Each entry follows the original → revised order. The test preselects 48 receivers, accounts for the 952 disabled receivers and applies **280 fF per output**. Each case uses the same devices, stimulus and dielectric assumptions on both sides apart from the exciter redesign. The two input layouts have the same hash of the sorted grid coordinates.

| IHP corner and reference planes | Peak discharge (mA) | Busiest drain contact (mA) | Mesh fall from 90 to 10% (ns) | Slower Y edge (ns) |
|---|---:|---:|---:|---:|
| FF, 1.32 V, −40 °C, open | 3.403 → 2.071 | 0.4267 → 0.2597 | 4.46 → 7.46 | 0.902 → 0.902 |
| TT, 1.20 V, 25 °C, two | 2.074 → 1.214 | 0.2600 → 0.1521 | 24.32 → 42.83 | 1.311 → 1.312 |
| SS, 1.08 V, 125 °C, two | 1.100 → 0.601 | 0.1380 → 0.0754 | 42.27 → 79.85 | 2.051 → 2.052 |

The slower discharge reduces the modeled peak by 39–45%. The time from 20 to 80% or 80 to 20% on the digital Y output stays below the 2.5074 ns library limit. This paired test does not exercise a bank change or a clock edge. Its load is a stress value.

## How to check the evidence

The [reference](reference) retains the standalone GDS, extracted circuit, device geometry, independent schematic and LVS log from [01a789b](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/tree/01a789babb6cdbf6ea3ec5e59b5ccd786d814721/reports/interface). The [revised block](../../reports/drive/revised/block) has its own GDS and LVS evidence. The [comparison](../../reports/drive/comparison.json) records the input hashes, model files and raw waveforms. Each side has three text decks and compressed ngspice samples.

From the repository root, use the [pinned tools](../../config/versions.env) and export `PDK_ELECTRICAL` and `OSDI_DIR`. The review checks the stored decks against both extracted circuits, solves the contact networks again, and recomputes all six measurements. Omit `--review` to run the transients again.

```bash
python3 experiments/drive/compare.py --review
python3 visual/drive.py
```

The [current partition](../../electrical/current_paths.py) solves the actual Metal1 through Metal4 rectangles with 160, 80 and 40 nm subdivisions. The two polarities use separate drain islands. Each solution distributes a unit current equally between four active islands, integrates resistance over the actual cuts and fixes a cross section of the output bus at a common voltage. The signed PSP current through the mesh terminal scales the solutions.

IHP SG13G2 process specification Table 2.15 gives 0.30 mA per contact for its stated lifetime conditions. A short peak is a useful design screen. It cannot establish electromigration lifetime, the permitted pulse envelope or operation at 125 °C. Short-circuit currents inside the driver, local charge storage, unequal finger drive, temperature gradients and the rest of the supplies need separate analysis. The model does not certify the design for manufacturing.
