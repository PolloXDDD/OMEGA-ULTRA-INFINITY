#!/usr/bin/env python3
"""Simulate every routed receiver and sampling FF in 21 SG13G2 PSP banks.

Each job has all enabled channels and the actual six selector buffers. Keep
coupling between selected routes explicit. Terminate outside coupling at
ground with a factor of two. Disabled receivers share an equivalent load.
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
from frontend import rx,source
from sequence import slew,transition

DATA=Path('reports/electrical')
OUT=DATA/'banks'
WORK=Path('build/banks')
VDD=1.08
LIMIT=2.5074

def digest(data):
    return hashlib.sha256(data).hexdigest()

def table(path):
    with path.open() as src:return list(csv.DictReader(src))

def load():
    path=Path('build/route.spef')
    raw=path.read_bytes() if path.exists() else gzip.decompress(Path('checkpoints/route.spef.gz').read_bytes())
    inputs=json.loads((DATA/'loads.json').read_text())
    assert digest(raw)==inputs['spef_sha256'] and inputs['liberty_D_max_transition_ns']==LIMIT
    text=raw.decode()
    assert '*C_UNIT 1 PF' in text and '*R_UNIT 1 OHM' in text
    header,*nets=text.split('\n*D_NET ')
    names=dict(re.findall(r'(?m)^(\*\d+) (\S+)$',header))
    readouts={names[n.split(None,1)[0]]:n for n in nets if names[n.split(None,1)[0]].startswith('sense_n[')}
    assert len(readouts)==1000
    taps=table(Path('reports/taps.csv'))
    loads=table(DATA/'loads.csv')
    assert [int(t['row']) for t in taps]==[int(t['row']) for t in loads]==list(range(1000))
    return readouts,names,taps,loads

def network(db,bank):
    nets,names,taps,loads=db
    rows=list(range(48*bank,min(48*(bank+1),1000)))
    assert len(rows)==(40 if bank==20 else 48)
    labels={}
    lines=[]
    caps=[]
    outside={r:0. for r in rows}
    full={r:0. for r in rows}
    devices=[]
    for r in rows:
        net=f'sense_n[{r}]'
        head,tail=nets[net].split('\n*CAP\n')
        cap,res=tail.split('\n*RES\n')
        (ff,kind),=re.findall(r'(?m)^\*I (\*\d+):D I \*D (sg13g2_dfrbpq_\d+)$',head)
        assert names[ff]==taps[r]['ff'] and int(taps[r]['bank'])==bank and int(taps[r]['buffers'])==0
        assert head.count('*I ')==1 and kind+'/D'==loads[r]['first_load']
        devices.append((r,names[ff],kind))
        lines.extend([f'Xrx{r} y{r} mesh en{r%6} rxrail 0 rx1',
                      f'Clead{r} y{r} 0 {loads[r]["extension_est_fF"]}f',
                      f'Xreg{r} q{r} clk d{r} ffrail ffrail 0 {kind}',f'Cq{r} q{r} 0 20f'])
        local={}
        for line in res.split('*END')[0].strip().splitlines():
            k,a,b,value=line.split()
            for n in (a,b):
                local.setdefault(n,f'r{r}p{len(local)}')
            if a==net or b==net:local[net]=f'y{r}'
            if ff+':D' in (a,b):local[ff+':D']=f'd{r}'
            lines.append(f'R{r}a{k} {local[a]} {local[b]} {max(float(value),.0001)}')
        assert net in local and ff+':D' in local and not set(local).intersection(labels)
        labels.update(local)
        total=0.
        for line in cap.splitlines():
            _,*ends,value=line.split()
            value=float(value)
            if value==0:continue
            assert value>0 and any(n in local for n in ends)
            total+=value
            if len(ends)==2 and not all(n in local for n in ends):full[r]+=value*1000
            caps.append((r,tuple(sorted(ends)),value))
        assert abs(1000*total-float(loads[r]['spef_fF']))<.001
    seen={}
    mutual=0
    for r,ends,value in caps:
        active=[labels[n] for n in ends if n in labels]
        if len(active)==2:
            # Each cross-net capacitor appears in both *D_NET sections.
            if ends in seen:
                owner,v=seen.pop(ends)
                assert v==value and owner!=r
                continue
            seen[ends]=r,value
            mutual+=1
            a,b=active
        else:
            a,=active
            b='0'
            if len(ends)==2:
                outside[r]+=value*1000
                value*=2
        lines.append(f'Crc{len(lines)} {a} {b} {value:.12g}p')
    assert not seen,seen
    # Check the separate lumped stress envelope even with *every* coupling doubled.
    envelopes={r:max(float(loads[r][c+'_total_fF']) for c in ('tt','ss','ff'))+full[r] for r in rows}
    assert max(envelopes.values())<280
    return lines,dict(bank=bank,rows=rows,driver_pairs=mutual,sampling_cells=[list(t) for t in devices],
        external_coupling_fF=sum(outside.values()),max_all_opposing_fF=max(envelopes.values()),
        row_max_all_opposing=max(envelopes,key=envelopes.get))

def deck(db,bank):
    lines,meta=network(db,bank)
    mode=json.loads((DATA/'modal.json').read_text())['cases'][4]
    assert mode['corner']=='max' and mode['screen']=='both'
    n=1000-len(meta['rows'])
    extra=' '.join(f'v(d{r}) v(q{r})' for r in meta['rows'])
    # Both captures use the minimum wait setting at 1 MHz. Return the
    # baseline and remove the enable 150 ps after each sampling clock.
    deck=f"""* OMEGA SG13G2 bank {bank} at 125 C, slow MOS, maximum grid RC
