# OMEGA ULTRA INFINITY architecture

The active IHP SG13G2 (130 nm) macro uses a 6 × 4 Tiny Tapeout custom-GDS outline, 1,289.28 × 710.64 µm. Zero external analog user pins. 24 contiguous tiles must be available on a compatible shuttle.

The left digital core interfaces to a distinct right-hand metal grid. Metal4 (50/0) forms 1,000 rows, Metal5 (67/0) forms 1,000 columns, Via4 (66/0) forms a million unique joints, with 16 separate feed cuts. The physical grid spans 479.84 × 629.67 µm. Its first via center is (804240, 41895) nm, then 480 nm horizontal and 630 nm vertical pitches. Row and column widths are 260 and 240 nm; via width 190 nm. The last center is (1283760, 671265) nm.

The grid is one conductive network with no direct external pin or static supply short. Grounded M2 screening and the independently reinforced conventional PDN do not substitute for the custom grid. The driven grid connects to 1,000 distinct protected CMOS receivers and sampling registers; banks are selected in groups of 48 (the last has 40). The reinforced driver uses the revised discharge device and the routed signal netlist is unchanged by the Metal2-only supply ECO.

The digital logic and command protocol remain described in [PROTOCOL.md](PROTOCOL.md). Inspect the exact mask files, not a conceptual drawing, with KLayout and the [layer stack](../config/omega.lyd25). See [validation](VALIDATION.md) and the [6 × 4 engineering release](../reports/power/RELEASE.md). The legacy 8 × 4 architecture is archived at [its former revision](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/blob/d97aaffde7e98a15298adfb88ba13b9426136abc/docs/ARCHITECTURE.md).
