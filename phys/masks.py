#!/usr/bin/env python3
"""Compare masks across stream compression or removal of a separate /22 fill study.
All comparisons are in memory. No input file is overwritten.
"""
import argparse,hashlib,json
from pathlib import Path
import klayout.db as k
from compare import scan
FILL={(i,22) for i in (1,5,8,10,30,50,67,126,134)}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def layer(l,i):
    info=l.get_info(i)
    return (info.layer,info.datatype)
def counts(l):
    return {(c.name,layer(l,i)):c.shapes(i).size() for c in l.each_cell() for i in l.layer_indexes()
            if not c.shapes(i).is_empty()}
def compare(a,b,output,fill):
    x,y=scan(a),scan(b)
    assert x.dbu==y.dbu==.001 and x.top_cell().name==y.top_cell().name
    cells={c.name for c in x.each_cell()}
    extra={c.name for c in y.each_cell()}-cells
    removed={}
    if fill:
        assert not set(layer(x,i) for i in x.layer_indexes())&FILL
        for name in extra:
            c=y.cell(name)
            for i in y.layer_indexes():
                assert c.shapes(i).is_empty() or layer(y,i) in FILL
            assert all(inst.cell.name in extra for inst in c.each_inst())
        for i in list(y.layer_indexes()):
            m=layer(y,i)
            if m not in FILL:continue
            count=k.Region(y.top_cell().begin_shapes_rec(i)).size()
            assert count>0
            removed['%s/%s'%m]=count
            y.delete_layer(i)
        assert len(removed)==len(FILL)
        y.delete_cells([y.cell(n).cell_index() for n in extra])
    assert cells=={c.name for c in y.each_cell()}
    flags=(k.LayoutDiff.NoLayerNames|k.LayoutDiff.NoTextDetails|k.LayoutDiff.NoTextOrientation|
           k.LayoutDiff.BoxesAsPolygons|k.LayoutDiff.PathsAsPolygons|k.LayoutDiff.FlattenArrayInsts)
    raw=k.LayoutDiff().compare(x.top_cell(),y.top_cell(),flags,0)
    xc,yc=counts(x),counts(y)
    diff=[dict(cell=c,mask='%s/%s'%m,original=xc.get((c,m),0),comparison=yc.get((c,m),0))
          for c,m in sorted(set(xc)|set(yc)) if xc.get((c,m),0)!=yc.get((c,m),0)]
    same=raw or k.LayoutDiff().compare(x.top_cell(),y.top_cell(),flags|k.LayoutDiff.IgnoreDuplicates,0)
    result=dict(inputs=[dict(path=str(p),sha256=sha(p)) for p in (a,b)],tool='KLayout '+k.__version__,
        tolerance_nm=0,compared_cells=len(cells),additional_fill_cells=sorted(extra),additional_fill_masks=removed,
        identical_including_multiplicity=raw,matching_masks_ignoring_identical_duplicates=same,
        cells_with_different_record_counts=diff)
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps(result,indent=2)+'\n')
    print('Layouts',len(cells),'cells, identical counts and coordinates',raw,'same unique geometry',same,
          'changed counts',len(diff),'fill boxes',removed)
    assert same, 'different mask geometry, text or hierarchy'
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('original',type=Path);p.add_argument('other',type=Path);p.add_argument('report',type=Path)
    p.add_argument('--fill',action='store_true')
    a=p.parse_args();compare(a.original,a.other,a.report,a.fill)