.temp 125
.lib @PDK_ELECTRICAL@/libs.tech/ngspice/models/cornerMOSlv.lib mos_ss
.lib @PDK_ELECTRICAL@/libs.tech/ngspice/models/cornerDIO.lib dio_ss
.include @PDK_ELECTRICAL@/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
Vdd vdd 0 1.08
Vtx vdd txrail 0
Vrx vdd rxrail 0
Vff vdd ffrail 0
Vclk clk 0 pulse(0 1.08 19.875n .25n .25n 499.75n 1000n)
Vin inp 0 PWL(0 0 1020.475n 0 1020.725n 1.08 2020.025n 1.08 2020.275n 0 3020.475n 0 3020.725n 1.08 5020.475n 1.08 5020.725n 0 6020.025n 0 6020.275n 1.08)
Vsel ben 0 PWL(0 0 20.475n 0 20.725n 1.08 2020.025n 1.08 2020.275n 0 4020.475n 0 4020.725n 1.08 6020.025n 1.08 6020.275n 0)
{source()}
Xdrive drv inp txrail 0 OMEGA_TX
Rmesh drv mesh {mode['r_equiv_ohm']}
Cmesh mesh 0 {mode['grid_pF']+mode['parameters']['lead_fF']}p
Xclamp mesh rxrail 0 sg13g2_antennanp m=1000
{rx(1)}
{rx(n)}
Xinactive off mesh 0 rxrail 0 rx{n}
Coff off 0 {40*n}f
"""
    for j in range(6):
        deck+=f'Xsel{j} en{j} ben rxrail 0 sg13g2_buf_2\nCsel{j} en{j} 0 4f\n'
    deck+='\n'.join(lines)+f"""
