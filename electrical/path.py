#!/usr/bin/env python3
"""PSP transient test up to a real sampling FF, with the routed SPEF R and C.
Coupling is referred to ground with a configurable activity factor (quiet or opposing).
The clock and control sources have specified relative timing at the custom interface.
"""
import re,json,subprocess,os,sys,csv,hashlib
from pathlib import Path
import numpy as np
from transient import rx,corners,P,OSDI

def read_spef(file):
    text=file.read_text()
    assert '*C_UNIT 1 PF' in text and '*R_UNIT 1 OHM' in text
    chunks=text.split('\n*D_NET ')
    names=dict(re.findall(r'(?m)^(\*\d+) (\S+)$',chunks[0]))
    starts={}
    for seg in chunks[1:]:
        n=names[seg.split()[0]]
        if n.startswith('sense_n['):starts[n]=seg
        for driver in re.findall(r'(?m)^\*I (\*\d+:X) O \*D sg13g2_buf_\d+',seg):
            starts[driver]=seg
    return names,starts

def chain(db,row,factor,ff):
    names,starts=db
    pin=f'sense_n[{row}]'
    dest='y'
    parts=[]; devices=[]; loads=[]
    for stage in range(3):
        seg=starts[pin]
        inst,cellpin,model=re.findall(r'(?m)^\*I (\*\d+):(A|D) I \*D (sg13g2_\w+)$',seg)[0]
        assert len(re.findall(r'(?m)^\*I .*? I \*D ',seg))==1
        head,tail=seg.split('\n*CAP\n')
        caps,res=tail.split('\n*RES\n')
        resistors=[ln.split() for ln in res.split('*END')[0].splitlines() if ln.strip()]
        nodes=sorted({x for _,a,b,_ in resistors for x in [a,b]})
        wire={name:f's{stage}p{i}' for i,name in enumerate(nodes)}
        wire[pin]=dest
        out=inst+':'+cellpin
        assert out in nodes and pin in nodes
        wire[out]='d' if cellpin=='D' else f'in{stage}'
        for k,a,b,v in resistors:parts.append(f'R{stage}a{k} {wire[a]} {wire[b]} {max(.0001,float(v))}')
        ct=0
        for line in caps.splitlines():
            k,*ends,c=line.split()
            local=[n for n in ends if n in wire]
            if len(local)==2: a,b=map(wire.get,local); mult=1
            else:
                assert len(local)==1
                a,b=wire[local[0]],'0'
                mult=1 if len(ends)==1 else factor
            if float(c)>0:
                parts.append(f'C{stage}a{k} {a} {b} {float(c)*mult}p')
                ct+=float(c)*mult
        devices.append(dict(instance=names[inst],model=model,port=cellpin,
                            extracted_resistors=len(resistors),effective_wire_fF=1e3*ct))
        if cellpin=='D':
            assert names[inst]==ff and model.startswith('sg13g2_dfrbpq_')
            parts.append(f'Xsample q clk d vdd vdd 0 {model}')
            break
        assert model.startswith('sg13g2_buf_')
        dest=f'next{stage}'
        parts.append(f'Xrep{stage} {dest} {wire[out]} vdd 0 {model}')
        pin=inst+':X'
    else:raise RuntimeError('FF missing')
    return '\n'.join(parts),devices

