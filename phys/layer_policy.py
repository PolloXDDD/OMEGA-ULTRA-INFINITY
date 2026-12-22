#!/usr/bin/env python3
"""Compare the two geometry sets against the SG13G2 layer list used by TT."""
import hashlib
import json
import os
from pathlib import Path
import sys

import gdstk

pre = Path(os.environ['TT_TOOLS'])/'precheck'
sys.path.insert(0, str(pre))
from tech_data import valid_layers, lyp_filename
from klayout_tools import parse_lyp_layers
tech='ihp-sg13g2'
lyp=Path(os.environ['PDK_ROOT'])/tech/'libs.tech/klayout/tech'/lyp_filename[tech]
definitions=parse_lyp_layers(str(lyp),False)
legal = set()
for layer in valid_layers[tech]:
    if type(layer) is str:
        ref=definitions[layer]
        legal.add((ref.layer,ref.data_type))
    else:
        legal.add(layer)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def measured(path, read):
    lib=read(str(path))
    used=lib.layers_and_datatypes() | lib.layers_and_texttypes()
    return dict(path=str(path),sha256=sha(path), layer_pairs_used=len(used),
                disallowed=sorted(f"{lay}/{dt}" for lay,dt in used-legal))

main=measured(Path('gds/tt_um_polloxddd_omega.gds'),gdstk.read_gds)
study=measured(Path('study/omega_fill_study.oas'),gdstk.read_oas)
assert not main['disallowed']
assert study['disallowed']==sorted(json.loads(Path('reports/fill/masks.json').read_text())['additional_fill_masks'])
print(json.dumps(dict(tech=tech,tech_data_sha256=sha(pre/'tech_data.py'),lyp_sha256=sha(lyp),
                      allowed_pairs=len(legal),macro=main,study=study),indent=2))
