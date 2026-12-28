#!/usr/bin/env python3
"""Render only polygons that exist in the root hierarchy of a released stream."""
from pathlib import Path
from xml.etree import ElementTree as ET
import sys,os,re,json,hashlib
import klayout.db as k
import numpy as np
from PIL import Image

# Colors deliberately identify masks, not material appearance.
METALS={1:('Activ','#39734a'),5:('GatPoly','#af5284'),6:('Cont','#e3e4e9'),
 8:('Metal1','#7881a2'),19:('Via1','#dfdfff'),10:('Metal2','#44639c'),
 29:('Via2','#b8c4ff'),30:('Metal3','#6c9fed'),49:('Via3','#bbddff'),
 50:('Metal4','#16d8c3'),66:('Via4','#ff598d'),67:('Metal5','#ffb445'),
 125:('TopVia1','#dfdaff'),126:('TopMetal1','#af96ff')}
D25=(Path(os.environ['PDK_ROOT'])/'ihp-sg13g2/libs.tech/klayout/tech/d25/sg13g2_beol.lyd25'
     if 'PDK_ROOT' in os.environ else Path('config/omega.lyd25'))
def profiles():
    layer_props=ET.Element('layer-properties')
    colors={}
    for mask,(name,color) in reversed(METALS.items()):
        item=ET.SubElement(layer_props,'properties')
        label={50:'Metal4 / rows',67:'Metal5 / columns',66:'Via4 / joints',126:'TopMetal1 / PDN'}.get(mask,name)
        fields={'frame-color':color,'fill-color':color,'dither-pattern':'I5' if mask==67 else 'I0',
            'visible':'true','transparent':'true' if mask==67 else 'false','width':'1','name':label,
            'source':f'{mask}/0@1'}
        for key,val in fields.items():ET.SubElement(item,key).text=val
        colors[name]=color.replace('#','0x')
    ET.indent(layer_props)
    ET.ElementTree(layer_props).write('config/omega.lyp',encoding='utf-8',xml_declaration=True)
    # Preserve the IHP layer relations and z coordinates. Change display colors only.
    original=D25.read_text()
    for layer,color in colors.items():
        original=re.sub(r'(z\('+layer+r',.*color: )0x[0-9a-f]+',r'\g<1>'+color,original)
    if D25 != Path('config/omega.lyd25'):
        Path('config/omega.lyd25').write_text(original.replace('BEOL 2.5D Viewer','OMEGA - BEOL SG13G2'))
    return {name:(float(z),float(thick)) for name,z,thick in
            re.findall(r'z\((\w+),[^\n]+zstart: ([0-9.]+),\s+height: ([0-9.]+)',original)}

def regions(l,mask,window):
    top=l.top_cell()
    box=k.Box(*window)
    it=top.begin_shapes_rec_overlapping(l.layer(mask,0),box)
    return k.Region(it) & k.Region(box)

def raster(l,window,res,layers,out):
    left,bottom,right,top=window
    width=(right-left+res-1)//res
    height=(top-bottom+res-1)//res
    # Area integration avoids sampling a metal trace at a single arbitrary point.
    img=np.zeros((height,width,3),dtype=np.float32)
    img[:]=[10,20,36]
    areas={}
    for mask in layers:
        r=regions(l,mask,window)
        if r.is_empty():continue
        r.merge()
        areas[mask]=round(r.area()*1e-6,5)
        name,color=METALS[mask]
        rgb=np.array(list(bytes.fromhex(color[1:])),dtype=np.float32)
        for j in range(0,height,256):
            h=min(height-j,256)
            coverage=np.array(r.rasterize(k.Point(left,bottom+j*res),k.Vector(res,res),width,h),dtype=np.float32)/(res**2)
            np.clip(coverage,0,1,out=coverage)
            alpha=coverage[:,:,None]*({67:.90,50:.95,126:.85}.get(mask,.94))
            img[j:j+h]+=alpha*(rgb-img[j:j+h])
        print(out,mask,r.size(),flush=True)
    Image.fromarray(np.rint(img[::-1]).astype(np.uint8)).save(out)
    return {'file':str(out),'window_nm':window,'nm_per_pixel':res,'size':[width,height],'drawn_um2':areas}

def mesh_crop(l,d25,out,window):
    # An interior 6.00 um by 5.04 um volume. The cut has no decorative geometry.
    records=[]
    for m in (50,66,67):
        r=regions(l,m,window)
        name,color=METALS[m]
        z,h=d25[name]
        for poly in r.each():
            assert poly.is_box()
            b=poly.bbox()
            records.append([m,b.left,b.bottom,b.right,b.top,round(z*1000),round((z+h)*1000)])
    counts={m:sum(1 for x in records if x[0]==m) for m in [50,66,67]}
    assert counts=={50:8,66:80,67:10},counts
    out.write_text(json.dumps(dict(bounds_nm=window,counts=counts,boxes_nm=records,colors=METALS),indent=1)+'\n')
    return {'file':str(out),'window_nm':window,'counts':counts,'heights_um':{m:d25[METALS[m][0]] for m in counts}}

def main(gds):
    l=k.Layout()
    l.read(str(gds))
    assert l.dbu==.001 and len(l.top_cells())==1
    d25=profiles()
    meta=json.loads(Path('reports/geometry.json').read_text())['streams'][0]
    x,y=meta['first_center_nm']; dx,dy=meta['pitch_x_nm'],meta['pitch_y_nm']
    crop=[x+dx//2,y+dy//2,x+dx//2+10*dx,y+dy//2+8*dy]
    width,height=meta['bbox_nm'][1]
    assert meta['sha256']==hashlib.sha256(gds.read_bytes()).hexdigest()
    info=dict(input=str(gds),sha256=hashlib.sha256(gds.read_bytes()).hexdigest(),top=l.top_cell().name,
              stack='SG13G2 sg13g2_beol.lyd25',colors=METALS,
              crop=mesh_crop(l,d25,Path('figures/crop.json'),crop),images=[])
    views=[
      ('crossings',crop,3,[50,67,66]),
      ('receivers',[x-26100,41580,x+5700,52920],10,[1,5,6,8,10,19,30,29,50,49,67,66]),
      ('excitation',[x-45000,32200,x+12400,45150],10,[1,5,6,8,10,19,30,29,50,49,67,66]),
      ('macro',[0,0,width,height],360,[8,10,30,50,67,66,126])]
    for name,box,res,layers in views:
        info['images'].append(raster(l,box,res,layers,Path('figures')/(name+'.png')))
    Path('reports/renders.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':main(Path(sys.argv[1]))
