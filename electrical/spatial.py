#!/usr/bin/env python3
"""Small-signal spatial correction to the nonlinear common-mode PSP waveform.

At each frequency the charge-weighted average of a shunt RC network is I/(s*C).
Subtract that common term before applying the linear transfer to the simulated
injection current. Restore the nonlinear common voltage from SPICE afterwards.
This is a perturbation estimate, not a nonlinear distributed transistor solution.
"""
import argparse,csv,json
from pathlib import Path
import numpy as np
from modal import model
from transient import cross

def measure(c,data,vdd,output,nfft):
    f0=1.e6
    ts=np.arange(nfft)*(420.e-9/nfft)
    freq=np.fft.rfftfreq(nfft,ts[1])
    assert data[-1,0]>=ts[-1]
    center=np.interp(ts,data[:,0],data[:,3])
    current=np.interp(ts,data[:,0],data[:,5])
    spec=np.fft.rfft(current)
    ct=c['total_ac_pF']*1.e-12
    p=c['parameters']
    # Diagnostic frequencies above 1 GHz resolve the transition edges in this
    # RC model. They do not include inductance and do not set an operating rate.
    samples=np.geomspace(f0,freq[-1],33)
    Z=[]
    splits=[]
    for f in samples:
        drive,edge,split=model(1000,p,f)
        Z.append(edge-1/(2j*np.pi*f*ct))
        splits.append(split)
    Z=np.asarray(Z)
    splits=np.asarray(splits)
    assert np.max(abs(splits.sum(axis=1)-1))<1.e-10
    # Compare 16 independent midpoint solves with the coarser interpolation.
    error=np.max(abs((Z[::2][1:]+Z[::2][:-1])/2-Z[1::2]))
    logf=np.log(samples)
    arg=np.log(np.maximum(freq,f0))
    rise=[];fall=[];local_peak=[];hi=[];lo=[]
    envelope_lo=np.full(nfft,np.inf);envelope_hi=-envelope_lo
    inj=[]
    def transient(v):
        H=np.interp(arg,logf,v)
        H[0]=H[0].real
        # The Nyquist bin of a real-valued series has zero imaginary part.
        H[-1]=H[-1].real
        return np.fft.irfft(H*spec,nfft)
    paths=np.zeros((len(ts),3))
    for j in range(splits.shape[1]):
        inj.append(transient(splits[:,j]))
    inj=np.array(inj)
    assert np.max(abs(inj.sum(axis=0)-current))<1.e-10
    for j in range(1000):
        dv=transient(Z[:,j])
        edge=center+dv
        if j in (0,499,999):paths[:,{0:0,499:1,999:2}[j]]=edge
        rise.append(cross(ts,edge,vdd/2)*1.e9)
        fall.append(cross(ts,edge,vdd/2,False)*1.e9)
        local_peak.append(np.max(abs(dv))*1.e3)
        hi.append(np.interp(190.e-9,ts,edge))
        lo.append(np.interp(410.e-9,ts,edge))
        envelope_lo=np.minimum(envelope_lo,dv)
        envelope_hi=np.maximum(envelope_hi,dv)
    span=(envelope_hi-envelope_lo)*1000
    assert max(lo)<vdd*.2 and min(hi)>vdd*.8
    tag=c['corner']+'_'+c['screen']
    with (output/('spatial_'+tag+'.csv')).open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(('row','rise50_abs_ns','fall50_abs_ns','max_deviation_from_common_mV','hi_190ns_V','lo_410ns_V'))
        w.writerows(zip(range(1000),rise,fall,local_peak,hi,lo,strict=True))
    ids=np.flatnonzero((((ts>=18.e-9)&(ts<=130.e-9))|((ts>=199.e-9)&(ts<=310.e-9))))[::4]
    np.savetxt(output/('spatial_time_'+tag+'.csv'),np.c_[ts*1e9,center,paths,span][ids],delimiter=',',fmt='%.9g',
            header='ns,common_V,row0_V,row499_V,row999_V,range_mV',comments='')
    return dict(case=tag,rows=len(rise),VDD=vdd,dt_ps=ts[1]*1.e12,
        nyquist_GHz=freq[-1]*1.e-9,max_16_midpoint_error_coarse_ohm=float(error),
        max_spread_mV=float(span.max()),max_spread_time_ns=float(ts[span.argmax()]*1.e9),
        rise50_range_ps=float(np.ptp(rise)*1000),fall50_range_ps=float(np.ptp(fall)*1000),
        minimum_high_V=float(min(hi)),maximum_low_V=float(max(lo)),unique_high_bits=1,unique_low_bits=1,
        max_injected_V4_mA=float(np.max(abs(inj))*1.e3),
        peak_each_V4_mA=(np.max(abs(inj),axis=1)*1.e3).tolist())
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,default=Path('build/transient_heavy'))
    p.add_argument('--output',type=Path,default=Path('reports/electrical'))
    a=p.parse_args();out=a.output
    modal=json.loads((out/'modal.json').read_text())
    heavy=json.loads((out/'heavy.json').read_text())
    assert heavy['grid_hash']==modal['grid_hash'] and heavy['load_per_output_fF']==150
    result=dict(layout_sha256=modal['layout_sha256'],method='Common-mode PSP plus linear AC deviations from the capacitance-weighted mean. 33 log-frequency solves, 16384 samples over 420 ns.',
                limits='Nominal linear tap loads, no mismatch or field solution at the die edges. Delay spread uses interpolation. Diagnostic RC spectrum, not an operating frequency or an EM qualification.',
                cases=[])
    for c,r in zip(modal['cases'],heavy['cases'],strict=True):
        assert c['corner']+'_'+c['screen']==r['name']
        raw=np.loadtxt(a.raw/(r['name']+'.dat'),skiprows=1)
        d=measure(c,raw,r['VDD'],out,16384)
        print(d['case'],round(d['max_spread_mV'],6),'mV,',round(d['rise50_range_ps'],5),'ps, peak on injection Via4',round(d['max_injected_V4_mA'],6),'mA',flush=True)
        result['cases'].append(d)
    (out/'spatial.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
