# Verification results and experimental limits

This review covers `tt_um_polloxddd_omega` with 16 injection contacts. Physical implementation, electrical response and digital evaluation have separate acceptance criteria. All results below come from design files or simulations. No wafer has been fabricated or measured.

## 1. Evidence in the masks

The [gdstk metrology pass](../reports/geometry.json) starts at the single top cell, expands arrays and measures areas, bounding boxes and pitches independently of the grid cell names. It found the following in both repository streams.

| Measurement | Result |
|---|---|
| Macro dimensions | 1,724.16 × 710.64 µm |
| Array M4, M5 and V4 | 1,000 rows, 1,000 columns and 1,000,000 unique joints |
| Missing and repeated index pairs | 0 and 0 |
| Injection conductor | 16 V1–V3 stacks and 16 additional V4 cuts |
| Minimum M4 and M5 side enclosures | 35 nm and 25 nm |
| GDSII and OASIS comparison | 74 cells at 0 nm tolerance |
| Readout | 1,000 distinct NAND outputs and 1,000 distinct capture registers |
| Macro ports | 43 digital signals and two supply nets |

A [second pass](../reports/connectivity.json) uses KLayout LayoutToNetlist to reconstruct metal and via continuity by overlap at 20,365 probe points. It separates the experimental network from supply and ground. The grid conductor reaches no external pin. The [tap coordinates](../reports/taps.csv) agree in GDSII and OASIS. Two independent reader implementations make the inspection reproducible. Third-party certification is still outstanding.

[Negative controls](../reports/negative_controls.json) use temporary copies. One moves a via onto its neighbor while preserving the total number of cuts. A second shorts the grid to power. A third breaks one tap. The auditor rejected all three copies. The [grid GLB check](../reports/glb.json) also reread the model and compared box coordinates at 1 nm resolution.

**Routing and LVS.** The [router](../reports/implementation/route.log) finished its last iteration with zero violations. [LVS](../reports/physical/lvs.log) compared the CDL and GDSII with strict port matching. Log paths containing `build/drive16` refer to the assembly directory of this revision. [Reassembly from DEF](../reports/implementation/rebuild.log) reproduced the published bytes. Conductive extraction of the full assembly complements OpenROAD connectivity analysis of the digital partition.

**Antenna checks.** OpenROAD flagged 694 nets in the abstract representation. Its ratio limit is 200 and the abstraction omits some physical diffusion. The largest reported ratio was 1,083.99. [Connection review](../reports/physical/antenna_review.json) traced 396 flags to receivers, 295 to net drivers and three to input protection. Minimum measured output diffusion was 0.6772 µm². This explains the discrepancy with the process-specific antenna deck, which checks the junctions and complete geometry.

The [first antenna database](../reports/physical/antenna.lyrdb) has 31 categories and zero markers. Its generating process returned an error after running Ant.i. The [local repeat](../reports/physical/antenna_repeat/) recorded KLayout exit code 0 and produced a byte-identical database. The [independent GitHub job](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51248400581/job/158301499744) also passed with zero markers. Its XML differs only in the deck installation path.

### Block rules and fill study

The [main IHP DRC](../reports/physical/drc.lyrdb) found zero markers in 560 categories. Its database is separate from the antenna, extended-rule and density results. [Tiny Tapeout precheck](../reports/actions/51249898904/results.md) passed ten checks, including SG13G2 DRC, outline, pins, layers and Verilog interface. The [original precheck ZIP](../reports/actions/51249898904/precheck_reports.zip) and its [metadata](../reports/actions/51249898904/summary.json) identify that run.

The pre-fill macro has [nine global density markers](../reports/physical/density_status.log). For the [local fill study](../study/omega_fill_study.oas), the generators use the block outline inset by 3.2 µm on each side in place of the seal ring interior. The M1 through M5 fill gaps are 1.20, 0.61, 0.75, 1.10 and 0.85 µm. An initial Metal2 gap of 0.75 µm produced 34.24% coverage. The same IHP decks measured both mask sets.

| Layer | Pre-fill macro | Local study | PDK range |
|---|---:|---:|---:|
| Active | 22.65% | 38.96% | 35 to 55% |
| Polysilicon | 14.68% | 24.55% | 15% minimum |
| Metal1 | 17.90% | 36.77% | 35 to 60% |
| Metal2 | 7.47% | 36.52% | 35 to 60% |
| Metal3 | 11.49% | 37.84% | 35 to 60% |
| Metal4 | 14.18% | 37.05% | 35 to 60% |
| Metal5 | 18.07% | 36.31% | 35 to 60% |
| TopMetal1 | 5.56% | 38.22% | 25 to 70% |
| TopMetal2 | 0.00% | 45.85% | 25 to 70% |

