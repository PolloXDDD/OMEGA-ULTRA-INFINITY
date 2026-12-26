# Reproducing OMEGA ULTRA INFINITY

Run these commands from the repository root on x86-64 Linux in a path without spaces. Targets that generate masks, reports or figures write to the working tree. Preserve the originals and use a clean checkout for regeneration. Several checks rely on Python assertions. Leave Python optimization disabled.

## Independent checks without rerouting

Install Python 3.12, Git, GNU Make, Bash, gzip and Icarus Verilog 12 with `vvp`. The minimum Python environment includes two layout readers. The KLayout Python package and the desktop executable are separate installations.

```bash
python3.12 -m venv ../omega-env
source ../omega-env/bin/activate
python -m pip install -r config/verification-requirements.txt
make verify
make test
make bounds
make tables
make audit
```

- `make verify` checks file integrity and the consistency of archived evidence. It runs without the PDK.
- `make test` uses an independent evaluator to generate vectors and checks RTL states, wait times and witnesses.
- `make bounds` compares a 688,115-cycle run with the [reference record](../reports/logic/bounds.json).
- `make tables` checks 4,096 evaluations against truth-table bits for every three-input Boolean function, every seed and both modes.
- `make audit` expands both streams from the single root with gdstk, measures all intersections, compares the hierarchies with KLayout and follows metal and via connectivity to the sampling registers. It checks each destination against the DEF and netlist. The audit must also reject three intentionally damaged copies. New results go to `build/audit`.

## PDK and reconstruction

