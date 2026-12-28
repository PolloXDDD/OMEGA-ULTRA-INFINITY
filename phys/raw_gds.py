#!/usr/bin/env python3
"""Independently read the three regular GDSII arrays in this particular release.

No EDA bindings, generated layout, CSV or geometry report is used as input.
The checker deliberately rejects hierarchy or transform changes. For the rest
of the chip, use the full recursive metrology and connectivity audits in main.
"""
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from struct import Struct, unpack
import sys
from zipfile import ZipFile

TOP='tt_um_polloxddd_omega'
FRONT='OMEGA_FRONTEND'
GRID='OMEGA_GRID_1000X1000'
ROW,COL,CUT='OMEGA_M4_ROW','OMEGA_M5_COL','OMEGA_CROSS_V4'
HEADER=Struct('>HBB')
RECT=Struct('<4i')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def real8(b):
    mantissa=int.from_bytes(b[1:],'big')
    return (-1 if b[0]&128 else 1)*math.ldexp(mantissa,4*((b[0]&127)-64)-56)

def records(data):
    pos=0
    while pos<len(data):
        size,kind,dtype=HEADER.unpack_from(data,pos)
        require(size>=4 and size%2==0 and pos+size<=len(data),'invalid record size')
        yield pos,kind,dtype,data[pos+4:pos+size]
        pos+=size

