#!/usr/bin/env python3
"""Bind the custom transistor geometry from strict LVS to the IHP PSP models.

Normalize each symmetric channel onto its schematic drain and source. KLayout's
MOS device data associates AS/PS with terminal S (the first extracted terminal)
and AD/PD with terminal D. Reject renamed devices or dimension changes unless
all gates, bodies and both channel endpoints match the independent schematic.
"""
import argparse
from decimal import Decimal
from functools import lru_cache
import hashlib
import itertools
import json
import os
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SCHEMATIC=ROOT/'phys/analog.cdl'
CELLS=Path(os.getenv('OMEGA_MODELS','reports/electrical/cells.json'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def number(s):
    scale={'n':1,'u':1000,'p':'0.001','f':'0.000001'}
    return int(Decimal(s[:-1])*Decimal(scale[s[-1]]))

def read(path,name):
    t=path.read_text().replace('\n+ ',' ')
    head,body=re.search(r'(?ms)^\.SUBCKT '+name+r' ([^\n]+)\n(.*?)^\.ENDS',t).groups()
    parts={}
    for ln in body.splitlines():
        if not ln.strip() or ln.startswith('*'): continue
        label,a,g,b,sub,model,*opts=ln.split()
        assert label.startswith('M') and model in ('sg13_lv_nmos','sg13_lv_pmos')
        data=dict(v.split('=') for v in ' '.join(opts).lower().split())
        key=model,number(data['w']),number(data['l'])
        assert key not in parts and min(key[1:])>0
        parts[key]=(label,[a,g,b,sub],data)
    ports=head.split()
    nets={p for _,pins,_ in parts.values() for p in pins}
    assert set(ports)<=nets
    return parts,sorted(nets-set(ports)),sorted(ports)

def normalize(path,name):
    intended,internal,ports=read(SCHEMATIC,name)
    extracted,nodes,pads=read(path,name)
    assert intended.keys()==extracted.keys() and ports==pads and len(internal)==len(nodes)
    assert len(intended)=={'OMEGA_TX':4,'OMEGA_RX':8}[name]
    candidates=[]
    for perm in itertools.permutations(internal):
        aliases=dict(zip(nodes,perm))
        normalized=[]
        for key,(ident,sch,props) in intended.items():
            _,pins,geom=extracted[key]
            s,g,d,b=[aliases.get(x,x) for x in pins]
            if [d,g,s,b]==sch:
                rev=False
            elif [s,g,d,b]==sch:
                rev=True
            else:break
            assert int(props['m'])==1
            ng=int(props['ng'])
            assert key[1]%ng==0
            record=dict(name=ident,terminals_DGSB=sch,device=key[0],w_nm=key[1],l_nm=key[2],ng=ng)
            for tag in ('ad','as','pd','ps'):
                field=tag if not rev else tag[0]+('s' if tag.endswith('d') else 'd')
                record[tag]=geom[field]
                assert re.fullmatch(r'[0-9.]+[pufn]',record[tag]),record
            normalized.append(record)
        else:candidates.append(normalized)
    assert len(candidates)==1,(name,'inconsistent device map')
    return candidates[0]

def extract(path):
    data={cell:normalize(path,cell) for cell in ('OMEGA_RX','OMEGA_TX')}
    data.update(extracted_sha256=sha(path),schematic_sha256=sha(SCHEMATIC),
        local_wire_fF=dict(pre=5.0,det=1.0,gain=1.0),
        method='Geometry and junctions from KLayout LVS. Internal metal capacitances are estimates. PSP uses total W and explicit ng per device.')
    CELLS.parent.mkdir(exist_ok=True,parents=True)
    CELLS.write_text(json.dumps(data,indent=2)+'\n')
    print('Matched both custom schematics, 8 RX and 4 TX merged MOS devices.')

@lru_cache(maxsize=1)
def models():
    data=json.loads(CELLS.read_text())
    assert data['schematic_sha256']==sha(SCHEMATIC)
    return data

def cell(name,n,header,internal):
    assert int(n)==n and n>0
    data=models()
    lines=['.subckt '+header]
    for m in data[name]:
        lines.append(' '.join(['X'+m['name'],*m['terminals_DGSB'],m['device'],
            'w=%dn'%m['w_nm'],'l=%dn'%m['l_nm'],'ng=%d'%m['ng'],
            *[key+'='+m[key] for key in ('ad','as','pd','ps')],f'm={n}']))
    for node in internal:
        lines.append(f'C{node} {node} VSS {data["local_wire_fF"][node]*n:g}f')
    return '\n'.join(lines+['.ends'])

def source():
    return cell('OMEGA_TX',1,'OMEGA_TX X A VDD VSS',['pre'])

def rx(n):
    return cell('OMEGA_RX',n,f'rx{n} Y A B VDD VSS',['det','gain'])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('netlist',nargs='?',type=Path,default=Path('reports/physical/lvs.extracted.cir'))
    extract(ap.parse_args().netlist)
