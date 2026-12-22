#!/usr/bin/env python3
"""IHP PSP transient analysis of the driver and one selected 48-channel bank.
Use the common-mode driving-point approximation checked by modal.py, not a
digital surrogate. The SPICE experiment is separate from physical generation.
"""
from pathlib import Path
from argparse import ArgumentParser
import os,re,subprocess,json
import numpy as np
P=Path(os.environ['PDK_ELECTRICAL']).resolve()
OSDI=Path(os.environ['OSDI_DIR']).resolve()
corners={'min':('ff',1.32,-40),'typ':('tt',1.2,25),'max':('ss',1.08,125)}
def rx(n):
    # Parallel identical MOSFETs in one gate instance share their voltages;
    # the PSP wrapper's m parameter is passed explicitly to each device.
    s=(P/'libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice').read_text()
    sg=re.search(r'(?ims)^\.subckt sg13g2_nand2_1 .*?^\.ends\b',s)[0]
    assert sg.count(' m=1')==4
    return sg.replace('sg13g2_nand2_1',f'rx{n}').replace(' m=1',f' m={n}')
def circuit(a,out,output_fF=25,explicit=False):
    c,v,temp=corners[a['corner']]
    # Additional load per sense line is a design assumption (fF).
    base=P/'libs.tech/ngspice/models'
    if explicit:
        loads='\n'.join(f'Xr{i} out mesh vr vr 0 sg13g2_nand2_1\nXq{i} mesh vc 0 sg13g2_antennanp' for i in range(4))
        n=4
    else:
        n=4 if out=='audit' else 48
        loads=(rx(n)+f'\nXgroup out mesh vr vr 0 rx{n}\nXclamp mesh vc 0 sg13g2_antennanp m={n if n==4 else 1000}')
    if n==48:
        loads+='\n'+rx(952)+'\nXoff off mesh 0 vr 0 rx952\nCoff off 0 '+str(952*output_fF)+'f'
    # 1000 leads in fF give the same numerical value in pF.
    cap=a['grid_pF']+1000*a['parameters']['lead_fF']*1e-3
    return f"""* OMEGA SG13G2 {a['corner']} / {a['screen']} - {n} sensing receivers
* Standard cell MOS definitions from IHP Open PDK (Apache-2.0)
.temp {temp}
.lib {base}/cornerMOSlv.lib mos_{c}
.lib {base}/cornerDIO.lib dio_{c}
.include {P}/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
Vdd vd 0 {v}
Vrx vr 0 {v}
Vcl vc 0 {v}
Vin input 0 pulse(0 {v} 20n 0.5n 0.5n 180n 420n)
Xdrive drv input vd 0 sg13g2_buf_8
Vmeas drv source 0
Raccess source mesh {a['r_equiv_ohm']:.10g}
Cmetal mesh 0 {cap:.9f}p
{loads}
Cload out 0 {n*output_fF}f
.options method=gear maxord=2 reltol=0.001 abstol=1p vntol=1u chgtol=1f itl4=100
.tran 0.05n 420n 0 0.10n
.control
pre_osdi {OSDI}/psp103.osdi
pre_osdi {OSDI}/psp103_nqs.osdi
set wr_vecnames
set wr_singlescale
set numdgt=12
run
wrdata {out}.dat v(input) v(drv) v(mesh) v(out) i(Vmeas) i(Vdd) i(Vrx) i(Vcl)
quit
.endc
.end
"""
def simulate(work,case,out,load,explicit=False):
    text=circuit(case,out,load,explicit)
    path=work/(out+'.cir')
    path.write_text(text)
    with (work/(out+'.log')).open('w') as log:
        subprocess.run(['ngspice','-b','-n',path.name],cwd=work,timeout=180,check=True,stdout=log,
            stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'1'})
    log=(work/(out+'.log')).read_text()
    if re.search(r'(?i)fatal|error|unknown model|timestep too small|simulation interrupted',log):
        raise RuntimeError(log[-500:])
    data=np.loadtxt(work/(out+'.dat'),skiprows=1)
    assert np.all(np.isfinite(data)) and data[-1,0]>=419.9e-9
    return data
