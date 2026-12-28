#!/usr/bin/env python3
"""Sensitivity test of SG13G2 density with a published die as surroundings.

This is area arithmetic. It does not modify the reference OASIS or create a
wrapper. Keep all coverage outside the rectangular site. Inside, substitute
our filled drawing for M1..M5 and active. Use actual top-level Metal2 of
the thick-metal pair for a separate integration coverage comparison.
"""
import argparse
import hashlib
import json
from pathlib import Path
import os
import klayout.db as k
from coverage import digest

REFERENCE='3cbd710da54f935c5896fb3715896cdfc5e179a53e672074f867e84278a493df'
SLOT=k.Box(1850880,1942920,3140160,2653560)
CHIP=k.Box(0,0,3600000,5000000)
SIZE=800000
STEP=SIZE//2
LAYERS={'Activ':1,'Metal1':8,'Metal2':10,'Metal3':30,'Metal4':50,'Metal5':67}
WINDOWS=[k.Box(x,y,x+SIZE,y+SIZE) for x in range(0,CHIP.width()-SIZE+1,STEP)
         for y in range(0,CHIP.height()-SIZE+1,STEP) if k.Box(x,y,x+SIZE,y+SIZE).overlaps(SLOT)]
assert len(WINDOWS)==20
BOUNDS=k.Box(min(w.left for w in WINDOWS),min(w.bottom for w in WINDOWS),
             max(w.right for w in WINDOWS),max(w.top for w in WINDOWS))

def read(file):
    opts=k.LoadLayoutOptions()
    lookup=k.LayerMap()
    pairs=[(39,4),(134,0)]
    pairs.extend((m,d) for m in LAYERS.values() for d in ([0,20,22] if m==1 else [0,22,24]))
    for n,mask in enumerate(pairs):lookup.map(k.LayerInfo(*mask),n)
    opts.set_layer_map(lookup,False)
    ly=k.Layout()
    ly.read(str(file),opts)
    assert ly.dbu==.001 and len(ly.top_cells())==1
    return ly

def area(ly,m,clip):
    top=ly.top_cell()
    def get(d):
        return k.Region(top.begin_shapes_rec_overlapping(ly.layer(m,d),clip))
    shapes=get(0)+get(22)
    if m==1:shapes+=get(20)
    else:shapes-=get(24)
    return (shapes & k.Region(clip)).merged()

def baseline(reference,output):
    assert digest(reference)==REFERENCE
    ref=read(reference)
    root=ref.top_cell()
    assert k.Region(root.begin_shapes_rec(ref.layer(39,4))).bbox()==CHIP
    tm2=k.Region(root.shapes(ref.layer(134,0)))&k.Region(SLOT)
    data=dict(reference_sha256=REFERENCE,top=root.name,die_nm=[CHIP.width(),CHIP.height()],
        wrapper_TopMetal2_drawing_pct=100*tm2.area()/SLOT.area(),windows=[dict(x=w.left,y=w.bottom) for w in WINDOWS],
        layers={})
    for name,mask in LAYERS.items():
        print('Read reference',name,flush=True)
        shapes=area(ref,mask,BOUNDS)
        data['layers'][name]=[dict(window_nm2=shapes.area(w),replaced_nm2=shapes.area(w&SLOT)) for w in WINDOWS]
        del shapes
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data,indent=2)+'\n')

def compare(source,layout,output):
    ref=json.loads(source.read_text())
    placement=json.loads(Path('reports/placement.json').read_text())['cases']['6x4']
    assert ref['reference_sha256']==REFERENCE
    assert placement['orient']=='FN' and placement['origin_nm']==[SLOT.left,SLOT.bottom]
    assert placement['size_nm']==[SLOT.width(),SLOT.height()]
    assert ref['windows']==[dict(x=w.left,y=w.bottom) for w in WINDOWS]
    study=read(layout)
    site=k.Box(0,0,SLOT.width(),SLOT.height())
    # DEF FN reflects the local x axis coordinate about the centre of the site.
    move=k.Trans(k.Trans.M90,SLOT.right,SLOT.bottom)
    assert move*site==SLOT
    results={}
    for name,mask in LAYERS.items():
        shapes=area(study,mask,site).transformed(move)
        lo,hi=(25,65) if mask==1 else (25,75)
        values=[]
        for w,row in zip(WINDOWS,ref['layers'][name],strict=True):
            before=row['window_nm2']
            added=shapes.area(w)
            after=before-row['replaced_nm2']+added
            ratio=100*after/w.area()
            values.append(dict(x_nm=w.left,y_nm=w.bottom,before_pct=100*before/w.area(),
                added_nm2=added,after_pct=ratio,within_limits=lo<=ratio<=hi))
        results[name]=dict(limits_pct=[lo,hi],minimum_pct=min(r['after_pct'] for r in values),
                          maximum_pct=max(r['after_pct'] for r in values),windows=values)
        print(name,results[name]['minimum_pct'],results[name]['maximum_pct'],flush=True)
    record=dict(study_sha256=digest(layout),context_sha256=digest(source),width_nm=SIZE,step_nm=STEP,
        site_nm=[SLOT.left,SLOT.bottom,SLOT.right,SLOT.top],orientation=placement['orient'],
        method='Historical surroundings only. Substitute filled material areas inside the site. Do not reuse any historical signal or power connectivity. No new routing or fill across boundaries.',
        checks=len(WINDOWS)*len(results),outside=sum(not r['within_limits'] for s in results.values() for r in s['windows']),
        layers=results)
    output.write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':
    default=Path(os.getenv('TT_INTEGRATION_DIR','build/shuttle-sources'))/'reference/release/v.1.0.0/gds/TT2609.oas'
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=default)
    p.add_argument('--read-reference',action='store_true')
    p.add_argument('--areas',type=Path,default=Path('reports/fill/reference.json'))
    p.add_argument('--study',type=Path,default=Path('study/omega_fill_study.oas'))
    p.add_argument('--output',type=Path,default=Path('reports/fill/context.json'))
    args=p.parse_args()
    if args.read_reference:baseline(args.source,args.areas)
    else:compare(args.areas,args.study,args.output)
