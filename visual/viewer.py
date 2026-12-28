#!/usr/bin/env python3
"""Build a portable, offline mask inspector with measured coordinates and tap destinations."""
from pathlib import Path
import hashlib,base64,csv,json,sys,io
import numpy as np
import gdstk
from PIL import Image
sys.path.insert(0,'phys')
from metrology import rectangles
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    results=Path('reports')
    meta=json.loads((results/'geometry.json').read_text())['streams'][0]
    taps=list(csv.DictReader((results/'taps.csv').open()))
    renders=json.loads((results/'renders.json').read_text())
    edges=json.loads((results/'connectivity.json').read_text())
    p=Path(meta['path'])
    assert digest(p)==meta['sha256']==renders['sha256']==edges['sha256']
    assert edges['verified_distinct_sampling_flops']==len(taps)==1000
    top,=gdstk.read_gds(p).top_level()
    xmin=(meta['first_center_nm'][0]-200)/1000
    rows=rectangles(top,50,xmin,41.5)
    rows=rows[rows[:,1].argsort()]
    cols=rectangles(top,67,xmin,41.5)
    cols=cols[cols[:,0].argsort()]
    cuts=rectangles(top,66,xmin,41.5)
    n=meta['via_width_nm']
    assert len(cuts)==1000000 and np.all(cuts[:,2:]-cuts[:,:2]==n)
    cx=(cols[:,0]+cols[:,2])//2
    cy=(rows[:,1]+rows[:,3])//2
    x=np.searchsorted(cx,cuts[:,0]+n//2)
    y=np.searchsorted(cy,cuts[:,1]+n//2)
    assert np.all(cx[x]==cuts[:,0]+n//2) and np.all(cy[y]==cuts[:,1]+n//2)
    freq=np.bincount(y*len(cols)+x,minlength=len(cols)*len(rows))
    assert len(freq)==len(cuts) and np.all(freq==1)
    raster=np.packbits(freq.astype('uint8'),bitorder='little').tobytes()
    # Decode the compact form as a final equality test on all four coordinates.
    ij=np.flatnonzero(np.unpackbits(np.frombuffer(raster,np.uint8),bitorder='little'))
    positions=np.c_[cx[ij%len(cols)],cy[ij//len(cols)]]
    restored=np.c_[positions-n//2,positions+n//2]
    assert np.array_equal(restored,cuts[(y*len(cols)+x).argsort()])
    assert [int(t['M4_y_nm']) for t in taps]==list(cy)
    assert [int(t['row']) for t in taps]==list(range(1000))
    fig=Path('figures')
    crop=json.loads((fig/'crop.json').read_text())
    z={str(m):[a,b] for m,*_,a,b in crop['boxes_nm']}
    index=[['bank','buffers','ff','D_x_nm','D_y_nm','gate1_x_nm','gate1_y_nm','gate2_x_nm','gate2_y_nm','interface_y_nm']]
    for r in taps:
        index.append([r[k] if k=='ff' else int(r[k]) for k in index[0]])
    inst=[dict(zip(index[0],r,strict=True)) for r in index[1:]]
    # Oversampled mask raster used solely for navigation around the macro.
    overview=Image.open(fig/'macro.png')
    overview.thumbnail((1440,700),resample=Image.Resampling.LANCZOS)
    fp=io.BytesIO()
    overview.save(fp,format='PNG',optimize=True)
    obj=dict(sha=meta['sha256'],top=top.name,size=meta['bbox_nm'][1],
        rows=rows.tolist(),cols=cols.tolist(),via=n,cuts=base64.b64encode(raster).decode(),
        z=z,receivers=inst,hash=meta['grid_hash_sorted_nm'])
    template=Path('visual/viewer.template.html').read_text()
    doc=template.replace('/*OMEGA_DATA*/null',json.dumps(obj,separators=(',',':')))
    doc=doc.replace('@OVERVIEW@',base64.b64encode(fp.getvalue()).decode())
    html=fig/'omega.html'
    html.write_text(doc)
    report=dict(file=str(html),sha256=digest(html),input_sha256=digest(p),
        hierarchy=top.name,verified_rectangles=len(rows)+len(cols)+len(cuts),
        storage='Exact row and column boxes, occupied crosspoints in row-major little-endian bitset and measured via size. Via coordinates recovered and compared one by one in nm.',
        tap_map_sha256=digest(results/'taps.csv'),offline=True)
    (results/'viewer.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__':main()