.options method=gear maxord=2 reltol=0.0005 abstol=1p vntol=1u chgtol=1f itl4=100
.tran .05n 6160n 0 8n
.control
pre_osdi @OSDI_DIR@/psp103.osdi
pre_osdi @OSDI_DIR@/psp103_nqs.osdi
set wr_vecnames
set wr_singlescale
set numdgt=15
run
wrdata bank{bank:02d}.dat v(clk) v(inp) v(ben) v(mesh) i(Vtx) i(Vrx) i(Vff) {extra}
quit
.endc
.end
"""
    return deck,meta

def compress(array):
    stream=io.BytesIO()
    # Preserve double-precision time and store traces with IEEE float32.
    np.savez_compressed(stream,time=array[:,0],values=np.ascontiguousarray(array[:,1:].T,dtype=np.float32))
    return stream.getvalue()

def analyze(binary,meta):
    with np.load(io.BytesIO(binary),allow_pickle=False) as data:
        t=data['time']*1e9
        values=data['values'].astype(float)
    rows=meta['rows']
    assert t[-1]>=6159.99 and np.min(np.diff(t))>0 and np.isfinite(values).all()
    assert values.shape==(7+2*len(rows),len(t))
    clk,inp,ben,mesh=values[:4]/VDD
    for event,level in [(2020,1),(6020,0)]:
        assert abs(transition(t,clk,.5,True,event-2,event+2)-event)<.002
        for signal,want in [(inp,level),(mesh,level),(ben,1)]:
            assert abs(float(np.interp(event-.05,t,signal))-want)<.1
    results=[]
    for i,r in enumerate(rows):
        d,q=values[7+i*2:9+i*2]/VDD
        # A falling D at high drive, release high, a second fall at
        # re-selection, then a rising D when the second pulse goes low.
        edges=[slew(t,d,j%2==1,start-3,start+300) for j,start in enumerate((1020.6,2020.0,4020.6,5020.6))]
        assert max(edges)<LIMIT,(r,edges)
        assert np.count_nonzero((d[:-1]>.5)!=(d[1:]>.5))==4,(r,'extra logic transition')
        before=[]
        after=[]
        stable=[]
        for mark,want in [(2020,0),(6020,1)]:
            before.append(float(np.interp(mark-.05,t,d)*VDD))
            after.append(float(np.interp(mark+90,t,q)*VDD))
            assert abs(before[-1]/VDD-want)<.1 and abs(after[-1]/VDD-want)<.1,(r,before,after)
            bad=np.flatnonzero((t>mark-1000)&(t<mark)&(np.abs(d-want)>.1))
            stable.append(float(mark-t[bad[-1]+1]))
        results.append(dict(row=r,slew_ns=edges,D_before_V=before,Q_after_V=after,settled_before_clock_ns=stable))
    currents=values[4:7]*1000
    rails={}
    for name,a in zip(('TX','RX_and_clamps','FF','total'),[*currents,currents.sum(axis=0)]):
        rails[name]=dict(peak_mA=float(a.max()),avg_mA=float(np.trapezoid(a,t)/(t[-1]-t[0])),
                         rms_mA=float(np.sqrt(np.trapezoid(a*a,t)/(t[-1]-t[0]))))
    return dict(samples=len(t),captures=2*len(rows),max_slew_ns=max(max(r['slew_ns']) for r in results),
        min_settled_before_clock_ns=min(min(r['settled_before_clock_ns']) for r in results),
        supply_model=rails,channels=results)

def run(db,bank,out,review):
    text,meta=deck(db,bank)
    tag=f'bank{bank:02d}'
    deckfile=out/(tag+'.cir.in')
    datafile=out/(tag+'.npz')
    result=out/(tag+'.json')
    if review:
        assert deckfile.read_text()==text
        binary=datafile.read_bytes()
    else:
        WORK.mkdir(exist_ok=True,parents=True)
        out.mkdir(exist_ok=True,parents=True)
        actual=text.replace('@PDK_ELECTRICAL@',str(Path(os.environ['PDK_ELECTRICAL']).resolve())).replace('@OSDI_DIR@',str(Path(os.environ['OSDI_DIR']).resolve()))
        (WORK/(tag+'.cir')).write_text(actual)
        path=WORK/(tag+'.dat')
        path.unlink(missing_ok=True)
        log=WORK/(tag+'.log')
        with log.open('w') as stream:
            subprocess.run(['ngspice','-b','-n',tag+'.cir'],cwd=WORK,stdout=stream,stderr=subprocess.STDOUT,
                           check=True,timeout=3600,env={**os.environ,'OMP_NUM_THREADS':'1'})
        assert not re.search('(?i)fatal|error|unknown model|timestep too small|simulation interrupted',log.read_text())
        binary=compress(np.loadtxt(path,skiprows=1))
        deckfile.write_text(text)
        datafile.write_bytes(binary)
    info=dict(**meta,deck_sha256=digest(text.encode()),trace_sha256=digest(binary),**analyze(binary,meta))
    if review:
        prior=json.loads(result.read_text())
        for key in prior:
            if key=='supply_model':
                for rail,metrics in prior[key].items():
                    for name,x in metrics.items():
                        assert abs(x-info[key][rail][name])<1e-9
            else:assert info[key]==prior[key],(bank,key)
    else:result.write_text(json.dumps(info,indent=2)+'\n')
    print(tag,info['captures'],'captures, max D slew',round(info['max_slew_ns'],5),'ns',flush=True)
    return info

def summarize(results):
    assert [r for k in results for r in k['rows']]==list(range(1000))
    core=json.loads((DATA/'modal.json').read_text())
    return dict(layout_sha256=core['layout_sha256'],spef_sha256=json.loads((DATA/'loads.json').read_text())['spef_sha256'],
        method='21 independent slow-corner PSP runs at 1.08 V, 125 C, 1 MHz. High and low test pulses. All selected receivers and FFs explicit. Common grid. Between selected routes use mutual SPEF capacitances. Outside the bank double coupling to ground. Disabled RX outputs grouped at 40 fF. Ideal rails and common clock. No process variation or package model.',
        archive='One row per signal in the float32 values matrix. Time vector in seconds, float64. See wrdata in each deck for the exact signal order.',
        banks=len(results),channels=1000,captures=sum(b['captures'] for b in results),max_transition_ns=LIMIT,
        max_slew_ns=max(b['max_slew_ns'] for b in results),
        min_settled_before_clock_ns=min(b['min_settled_before_clock_ns'] for b in results),
        max_all_opposing_fF=max(b['max_all_opposing_fF'] for b in results),
        per_bank=[{k:b[k] for k in ('bank','captures','driver_pairs','max_slew_ns','min_settled_before_clock_ns','deck_sha256','trace_sha256')} for b in results])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--review',action='store_true')
    ap.add_argument('--banks',type=int,nargs='+',default=list(range(21)))
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--summary',action='store_true',help='Write the combined summary after validating all traces.')
    args=ap.parse_args()
    data=load()
    results=[run(data,i,args.out,args.review or args.summary) for i in args.banks]
    if len(results)==21:
        summary=summarize(results)
        dst=args.out.with_suffix('.json')
        if args.review and not args.summary:assert json.loads(dst.read_text())==summary
        else:dst.write_text(json.dumps(summary,indent=2)+'\n')
        print('PASS',summary['captures'],'captures across all banks')