The [study density check](../reports/fill/density.log) returned zero markers. We checked [the original shapes](../reports/fill/masks.json) and [the shuttle layer policy](../reports/fill/layer_policy.json). Tiny Tapeout excludes all nine added datatype 22 pairs from the individual block submission. The project GDSII in `gds/` remains free of that fill. Full-chip density still needs verification with neighbors and final power distribution in place.

### Submission package and fill study checks

The following checks ran in [GitHub Actions](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51248400581). The [index](../reports/actions/ihp/index.json) records each job, ZIP size and digest. [ihp_evidence.py](../tools/ihp_evidence.py) checks the PDK revision, layout digest and CDL digest, then opens the marker database or LVS comparison log.

| Input | Original artifact | Result |
|---|---|---|
| Macro GDSII | [Extended rules](../reports/actions/ihp/macro-maximal.zip) | 272 categories, zero markers |
| Macro GDSII | [Antenna](../reports/actions/ihp/macro-antenna.zip) | 31 categories, zero markers |
| Compressed OASIS matching the TT package | [LVS](../reports/actions/ihp/compressed-lvs.zip) | Ports and nets match |
| Fill study OASIS | [Main DRC](../reports/actions/ihp/study-drc.zip) | 560 categories, zero markers |
| Fill study OASIS | [Extended rules](../reports/actions/ihp/study-maximal.zip) | 272 categories, zero markers |
| Fill study OASIS | [Density](../reports/actions/ihp/study-density.zip) | Zero markers |
| Fill study OASIS | [LVS](../reports/actions/ihp/study-lvs.zip) | Ports and nets match |

The extended deck logs for the [macro](../reports/physical/maximal.log) and [fill study](../reports/fill/maximal.log) each report 292 rule outputs grouped in 272 categories. These include LU.a, LU.c, LU.c1, LU.d and LU.d1. Open the [macro](../reports/physical/maximal.lyrdb) and [study](../reports/fill/maximal.lyrdb) databases in KLayout. The global density check runs separately.

An independent `strm2oas` conversion produced the same SHA-256 as the [Tiny Tapeout compressed stream](../reports/actions/submission/artifacts.json). Both LVS ZIPs contain extracted netlists. The replay reads cell declarations to account for differing subcircuit port orders. Tests on the [compressed copy](../reports/actions/ihp/compressed-lvs/) and the [study](../reports/actions/ihp/study-lvs/) ran locally with zero-delay digital cells and stimuli confined to the digital pins. Each reproduced six test cases over 17,488 cycles and a sweep of 64 acquisitions and 64,000 reads. Results agree with the GDSII extraction. The sweep checks logic and connectivity. Voltage estimates come from separate electrical simulations.

The study also has a [GDSII export](../study/omega_fill_study.gds). Its [comparison with OASIS](../reports/fill/streams.json) covers 88 cells at 0 nm tolerance. The [joint count](../reports/fill/geometry_gds.json), [GDSII density check](../reports/fill/gds/density.log) and [GDSII](../reports/fill/gds/connectivity.json) and [OASIS](../reports/fill/oas/connectivity.json) conductor extractions run independently of conversion. Both formats retain all 1,000 capture paths from the pre-fill macro.

## 2. Electrical network and receivers

The [model inventory](../reports/pdk.json) pins inputs from two public revisions. Geometry and manufacturing decks come from the SG13G2 revision used by Tiny Tapeout. The electrical revision provides minimum, typical and maximum ITF data and updated protection junctions for ngspice. The compared GDS, CDL and SPICE libraries and PSP103 source directory are identical across revisions. The diode model file differs, including convergence parameters. Changing these models changes the experiment.

### Capacitance and resistance

The [field solver](../electrical/field.py) computes potential over a quarter period of M4–V4–M5 with lateral symmetry and equipotential grid metals. Typical relative permittivity is 4.1. Three idealized environments bound the modeled coupling to nearby conductors. Actual shuttle wiring and fill will differ.