def read(data):
    # Identify true incoming references and decode the regular grid subhierarchy.
    structures=set()
    referenced=set()
    src=None
    refs=defaultdict(list)
    shapes=defaultdict(list)
    units=[]
    seen_end=False
    for offset,k,dt,b in records(data):
        if k==3:
            require(dt==5 and len(b)==16,'UNITS')
            units.append(real8(b[8:]))
        elif k==4:
            seen_end=True
        elif k==6:
            src=b.rstrip(b'\0').decode()
            require(src not in structures,'duplicate STRNAME')
            structures.add(src)
        elif k==7:
            src=None
        elif k in (8,9,10,11,12,20,21,45):
            kind=k
            start=offset
            fields={}
        elif k==18:
            fields[k]=b.rstrip(b'\0').decode()
            referenced.add(fields[k])
        elif k in (13,14,19,26,27,28,16):
            if src in {TOP,FRONT,GRID,ROW,COL,CUT}:
                if k==16:
                    fields[k]=unpack('>'+str(len(b)//4)+'i',b)
                elif k in (27,28):
                    fields[k]=real8(b)
                else:
                    fields[k]=unpack('>'+str(len(b)//2)+'h',b)
        elif k==17:
            if kind in (10,11) and fields[18] in {FRONT,GRID,ROW,COL,CUT}:
                require(not any(t in fields for t in (26,27,28)),'unexpected instance transform')
                refs[fields[18]].append((src,kind,fields,start))
            if src in (ROW,COL,CUT):
                require(kind==8,'unexpected object in grid leaf')
                shapes[src].append(fields)
            if src==GRID:
                require(kind==11 and fields[18] in (ROW,COL,CUT),'unexpected object in grid')
    require(seen_end and len(units)==1 and abs(units[0]-1e-9)<1e-20,'GDSII units')
    require(structures-referenced=={TOP} and referenced<=structures,'single root and resolved references')
    require({TOP,FRONT,GRID,ROW,COL,CUT,'OMEGA_GROUND_SCREEN','OMEGA_TX','OMEGA_RX'}<=structures,'missing physical cell')
    for name,parent in [(FRONT,TOP),(GRID,FRONT)]:
        (owner,kind,f,offset),=refs[name]
        require(owner==parent and kind==10 and f[16]==(0,0),name+' parent and placement')

    arrays={}
    for name,layer in ((ROW,50),(COL,67),(CUT,66)):
        (owner,kind,f,offset),=refs[name]
        require(owner==GRID and kind==11,name+' AREF parent')
        nx,ny=f[19]
        require(nx>0 and ny>0 and nx<=1000 and ny<=1000,'array dimensions')
        x,y,xx,xy,yx,yy=f[16]
        # AREF endpoint vectors span the count times the pitch.
        require(xy==y and yx==x and (xx-x)%nx==0 and (yy-y)%ny==0,'orthogonal AREF axes')
        dx,dy=(xx-x)//nx,(yy-y)//ny
        leaf,=shapes[name]
        require(leaf[13]==(layer,) and leaf[14]==(0,),name+' mask')
        coords=leaf[16]
        pts=list(zip(coords[::2],coords[1::2],strict=True))
        require(len(pts)==5 and pts[0]==pts[4] and len(set(pts))==4,'closed rectangle')
        require(all((a==c) != (b==d) for (a,b),(c,d) in zip(pts,pts[1:])), 'axis-aligned rectangle')
        xl,xh=min(coords[::2]),max(coords[::2])
        yl,yh=min(coords[1::2]),max(coords[1::2])
        arrays[name]=dict(record_offset=offset,mask=[layer,0],columns=nx,rows=ny,
                          xy_nm=[x,y],pitch_nm=[dx,dy],leaf_nm=[xl,yl,xh,yh])

    def boxes(name):
        a=arrays[name]
        x,y=a['xy_nm']
        dx,dy=a['pitch_nm']
        xl,yl,xh,yh=a['leaf_nm']
        for j in range(a['rows']):
            for i in range(a['columns']):
                yield (xl+x+i*dx,yl+y+j*dy,xh+x+i*dx,yh+y+j*dy)

    rows=list(boxes(ROW))
    cols=list(boxes(COL))
    require(len(rows)==len(cols)==1000,'track count')
    require(all((x1,x2,y2-y1)==(804080,1283920,260) for x1,y1,x2,y2 in rows),'row dimensions')
    require(all((y1,y2,x2-x1)==(41745,671415,240) for x1,y1,x2,y2 in cols),'column dimensions')
    require(arrays[CUT]['columns']==arrays[CUT]['rows']==1000,'cut array size')
    require(arrays[ROW]['pitch_nm']==[0,630] and arrays[COL]['pitch_nm']==[480,0],'track pitch')
    checksum=sha256()
    for box in rows+cols:
        checksum.update(RECT.pack(*box))
    occupied=bytearray(1_000_000)
    first=last=None
    for box in boxes(CUT):
        x1,y1,x2,y2=box
        require(x2-x1==y2-y1==190,'cut dimensions')
        x,y=x1+95,y1+95
        j=(x-804240)//480
        i=(y-41895)//630
        require(0<=i<1000 and 0<=j<1000,'cut index range')
        hx,hy,hX,hY=rows[i]
        vx,vy,vX,vY=cols[j]
        require(x*2==vx+vX and y*2==hy+hY,'cut centered on both conductors')
        require(hx<=x1 and x2<=hX and vy<=y1 and y2<=vY,'track end')
        require(y1-hy==hY-y2==35 and x1-vx==vX-x2==25,'via side enclosure')
        idx=i*1000+j
        require(not occupied[idx],'duplicate crossing')
        occupied[idx]=1
        if first is None:
            first=[x,y]
        last=[x,y]
        checksum.update(RECT.pack(*box))
    require(all(occupied),'missing crossing')
    return dict(gds_sha256=sha256(data).hexdigest(),top=TOP,cell_count=len(structures),
                dbu_nm=1, hierarchy=[TOP,FRONT,GRID],arrays=arrays,
                grid_hash_sorted_nm=checksum.hexdigest(),row_count=len(rows),column_count=len(cols),
                unique_contacts=occupied.count(1),first_center_nm=first,last_center_nm=last)

if __name__=='__main__':
    p=Path(sys.argv[1])
    if p.suffix=='.zip':
        with ZipFile(p) as z:
            raw=z.read('tt_submission/'+TOP+'.gds')
    else:
        raw=p.read_bytes()
    print(json.dumps(read(raw),indent=2))
