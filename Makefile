SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
TOP := tt_um_polloxddd_omega
GDS := gds/$(TOP).gds
OAS := oasis/$(TOP).oas
CDL := netlist/$(TOP).cdl
.DEFAULT_GOAL := help
.PHONY: stage6x4
stage6x4:
	python3 tools/release6x4.py stage
.PHONY: help test bounds tables study-pair replay-ihp interruptions sweep restore synth pnr assemble physical rebuild audit cones sta frontend drc density antenna maximal lvs precheck electrical host plots geometry study extracted replay verify viewer report antenna-source sequence coupled review-sequence
help:
	@echo "make verify | test | bounds | tables | sweep | rebuild | audit | restore | cones | electrical | replay | extracted | precheck"
	@echo "Active: make stage6x4 verify audit. Official route workflow rebuilds the 6x4 signal route; use documented power ECO. Other legacy targets are for the frozen prior revision."
test:
	bash sim/run.sh rtl
bounds:
	python3 sim/bounds.py
	cmp reports/logic/bounds.json build/bounds/bounds.json
tables:
	python3 sim/tables.py
	cmp reports/logic/tables.json build/tables/tables.json
replay-ihp:
	python3 tools/ihp_evidence.py --replay
restore:
	mkdir -p build
	for f in core.v route.v route.def route.spef route.odb; do gzip -dc checkpoints/$$f.gz >build/$$f; done
synth:
	mkdir -p build
	yosys -c phys/synth.tcl >build/synth.log
	python3 phys/protect.py
	bash sim/run.sh synth
pnr:
	python3 phys/floorplan.py
	THREADS=2 bash phys/run_pnr.sh place cts
	THREADS=4 bash phys/run_pnr.sh route extract
	grep 'Number of violations =' build/route.log | tail -1 | grep -F 'violations = 0.'
	test ! -s build/drt.rpt
assemble:
	python3 phys/assemble.py
	python3 phys/netlist.py build/route.def $(CDL)
physical:
	$(MAKE) synth
	$(MAKE) pnr
	$(MAKE) assemble
	$(MAKE) sta
	$(MAKE) cones
	bash sim/run.sh route
rebuild:
	bash phys/rebuild.sh
audit:
	bash tools/audit_release6x4.sh
cones:
	bash phys/cones.sh
sta:
	bash phys/sta.sh
	for c in tt ff ss; do CORNER=$$c openroad -no_init -exit -threads 1 phys/boundary.tcl >build/arrival_$$c.log 2>&1; done
	python3 phys/boundary.py
extracted:
	bash sim/extracted.sh
antenna-source:
	gzip -dc reports/implementation/openroad_antennas.rpt.gz >build/antennas.rpt
	python3 phys/antenna_review.py $(GDS) build/route.def build/antennas.rpt reports/physical
geometry:
	python3 phys/metrology.py $(GDS) $(OAS)
	python3 phys/compare.py $(GDS) $(OAS) reports/streams.json
	python3 phys/trace.py $(GDS) reports
	python3 phys/trace.py $(OAS) reports/oasis
	cmp reports/taps.csv reports/oasis/taps.csv
	python3 phys/controls.py $(GDS) reports/negative_controls.json
frontend:
	python3 phys/frontend.py
	python3 phys/netlist.py
	python3 phys/trace.py build/frontend.gds build/fetrace --standalone
	bash phys/check.sh drc build/frontend.gds build/fe
	bash phys/check.sh lvs build/frontend.gds build/fe_lvs build/frontend.cdl
drc density antenna maximal:
	bash phys/check.sh $@ $(GDS) build/verify/$@
lvs:
	bash phys/check.sh lvs $(GDS) build/verify/lvs $(CDL)
precheck:
	bash phys/precheck.sh
sequence:
	python3 electrical/sequence.py
coupled:
	python3 electrical/coupled.py
review-sequence:
	python3 electrical/sequence.py --review
	python3 electrical/coupled.py --review
electrical:
	mkdir -p reports/electrical
	python3 electrical/loads.py build/route.spef reports/electrical
	python3 electrical/field.py reports/geometry.json --output reports/electrical/field.json
	python3 electrical/modal.py reports/geometry.json reports/electrical/field.json reports/electrical
	for item in typical:25 heavy:150; do kind=$${item%:*}; load=$${item#*:}; \
	    python3 electrical/transient.py reports/electrical/modal.json build/transient_$$kind --out-ff $$load; \
	    cp build/transient_$$kind/transient.json reports/electrical/$$kind.json; done
	python3 electrical/path.py
	python3 electrical/archive.py
	python3 electrical/spatial.py
	$(MAKE) sequence
	$(MAKE) coupled
replay:
	python3 electrical/archive.py --restore
	bash sim/host.sh rtl build/replay/transient_heavy
	bash sim/host.sh route build/replay/transient_heavy
host:
	bash sim/host.sh rtl
	bash sim/host.sh route
viewer:
	python3 visual/viewer.py
	python3 sim/viewer_test.py
plots:
	python3 visual/geometry.py $(GDS)
	python3 visual/glb.py $(GDS)
	env -u LD_LIBRARY_PATH blender -b --factory-startup -noaudio -t 2 --python-exit-code 1 -P visual/render.py
	python3 visual/viewer.py
	python3 visual/atlas.py
	python3 visual/sequence.py
study-pair:
	python3 phys/study_export.py
	python3 phys/metrology.py study/omega_fill_study.gds --output reports/fill/geometry_gds.json
	for ext in gds oas; do python3 phys/trace.py study/omega_fill_study.$$ext reports/fill/$$ext; cmp reports/taps.csv reports/fill/$$ext/taps.csv; done
study:
	mkdir -p study build/verify
	bash phys/study.sh $(GDS) study/omega_fill_study.oas
	$(MAKE) study-pair
	python3 phys/metrology.py study/omega_fill_study.oas --output build/verify/filled.json
	python3 phys/masks.py $(GDS) study/omega_fill_study.oas build/verify/fill_masks.json --fill
	python3 phys/layer_policy.py >build/verify/layer_policy.json
	bash phys/check.sh lvs study/omega_fill_study.oas build/verify/fill_lvs $(CDL)
	for kind in density drc maximal; do bash phys/check.sh $$kind study/omega_fill_study.oas build/verify/fill_$$kind; done

interruptions: extracted
	python3 sim/interruptions.py
	cmp build/extracted/interruptions.json reports/logic/interruptions.json

sweep: extracted
	python3 sim/acquire_test.py
	cmp build/extracted/acquisition.json reports/logic/acquisition.json

verify:
	python3 tools/release6x4.py verify
	sha256sum --quiet -c SHA256SUMS

report:
	python3 visual/report.py
