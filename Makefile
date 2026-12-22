SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
TOP := tt_um_polloxddd_omega
GDS := gds/$(TOP).gds
OAS := oasis/$(TOP).oas
CDL := netlist/$(TOP).cdl
.DEFAULT_GOAL := help
.PHONY: help test restore synth pnr assemble physical rebuild audit cones sta frontend drc density antenna maximal lvs precheck electrical host plots geometry study
help:
	@echo "make test | rebuild | audit | restore | cones | electrical | host | precheck"
	@echo "Fresh physical build: make physical. Separate checks: drc maximal antenna lvs density study"
test:
	bash sim/run.sh rtl
restore:
	mkdir -p build
	for f in core.v route.v route.def route.spef; do gzip -dc checkpoints/$$f.gz >build/$$f; done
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
	bash phys/audit.sh
cones:
	bash phys/cones.sh
sta:
	bash phys/sta.sh
	for c in tt ff ss; do CORNER=$$c openroad -no_init -exit -threads 1 phys/boundary.tcl >build/arrival_$$c.log 2>&1; done
	python3 phys/boundary.py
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
host:
	bash sim/host.sh rtl
	bash sim/host.sh route
plots:
	python3 visual/geometry.py $(GDS)
	python3 visual/glb.py $(GDS)
	env -u LD_LIBRARY_PATH blender -b --factory-startup -noaudio -t 2 --python-exit-code 1 -P visual/render.py
	python3 visual/atlas.py
study:
	mkdir -p study
	bash phys/study.sh $(GDS) study/omega_fill_study.oas
	python3 phys/metrology.py study/omega_fill_study.oas --output build/verify/filled.json
	for kind in density drc maximal; do bash phys/check.sh $$kind study/omega_fill_study.oas build/verify/fill_$$kind; done
