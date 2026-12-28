#!/usr/bin/env python3
"""Build a temporary SG13G2 wrapper test. Never deliver this as a TT macro.

Use a synthetic seal ring only to supply the hole required by the unmodified
shuttle fill macros. Discard the wrapper after transferring the /22 shapes.
Power option adds the projected HP4 upper straps, never a pin to the mesh.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import klayout.db as k

NAME = 'OMEGA_TT26_POWER_TEST'
TOP = 'tt_um_polloxddd_omega'
W,H = 1289280,710640
TARGETS = (1,5,8,10,30,50,67,126,134)
FRAME = k.Box(0,0,W,H)

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def write(ly,file):
    file.parent.mkdir(parents=True,exist_ok=True)
    opt=k.SaveLayoutOptions()
    opt.set_format_from_filename(str(file))
    opt.gds2_write_timestamps=False
    opt.oasis_compression_level=0
    opt.gds2_max_cellname_length=128
    ly.write(str(file),opt)

def add_power(ly,lef):
    assert ly.find_layer(134,0) is None and ly.find_layer(133,0) is None
    top=ly.top_cell()
    c=ly.create_cell(NAME)
    top.insert(k.CellInstArray(c.cell_index(),k.Trans()))
    wires=c.shapes(ly.layer(134,0))
    vias=c.shapes(ly.layer(133,0))
    # The FN mirror has its power switch on the side of local x=0.
    # Stop at the right edge of the last VDPWR pin. VGND crosses the slot.
    gds_ports={sh.bbox().to_s() for sh in top.shapes(ly.layer(126,2)).each()}
    for name,base,n,width,rows in [('VDPWR',77490,8,25000,12),('VGND',37800,9,10000,5)]:
        sec=lef.read_text().split('  PIN '+name+'\n')[1].split('  END '+name)[0]
        pins=[k.Box(*[round(1000*float(x)) for x in row.split()]) for row in re.findall('RECT ([.0-9 ]+) ;',sec)]
        assert len(pins)==16 and all(r.width()==2200 for r in pins)
        for r in pins:gds_ports.remove(r.to_s())
        end=W if name=='VGND' else max(r.right for r in pins)
        for i in range(n):
            y=base+79380*i
            wires.insert(k.Box(0,y-width//2,end,y+width//2))
            if name=='VGND':
                for d in (-15000,15000):
                    wires.insert(k.Box(0,y+d-5000,W,y+d+5000))
            for r in pins:
                x=r.center().x
                for j in range(rows):
                    cy=y+(2*j+1-rows)*980
                    cut=k.Box(x-450,cy-450,x+450,cy+450)
                    assert (cut&r)==cut
                    vias.insert(cut)
    assert not gds_ports and vias.size()==2256 and wires.size()==35

def prepare(gds,directory,power,margin):
    ly=k.Layout()
    ly.read(str(gds))
    assert ly.dbu==.001 and ly.top_cell().name==TOP and ly.top_cell().bbox()==FRAME
    if power:
        add_power(ly,Path('lef')/(TOP+'.lef'))
    core=ly.top_cell()
    write(ly,directory/'bare.gds')
    wrapper=ly.create_cell('OMEGA_FILL_DOMAIN')
    wrapper.insert(k.CellInstArray(core.cell_index(),k.Trans()))
    ring=k.Region(FRAME)-k.Region(FRAME.enlarged(-margin))
    wrapper.shapes(ly.layer(39,0)).insert(ring)
    write(ly,directory/'wrapper.gds')

def transfer(gds,directory,power,margin,output):
    ly=k.Layout()
    ly.read(str(directory/'bare.gds'))
    top=ly.top_cell()
    assert (ly.cell(NAME) is not None)==power and ly.find_layer(39,0) is None
    result=k.Layout()
    result.read(str(directory/'combined.gds'))
    wrapper=result.top_cell()
    assert wrapper.name=='OMEGA_FILL_DOMAIN'
    measurements={}
    for mask in TARGETS:
        src=result.find_layer(mask,22)
        assert ly.find_layer(mask,22) is None
        actual=k.Region() if src is None else k.Region(wrapper.begin_shapes_rec(src))
        counts=Counter()
        cell=ly.create_cell('OMEGA_FILL_'+str(mask))
        for p in actual.each():
            r=p.bbox()
            assert r.area()==p.area() and (FRAME&r)==r
            counts[r.to_s()]+=1
            cell.shapes(ly.layer(mask,22)).insert(r)
        if counts:
            top.insert(k.CellInstArray(cell.cell_index(),k.Trans()))
        else:
            ly.delete_cell(cell.cell_index())
        measurements[str(mask)+'/22']=dict(count=actual.size(),area_nm2=actual.area())
        assert all(x==1 for x in counts.values())
    assert ly.top_cell()==top and top.bbox()==FRAME
    write(ly,output)
    # Read back each mask, including rectangle multiplicities.
    chk=k.Layout()
    chk.read(str(output))
    for mask in TARGETS:
        def records(db):
            return Counter(p.bbox().to_s() for p in k.Region(db.top_cell().begin_shapes_rec(db.layer(mask,22))).each())
        assert records(result)==records(chk)
    rec=dict(source_sha256=digest(gds),layout_sha256=digest(output),synthetic_seal_inset_nm=margin,
             projected_upper_power=power,rectangles=sum(r['count'] for r in measurements.values()),
             layers=measurements,matched_shuttle_fill_rectangles=True)
    print(json.dumps(rec,indent=2))
    (directory/'transfer.json').write_text(json.dumps(rec,indent=2)+'\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage',choices=['prepare','transfer'])
    ap.add_argument('dir',type=Path)
    ap.add_argument('target',type=Path)
    ap.add_argument('--gds',type=Path,default=Path('gds')/(TOP+'.gds'))
    ap.add_argument('--power',action='store_true')
    ap.add_argument('--margin',type=int,default=3200)
    a=ap.parse_args()
    args=(a.gds,a.dir,a.power,a.margin)
    if a.stage=='prepare':prepare(*args)
    else:transfer(*args,a.target)
