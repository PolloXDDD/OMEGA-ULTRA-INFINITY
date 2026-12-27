#!/usr/bin/env python3
"""PSP DC transfer, small-signal pin loads and large-signal ramp tests.

Each cell comes from the strictly matched LVS transistor inventory. Compare
against the first *digital* pin specification only at the restored boundary.
The raw gate has its own ramp and trip-point experiment, with both polarities.
"""
from pathlib import Path
import argparse,gzip,hashlib,io,json,os,re,subprocess
import numpy as np
from frontend import rx,source,sha,CELLS

ROOT=CELLS.parent
ARCHIVE=ROOT/'characterization'
RESULT=ROOT/'characterization.json'
WORK=Path('build/characterization')
CORNERS={'min':('ff',1.32,-40),'typ':('tt',1.2,25),'max':('ss',1.08,125),
         'sf':('sf',1.08,125),'fs':('fs',1.08,125)}
RAMPS=(1,10,100,400)
LOAD=280
DIGEST=lambda data:hashlib.sha256(data).hexdigest()

def header(c,v,t):
    return f"""* OMEGA {c} {v} V {t} C. Custom extracted CMOS.
.temp {t}
.lib @PDK_ELECTRICAL@/libs.tech/ngspice/models/cornerMOSlv.lib mos_{c}
{rx(1)}
{source()}
.options method=gear maxord=2 reltol=0.0005 abstol=1p vntol=1u chgtol=1f itl4=100
"""

CONTROLS=""".control
pre_osdi @OSDI_DIR@/psp103.osdi
pre_osdi @OSDI_DIR@/psp103_nqs.osdi
set wr_vecnames
set wr_singlescale
set numdgt=12
"""

def acdc(c,v,t):
    parts=[header(c,v,t),f"""VDD vdd 0 {v}
Voff voff 0 {v}
Ven ven 0 {v}
Vsweep mesh 0 0
Xon y mesh vdd ven 0 rx1
Xoff z mesh 0 voff 0 rx1
Cout y 0 {LOAD}f
Coff z 0 {LOAD}f
Xtx step mesh vdd 0 OMEGA_TX
"""]
    ports=[]
    # Independent AC test ports, all biased at the same ideal supply.
    for j,bias in enumerate([0,.5,1]):
        for role in ('armed','off','bank','cmd'):
            key=f'{role}{j}'
            ports.append(f'imag(i(V{key}))')
            parts.append(f'V{key} {key} 0 dc {bias*v} ac 1')
            pins={'armed':f'{key} vdd vdd 0 rx1','off':f'{key} 0 vdd 0 rx1',
                  'bank':f'vdd {key} vdd 0 rx1','cmd':f'{key} vdd 0 OMEGA_TX'}[role]
            parts.append(f'X{key} out{key} {pins}')
            parts.append(f'Cl{key} out{key} 0 {LOAD}f')
    parts.extend([CONTROLS,f'dc Vsweep 0 {v} {v/1000}',
        'wrdata dc.dat v(y) v(z) v(step) i(Ven) i(Voff) v(xon.det) v(xon.gain)',
        'ac lin 1 1meg 1meg','wrdata ac.dat '+' '.join(ports),'quit','.endc','.end'])
    return '\n'.join(parts)+'\n'

def ramp(c,v,t,ns):
    stop=100+ns*2
    return header(c,v,t)+f"""Vdd vdd 0 {v}
Vedge mesh 0 pulse(0 {v} 10n {ns}n {ns}n 40n {stop+100}n)
Xrx wire mesh vdd vdd 0 rx1
Vsense wire out 0
Cl out 0 {LOAD}f
.tran 0.02n {stop}n 0 0.05n
{CONTROLS}run
wrdata edge.dat v(mesh) v(xrx.det) v(xrx.gain) v(out) i(Vsense) i(Vdd)
quit
.endc
.end
"""

def read_run(tag,text,which,review):
    path=WORK/tag
    files=ARCHIVE/tag
    if not review:
        from transient import OSDI,P
        path.mkdir(exist_ok=True,parents=True)
        files.mkdir(exist_ok=True,parents=True)
        for stem in which:(path/(stem+'.dat')).unlink(missing_ok=True)
        (path/'deck.cir').write_text(text.replace('@PDK_ELECTRICAL@',str(P)).replace('@OSDI_DIR@',str(OSDI)))
        with (path/'run.log').open('w') as stream:
            subprocess.run(['ngspice','-n','-b','deck.cir'],cwd=path,check=True,timeout=600,
                     stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'1'})
        log=(path/'run.log').read_text()
        if re.search(r'(?i)fatal|error|unknown model|timestep too small|simulation interrupted|singular matrix',log):
            raise RuntimeError(tag+' '+log[-600:])
        (files/'deck.cir.in').write_text(text)
        for stem in which:
            (files/(stem+'.dat.gz')).write_bytes(gzip.compress((path/(stem+'.dat')).read_bytes(),compresslevel=7,mtime=0))
    assert (files/'deck.cir.in').read_text()==text
    values={}
    refs={'case':tag,'deck_sha256':DIGEST(text.encode())}
    for stem in which:
        raw=gzip.decompress((files/(stem+'.dat.gz')).read_bytes())
        values[stem]=np.loadtxt(io.BytesIO(raw),skiprows=1)
        assert np.isfinite(values[stem]).all()
        refs[stem+'_sha256']=DIGEST(raw)
    return values,refs

