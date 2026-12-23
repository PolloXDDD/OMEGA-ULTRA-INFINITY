#!/usr/bin/env python3
"""Rebuild the direct capacitive neighborhood of sense_n[475] from the routed SPEF.

Drive every nonzero coupling partner of this line with its actual cell. Other
couplings terminate at AC ground. Relative FF clock arrivals use OpenSTA.
This is a local experiment with the same mesh and command timing as sequence.py.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import io
import json
import os
from pathlib import Path
import re
import subprocess

import numpy as np
from sequence import DATA, sha, measure

ROWS = (474,475,478,483)
TARGET = 'sense_n[475]'
DIR = DATA/'coupled'
WORK = Path('build/coupled')
REPORT = DATA/'coupled.json'

def table(file):
    with file.open() as src:
        return list(csv.DictReader(src))

def extract(path):
    text=path.read_text()
    assert '*C_UNIT 1 PF' in text and '*R_UNIT 1 OHM' in text
    head,*chunks=text.split('\n*D_NET ')
    names={k:v.replace('\\','') for k,v in re.findall(r'(?m)^(\*\d+) (\S+)$',head)}
    lookup={v:k for k,v in names.items()}
    # Buffer output on row 474 is included all the way to its sampling FF.
    picked=[f'sense_n[{r}]' for r in ROWS]+['net2865','sense_ff[478]']
    nets={names[ch.split()[0]]:ch for ch in chunks if names[ch.split()[0]] in picked}
    assert len(nets)==len(picked)
    taps=table(Path('reports/taps.csv'))
    loads=table(DATA/'loads.csv')
    ports={f'sense_n[{r}]':f'y{r}' for r in ROWS}
    dev=[]
    for r in ROWS:
        ff=lookup[taps[r]['ff']]
        seg=nets[f'sense_n[{r}]']
        if r==474:
            buf=lookup['wire2865']
            assert f'*I {buf}:A I *D sg13g2_buf_2' in seg
            ports[buf+':A']='b474'
            ports[buf+':X']='bout'
            dev.append('Xbuf bout b474 vdd 0 sg13g2_buf_2')
            seg=nets['net2865']
            assert f'*I {buf}:X O *D sg13g2_buf_2' in seg
        kind=re.search(r'\*I '+re.escape(ff)+r':D I \*D (sg13g2_dfrbpq_\d+)',seg)[1]
        ports[ff+':D']=f'd{r}'
        dev.append(f'Xff{r} q{r} clk{r} d{r} vdd vdd 0 {kind}')
        en=f'en{r}' if r//48==9 else '0'
        dev.append(f'Xread{r} y{r} mesh {en} vdd 0 sg13g2_nand2_1')
        dev.append(f"Cext{r} y{r} 0 {loads[r]['extension_est_fF']}f")
        if r!=478:
            dev.append(f'Cout{r} q{r} 0 20f')
        else:
            seg=nets['sense_ff[478]']
            assert f'*I {ff}:Q O *D {kind}' in seg
            ports[ff+':Q']='q478'
            end=re.search(r'\*I (\*\d+:A) I \*D sg13g2_xnor2_1',seg)[1]
            ports[end]='load478'
            dev.extend(['Xload logic478 load478 0 vdd 0 sg13g2_xnor2_1','Clogic logic478 0 20f'])
    local={}
    labels={}
    resistors=[]
    caps=[]
    totals={}
    for n,net in enumerate(picked):
        first,tail=nets[net].split('\n*CAP\n')
        cc,rr=tail.split('\n*RES\n')
        for k,line in enumerate(rr.split('*END')[0].strip().splitlines()):
            _,a,b,value=line.split()
            for pin in (a,b):
                assert local.setdefault(pin,net)==net
                labels.setdefault(pin,ports.get(pin,f'p{len(labels)}'))
            resistors.append(f'R{n}_{k} {labels[a]} {labels[b]} {max(float(value),.0001)}')
        total=0
        for line in cc.splitlines():
            _,*nodes,val=line.split()
            if float(val)>0:
                total+=float(val)
                caps.append((net,tuple(sorted(nodes)),val))
        assert abs(total-float(first.split()[1]))<1e-6
        totals[net]=total*1000
    assert set(ports)<=set(labels)
    seen={}
    parts=[]
    pairs=[]
    for owner,nodes,val in caps:
        ends=[local.get(x) for x in nodes]
        assert owner in ends
        if owner==TARGET:
            assert all(ends),nodes
        if nodes in seen:
            assert len(nodes)==2 and all(ends) and seen[nodes]==(val,1)
            seen[nodes]=(val,2)
            continue
        seen[nodes]=(val,1)
        a,b=([labels.get(x,'0') for x in nodes]+['0'])[:2]
        if len(ends)==2 and all(ends):
            pairs.append(dict(nets=sorted(ends),terminals=list(nodes),fF=float(val)*1000))
        parts.append(f'Crc{len(parts)} {a} {b} {val}p')
    assert len(pairs)==3 and all(TARGET in p['nets'] and seen[tuple(p['terminals'])][1]==2 for p in pairs)
    return '\n'.join(dev+resistors+parts),dict(couplings=pairs,wire_fF=totals,resistors=len(resistors),capacitors=len(parts))

def deck(name,case,rc):
    from transient import rx
    baseline=DATA/'sequence'/(name+'.cir.in')
    original=baseline.read_text()
    assert sha(original.encode())==case['deck_sha256']
    header=original.split('Xen ena ')[0].split('\n',1)[1]
    header=header.replace('Vclk clk ','Vclk475 clk475 ')
    body=['* OMEGA neighborhood of row 475',header,rc]
    v=case['VDD']
    timing=table(Path('reports/timing')/(case['process']+'_boundary.csv'))
    for r in ROWS:
        delta=float(timing[r]['sample_clk_ns'])-float(timing[475]['sample_clk_ns'])
        if r!=475:
            body.append(f'Vclk{r} clk{r} 0 pulse(0 {v} {19.875+delta:.6f}n .25n .25n 499.75n 1000n)')
    # Three distinct select buffers (r mod 6). The other three drive 24 peers.
    selected=[r for r in ROWS if r//48==9]
    assert len({r%6 for r in selected})==len(selected)==3
    body.extend([rx(7),rx(24),rx(951)])
    for r in selected:
        body.extend([f'Xsel{r} en{r} ben vdd 0 sg13g2_buf_2',f'Csel{r} en{r} 0 4f',
                     f'Xpeers{r} peers{r} mesh en{r} vdd 0 rx7',f'Cpeers{r} peers{r} 0 252f'])
    body.extend(['Xothers other ben vdd 0 sg13g2_buf_2 m=3','Cother other 0 12f',
                 'Xadj adj mesh other vdd 0 rx24','Cadj adj 0 864f',
                 'Xdisabled off mesh 0 vdd 0 rx951','Coff off 0 34236f'])
    # Each selected branch has 1+7, other branches have 24, and 951+1 are disabled.
    assert 3*8+24+951+1==1000
    tail='.options '+original.split('.options ')[1].split('wrdata ')[0]
    body.append(tail.replace('0 0.5n\n','0 0.25n\n').replace('reltol=0.001','reltol=0.0005'))
    body.extend([f'wrdata {name}.dat v(clk475) v(input) v(ben) v(en475) v(mesh) v(y475) v(d475) v(q475) i(Vdd) '
                 'v(d474) v(q474) v(d478) v(q478) v(d483) v(q483) v(load478)','quit','.endc','.end'])
    return '\n'.join(body)+'\n'

def inspect(raw,case):
    row=measure(raw[:,[0,1,2,3,4,5,6,7,7,8,9]],case['VDD'],case['mode']=='pulse',case['level'],case['limit_ns'])
    t=raw[:,0]*1e9
    v=case['VDD']
    values={}
    for r,col in [(474,10),(475,7),(478,12),(483,14)]:
        d,q=raw[:,col:col+2].T
        before=float(np.interp(3019.95,t,d))
        after=float(np.interp(3110,t,q))
        want=1 if r==483 else 1-case['level']
        assert abs(after/v-want)<.1 and abs(before/v-want)<.1,(r,after,before)
        values[str(r)]=dict(D_before_V=before,Q_after_V=after,expected_Q=want)
    released=np.flatnonzero((t>3020)&(np.abs(raw[:,7]/v-row['expected_Q'])>.1))
    return dict(run=case['run'],VDD=v,process=case['process'],mode=case['mode'],level=case['level'],
                D_ns_20_80=row['D']['slew_ns'],over_limit=row['D']['exceeds_limit'],limit_ns=case['limit_ns'],
                captures=values,first_D475_exit_ns_after_clock=float(t[released[0]]-3020) if len(released) else None,
                min_inactive_D483_V=float(raw[t>20,14].min()),samples=len(raw))

def run(case,rc):
    from transient import P,OSDI
    name=case['run']
    portable=deck(name,case,rc)
    text=portable.replace('@PDK_ELECTRICAL@',str(P)).replace('@OSDI_DIR@',str(OSDI))
    (WORK/(name+'.cir')).write_text(text)
    dest=WORK/(name+'.dat')
    dest.unlink(missing_ok=True)
    log=WORK/(name+'.log')
    with log.open('w') as f:
        subprocess.run(['ngspice','-n','-b',name+'.cir'],cwd=WORK,stdout=f,stderr=subprocess.STDOUT,
                       check=True,timeout=1500,env={**os.environ,'OMP_NUM_THREADS':'1'})
    assert not re.search('(?i)fatal|error|unknown model|timestep too small|simulation interrupted',log.read_text())
    binary=dest.read_bytes()
    result=inspect(np.loadtxt(io.BytesIO(binary),skiprows=1),case)
    (DIR/(name+'.cir.in')).write_text(portable)
    (DIR/(name+'.dat.gz')).write_bytes(gzip.compress(binary,compresslevel=7,mtime=0))
    print(name,result['D_ns_20_80'],result['min_inactive_D483_V'],flush=True)
    return dict(**result,deck_sha256=sha(portable.encode()),trace_sha256=sha(binary))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review',action='store_true')
    args=parser.parse_args()
    ref=json.loads((DATA/'sequence.json').read_text())
    selected=[c for c in ref['experiments'] if c['scenario'] in ('ss_long','tt_both')]
    assert len(selected)==8
    if args.review:
        data=json.loads(REPORT.read_text())
        for case,row in zip(selected,data['experiments'],strict=True):
            base=DIR/case['run']
            raw=gzip.decompress(base.with_suffix('.dat.gz').read_bytes())
            check=inspect(np.loadtxt(io.BytesIO(raw),skiprows=1),case)
            assert row==dict(**check,deck_sha256=sha(base.with_suffix('.cir.in').read_bytes()),trace_sha256=sha(raw))
        print('PASS 32 receiver captures and 8 coupled transients from archived traces.')
        return
    for path in (DIR,WORK):
        path.mkdir(parents=True,exist_ok=True)
    path=Path('build/route.spef')
    assert sha(path.read_bytes())==ref['spef_sha256']
    rc,summary=extract(path)
    print(summary,flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs=list(pool.map(lambda x:run(x,rc),selected))
    REPORT.write_text(json.dumps(dict(layout_sha256=ref['layout_sha256'],spef_sha256=ref['spef_sha256'],
            scope='Only three capacitive neighbors of sense_n[475] explicit. Other coupling to ground. Common-mode grid. Local time shifts from STA. No silicon measurement.',
            neighborhood=summary,experiments=runs),indent=2)+'\n')

if __name__=='__main__':
    main()
