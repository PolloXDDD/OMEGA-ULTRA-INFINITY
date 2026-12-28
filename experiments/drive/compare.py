#!/usr/bin/env python3
"""Compare the two extracted exciters with the same grid and load test.

Use the reference 230 nm nMOS and the 600 nm nMOS, each on its own physical
output comb and RC access estimate. Preserve the raw samples of the paired
test. Only the second circuit is part of the delivered 6 × 4 macro.
"""
from pathlib import Path
import argparse,gzip,io,json,os,sys
import numpy as np
sys.path.append('electrical')
import frontend
from frontend import sha
from current_paths import extract,refinement,measure
from transient import simulate,circuit,summarize,P,OSDI

def read(path):
    return json.loads(path.read_text())

def one(label,front,schematic,modal,archive,review):
    layout=front/'frontend.gds'
    geom=read(front/'geometry.json')['streams'][0]
    devices=read(front/'cells.json')
    extracted=front/'lvs.extracted.cir'
    frontend.SCHEMATIC=schematic
    frontend.CELLS=front/'cells.json'
    frontend.models.cache_clear()
    assert 'Netlists match.' in (front/'lvs.log').read_text()
    assert devices['extracted_sha256']==sha(extracted)
    for name in ['OMEGA_TX','OMEGA_RX']:
        assert devices[name]==frontend.normalize(extracted,name)
    out_n=next(r for r in devices['OMEGA_TX'] if r['name']=='MNX')
    assert (out_n['l_nm'],out_n['ng'])==({'original':230,'revised':600}[label],8)
    model=read(modal)
    assert geom['sha256']==model['layout_sha256']==sha(layout)
    assert geom['grid_hash_sorted_nm']==model['grid_hash']
    body=dict(layout_sha256=sha(layout),extracted_sha256=sha(extracted),devices_sha256=sha(front/'cells.json'),
        draw_grid_sha256=model['grid_hash'],discharge_length_nm=out_n['l_nm'],
        model_sha256=sha(modal),cases={})
    shape=extract(layout)
    folder=archive/label
    folder.mkdir(parents=True,exist_ok=True)
    work=Path('build/drive-comparison')/label
    work.mkdir(parents=True,exist_ok=True)
    for index in (0,3,4):
        tech=model['cases'][index]
        key=tech['corner']+'_'+tech['screen']
        levels,shares,centers=refinement(shape,tech['corner'])
        template=folder/(key+'.cir.in')
        wave=folder/(key+'.dat.gz')
        deck=circuit(tech,key,280).replace(str(P),'@PDK_ELECTRICAL@').replace(str(OSDI),'@OSDI_DIR@')
        if not review:
            simulate(work,tech,key,280)
            template.write_text(deck)
            wave.write_bytes(gzip.compress((work/(key+'.dat')).read_bytes(),mtime=0))
        assert deck==template.read_text()
        data=np.loadtxt(io.BytesIO(gzip.decompress(wave.read_bytes())),skiprows=1)
        results=summarize(data,tech)
        paths=measure(wave,shares,centers)
        high=float(data[:,5].max()*1000)
        low=float(-data[:,5].min()*1000)
        print(label,key,high,low,paths['groups']['Contact']['peak_mA'],flush=True)
        body['cases'][key]=dict(deck_sha256=sha(template),wave_sha256=sha(wave),charge_mA=high,discharge_mA=low,
            channel_load_fF=280,estimates=results,partitions=levels,branch_peaks=paths['groups'])
    return body

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--revised',type=Path,default=Path('reports/drive/revised/block'))
    ap.add_argument('--schematic',type=Path,default=Path('experiments/drive/physical/analog.cdl'))
    ap.add_argument('--output',type=Path,default=Path('reports/drive'))
    ap.add_argument('--review',action='store_true')
    args=ap.parse_args()
    baseline=Path('experiments/drive/reference')
    combined={}
    for label,front,schematic in [('original',baseline,baseline/'analog.cdl'),('revised',args.revised,args.schematic)]:
        combined[label]=one(label,front,schematic,args.output/label/'modal.json',args.output,args.review)
    assert combined['original']['draw_grid_sha256']==combined['revised']['draw_grid_sha256']
    assert read(baseline/'cells.json')['OMEGA_RX']==read(args.revised/'cells.json')['OMEGA_RX']
    for name,row in combined['revised']['cases'].items():
        assert row['discharge_mA']<combined['original']['cases'][name]['discharge_mA']
        assert max(row['estimates'][s] for s in ('sense_fall80_20_ns','sense_rise20_80_ns'))<2.5074
    dest=args.output/'comparison.json'
    if not args.review:
        dest.write_text(json.dumps(combined,indent=2)+'\n')
    assert combined==read(dest)

if __name__=='__main__':main()