| Environment | 40 nm step | 20 nm step | 10 nm step |
|---|---:|---:|---:|
| Substrate with open top | 3.352 pF | 3.350 pF | 3.350 pF |
| Nearby lower reference | 23.911 pF | 23.838 pF | 23.807 pF |
| Lower and upper references | 39.439 pF | 39.347 pF | 39.310 pF |

The [distributed model](../reports/electrical/modal.json) has two million metal nodes, 1,998,000 segments between intersections and one million via resistances. It retains 16 injection points and 1,000 lateral loads. M4 and M5 sheet resistances are 0.073 / 0.088 / 0.103 Ω per square. V4 resistances are 5 / 9 / 20 Ω. A numerical cross-check against a direct 23 × 23 nodal matrix at 10 GHz gave a maximum relative difference of 8.73 × 10⁻¹¹. Both the physical grid and the distributed analysis retain the full 1,000 × 1,000 array.

### Simulation with the PDK

![ngspice transients for five conditions](../figures/response.png)

The large-signal simulation combines a common-mode reduction of the metal network with an IHP buffer, 48 enabled NAND gates, 952 disabled NAND gates and 1,000 protection devices. A symmetry assumption allows grouping devices by multiplicity. An explicit four-branch experiment checked this approximation. The transients use PSP103 and junction models. In ngspice the actual devices replace the AC solution's linear gate and diode loads to avoid counting them twice.

The last two columns measure the delay from the rising drive command crossing 50% to Y falling through 50%. Resistance is the real part of the input impedance at 1 MHz. AC capacitance includes the tap loads.

| Corner and environment | Supply and temperature | Total C | Input R | Y at 25 fF | Y at 150 fF |
|---|---|---:|---:|---:|---:|
| FF open | 1.32 V and −40 °C | 9.426 pF | 2.468 Ω | 2.562 ns | 3.372 ns |
| TT open | 1.20 V and 25 °C | 9.379 pF | 3.725 Ω | 4.079 ns | 5.374 ns |
| TT lower plane | 1.20 V and 25 °C | 29.836 pF | 3.759 Ω | 11.713 ns | 13.919 ns |
| TT two planes | 1.20 V and 25 °C | 45.339 pF | 3.766 Ω | 17.355 ns | 20.006 ns |
| SS two planes | 1.08 V and 125 °C | 46.194 pF | 6.792 Ω | 27.865 ns | 32.424 ns |

The [waveform index](../reports/electrical/waveforms.json) covers 22 runs and 72,945 samples. Use the [original decks and samples](../reports/electrical/waves) to check the table. The worst delay to the 10% level at Y was 36.32 ns. The slowest 80–20% transition took 6.74 ns. It exceeds the boundary test's 2.5 ns assumption and part of the standard cell characterization range. Electrical margins need confirmation before fabrication.

### Row variation and current

The [spatial reconstruction](../reports/electrical/spatial.json) combines the nonlinear common voltage from ngspice with linear differences from the distributed network at 33 frequencies. It subtracts the common term and applies the response to the simulated current, reconstructing 16,384 time points over 420 ns. Peak simultaneous row separation was 2.04 mV. The largest spread of 50% crossings was 33.71 ps on rising edges and 33.85 ps on falling edges. Interpolation and idealized loads limit these estimates.

At observation thresholds of 20% and 80%, all 1,000 taps read high at 190 ns and low at 410 ns in all five cases. Those times belong to the ngspice stimulus. At 1 MHz the controller samples at least one cycle after a drive change. Waiting longer favors settling and reduces sensitivity to transient differences. These runs show no evidence of 1,000 independent random bits.

The [current estimate](../reports/electrical/current.json) gives peaks of 3.813 mA at the driver and 8.138 mA in the receiver supply. Using the modeled 1 MHz current division, the highest estimated current in a single injection via is 0.2714 mA. The process specification, Rev. 1.2, Table 2.15 at 105 °C, gives reference values of 4.84 mA for the 2.42 µm M4 bus and 0.4 mA per V4. Electromigration, heating, local variation, pulse limits, supply noise and IR drop remain unqualified. The 125 °C simulation is outside that reference temperature.

## 3. Arrival at the registers

![Loads of all 1,000 rows and arrival at the registers](../figures/sampling.png)

[OpenRCX extraction](../reports/implementation/extract.log) covers 23,700 core nets, 125,944 resistive segments and 201,631 couplings. [Per-row loads](../reports/electrical/loads.csv) combine the SPEF, local extension and first digital load. Median TT load was 20.23 fF. The largest load across all three corners was 149.93 fF.

