#!/usr/bin/env python3
"""Measure mask coverage directly in nm² using integer polygon unions.

The IHP density deck remains authoritative. Here the same DRC limits are
read from its rule table. Extra translated strips exercise sensitivity to
the x offset at the real 710.64 µm macro height. There is no 800 µm square
entirely inside the macro, so these are cross-checks, not a die assessment.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import klayout.db as k

LAYERS=[('Activ',1,'AFil_g','AFil_g1'),('GatPoly',5,'GFil_g',None),
        ('Metal1',8,'M1_j','M1_k'),('Metal2',10,'Mn_j','Mn_k'),
        ('Metal3',30,'Mn_j','Mn_k'),('Metal4',50,'Mn_j','Mn_k'),
        ('Metal5',67,'Mn_j','Mn_k'),('TopMetal1',126,'TM1_c','TM1_d'),
        ('TopMetal2',134,'TM2_c','TM2_d')]

def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def audit(path,rules):
    ly=k.Layout()
    ly.read(str(path))
    cell=ly.top_cell()
    frame=cell.bbox()
    assert frame==k.Box(0,0,1289280,710640) and ly.dbu==.001
    area=frame.area()
    records={}
    def region(mask,dt):
        i=ly.find_layer(mask,dt)
        if i is None:return k.Region()
        return k.Region(cell.begin_shapes_rec(i))
    def measure(size,coverage,bounds):
        frac=coverage/size
        return dict(area_nm2=coverage,density_pct=100*frac,within_limits=bounds[0]<=frac<=bounds[1])
    assert rules['AFil_g_w']==rules['MFil_h_w']==800
    xs=[*range(0,frame.width()-800000,100000),frame.width()-800000]
    for name,mask,lo,hi in LAYERS:
        drawing=region(mask,0)
        if name=='Activ':drawing+=region(1,20)
        slits=region(mask,24) if 'Metal' in name else k.Region()
        drawing=(drawing-slits).merged()
        fill=region(mask,22).merged()
        assert (fill&drawing).is_empty() and (fill&slits).is_empty()
        limits=[rules[lo],rules[hi] if hi else 1.]
        full=drawing+fill
        before=drawing.area()
        after=before+fill.area()
        assert full.bbox().empty() or (full.bbox()&frame)==full.bbox()
        row=dict(layer=mask,global_bounds_pct=[100*x for x in limits],
                 original=measure(area,before,limits),added_nm2=after-before,combined=measure(area,after,limits))
        if mask==1 or name.startswith('Metal'):
            low,high=('AFil_g2','AFil_g3') if mask==1 else ('MFil_h','MFil_k')
            bounds=[rules[low],rules[high]]
            row['strip_bounds_pct']=[100*x for x in bounds]
            row['strips']=[]
            for x in xs:
                box=k.Box(x,0,x+800000,frame.height())
                value=drawing.area(box)+fill.area(box)
                row['strips'].append(dict(x_nm=x,**measure(box.area(),value,bounds)))
        records[name]=row
        print(f'{name:10} {100*before/area:6.3f}% + {100*(after-before)/area:6.3f}% = {100*after/area:6.3f}%',flush=True)
    return dict(layout_sha256=digest(path),area_nm2=area,strip_dimensions_nm=[800000,frame.height()],
        method='Independent integer polygon area. Six overlapping full-height strips are a sensitivity check.',
        rules_sha256=digest(TABLE),layers=records,
        outside_before=[n for n,r in records.items() if not r['original']['within_limits']],
        outside_after=[n for n,r in records.items() if not r['combined']['within_limits']],
        outside_strips=[n for n,r in records.items() if any(not s['within_limits'] for s in r.get('strips',[]))])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('layout',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    TABLE=Path(os.environ['PDK_ROOT'])/'ihp-sg13g2/libs.tech/klayout/tech/drc/rule_decks/sg13g2_tech_default.json'
    data=audit(args.layout,json.loads(TABLE.read_text())['drc_rules'])
    args.output.write_text(json.dumps(data,indent=2)+'\n')
    assert not data['outside_after'] and not data['outside_strips']