def cross(t,y,target,rising=True):
    v=y-target
    i=np.flatnonzero(((v[:-1]<0)&(v[1:]>=0)) if rising else ((v[:-1]>0)&(v[1:]<=0)))
    assert len(i)==1, (target,rising,i)
    j=i[0]
    return t[j]-(t[j+1]-t[j])*v[j]/(v[j+1]-v[j])
def summarize(data,a):
    t,inp,drv,mesh,out,i,idd,irx,icl=data.T
    c,v,temp=corners[a['corner']]
    up,down=cross(t,inp,v/2),cross(t,inp,v/2,False)
    charge=np.trapezoid(np.abs(i),t)
    hi=np.interp(190e-9,t,mesh); lo=np.interp(410e-9,t,mesh)
    assert hi>v*.99 and lo<v*.01
    assert np.interp(190e-9,t,out)<.01*v and np.interp(410e-9,t,out)>.99*v
    spread=a['ac'][0]['tap_spread_ohm']
    return dict(process=c,VDD=v,temp_C=temp,steps=len(t),high_V=hi,low_V=lo,
        rise_10_90_ns=1e9*(cross(t,mesh,v*.9)-cross(t,mesh,v*.1)),
        fall_90_10_ns=1e9*(cross(t,mesh,v*.1,False)-cross(t,mesh,v*.9,False)),
        mesh_rise50_ns=1e9*(cross(t,mesh,v/2)-up),
        mesh_fall50_ns=1e9*(cross(t,mesh,v/2,False)-down),
        sense_fall50_ns=1e9*(cross(t,out,v/2,False)-up),
        sense_rise50_ns=1e9*(cross(t,out,v/2)-down),
        sense_fall80_20_ns=1e9*(cross(t,out,v*.2,False)-cross(t,out,v*.8,False)),
        sense_rise20_80_ns=1e9*(cross(t,out,v*.8)-cross(t,out,v*.2)),
        sense_fall_to10_ns=1e9*(cross(t,out,v*.1,False)-up),
        sense_rise_to90_ns=1e9*(cross(t,out,v*.9)-down),
        peak_mesh_mA=float(1e3*np.max(np.abs(i))),peak_rx_supply_mA=float(-1e3*irx.min()),
        abs_charge_cycle_pC=charge*1e12,
        avg_abs_current_uA_at_3us=charge*1e6/3.e-6,
        energy_supply_window_pJ=-v*np.trapezoid(idd+irx+icl,t)*1e12,
        first_order_spread_mV=float(1e3*spread*np.max(abs(i))))
def main():
    ap=ArgumentParser()
    ap.add_argument('modal',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('--out-ff',type=float,default=25.0)
    args=ap.parse_args()
    d=json.loads(args.modal.read_text())
    work=args.dest.resolve()
    work.mkdir(exist_ok=True,parents=True)
    results={'grid_hash':d['grid_hash'],'load_per_output_fF':args.out_ff,'cases':[]}
    a=d['cases'][1]
    exp=simulate(work,a,'explicit',args.out_ff,True)
    agg=simulate(work,a,'audit',args.out_ff)
    diffs={}
    for j in (3,4,5,7,8):
        ta=np.arange(0,419e-9,1.e-10)
        ref=np.interp(ta,exp[:,0],exp[:,j]); trial=np.interp(ta,agg[:,0],agg[:,j])
        diffs[str(j)]=float(np.max(np.abs(ref-trial)))
    print('Four explicit receivers vs scaled',diffs,flush=True)
    assert diffs['3']<.002 and diffs['4']<.005
    results['explicit_vs_scaled_max_abs_SI']=diffs
    for a in d['cases']:
        name=f"{a['corner']}_{a['screen']}"
        data=simulate(work,a,name,args.out_ff)
        r=summarize(data,a)
        print(name,r,flush=True)
        results['cases'].append(dict(name=name,**r))
    (work/'transient.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