def netlist(a,rc,row,drive,skew,load,dest):
    corner,v,temp=corners[a['corner']]
    base=P/'libs.tech/ngspice/models'
    # Launch pulse one clock before capture. The selected bank is disarmed
    # skew ns after the capturing clock edge. A negative value is an early switch.
    def pulse(lo,hi,start,stop):
        return f'PWL(0 {lo} {start-.125}n {lo} {start+.125}n {hi} {stop-.125}n {hi} {stop+.125}n {lo})'
    B=pulse(0,v,20.6,2020+skew)
    A=pulse((1-drive)*v,drive*v,1020.6,2020+skew)
    # One detailed receiver, seven peers on its enable and forty on five other
    # select buffers. The remaining 952 NANDs are disabled, all A pins connected.
    return f"""* OMEGA single receiving path with SPICE devices and SPEF RC
.temp {temp}
.lib {base}/cornerMOSlv.lib mos_{corner}
.lib {base}/cornerDIO.lib dio_{corner}
.include {P}/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
Vdd vdd 0 {v}
Vclk clk 0 pulse(0 {v} 19.875n .25n .25n 499.75n 1000n)
Vstep input 0 {A}
Vgate ben 0 {B}
Xdrive drv input vdd 0 sg13g2_buf_8
Rmesh drv mesh {a['r_equiv_ohm']}
Cmesh mesh 0 {a['grid_pF']+a['parameters']['lead_fF']}p
Xclamp mesh vdd 0 sg13g2_antennanp m=1000
Xen ena ben vdd 0 sg13g2_buf_2
Xbank other ben vdd 0 sg13g2_buf_2 m=5
Cbranch ena 0 4f
Cother other 0 20f
Xreceiver y mesh ena vdd 0 sg13g2_nand2_1
Clead y 0 {load}f
{rx(7)}
{rx(40)}
{rx(952)}
Xpeers peers mesh ena vdd 0 rx7
Xadj adjacent mesh other vdd 0 rx40
Xdisabled off mesh 0 vdd 0 rx952
Cpeers peers 0 252f
Cadj adjacent 0 1440f
Coff off 0 34272f
{rc}
Cq q 0 20f
.options method=gear maxord=2 reltol=0.001 abstol=1p vntol=1u chgtol=1f itl4=100
.tran 0.2n 2140n 0 1.5n
.control
pre_osdi {OSDI}/psp103.osdi
pre_osdi {OSDI}/psp103_nqs.osdi
set wr_vecnames
set wr_singlescale
set numdgt=12
run
wrdata {dest}.dat v(clk) v(input) v(ben) v(ena) v(mesh) v(y) v(d) v(q) i(Vdd)
quit
.endc
.end
"""
def run(db,a,tag,row,drive,factor,skew,work,taps,loads):
    name=f'{tag}_row{row}_level{drive}'
    rc,devices=chain(db,row,factor,taps[row]['ff'])
    assert len(devices)==int(taps[row]['buffers'])+1
    text=netlist(a,rc,row,drive,skew,loads[row]['extension_est_fF'],name)
    (work/(name+'.cir')).write_text(text)
    with (work/(name+'.log')).open('w') as log:
        subprocess.run(['ngspice','-b','-n',name+'.cir'],cwd=work,stdout=log,stderr=subprocess.STDOUT,
                       timeout=480,check=True,env={**os.environ,'OMP_NUM_THREADS':'1'})
    log=(work/(name+'.log')).read_text()
    if re.search(r'(?i)fatal|error|unknown model|timestep too small|simulation interrupted',log):raise ValueError(log[-800:])
    t,clk,inp,sel,b,m,y,d,q,i=np.loadtxt(work/(name+'.dat'),skiprows=1).T
    t*=1e9
    corner,v,temp=corners[a['corner']]
    assert t[-1]>=2139.9 and np.isfinite(q).all()
    # Measure D immediately before the edge and Q after propagation.
    before=float(np.interp(2019.95,t,d))
    result=float(np.interp(2110.,t,q))
    assert abs(before/v-(1-drive))<.1 and abs(result/v-(1-drive))<.1,(name,before,result,v)
    at_goal=np.abs(d/v-(1-drive))<.1
    settle=float(t[np.flatnonzero((t>1020.6)&at_goal)[0]]-1020.6)
    # D may never leave its intended value when the sampled mesh level is low.
    changes=t[(t>2019.95)&(~at_goal)]
    margin=float(changes[0]-2020) if len(changes) else None
    return dict(name=name,process=corner,vdd_V=v,temp_C=temp,selected_physical_row=row,
                devices=devices,screen=a['screen'],coupling_factor=factor,disarm_skew_ns=skew,
                expected_raw_Q=1-drive,pulse_level=drive,D_before_clock_V=before,
                Q_after_clock_V=result,D_enter_10pct_ns=settle,D_first_exit_after_clock_ns=margin,
                rows=len(t),passed=True)
def main():
    out=Path('reports/electrical')
    work=Path('build/path');work.mkdir(exist_ok=True)
    db=read_spef(Path('build/route.spef'))
    a=json.loads((out/'modal.json').read_text())['cases']
    taps=list(csv.DictReader(open('reports/taps.csv')))
    loads=list(csv.DictReader(open(out/'loads.csv')))
    first48=[i for i,t in enumerate(taps) if int(t['bank'])<20]
    long=max(first48,key=lambda i:float(loads[i]['tt_total_fF']))
    short=min([i for i in first48 if taps[i]['buffers']=='0'],key=lambda i:float(loads[i]['tt_total_fF']))
    buffered=max([i for i in first48 if taps[i]['buffers']=='1'],key=lambda i:float(loads[i]['tt_total_fF']))
    runs=[]
    for tag,row,case,factor,skew in [('typ',long,1,1,.45),('early',short,0,1,0),
                                     ('slow',long,4,2,.15),('repeater',buffered,4,1,.15)]:
        for level in [0,1]:
            res=run(db,a[case],tag,row,level,factor,skew,work,taps,loads)
            print(res,flush=True)
            runs.append(res)
    (out/'paths.json').write_text(json.dumps(dict(clock_ns=1000,capture_at_ns=2020,experiments=runs),indent=2)+'\n')
if __name__=='__main__':main()
