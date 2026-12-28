#!/usr/bin/env python3
"""Sweep every full-height 800 µm strip on the 1 nm database grid.

Accumulate signed vertical polygon edges to obtain the covered height of
each x interval. A second cumulative sum integrates the exact union area.
The diagnostic uses the local density thresholds but a shorter window.
"""
from pathlib import Path
from argparse import ArgumentParser
import json
import klayout.db as k
import numpy as np
from coverage import digest

W,H=1289280,710640
WINDOW=800000

def profile(region):
    # KLayout orients outer hulls clockwise and holes counterclockwise.
    delta=np.zeros(W+1,dtype=np.int64)
    for poly in region.each_merged():
        for edge in poly.each_edge():
            if edge.dy()==0:continue
            assert edge.dx()==0,'strip integration requires Manhattan geometry'
            delta[edge.p1.x]+=edge.dy()
    height=np.cumsum(delta)
    assert height.min()>=0 and height.max()<=H and height[-1]==0
    area=np.cumsum(height)
    assert area[-1]==region.area()
    areas=area[WINDOW-1:W]-np.r_[0,area[:W-WINDOW]]
    assert len(areas)==W-WINDOW+1
    return areas

def describe(values,bounds):
    def at(index):
        value=int(values[index])
        return dict(x_nm=int(index),area_nm2=value,density_pct=100*value/(H*WINDOW))
    lo,hi=at(np.argmin(values)),at(np.argmax(values))
    return dict(minimum=lo,maximum=hi,within_limits=bool(bounds[0]<=lo['density_pct'] and hi['density_pct']<=bounds[1]))

def run(path,directory):
    baseline=json.loads((directory/'coverage.json').read_text())
    assert digest(path)==baseline['layout_sha256']
    layout=k.Layout()
    layout.read(str(path))
    top=layout.top_cell()
    assert layout.dbu==.001 and top.bbox()==k.Box(0,0,W,H)
    def region(layer,dt=0):
        i=layout.find_layer(layer,dt)
        return k.Region() if i is None else k.Region(top.begin_shapes_rec(i))
    result=dict(layout_sha256=digest(path),method='Signed edge integration of Manhattan polygon unions. Full-height diagnostic, shorter than a die-level 800 by 800 um window.',
        size_nm=[WINDOW,H],pitch_nm=1,positions=W-WINDOW+1,layers={})
    for name,record in baseline['layers'].items():
        if 'strips' not in record:continue
        mask=record['layer']
        drawing=region(mask)
        if mask==1:drawing+=region(1,20)
        else:drawing-=region(mask,24)
        drawing.merge()
        fill=region(mask,22).merged()
        assert (fill&drawing).is_empty()
        a=profile(drawing)
        b=a+profile(fill)
        for spot in record['strips']:
            assert b[spot['x_nm']]==spot['area_nm2']
        bounds=record['strip_bounds_pct']
        item=dict(bounds_pct=bounds,original=describe(a,bounds),combined=describe(b,bounds))
        result['layers'][name]=item
        lo=item['combined']['minimum']
        hi=item['combined']['maximum']
        print(name,lo['density_pct'],lo['x_nm'],hi['density_pct'],hi['x_nm'],flush=True)
    assert len(result['layers'])==6
    (directory/'strips.json').write_text(json.dumps(result,indent=2)+'\n')
    assert all(r['combined']['within_limits'] for r in result['layers'].values())

if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('layout',type=Path)
    ap.add_argument('directory',type=Path)
    args=ap.parse_args()
    run(args.layout,args.directory)
