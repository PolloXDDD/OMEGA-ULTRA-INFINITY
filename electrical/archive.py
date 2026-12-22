#!/usr/bin/env python3
"""Publish portable decks, raw ngspice traces and current screening.
Recover the captured files from a fresh checkout with --restore.
"""
import argparse,gzip,hashlib,json,os,re
from pathlib import Path
import numpy as np

ROOT=Path('reports/electrical')
DEST=ROOT/'waves'
BUILD=Path('build')
GROUPS={'typical':'transient_typical','heavy':'transient_heavy','path':'path'}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return json.loads((ROOT/(name+'.json')).read_text())
def write(name,obj):(ROOT/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
def current(data,case,load):
    # One charge/discharge pair. DRIVE can toggle every 1 us on the 1 MHz
    # reference clock, faster than the one pair per 3 us of minimum wait pulses.
    # Integrate the transition window only. No leakage extension or waveform
    # extrapolation beyond it, no assumption that the output stacks share equally.
    t,i=data[:,0],data[:,5]
    charge=np.trapezoid(abs(i),t)
    square=np.trapezoid(i*i,t)
    peak=max(abs(i))*1000
    fraction=max(case['current_split'])
    assert abs(sum(case['current_split'])-1)<1.e-9
    return dict(per_output_fF=load,peak_mA=peak,charge_abs_pC=charge*1.e12,
        max_injection_fraction_1MHz=fraction,estimated_peak_on_one_V4_mA=peak*fraction,
        estimates=[dict(period_us=u,mean_abs_uA=charge*1.e12/u,
            rms_uA=1.e6*np.sqrt(square/(u*1.e-6)),
            max_V4_mean_abs_uA=charge*1.e12/u*fraction,
            max_V4_rms_uA=1.e6*np.sqrt(square/(u*1.e-6))*fraction) for u in (2,3)])
def pack():
    modal=read('modal')
    paths=read('paths')['experiments']
    cases={c['corner']+'_'+c['screen']:c for c in modal['cases']}
    index={'format':'ngspice wrdata, whitespace columns, time in s, voltages in V, currents in A',
           'grid_hash':modal['grid_hash'],'runs':[]}
    assert modal['injections']==16
    j=dict(layout_sha256=modal['layout_sha256'],reference='SG13G2 Process Specification Rev. 1.2, table 2.15 and A.v, 11 years at 105 C',
           reference_bus_M4_mA=2*2.42,reference_narrow_M5_mA=.6,reference_single_V4_mA=.4,
           method='PSP common drive, 420 ns integration per pulse pair. V4 estimates use the 1 MHz AC current split. Compare pulse, mean absolute and RMS separately. No foundry pulse derating, thermal, EM or IR-drop qualification.',
           cases=[])
    replacements={str(Path(os.environ[k]).resolve()):'@'+k+'@' for k in ['PDK_ELECTRICAL','OSDI_DIR']}
    for group,folder in GROUPS.items():
        work=BUILD/folder
        dest=DEST/group
        dest.mkdir(parents=True,exist_ok=True)
        if group!='path':
            s=read(group)
            assert json.loads((work/'transient.json').read_text())==s
            names={c['name'] for c in s['cases']}|{'audit','explicit'}
        else:names={c['name'] for c in paths}
        for name in sorted(names):
            deck=(work/(name+'.cir')).read_text()
            for old,new in replacements.items():
                assert old in deck
                deck=deck.replace(old,new)
            assert '/workspace/' not in deck
            deckfile=dest/(name+'.cir.in')
            deckfile.write_text(deck)
            raw=(work/(name+'.dat')).read_bytes()
            data=np.loadtxt(work/(name+'.dat'),skiprows=1)
            assert np.all(np.isfinite(data)) and np.min(np.diff(data[:,0]))>0
            if group=='path':
                assert len(data)==next(c['rows'] for c in paths if c['name']==name)
            elif name in cases:
                stored=next(c for c in s['cases'] if c['name']==name)
                d=current(data,cases[name],s['load_per_output_fF'])
                assert abs(stored['peak_mesh_mA']-d['peak_mA'])<1.e-9
                j['cases'].append(dict(name=name,**d))
            packed=gzip.compress(raw,compresslevel=9,mtime=0)
            (dest/(name+'.dat.gz')).write_bytes(packed)
            index['runs'].append(dict(group=group,name=name,rows=len(data),
                  columns=raw.splitlines()[0].decode().split(),trace_sha256=sha(raw),deck_sha256=sha(deckfile.read_bytes())))
    assert len(index['runs'])==22
    j['largest_estimated_V4_mA']=max(d['estimated_peak_on_one_V4_mA'] for d in j['cases'])
    j['largest_total_peak_mA']=max(d['peak_mA'] for d in j['cases'])
    write('current',j)
    write('waveforms',index)
    print('Archived',len(index['runs']),'runs with',sum(c['rows'] for c in index['runs']),'points.')
def restore():
    index=read('waveforms')
    for run in index['runs']:
        group=run['group']
        work=BUILD/'replay'/GROUPS[group]
        work.mkdir(exist_ok=True,parents=True)
        src=DEST/group
        name=run['name']
        raw=gzip.decompress((src/(name+'.dat.gz')).read_bytes())
        deck=(src/(name+'.cir.in')).read_text()
        assert sha(raw)==run['trace_sha256'] and sha(deck.encode())==run['deck_sha256']
        for key in ('OSDI_DIR','PDK_ELECTRICAL'):
            if key in os.environ:deck=deck.replace('@'+key+'@',str(Path(os.environ[key]).resolve()))
        (work/(name+'.dat')).write_bytes(raw)
        (work/(name+'.cir')).write_text(deck)
        if group!='path':(work/'transient.json').write_bytes((ROOT/(group+'.json')).read_bytes())
    print('Verified decks and restored',len(index['runs']),'raw traces under build/replay.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--restore',action='store_true')
    if p.parse_args().restore:restore()
    else:pack()
