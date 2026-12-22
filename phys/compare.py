"""Compare the entire hierarchy in GDSII vs OASIS at zero coordinate tolerance."""
import hashlib,json,argparse
from pathlib import Path
import klayout.db as k

def scan(path):
    l=k.Layout()
    l.read(str(path))
    assert len(l.top_cells())==1
    return l

def compare(path1,path2,report):
    a,b=scan(path1),scan(path2)
    assert a.dbu==b.dbu==.001
    assert a.top_cell().name==b.top_cell().name
    assert {c.name for c in a.each_cell()}=={c.name for c in b.each_cell()}
    diff=k.LayoutDiff()
    flags=(diff.NoLayerNames|diff.NoTextDetails|diff.NoTextOrientation|
            diff.BoxesAsPolygons|diff.PathsAsPolygons|diff.FlattenArrayInsts)
    result=diff.compare(a.top_cell(),b.top_cell(),flags,0)
    info=dict(files=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (path1,path2)],
          tool='KLayout LayoutDiff '+k.__version__,top=a.top_cell().name,
          cells=a.cells(),tolerance_nm=0,identical=result,
          comparison='All referenced cells by name, coordinates, shapes, references and texts. Ignore layer names and text presentation. Expand arrays and compare paths/boxes as polygons.')
    report.write_text(json.dumps(info,indent=2)+'\n')
    if not result: raise ValueError('GDSII and OASIS differ')
    print(f'Matched {a.cells()} cells, zero nm tolerance')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('gds',type=Path)
    ap.add_argument('oas',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    compare(args.gds,args.oas,args.output)
