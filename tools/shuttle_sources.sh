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
  if [[ $(git -C "$target" config --bool core.sparseCheckout || true) == true ]]; then
    local pattern
    local -a missing=()
    for pattern in "$@"; do
      if ! git -C "$target" sparse-checkout list | grep -Fqx -- "$pattern"; then
        missing+=("$pattern")
      fi
    done
    if ((${#missing[@]})); then git -C "$target" sparse-checkout add "${missing[@]}"; fi
  fi
}

fetch_shuttle tinytapeout-ihp-26b tt26 "$TT_ASSEMBLY_REV" '/config.yaml' '/fill/' '/.github/workflows/gds.yaml'
fetch_shuttle tinytapeout-ihp-27a tt27 "$TT_NEXT_REV" '/config.yaml' '/.github/workflows/gds.yaml'
fetch_shuttle tt-multiplexer mux26 "$TT_MUX_REV" '/cfg/ihp-sg13g2.yaml' '/py/tt/' \
    '/pg/ihp-sg13g2/tt_pg_1v5_hp_4/xschem/tt_pg_1v5_hp_4.sch' \
    '/pg/ihp-sg13g2/tt_pg_1v5_hp_4/lef/tt_pg_1v5_hp_4.lef' '/ol2/tt_top/odb_route.py' '/ol2/tt_top/build.py'
if [[ ${1:-} == --fill ]]; then
  fetch_shuttle IHP-Open-PDK pdk26 "$TT_FILL_PDK_REV" '/ihp-sg13g2/libs.tech/klayout/tech/macros/' '/ihp-sg13g2/libs.tech/klayout/tech/scripts/' \
      '/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_tech.lef'
fi
if [[ ${1:-} == --context ]]; then
  fetch_shuttle tinytapeout-ihp-26b-foundry-submission reference "$TT_CONTEXT_REV" '/release/v.1.0.0/gds/TT2609.oas'
fi
