# Physical architecture of OMEGA ULTRA INFINITY

OMEGA ULTRA INFINITY is a test macro for studying how a distributed metal grid charges and what a CMOS receiver samples at each row. A digital engine evaluates a Circuit-SAT description sent as a stream of packets. The experiment separates physical connectivity, the voltage at the receivers and the logical conclusions that can be drawn from each assignment.

![Macro floorplan and detail of the physical layers](../figures/layout.png)

## Area and outline

The design uses the custom GDS flow of the Tiny Tapeout analog template. Its outline follows the SG13G2 `tt_block_8x4_pgvdd.def` floorplan. The standard digital interface is intact and the design declares zero analog user pins. The shuttle operator must confirm availability of all 32 tiles.

| Footprint | Width × height in µm | Fit |
|---|---|---|
| Original 1 × 2 template | 202.08 × 313.74 | Too small along both axes |
| 2 × 2 reference | 419.52 × 313.74 | Too small along both axes |
| Implemented 8 × 4 macro | 1,724.16 × 710.64 | Fits the full grid with the digital core on the left |
| Grid alone | 599.72 × 629.67 | Bounding box of the tracks, excluding readout extensions |

Even a line of 1,000 Via4 cuts at 190 nm each with 999 ordinary minimum gaps of 220 nm needs 409.78 µm. That lower bound already exceeds the original height before adding enclosures or applying the special via array rule. The 8 × 4 choice preserves all 1,000 rows and 1,000 columns.

## Locating the grid

Both layout files have a single top cell, `tt_um_polloxddd_omega`. Expand `OMEGA_FRONTEND` and then `OMEGA_GRID_1000X1000`. The grid uses three hierarchical arrays. Each array instance expands to a distinct position on the physical masks.

| Cell or feature | GDS layer/datatype | Count | Physical geometry |
|---|---|---:|---|
| `OMEGA_M4_ROW` | 50/0 | 1,000 | 599.72 × 0.26 µm at a vertical pitch of 0.63 µm |
| `OMEGA_M5_COL` | 67/0 | 1,000 | 0.24 × 629.67 µm at a horizontal pitch of 0.60 µm |
| `OMEGA_CROSS_V4` | 66/0 | 1,000,000 | 0.19 × 0.19 µm, one cut per index pair |
| Driver contacts | 66/0 | 16 more | Y = 35.870 µm, columns 0 through 15 |

For row `i` and column `j`, both indexed from 0 to 999, the via center in nanometers is `(1104000 + 600 j, 41895 + 630 i)`. The first center is at (1104.000, 41.895) µm and the last at (1703.400, 671.265) µm. Both streams use 1 nm database units and all coordinates lie on a 5 nm grid.

The clear spacing between neighboring M4 tracks is 370 nm. For M5 it is 360 nm. The Via4 gaps are 410 nm in X and 440 nm in Y. Minimum side enclosures are 35 nm on M4 and 25 nm on M5. The corresponding end enclosures within the array are 65 and 55 nm.

## Drive, protection and readout

![Driver and receiver regions taken from the layout](../figures/interface.png)

The controller drives a single `sg13g2_buf_8`. Its output connects through 16 stacks of V1, V2 and V3 to a 2.42 µm wide M4 bus. Sixteen V4 cuts connect the bus to the first 16 columns. A single driver avoids contention between logic outputs. DRIVE sets a baseline level and SAMPLE can invert that level during acquisition.

At DC, an otherwise unloaded conducting network with negligible leakage approaches its source voltage. Spatial differences can arise from distributed resistance and capacitance during transitions, leakage and device variation.

Each M4 row reaches input A of a `sg13g2_nand2_1` and an `sg13g2_antennanp` protection device through V3, M3, V2, M2, V1 and M1. A local bank select drives input B. With B low, Y stays high. With B high, Y is the inverse of the grid reading. Y returns to the core on M3. The [tap map](../reports/taps.csv) records the two gate crossings and the destination D pin for each row. Of the 1,000 routes, 884 go directly to the register and 116 include a buffer. Each ends at a different register.

Each of 21 select signals drives six `sg13g2_buf_2` buffers. Each buffer drives at most eight receivers. The first 20 banks contain 48 bits each and the last contains 40. All 19 digital core inputs, including clock, reset and enable, also have protection.

The conventional power distribution network uses M1 and M2 in the interface, M5 straps in the core and 44 TopMetal1 straps, 22 per rail. [Polygon extraction](../reports/connectivity.json) separates the VDPWR, VGND and grid conductors even where they share a layer. The antenna protection devices add semiconductor junctions to the rails. Those junctions can contribute leakage and capacitance even with no direct metal short. External output bit 6 monitors the digital drive command upstream of the buffer.

## Digital evaluation

The [RTL core](../rtl/omega_core.v) maps to standard cells. It has two 1,000-bit pages, a capture register per row, a 32-entry stack, 32 one-bit temporaries and a 64-word memory for 12-bit instructions. Streaming mode consumes one instruction at a time. The second page retains a previous acquisition, allowing two batches to provide up to 2,000 values. A host-supplied mask lets the host choose different bits even when all rows settle to the same state. See the [digital protocol](PROTOCOL.md) for timing and packet formats.

| Mode | Variables | Candidate | Response to a false evaluation |
|---|---:|---|---|
| Streaming | 0 to 2,000 | Acquired or host-loaded pages | Indeterminate |
| Exhaustive | 0 to 12 | Seed XOR counter | Advance to the next assignment. Return UNSAT only after the last one fails. |

The million intersections form a single electrical network. Separate storage for 1,000 variables does not establish 1,000 independent electrical degrees of freedom. A late sample can give the same bit on every channel. The digital engine evaluates each candidate explicitly. The seed can change search order, while the exhaustive search space still grows as two raised to the number of variables.

## Inspection in KLayout and the offline viewer

1. Open the [GDSII](../gds/tt_um_polloxddd_omega.gds) or [OASIS](../oasis/tt_um_polloxddd_omega.oas) file in KLayout. Load [omega.lyp](../config/omega.lyp), select the top cell, show the full hierarchy and zoom in on the right side. Ordinary displays cannot resolve a million individual contacts at full chip scale.
2. Isolate 50/0, 66/0 and 67/0. The reference crop spans X = 1104.300 to 1110.300 µm and Y = 42.210 to 47.250 µm. Hide M5 to see the cuts. Select 126/0 to inspect the upper power straps separately.
3. Open [omega.lyd25](../config/omega.lyd25) in KLayout's 2.5D view for this crop. Heights and thicknesses follow the process stack. Colors identify layers.
4. Download [omega.html](../figures/omega.html) and open it locally to inspect any intersection and its row's register. The generator reconstructs all 1,002,000 measured rectangles from the coordinates and occupancy map, then checks each one. The overview shows the other metals. The [full grid GLB](../figures/grid_1000x1000.glb) requires `EXT_mesh_gpu_instancing` support. The [80-joint GLB](../figures/crossings.glb) uses standard nodes.
5. Follow the [build instructions](REPRODUCE.md) and run `make audit` to check both streams, coordinate uniqueness and the continuity of all 1,000 routes.

The HTML, GLB files and figures are views derived from the layout. Use the mask files and extraction results as the primary evidence of physical integration.