[Eight path experiments](../reports/electrical/paths.json) checked both levels on a long route at row 475, a short route at row 534 and a buffered route at row 326. The cases include all three corners and doubled coupling on the slow row 475 path to approximate opposite switching. All eight captured the expected value at Q. The longest time from stimulus to entering the 10% band at D was 40.63 ns. The reference clock period is 1,000 ns.

| Core STA at 1 MHz | Setup slack | Hold slack | TNS |
|---|---:|---:|---:|
| [TT](../reports/timing/tt.log) | 974.463 ns | 0.224 ns | 0 ns |
| [SS](../reports/timing/ss.log) | 971.685 ns | 0.385 ns | 0 ns |
| [FF](../reports/timing/ff.log) | 976.106 ns | 0.134 ns | 0 ns |

Three Liberty files used the same typical SPEF. The 16 unconstrained endpoints correspond to bidirectional outputs and enables tied low. Forty-one unloaded clock balancing outputs lack annotation. A [boundary test](../reports/timing/boundary.json) assumed 100 ns arrival at the capture inputs and reported at least 899.06 ns of slack under that model. Full mixed-signal parasitic extraction, device variation and metastability analysis remain open after core STA and the eight path simulations.

### Effect of drive timing

![Transition time at D for precharge and pulse modes](../figures/sequence.png)

The [timing comparison](../reports/electrical/sequence.json) measures the interval between 20% and 80% of VDD in either direction. Liberty models at all three corners specify a 2.5074 ns maximum transition for the pins under study. Six combinations of route, corner, shielding and coupling each ran at two levels in two modes. Precharge sets the level one cycle before bank selection. Pulse mode inverts the grid drive with the bank selected. Each experiment isolates one access using 250 ps control edges, a 1 MHz clock and a single bank enabled at the reference time. The full controller sweep runs separately.

| Maximum time step of 0.5 ns | Precharge | Pulse |
|---|---:|---:|
| Correct captures at Q | 12 of 12 | 12 of 12 |
| NAND input A above Liberty limit | 11 of 12 | 11 of 12 |
| First output load above limit | 1 of 12 | 8 of 12 |
| Register D above limit | 1 of 12 | 6 of 12 |
| Longest transition at D | 2.519 ns | 8.716 ns |

In six low precharge captures D stayed high when the bank was selected. Constant signals contributed no edge. For row 475 with a quiet load at SS, the falling edge at D took 1.394 ns with precharge and 6.794 ns with a pulse. Doubling coupling approximates a neighbor switching in the opposite direction. In that case, reducing the maximum step to 0.1 ns changed the precharge transition from 2.519 to 2.503 ns and the pulse transition from 8.716 to 8.699 ns. The precharge result crosses the limit as the step changes. That margin is too small to claim compliance under all conditions.

The grid edge at the NAND input remains slow even while the bank is disabled. Correct Q values demonstrate capture in the tested models. Receiver operation outside the digital tables, including power consumption and noise sensitivity, needs characterization. Longer waits allow settling without shortening the edge itself.

### Explicit coupling on row 475

The [neighborhood experiment](../reports/electrical/coupled.json) replaces the long route's coupling multiplier with its three nonzero SPEF couplings. Row 475 couples to register output 478 by 61.4522 fF, line 483 by 61.3425 fF and line 474 by 0.225713 fF. The SPEF lists each pair at both endpoints. Each pair appears once in the circuit. This subcircuit retains 28 resistors, 44 wiring capacitors, four registers and the row 474 repeater. Bank 9 is active. Row 483 belongs to disabled bank 10.

All four level and inversion combinations ran at TT and SS with two reference planes. Register clocks include arrival differences from STA. The maximum time step was 0.25 ns. Remaining coupling is approximated with capacitance to ground. The logical load on output 478 includes an XNOR whose second input is tied low. This local test retains the common-mode grid reduction.

| Longest 20–80% interval at row 475 D | TT | SS |
|---|---:|---:|
| High precharge | 0.871 ns | 1.419 ns |
| Pulse to high | 4.022 ns | 6.782 ns |
| Pulse to low | 3.296 ns | 5.660 ns |
| Low precharge | No edge | No edge |