The [version file](../config/versions.env) pins the [IHP PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) and [tt-support-tools](https://github.com/TinyTapeout/tt-support-tools). Databases and models may require several GB. The dependency script checks each revision and leaves existing repositories in place.

```bash
source config/environment.sh
bash tools/deps.sh
make restore
make rebuild
make cones
make extracted
```

- `restore` decompresses the synthesis, routing, DEF, OpenDB and SPEF checkpoints into `build`. It works without the PDK.
- `rebuild` integrates the analog macro and frozen DEF with the actual cells. It writes GDSII, OASIS, LEF and CDL to `build/rebuilt` and requires byte-for-byte agreement with the published files.
- `cones` requires Yosys 0.52. It compares the combinational structure at every register input and output port before and after routing. This is a structural check limited to those boundaries.
- `extracted` simulates the connections from the [KLayout extraction](../reports/physical/lvs.extracted.cir) with zero-delay IHP digital cell models. To test a new extraction, run `bash sim/extracted.sh build/verify/lvs.extracted.cir` after `make lvs`.

## Fresh synthesis and physical implementation

The original flow used Yosys 0.52, OpenROAD v2.0-17598-ga008522d8 and Icarus 12. See the [implementation logs](../reports/implementation). Other versions may change cell order and routing. Repeat verification and electrical analysis after any geometry change.

```bash
make physical
make geometry
make drc
make lvs
make antenna
make maximal
```

`physical` runs synthesis, placement, clock tree synthesis, routing, extraction, assembly, static timing analysis, logic comparison and simulation of the routed netlist. To repeat timing alone run `make restore` and `make sta`. DRC and LVS use the KLayout 0.30.12 executable with Ruby, Python and the shuttle PDK scripts. Run the rule checks individually to limit memory use with millions of polygons.

The rule checks write to `build/verify`. Count markers with `python3 phys/markers.py build/verify/drc.lyrdb`. The command fails on any markers. To inspect the original LVS database beside the GDSII in KLayout, decompress it with `zstd -dc reports/physical/lvs.lvsdb.zst >build/lvs.lvsdb`.

**Expected density failure.** `make density` checks the pre-fill macro and returns an error for nine density minima. `make study` generates and checks a separate copy with local fill. The additional datatype 22 layers fall outside the Tiny Tapeout submission policy. Keep that copy separate from the project GDSII.

## Tiny Tapeout

The [GDS workflow](../.github/workflows/gds.yaml) uses the upstream `custom_gds` and `precheck` actions for `ttihp27a`. The [docs workflow](../.github/workflows/docs.yaml) runs the upstream documentation action. Both target IHP SG13G2. To repeat the documentation and precheck steps locally, use separate virtual environments because the two packages require different gdstk and KLayout versions. Install the physical PDK, the KLayout CLI and the utilities listed in the [precheck environment](https://github.com/TinyTapeout/tt-support-tools/blob/a329b99ef7e38e8c7953c06e2a02fb94bf67dbdd/precheck/default.nix).

```bash
python3.11 -m venv ../omega-docs
python3.11 -m venv ../omega-precheck
../omega-docs/bin/pip install -r "$TT_TOOLS/requirements.txt"
../omega-precheck/bin/pip install -r "$TT_TOOLS/precheck/requirements.txt"
export TT_DOCS_PYTHON="$(realpath ../omega-docs/bin)/python"
export TT_CHECK_PYTHON="$(realpath ../omega-precheck/bin)/python"
make precheck
```

Local results go to `reports/tiny`. The remote flow also converts GDSII to OASIS with `strm2oas`. The [mask comparator](../phys/masks.py) requires equal unique shapes even if the conversion removes identical repeated records. For the two original repository streams, the stricter comparison also checks multiplicity.

After a remote build, download `tt_submission` from the GDS run. Check `tt_submission/commit_id.json` and `tt_submission/pdk.json` inside the ZIP. Inspect the attached precheck results and compare the geometry and tap reports against the submitted files. The offline viewer artifact bundles the submitted layout and visual inspection files. The upstream Pages deployment is optional and requires a Pages-enabled repository and `TT_DEPLOY_PAGES=true`.

## Reviewing the IHP results

Run `python3 tools/ihp_evidence.py` from the root to recheck the [archived IHP artifacts](../reports/actions/ihp/). Each ZIP contains input hashes in `inputs.sha256`, the IHP revision, run logs and a results database. For LVS, use `zstd -d` on `lvs.lvsdb.zst` before opening it in KLayout. The extracted SPICE circuit is also included separately.

With the physical PDK and Icarus Verilog installed, `make replay-ihp` retrieves both extracted circuits, reads each subcircuit port order, generates the digital models and repeats the 17,488-cycle test, 64 acquisitions and 14 protocol interruptions for each. It compares outputs, readings and cell bindings with the published results. This target uses `build/extracted`. Run `make extracted`, `make interruptions` and `make sweep` separately in the same checkout to avoid concurrent writes.

Use `make restore study-pair` to regenerate the study GDSII, compare all 88 cells with OASIS, measure the vias and trace the taps. `make study` also repeats the fill generators and IHP checks. To repeat the density check on the study GDSII directly, run `bash phys/check.sh density study/omega_fill_study.gds build/verify/study_gds_density`.

## Models and simulation

```bash
python -m pip install -r config/analysis-requirements.txt
make restore
make replay
```

`replay` checks the hashes for 22 archived simulations, restores the samples and reruns the AIGER host on RTL and routed logic. It works without ngspice. To recompute from models, install ngspice 44.2 with OSDI and OpenVAF-R v24.0.2mob. Set `OPENVAF` to the compiler binary if necessary. Avoid loading the same models twice in the ngspice startup file.

```bash
bash tools/deps.sh --electrical
make electrical
make host
```

The flow reads the geometry, computes the electrostatic field, solves the distributed network, evaluates PSP103 transients and reconstructs the spatial response. Physical checks use the PDK revision selected by the precheck. Simulation uses a separately pinned electrical revision with three ITF corners and a diode model correction for ngspice convergence. The [waveform archive](../reports/electrical/waves) contains portable decks and samples. To repeat one case, run `python3 electrical/archive.py --restore` with the electrical environment active. In its folder under `build/replay` run `ngspice -b -n name.cir` using the actual deck name.

`make sequence`, part of `make electrical`, compares precharge and pulse operation with the measured route delays. The [26 decks and traces](../reports/electrical/sequence/) have individual hashes in [sequence.json](../reports/electrical/sequence.json). With Python 3.12 and NumPy 2.3.5, `make review-sequence` remeasures edge voltages and 20–80% transition times without ngspice or a PDK. The decks use `@PDK_ELECTRICAL@` and `@OSDI_DIR@` placeholders for local installation paths.

With the SPEF restored, `make coupled` derives the three direct couplings of row 475 from the preceding cases. The [eight runs](../reports/electrical/coupled/) and [measurements](../reports/electrical/coupled.json) are archived. This target also runs under `make electrical`. The `make review-sequence` target checks all 32 captures from this second series using the waveforms.

## Visualization

- Download [omega.html](../figures/omega.html) and open it in a browser. All data are embedded.
- `make plots` rebuilds the GDS views, GLB models and illustrated plates. It uses Blender 4.3.2, Noto Sans, DejaVu Sans Mono and the analysis packages.
- To test the viewer, install `playwright==1.62.0`, point `CHROMIUM` to a local Chromium executable and run `make viewer`. The test disables network access and exercises multiple locations, viewports and layers.

## Integrity and documentation

With Python 3.12, GNU Make and GNU coreutils, `make verify` checks the [file manifest](../SHA256SUMS), both layout hashes, connection inventory, archived GitHub prechecks and simulation records. Run the polygon audit separately with `make audit`. Preserve the previous report when preparing a new revision and regenerate data only after checking their provenance.

After setting up the electrical environment, `python3 tools/provenance.py > build/pdk.json` and `cmp reports/pdk.json build/pdk.json` check revisions, PSP103 sources and IHP libraries. Review the [layer policy](../reports/fill/layer_policy.json) with `python3 phys/layer_policy.py` using the pinned physical PDK and Tiny Tapeout tools.

Run `make interruptions` to test reset and disable at seven phases of the GDS-extracted controller. Use `make sweep` to repeat all 64 combinations on the extracted circuit. It writes `build/extracted/acquisition.json`. To regenerate the [PDF report](../output/pdf/OMEGA_ULTRA_INFINITY.pdf), run `make report` with the analysis packages and fonts listed above.
