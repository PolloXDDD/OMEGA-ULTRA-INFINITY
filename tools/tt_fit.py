#!/usr/bin/env python3
"""Run the actual SG13G2 shuttle placer on an otherwise empty allocation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

root=Path(os.environ['TT_INTEGRATION_DIR']).resolve()
def git(directory,*args):
    return subprocess.check_output(['git','-C',root/directory,*args],text=True).strip()

def reference(name,key):
    rev=git(name,'rev-parse','HEAD')
    assert rev==os.environ[key] and not git(name,'diff','--name-only','HEAD')
    cfg=yaml.safe_load((root/name/'config.yaml').read_text())
    build=yaml.safe_load((root/name/'.github/workflows/gds.yaml').read_text())
    assert cfg['pdk']==build['jobs']['gds']['env']['PDK']
    return {**{k:cfg[k] for k in ['id','pdk','end_date']},'revision':rev}

def check():
    sg=reference('tt26','TT_ASSEMBLY_REV')
    other=reference('tt27','TT_NEXT_REV')
    assert sg['pdk']=='ihp-sg13g2' and other['pdk']=='ihp-sg13cmos5l'
    muxrev=git('tt26','rev-parse','HEAD:tt-multiplexer')
    assert muxrev==git('mux26','rev-parse','HEAD')==os.environ['TT_MUX_REV']
    assert not git('mux26','diff','--name-only','HEAD')
    assert git('tt26','rev-parse','HEAD:IHP-Open-PDK')==os.environ['TT_FILL_PDK_REV']
    sys.path.insert(0,str(root/'mux26/py'))
    import tt
    assert Path(tt.__file__).is_relative_to(root/'mux26/py')
    project=yaml.safe_load(Path('info.yaml').read_text())['project']
    name=project['top_module']
    assert name.startswith('tt_um_') and project['analog_pins']==0
    results={}
    for w in [8,6]:
        data={'modules':[dict(name=name[6:],width=w,height=4)]}
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'modules.yaml'
            file.write_text(yaml.safe_dump(data))
            try:
                chip=tt.TinyTapeout('ihp-sg13g2.yaml',str(file))
            except RuntimeError as err:
                assert w==8 and str(err)==f"Module '{name[6:]}' has invalid width 8"
                results['8x4']=dict(accepted=False,reason=str(err))
                continue
            block,=[m for m in chip.die.get_sub_macros() if m.mod_name==name]
            assert w==6 and [block.elem.width,block.elem.height]==[1289280,710640]
            results['6x4']=dict(accepted=True,orient=block.orient,origin_nm=[block.pos.x,block.pos.y],
                size_nm=[block.elem.width,block.elem.height],slot=chip.placer.modules[0].as_dict())
    assert set(results)=={'8x4','6x4'}
    return dict(module=name,scope='Historical reference, empty placement test. No booking or capacity guarantee.',
        sg13g2=sg,other_process=other,placer_revision=muxrev,grid=[chip.cfg.tt.grid.x,chip.cfg.tt.grid.y],
        cases=results)

if __name__=='__main__':
    print(json.dumps(check(),indent=2))
