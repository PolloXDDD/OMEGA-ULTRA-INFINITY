#!/usr/bin/env python3
"""Compare the two public SG13G2 checkouts used for layout and electrical work."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

def version(repo, key):
    head = subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    if head != os.environ[key]:
        raise ValueError(f'{repo}: {head} differs from {key}')
    return head

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def evidence():
    pdk = Path(os.environ['PDK_ROOT'])/'ihp-sg13g2'
    models = Path(os.environ['PDK_ELECTRICAL'])
    tt = Path(os.environ['TT_TOOLS'])
    layout_rev = version(pdk.parent, 'IHP_LAYOUT_REV')
    model_rev = version(models.parent, 'IHP_MODELS_REV')
    support_rev = version(tt, 'TT_SUPPORT_REV')
    common = [f'libs.ref/sg13g2_stdcell/{ext}/sg13g2_stdcell.{ext}' for ext in ('spice','gds','cdl')]
    psp = 'libs.tech/verilog-a/psp103'
    common += sorted(str(f.relative_to(pdk)) for f in (pdk/psp).iterdir() if f.is_file())
    for name in common:
        if sha(pdk/name) != sha(models/name):
            raise ValueError('PDK sources differ: '+name)
    deck = 'libs.tech/klayout/tech/'
    rules = [deck+'drc/'+name for name in ('ihp-sg13g2.drc','rule_decks/density.drc',
            'rule_decks/sg13g2_maximal.drc','rule_decks/antenna.drc','rule_decks/sg13g2_tech_default.json')]
    rules.append(deck+'lvs/sg13g2.lvs')
    rules.append('libs.tech/klayout/python/sg13g2_pycell_lib/sg13g2_tech_mod.json')
    rules += [deck+'macros/sg13g2_filler_'+n+'.lym' for n in ('ActGatP','Metal','TopMetal')]
    model_files = ['libs.tech/ngspice/models/'+name for name in ('diodes.lib','cornerDIO.lib','cornerMOSlv.lib')]
    model_files += ['libs.tech/parasitics/itf/sg13g2_'+n+'.itf' for n in ('min','typ','max')]
    template='tech/ihp-sg13g2/def/tt_block_8x4_pgvdd.def'
    return dict(technology='ihp-sg13g2', layout_rev=layout_rev, model_rev=model_rev,
                tt_support_rev=support_rev, template={template:sha(tt/template)},
                identical_in_both={k:sha(pdk/k) for k in common},
                deck_entry_points_and_fill_macros={k:sha(pdk/k) for k in rules},
                electrical_inputs={k:sha(models/k) for k in model_files},
                layout_revision_inputs={k:sha(pdk/k) if (pdk/k).is_file() else None for k in model_files})

if __name__=='__main__':
    print(json.dumps(evidence(),indent=2))
