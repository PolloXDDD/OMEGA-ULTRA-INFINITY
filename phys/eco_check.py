#!/usr/bin/env python3
"""Independently check additions to M2 and Via1 on the two physical GDS streams.

Use only polygon unions, not DEF metal declarations. For each new conductor
the layout must contain all additions, no old metal may disappear, and every
Via1 cut must touch the continuous, intended M1 rail. The regular GDS graph
audit and IHP LVS independently check net identity.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import zipfile
import klayout.db as k

def digest(data):
    return hashlib.sha256(data).hexdigest()

def layer(layout,num):
    return k.Region(layout.top_cell().begin_shapes_rec(layout.layer(num,0))).merged()

def run(before,after,plan):
    orig=k.Layout()
    orig.read_bytes(before)
    eco=k.Layout()
    eco.read_bytes(after)
    assert orig.dbu==eco.dbu==.001 and orig.top_cell().name==eco.top_cell().name
    m2=k.Region()
    cuts=k.Region()
    rails=k.Region()
    count={'VGND':0,'VDPWR':0}
    for ln in plan.decode().splitlines():
        net,x,y,yy=ln.split()
        x,y,yy=map(int,(x,y,yy))
        assert 2880+145<=x<=759360-145 and 3780<=y<yy<=706860
        assert y%3780==0 and (yy-y)%7560==0
        assert net==('VGND' if y%7560 else 'VDPWR')
        count[net]+=1
        m2.insert(k.Box(x-130,y-150,x+130,yy+150))
        for t in range(y,yy+1,7560):
            cuts.insert(k.Box(x-95,t-95,x+95,t+95))
    for y in range(3780,706861,3780):
        rails.insert(k.Box(2880,y-220,759360,y+220))
    result=dict(original_gds_sha256=digest(before),gds_sha256=digest(after),
        plan_sha256=digest(plan),nets=count,rail_count=rails.size(),straps=m2.size(),cuts=cuts.size(),
        comparison='Integer nm polygon unions in the core. M1, Via1, M2 and the original M1 rail footprints.',
        layers={})
    assert m2.merged().size()==m2.size() and cuts.merged().size()==cuts.size()
    assert (cuts-rails).is_empty() and (cuts-m2).is_empty()
    region=k.Box(0,0,800000,710640)
    for mask,add in [(10,m2),(19,cuts),(8,k.Region())]:
        a=layer(orig,mask)
        b=layer(eco,mask)
        if mask==8:assert (rails-b).is_empty()
        if mask==10:
            result['left_strip_pct']={tag:100*q.area(region)/region.area() for tag,q in [('before',a),('after',b)]}
            assert (a.sized(240)&add).is_empty() and add.space_check(210).is_empty()
        extra=b-a
        assert (a-b).is_empty() and (extra^add).is_empty() and extra.area()==add.area()
        result['layers'][str(mask)]=dict(original_nm2=a.area(),revised_nm2=b.area(),added_nm2=extra.area(),
                                        missing_nm2=0,unexpected_nm2=0)
    return result

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--output',type=Path,default=Path('reports/power/geometry_delta.json'))
    a=args.parse_args()
    file=Path('gds/tt_um_polloxddd_omega.gds')
    with zipfile.ZipFile('reports/drive/revised/6x4-revised.zip') as z:
        before=z.read(str(file))
    plan=gzip.decompress(Path('reports/power/bridges.tsv.gz').read_bytes())
    record=run(before,file.read_bytes(),plan)
    a.output.write_text(json.dumps(record,indent=2)+'\n')
    print(record['left_strip_pct'],record['straps'],record['cuts'])
