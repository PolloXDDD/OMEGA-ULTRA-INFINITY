#!/usr/bin/env bash
# Fetch only the public source files needed for the reference shuttle checks.
set -euo pipefail
source config/integration.env

fetch_shuttle() {
  local repo=$1 target=$TT_INTEGRATION_DIR/$2 rev=$3
  shift 3
  if [[ ! -e $target ]]; then
    git init -q "$target"
    git -C "$target" remote add origin "https://github.com/TinyTapeout/$repo.git"
    git -C "$target" fetch --depth=1 --filter=blob:none origin "$rev"
    git -C "$target" sparse-checkout set --no-cone "$@"
    git -C "$target" checkout -q --detach FETCH_HEAD
  fi
  test "$(git -C "$target" rev-parse HEAD)" = "$rev"
  git -C "$target" diff --quiet HEAD
}

fetch_shuttle tinytapeout-ihp-26b tt26 "$TT_ASSEMBLY_REV" '/config.yaml' '/fill/' '/.github/workflows/gds.yaml'
fetch_shuttle tinytapeout-ihp-27a tt27 "$TT_NEXT_REV" '/config.yaml' '/.github/workflows/gds.yaml'
fetch_shuttle tt-multiplexer mux26 "$TT_MUX_REV" '/cfg/ihp-sg13g2.yaml' '/py/tt/'
if [[ ${1:-} == --fill ]]; then
  fetch_shuttle IHP-Open-PDK pdk26 "$TT_FILL_PDK_REV" '/ihp-sg13g2/libs.tech/klayout/tech/macros/' '/ihp-sg13g2/libs.tech/klayout/tech/scripts/'
fi
