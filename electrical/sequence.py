#!/usr/bin/env python3
"""Compare DRIVE before SAMPLE with the pulsed mode, through extracted RC to Q.

The two commands are separated by a clock. The initial baseline is opposite
to the requested level for the static test. All other banks are disabled while
DRIVE settles. Pulse mode changes the grid only with this bank selected.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess

import numpy as np

WORK=Path('build/sequence')
DATA=Path('reports/electrical')
DEST=DATA/'sequence'
CONFIG=[('tt_open',1,475,1,0.45),('tt_both',3,475,1,0.45),
        ('ff_short',0,534,1,0.0),('ss_long',4,475,1,0.15),
        ('ss_coupled',4,475,2,0.15),('ss_buffer',4,326,1,0.15)]
LIBS={'tt':'typ_1p20V_25C','ff':'fast_1p32V_m40C','ss':'slow_1p08V_125C'}

def sha(b):
    return hashlib.sha256(b).hexdigest()
def limits():
    libdir=Path(os.environ['PDK_ROOT'])/'ihp-sg13g2/libs.ref/sg13g2_stdcell/lib'
    ret={}
    pins={('sg13g2_nand2_1','A')}
    with (DATA/'loads.csv').open() as f:
        pins.update(tuple(row['first_load'].split('/')) for row in csv.DictReader(f))
    for code,name in LIBS.items():
        lib=libdir/('sg13g2_stdcell_'+name+'.lib')
        source=lib.read_text()
        assert 'time_unit : "1ns";' in source
        for edge in ('fall','rise'):
            assert f'slew_lower_threshold_pct_{edge} : 20;' in source
            assert f'slew_upper_threshold_pct_{edge} : 80;' in source
        thresholds={}
        for cell,pin in sorted(pins):
            text=source.split(f'  cell ({cell})')[1].split('  cell (')[0]
            arc=text.split(f'    pin ({pin})')[1].split('    pin (')[0]
            thresholds[cell+'/'+pin]=float(re.search(r'max_transition : ([0-9.]+);', arc)[1])
        ret[code]=dict(liberty=lib.name,sha256=sha(lib.read_bytes()),max_transition_ns=thresholds)
    return ret

def pwl(low,high,start,stop=None):
    v=f'PWL(0 {low} {start-.125:.4f}n {low} {start+.125:.4f}n {high}'
    if stop is not None:
        v+=f' {stop-.125:.4f}n {high} {stop+.125:.4f}n {low}'
    return v+')'

def transition(t,v,threshold,up,start,end):
    s=v-threshold
    ids=np.flatnonzero(((s[:-1]<0)&(s[1:]>=0) if up else (s[:-1]>0)&(s[1:]<=0)) &
                       (t[:-1]>=start)&(t[1:]<=end))
    if len(ids)!=1:
        raise ValueError(f'expected a single edge between {start} and {end} ns, got {len(ids)}')
    i=ids[0]
    return float(t[i]-s[i]*(t[i+1]-t[i])/(s[i+1]-s[i]))

def slew(t,v,up,start,end):
    crossings=[transition(t,v,th,up,start,end) for th in (0.2,0.8)]
    return abs(crossings[0]-crossings[1])

def measure(raw,vdd,pulse,level,threshold):
    t,clk,inp,ben,ena,mesh,y,first,d,q,i=raw.T
    t=t*1e9
    assert t[-1]>3139.9 and np.all(np.isfinite(raw)) and np.min(np.diff(t))>0
    at=lambda when,signal:float(np.interp(when,t,signal)/vdd)
    for signal,when,want in ((ben,1050,1),(ben,3070,0),(inp,2500,level),
                            (mesh,2990,level),(ena,2990,1),(d,3019.95,1-level),(q,3110,1-level)):
        assert abs(at(when,signal)-want)<0.1, (when,at(when,signal),want)
    assert abs(at(3020,clk)-0.5)<0.05
    onset=2020.6 if pulse else 20.6
    analog=slew(t,mesh/vdd,level==1,onset-2,onset+250)
    # Falling when enabled on a high grid, rising when disabled or pulsed low.
    windows=[]
    if pulse and not level:
        windows=[(False,1020.6),(True,2020.6)]
    elif level:
        windows=[(False,2020.6 if pulse else 1020.6),(True,3020.)]
    else:
        assert min(first)/vdd>0.8 and min(d)/vdd>0.8
    stages={}
    for name,signal in [('first_pin',first),('D',d)]:
        values={}
        for rising,mark in windows:
            values['rise' if rising else 'fall']=slew(t,signal/vdd,rising,mark-3,mark+115)
        stages[name]=dict(slew_ns=values,exceeds_limit=any(v>threshold for v in values.values()))
    return dict(mesh_slew_ns=analog,mesh_exceeds_digital_limit=analog>threshold,
                D_at_clock_minus_50ps_V=at(3019.95,d)*vdd,Q_after_clock_V=at(3110,q)*vdd,
                expected_Q=1-level,observed_Q=int(at(3110,q)>.5),samples=len(t),**stages)

def run(config,a,db,taps,loads,threshold,pulse,level,dt):
    from path import chain, netlist
    from transient import corners, P, OSDI
    label,_,row,factor,skew=config
    process,vdd,temp=corners[a['corner']]
    tag=f"{label}_{'pulse' if pulse else 'static'}{level}"+('_fine' if dt<.5 else '')
    rc,devices=chain(db,row,factor,taps[row]['ff'])
    text=netlist(a,rc,row,level,skew,loads[row]['extension_est_fF'],tag)
    drive=pwl((1-level)*vdd,level*vdd,2020.6,3020+skew) if pulse else pwl((1-level)*vdd,level*vdd,20.6)
    gate=pwl(0,vdd,1020.6,3020+skew)
    text=re.sub('(?m)^Vgate .*$', 'Vgate ben 0 '+gate, text)
    text=re.sub('(?m)^Vstep .*$', 'Vstep input 0 '+drive, text)
    text=re.sub('(?m)^\\.tran .*$', f'.tran 0.05n 3140n 0 {dt}n',text)
    first='in0' if len(devices)>1 else 'd'
    text=text.replace('v(y) v(d)',f'v(y) v({first}) v(d)')
    assert f'.tran 0.05n 3140n 0 {dt}n' in text
    cir=WORK/(tag+'.cir')
    cache=WORK/(tag+'.dat')
    cache.unlink(missing_ok=True)
    cir.write_text(text)
    with (WORK/(tag+'.log')).open('w') as log:
        subprocess.run(['ngspice','-b','-n',cir.name],cwd=WORK,stdout=log,stderr=subprocess.STDOUT,
                       timeout=900,check=True,env={**os.environ,'OMP_NUM_THREADS':'1'})
    trace=(WORK/(tag+'.log')).read_text()
    if re.search(r'(?i)fatal|error|unknown model|timestep too small|simulation interrupted',trace):
        raise ValueError(trace[-800:])
    raw=np.loadtxt(cache,skiprows=1)
    pin=loads[row]['first_load']
    bound=threshold[process]['max_transition_ns'][pin]
    assert set(threshold[process]['max_transition_ns'].values())=={bound}
    measured=measure(raw,vdd,pulse,level,bound)
    portable=text.replace(str(P),'@PDK_ELECTRICAL@').replace(str(OSDI),'@OSDI_DIR@')
    assert '/workspace/' not in portable
    (DEST/(tag+'.cir.in')).write_text(portable)
    binary=cache.read_bytes()
    (DEST/(tag+'.dat.gz')).write_bytes(gzip.compress(binary,compresslevel=7,mtime=0))
    result=dict(run=tag,scenario=label,mode='pulse' if pulse else 'static',level=level,
                physical_row=row,first_cell_pin=pin,target_ff=taps[row]['ff'],coupling_factor=factor,
                process=process,VDD=vdd,temp_C=temp,max_step_ns=dt,limit_ns=bound,
                trace_sha256=sha(binary),deck_sha256=sha(portable.encode()),**measured)
    print(tag,'mesh',round(result['mesh_slew_ns'],3),'first',result['first_pin']['slew_ns'],
          'D',result['D']['slew_ns'],'Q',result['observed_Q'],flush=True)
    return result

def summarize(experiments):
    stats={}
    for mode in ('static','pulse'):
        cases=[c for c in experiments if c['mode']==mode and c['max_step_ns']==.5]
        stats[mode]=dict(captures=len(cases),Q_matches=sum(c['observed_Q']==c['expected_Q'] for c in cases),
                         mesh_over_limit=sum(c['mesh_exceeds_digital_limit'] for c in cases))
        for port in ('first_pin','D'):
            edges=[s for c in cases for s in c[port]['slew_ns'].values()]
            stats[mode][port]=dict(max_slew_ns=max(edges),edges=len(edges),
                                   cases_over_limit=sum(c[port]['exceeds_limit'] for c in cases))
    checks=[]
    for sub in experiments[-2:]:
        nominal=next(c for c in experiments if c['run']+'_fine'==sub['run'])
        checks.append(dict(mode=sub['mode'],max_D_slew_discrepancy_ns=max(abs(v-sub['D']['slew_ns'][k])
                                for k,v in nominal['D']['slew_ns'].items())))
    return stats,checks

def review():
    result=json.loads((DATA/'sequence.json').read_text())
    records=result['experiments']
    assert len(records)==26
    for item in records:
        tag=item['run']
        text=(DEST/(tag+'.cir.in')).read_bytes()
        raw=gzip.decompress((DEST/(tag+'.dat.gz')).read_bytes())
        assert sha(text)==item['deck_sha256'] and sha(raw)==item['trace_sha256'],tag
        bound=item['limit_ns']
        assert bound==result['libraries'][item['process']]['max_transition_ns'][item['first_cell_pin']],tag
        measured=measure(np.loadtxt(io.BytesIO(raw),skiprows=1),item['VDD'],
                         item['mode']=='pulse',item['level'],bound)
        for key,value in measured.items():
            assert item[key]==value,(tag,key,item[key],value)
    counts,steps=summarize(records)
    assert counts==result['counts'] and steps==result['step_checks']
    print('PASS Recomputed all 26 Q captures and 20-80% transitions from archived waveforms.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review',action='store_true',help='Recompute every measurement from archived traces, without a PDK.')
    if parser.parse_args().review:
        review()
        return
    from path import read_spef
    WORK.mkdir(exist_ok=True,parents=True)
    DEST.mkdir(exist_ok=True,parents=True)
    lib=limits()
    with Path('reports/taps.csv').open() as f:taps=list(csv.DictReader(f))
    with (DATA/'loads.csv').open() as f:loads=list(csv.DictReader(f))
    spef=Path('build/route.spef')
    assert sha(spef.read_bytes())==json.loads((DATA/'loads.json').read_text())['spef_sha256']
    db=read_spef(spef)
    modal=json.loads((DATA/'modal.json').read_text())
    experiments=[]
    for config in CONFIG:
        for pulse in (0,1):
            for level in (1,0):
                experiments.append(run(config,modal['cases'][config[1]],db,taps,loads,lib,pulse,level,.5))
    for pulse in (0,1):
        config=CONFIG[4]
        experiments.append(run(config,modal['cases'][config[1]],db,taps,loads,lib,pulse,1,.1))
    stats,checks=summarize(experiments)
    result=dict(layout_sha256=modal['layout_sha256'],spef_sha256=sha(spef.read_bytes()),
                scope='PSP common-mode, timing at first bank enable with selected SPEF loads. 1 MHz. No silicon measurements.',
                trigger_ns=dict(drive=20.6,select=1020.6,arm=2020.6,capture=3020.0),
                libraries=lib,counts=stats,step_checks=checks,experiments=experiments)
    (DATA/'sequence.json').write_text(json.dumps(result,indent=2)+'\n')
    print(stats,checks,flush=True)

if __name__=='__main__':
    main()