All 32 captures at the four registers returned the expected level. In all eight cases, the disabled row's D voltage stayed above 90% of VDD from 20 ns onward. All four pulse runs exceeded the 2.5074 ns library limit at row 475 D. These results support starting with precharge. The explicit neighborhood covers only a subset of possible chip states, loads and relative delays.

## 4. Observed computational capacity

| Experiment | Coverage and result |
|---|---|
| [RTL versus reference evaluator](../reports/logic/full.json) | 187 exhaustive and 183 streaming instances. Observed 260 SAT, 15 UNSAT and 95 indeterminate results. Rejected 39 invalid sequences. |
| [Three-input truth tables](../reports/logic/tables.json) | 256 functions with eight seeds and two modes. Checked 4,096 programs, 9,192 witness bits and 10,798 cycles of ignored data. |
| [Resource limits](../reports/logic/bounds.json) | 688,115 cycles. Two 64-token programs visited all 4,096 assignments. One was UNSAT and the other had a sole witness on its last trial. |
| [Two-page stream](../reports/logic/bounds.json) | Read back and checked all 2,000 witness bits over 76,492 instructions. Flipping one bit gave an indeterminate result. |
| [Structural equivalence](../reports/logic/cones.json) | Compared 11,998 endpoints from synthesis to routing. Data, clock and reset for 3,984 registers and 46 output bits agreed. |
| [AIGER host](../reports/logic/host_route.json) | 3,620 compiler truth comparisons and 23 transactions per simulation level. These include the settled levels from electrical simulations. |
| [Extracted circuit](../reports/logic/lvs_results.json) | Bound 24,868 instances to zero-delay cells. All 21 banks switched. Three SAT, one UNSAT and two indeterminate results in 17,488 cycles. |

The [truth-table test](../sim/tables.py) converts each of the 256 three-input truth tables into an expression of up to 59 instructions. The reference evaluator directly looks up the table bits. Exhaustive mode gave 2,040 SAT and eight UNSAT results, one per seed for the always-false function. Streaming gave 1,024 SAT and 1,024 indeterminate results. Checks covered latency, each witness bit and idle cycles with `valid` low. Coverage is complete for those functions and their tested three-input encodings.

The macro, compressed stream and fill study extractions each underwent [14 interruptions](../reports/logic/interruptions.json). Reset and disable were applied separately during SHIFT, ARM, WAIT_RX, CAPTURE, STORE, STREAM and RUN. Each case invalidated both pages and accepted a new true expression. Two searches stopped after 247 evaluation cycles without issuing UNSAT. Finally, a three-variable contradiction ran all eight trials and returned UNSAT. All three extractions agreed across the 2,017 cycles of this protocol test.

The [digital pin sweep](../reports/logic/acquisition.json) ran all 16 wait codes and all four baseline and inversion pairs on the extracted cell model. It read 64,000 bits over 78,241 cycles after reset. The 64 acquisitions returned two different words, all ones and all zeros, with no discrepancies from the commanded level. This test observes the output byte. The ngspice analysis estimates the distributed electrical response separately.

Gate-level tests use IHP digital models with timing-check inputs connected to their undelayed signals for Icarus. The extracted simulation derives receiver connections from KLayout's SPICE netlist and propagates logic through digital cells. Electrical delays are analyzed separately.

A host can verify every SAT witness by evaluating the input circuit. Only full enumeration of a valid program with at most 12 variables and 64 instructions may produce UNSAT. Time multiplexing doubles the accessible assignment storage while preserving finite stack and temporary storage limits. The data establish neither a grid-based speedup nor unlimited search capacity.

## 5. Proposed silicon measurements

1. After shuttle integration and review, confirm the board's voltage, current and clock limits. Apply synchronous reset and start with a constant reference.
2. Run the [digital sweep](PROTOCOL.md#sweep-through-the-digital-pins). Save all 1,000-bit words, date, sample ID, supply, temperature, clock and wait setting. Record protocol errors separately.
3. Repeat across several devices and approved conditions. Compare both polarities and constant references. Analyze per-row error rates, inter-bank correlation and history dependence. Preserve sweeps with no variation.
4. Load identical assignments with SHIFT and with SAMPLE plus a mask. Verify each witness and every bounded UNSAT answer by independent enumeration on the host. Keep indeterminate results in the counts.
5. Report capture errors, evaluator errors and the fraction of satisfactory candidates separately. Until devices have been measured, these figures describe design and simulation results only.
