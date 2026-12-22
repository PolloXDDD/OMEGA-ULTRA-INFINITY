#!/usr/bin/env python3
"""Independent gdstk reader. Does not import KLayout, the DEF or the generator.
Inspect physical polygons expanded from the unique root, ignoring all names and labels.
"""
from pathlib import Path
import argparse, hashlib, json, time
import gdstk
import numpy as np

def require(ok,msg):
    if not ok: raise ValueError(msg)

def rectangles(top,layer,xmin,ymin):
    polys=top.get_polygons(layer=layer,datatype=0)
    # Verify actual area as well as bbox to reject missing corners and diagonal shapes.
    def values():
        for p in polys:
            (x,y),(xx,yy)=p.bounding_box()
            if x>=xmin and y>=ymin:
                yield x,y,xx,yy,p.area()
    a=np.fromiter(values(),dtype=np.dtype((float,5)))
    boxes=np.rint(a[:,:4]*1000).astype('int32')
    require(np.allclose(a[:,:4]*1000,boxes,atol=1e-5,rtol=0),f'non-integer nm on {layer}')
    require(np.all(boxes%5==0),f'off-grid polygons on {layer}')
    require(np.allclose((boxes[:,2]-boxes[:,0])*(boxes[:,3]-boxes[:,1]),
                        a[:,4]*1e6,atol=.05,rtol=0),f'not rectangles on {layer}')
    return boxes

def inspect(path,standalone=False):
    load={'.gds':gdstk.read_gds,'.oas':gdstk.read_oas}[path.suffix]
    lib=load(path)
    require(abs(lib.unit-1e-6)<1e-15 and abs(lib.precision-1e-9)<1e-17,'unit/precision')
    roots=lib.top_level()
    require(len(roots)==1,'single root')
    root=roots[0]
    bounds=np.rint(np.array(root.bounding_box())*1000).astype(int).tolist()
    if not standalone:
        require(bounds==[[0,0],[1724160,710640]],'8x4 boundary')
    h=rectangles(root,50,1103.8,41.5)
    v=rectangles(root,67,1103.8,41.5)
    require(len(h)==1000 and len(v)==1000,f'wrong track counts {len(h)}, {len(v)}')
    h=h[h[:,1].argsort()]; v=v[v[:,0].argsort()]
    require(np.all(h[:,0]==1103840) and np.all(h[:,2]==1703560),'horizontal spans')
    require(np.all(v[:,1]==41745) and np.all(v[:,3]==671415),'vertical spans')
    require(np.all(h[:,3]-h[:,1]==260) and np.all(v[:,2]-v[:,0]==240),'metal widths')
    y=(h[:,1]+h[:,3])//2; x=(v[:,0]+v[:,2])//2
    require(np.all(np.diff(x)==600) and np.all(np.diff(y)==630),'pitches')
    cut=rectangles(root,66,1103.8,0)
    feeds=cut[cut[:,1]<41500]
    cut=cut[cut[:,1]>=41500]
    require(len(feeds)==16 and np.array_equal(np.sort(feeds[:,0])+95,x[:16]),'driver feed cuts')
    require(np.all(feeds[:,1]+95==35870) and np.all(feeds[:,2:]-feeds[:,:2]==190),'feed sizes')
    def near_driver(mask):
        r=rectangles(root,mask,1082.0,34.55)
        return r[r[:,1]<37200]
    bus=near_driver(50)
    require(bus.tolist()==[[1082170,34660,1113160,37080]],'M4 output bus')
    stubs=near_driver(67)
    stubs=stubs[stubs[:,0].argsort()]
    require(len(stubs)==16 and np.array_equal(stubs[:,0]+120,x[:16]) and
            np.all(stubs[:,2]-stubs[:,0]==240) and np.all(stubs[:,1]==35720) and
            np.all(stubs[:,3]==41895),'M5 drive stubs')
    stacks=[]
    for mask in (19,29,49):
        contacts=near_driver(mask)
        require(len(contacts)==16 and np.all(contacts[:,2:]-contacts[:,:2]==190),'pickup count and size')
        stacks.append(sorted((int(cx)+95,int(cy)+95) for cx,cy in contacts[:,:2]))
    require(stacks[0]==stacks[1]==stacks[2] and len(set(stacks[0]))==16,'V1 to V3 pickup alignment')
    driver=dict(M4_bus_nm=bus[0].tolist(),V1_V2_V3_centers_nm=stacks[0],
                M5_stub_width_nm=240,feed_y_nm=int(feeds[0,1]+95))
    require(len(cut)==1000000,f'via count {len(cut)}')
    require(np.all(cut[:,2:]-cut[:,:2]==190),'via sizes')
    cx,cy=cut[:,0]+95,cut[:,1]+95
    ix,iy=(cx-x[0])//600,(cy-y[0])//630
    require(ix.min()==iy.min()==0 and ix.max()==iy.max()==999,'index range')
    require(np.all(cx==x[ix]) and np.all(cy==y[iy]),'every cut centred')
    require(np.all(np.bincount(iy*1000+ix,minlength=1000000)==1),'missing or duplicate pair')
    # Both dimensions of the real metal must enclose the real via at every crossing.
    def min_enclosure(tracks):
        return int(min((cut[:,:2]-tracks[:,:2]).min(),(tracks[:,2:]-cut[:,2:]).min()))
    bottom=min_enclosure(h[iy]); upper=min_enclosure(v[ix])
    require(bottom>=5 and upper>=5,'cut outside metal')
    require(np.all(cut[:,0]-h[iy,0]>=50) and np.all(h[iy,2]-cut[:,2]>=50)
        and np.all(cut[:,1]-v[ix,1]>=50) and np.all(v[ix,3]-cut[:,3]>=50),'end enclosure')
    order=np.argsort(iy*1000+ix)
    fingerprint=hashlib.sha256()
    for arr in [h,v,cut[order]]:
        fingerprint.update(arr.astype('<i4').tobytes())
    return dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),root=root.name,
        bbox_nm=bounds,cell_count=len(lib.cells),rows_M4=len(h),columns_M5=len(v),joints_V4=len(cut),
        unique_pairs=len(cut),injection_V4=len(feeds),exciter=driver,grid_hash_sorted_nm=fingerprint.hexdigest(),
        first_center_nm=[int(x[0]),int(y[0])],last_center_nm=[int(x[-1]),int(y[-1])],
        layer=[50,66,67],datatype=0,pitch_x_nm=int(x[1]-x[0]),pitch_y_nm=int(y[1]-y[0]),
        row_width_nm=int(h[0,3]-h[0,1]),column_width_nm=int(v[0,2]-v[0,0]),
        row_span_nm=int(h[0,2]-h[0,0]),column_span_nm=int(v[0,3]-v[0,1]),
        spaces_nm={'M4':int(min(h[1:,1]-h[:-1,3])),'M5':int(min(v[1:,0]-v[:-1,2])),
        'V4x':int(min(np.diff(x))-190),'V4y':int(min(np.diff(y))-190)},
        via_width_nm=190,via_enclosure_nm={'M4':bottom,'M5':upper},missing=0,duplicate=0)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('files',nargs='+',type=Path)
    ap.add_argument('--standalone',action='store_true')
    ap.add_argument('--output',type=Path,default=Path('reports/geometry.json'))
    args=ap.parse_args()
    result=[inspect(f,args.standalone) for f in args.files]
    require(len(set(r['grid_hash_sorted_nm'] for r in result))==1,'different streams')
    data={'reader':f'gdstk {gdstk.__version__}','streams':result}
    args.output.parent.mkdir(exist_ok=True)
    args.output.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))
