#!/usr/bin/env bash
# Fetch the public technology sources without modifying any pre-existing checkout.
set -euo pipefail
source config/environment.sh
get_revision() {
  local url=$1 path=$2 rev=$3
  if ! test -e "$path"; then
    git init -q "$path"
    git -C "$path" remote add origin "$url"
    git -C "$path" fetch --depth 1 origin "$rev"
    git -C "$path" checkout --detach FETCH_HEAD
  fi
  if [[ "$(git -C "$path" rev-parse HEAD)" != "$rev" ]]; then
    echo "Check the revision in $path. Expected $rev." >&2
    exit 1
  fi
}
get_revision https://github.com/IHP-GmbH/IHP-Open-PDK.git "$PDK_ROOT" "$IHP_LAYOUT_REV"
get_revision https://github.com/TinyTapeout/tt-support-tools.git "$TT_TOOLS" "$TT_SUPPORT_REV"
if [[ ${1:-} == --electrical ]]; then
  get_revision https://github.com/IHP-GmbH/IHP-Open-PDK.git "$(dirname "$PDK_ELECTRICAL")" "$IHP_MODELS_REV"
  mkdir -p "$OSDI_DIR"
  for model in psp103 psp103_nqs; do
    "${OPENVAF:-openvaf-r}" -D__NGSPICE__ -o "$OSDI_DIR/$model.osdi" "$PDK_ELECTRICAL/libs.tech/verilog-a/psp103/$model.va"
  done
fi
