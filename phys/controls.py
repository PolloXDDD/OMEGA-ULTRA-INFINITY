#!/usr/bin/env python3
"""Fail if deliberately damaged copies escape the audit. No mutation of a delivery file."""
import argparse,hashlib,json,tempfile
from pathlib import Path
import klayout.db as k
import metrology
from trace import extract

def misplaced_cut(l):
    # Move (500,500) onto (499,500), preserving the number and area of via polygons.
    array=l.cell('OMEGA_GRID_1000X1000')
    i,=[i for i in array.each_inst() if i.cell.name=='OMEGA_CROSS_V4']
    i.delete()
    def put(x,y,w,h):
        array.insert(k.CellInstArray(l.cell('OMEGA_CROSS_V4').cell_index(),
            k.Trans(1104000+600*x,41895+630*y),k.Vector(600,0),k.Vector(0,630),w,h))
    put(0,0,1000,500)
    put(0,500,500,1)
    put(499,500,1,1)
    put(501,500,499,1)
    put(0,501,1000,499)

def bridge(l):
    # Short the vertical VDPWR bus (M2) to row 0 (M4).
    for m,r in [(29,95),(30,280),(49,95)]:
        l.top_cell().shapes(l.layer(m,0)).insert(k.Box(1104240-r,41895-r,1104240+r,41895+r))

def remove_tap(l):
    # Only the lead breaks. The metal track and its thousand intersections remain.
    y=41895+500*630
    shapes=l.cell('OMEGA_RX_1000').shapes(l.layer(50,0))
    lead,=[s for s in shapes.each() if s.bbox().right==1104000 and s.bbox().center().y==y]
    lead.delete()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check(original,output,net_dir=Path('build')):
    initial=digest(original)
    results=[]
    with tempfile.TemporaryDirectory(dir='build') as d:
        for mutation,expected in [(misplaced_cut,'missing or duplicate pair'),
                                  (bridge,'mesh to PDN short'),
                                  (remove_tap,'antenna diode not connected')]:
            layout=k.Layout()
            layout.read(str(original))
            f=Path(d)/(mutation.__name__+'.gds')
            mutation(layout)
            opt=k.SaveLayoutOptions()
            opt.gds2_write_timestamps=False
            layout.write(str(f),opt)
            del layout
            try:
                if mutation==misplaced_cut:metrology.inspect(f)
                else:extract(f,False,Path(d),net_dir)
            except (RuntimeError,ValueError) as e:
                if str(e)!=expected:raise
                print('Detected',mutation.__name__,e,flush=True)
                results.append(dict(mutation=mutation.__name__,rejected=True,reason=str(e),
                                    mutated_sha256=digest(f)))
            else:raise AssertionError('negative control escaped the audit')
    assert digest(original)==initial
    output.write_text(json.dumps(dict(original_sha256=initial,controls=results),indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--net-dir',type=Path,default=Path('build'))
    args=parser.parse_args()
    check(args.input,args.output,args.net_dir)