def point(t,vals,level,up=True):
    delta=(vals-level)*(1 if up else -1)
    (idx,)=np.flatnonzero((delta[:-1]<0)&(delta[1:]>=0))
    return float(t[idx]-delta[idx]*(t[idx+1]-t[idx])/(delta[idx+1]-delta[idx]))

def static(data,v):
    voltage,y,z,step,on,off,det,gain=data['dc'].T
    assert len(voltage)==1001 and abs(voltage[-1]-v)<1e-6
    assert y[0]>.99*v and y[-1]<.01*v and z.min()>.99*v
    assert step[0]<.01*v and step[-1]>.99*v
    trip=[point(voltage,y,v*x,False) for x in (.9,.5,.1)]
    freq,*ac=data['ac']
    assert freq==1e6 and len(ac)==12
    caps=-np.array(ac).reshape(3,4)*1e15/(2*np.pi*freq)
    cv={p:dict(zip(['low','half','high'],col)) for p,col in zip(['armed','off','bank','cmd'],caps.T)}
    # Linearize at the two settled rails, averaging both. Large-signal
    # simulations use the actual nonlinear devices, never this linear C.
    ce=np.mean(caps[[0,2],0]*.048+caps[[0,2],1]*.952)
    assert 0<ce<20
    return dict(transfer_V_at_Y90_50_10=trip,tx_trip_V=point(voltage,step,.5*v),
        disabled_min_V=float(z.min()),selected_peak_static_uA=float(-on.min()*1e6),
        unselected_peak_static_uA=float(-off.min()*1e6),gain_max=float(np.max(abs(np.gradient(y,voltage)))),
        gate_fF=ce,ac_fF=cv)

def dynamic(data,v,ns):
    t,edge,det,gain,y,iy,idd=data['edge'].T
    t=t*1e9
    assert t[-1]>=99.99+2*ns and np.diff(t).min()>0
    assert y[0]>.99*v and y[-1]>.99*v and np.interp(ns+40,t,y)<.01*v
    def pair(w,up):
        return [abs(point(t,w,x*v,r)-point(t,w,(1-x)*v,r)) for x in [.2] for r in [up,not up]]
    out=pair(y,False)
    return dict(input_full_ramp_ns=ns,mesh_20_80_ns=pair(edge,True),detector_20_80_ns=pair(det,False),
        gain_20_80_ns=pair(gain,True),output_20_80_ns=out,output_min_V=float(y.min()),output_max_V=float(y.max()),
        peak_Y_mA=float(np.max(abs(iy))*1e3),peak_VDD_mA=float(np.max(abs(idd))*1e3),
        energy_pJ=-v*np.trapezoid(idd,t)*1e3,
        rms_Y_uA_for_one_pair_per_2us=float(1e6*np.sqrt(np.trapezoid(iy**2,t)/2000)))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--review',action='store_true')
    ap.add_argument('--only',choices=CORNERS.keys())
    args=ap.parse_args()
    report=dict(model_sha256=sha(CELLS),method='IHP PSP, DC and 1 MHz AC. Linear 0 to VDD ramps into selected receivers. One full charge and discharge. Ideal rails.',
          load_fF=LOAD,linearization={},ramps={},decks=[])
    for corner,(process,v,temp) in CORNERS.items():
        if args.only and corner!=args.only:continue
        data,refs=read_run(corner+'_dc',acdc(process,v,temp),['ac','dc'],args.review)
        report['decks'].append(refs)
        record=static(data,v)
        report['linearization'][corner]=dict(process=process,VDD=v,temp_C=temp,**record)
        print(corner,'trip',record['transfer_V_at_Y90_50_10'],'gate',record['gate_fF'],flush=True)
        results=report['ramps'][corner]=[]
        for ns in RAMPS:
            data,refs=read_run(corner+'_'+str(ns),ramp(process,v,temp,ns),['edge'],args.review)
            report['decks'].append(refs)
            run=dynamic(data,v,ns)
            results.append(run)
            print(corner,ns,'ns ->',run['output_20_80_ns'],run['peak_Y_mA'],'mA',flush=True)
    if args.only:return
    edges=[item for tests in report['ramps'].values() for item in tests]
    report['max_slew_ns']=max(max(s['output_20_80_ns']) for s in edges)
    report['max_peak_Y_mA']=max(s['peak_Y_mA'] for s in edges)
    report['max_rms_Y_uA']=max(s['rms_Y_uA_for_one_pair_per_2us'] for s in edges)
    if args.review:
        assert report==json.loads(RESULT.read_text())
    else:RESULT.write_text(json.dumps(report,indent=2)+'\n')
    print('Recomputed',len(edges),'rise/fall pairs and',len(report['linearization']),'transfer curves.')
if __name__=='__main__':main()
