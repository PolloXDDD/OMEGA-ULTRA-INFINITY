#!/usr/bin/env python3
"""Check downloaded workflow artifacts against the exact files published with this design."""
import argparse,gzip,hashlib,json
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('synth',type=Path,help='unpacked omega-sg13g2-synthesis')
    parser.add_argument('tt',type=Path,help='unpacked tt_submission artifact root')
    parser.add_argument('--output',type=Path,default=Path('build/remote/comparison.json'))
    a=parser.parse_args()
    top='tt_um_polloxddd_omega'
    root=a.tt/'tt_submission'
    ref=json.loads((root/'commit_id.json').read_text())
    rows=[]
    def match(local,remote):
        data=local.read_bytes()
        if local.suffix=='.gz':data=gzip.decompress(data)
        actual=remote.read_bytes()
        assert actual==data, 'artifact mismatch '+str(remote)
        rows.append(dict(local=str(local),artifact_file=remote.name,bytes=len(data),sha256=sha(data)))
    match(Path('checkpoints/core.v.gz'),a.synth/'core.v')
    for name in ('cones','full','quick'):
        match(Path('reports/logic')/(name+'.json'),a.synth/(name+'.json'))
    tests={}
    for name in ('rtl','mapped','routed'):
        lines=(a.synth/(name+'.log')).read_text().splitlines()
        tests[name]=next(line for line in lines if line.startswith('PASS packets='))
    for ext in ('gds','lef'):
        match(Path(ext)/(top+'.'+ext),root/(top+'.'+ext))
    match(Path('src/project.v'),root/(top+'.v'))
    match(Path('info.yaml'),a.tt/'info.yaml')
    # The Tiny Tapeout action converts GDS to a newly compressed OAS independently.
    # Use phys/metrology.py, phys/masks.py and phys/trace.py for that file.
    oas=root/(top+'.oas')
    result=dict(source=ref,processor_run=a.synth.name,tests=tests,identical_files=rows,
                tt_oasis_sha256=sha(oas.read_bytes()))
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print('Verified',len(rows),'identical files. Remote pin tests',tests)
if __name__=='__main__':main()
