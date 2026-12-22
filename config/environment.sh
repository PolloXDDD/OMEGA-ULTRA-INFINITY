#!/usr/bin/env bash
# Source from the repository root. Clones live outside the tracked project by default.
source config/versions.env
export OMEGA_DEPS=${OMEGA_DEPS:-"$PWD/../omega-deps"}
export PDK_ROOT=${PDK_ROOT:-"$OMEGA_DEPS/pdk"}
export PDK_ELECTRICAL=${PDK_ELECTRICAL:-"$OMEGA_DEPS/models/ihp-sg13g2"}
export TT_TOOLS=${TT_TOOLS:-"$OMEGA_DEPS/tt-support-tools"}
export OSDI_DIR=${OSDI_DIR:-"$OMEGA_DEPS/osdi"}
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
