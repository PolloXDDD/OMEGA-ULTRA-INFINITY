#!/usr/bin/env python3
"""SG13G2 front end, geometry in integer nanometres. Run from the project root."""
import os
from pathlib import Path
import klayout.db as k
from analog_cells import build_analog

BUILD = Path("build")
PDK = Path(os.environ["PDK_ROOT"]) / "ihp-sg13g2"
SCL = PDK / "libs.ref/sg13g2_stdcell"
N, DX, DY = 1000, 480, 630
EDGE, FIRST, Y0 = 762240, 804240, 41580
PITCH, LANE, RAIL = 3780, 6720, 810000
TOP = 'tt_um_polloxddd_omega'
W, H = 1289280, 710640
ROW_Y = (420, 840, 1680, 2100, 2940, 3360)
BIAS_Y = Y0 - 2*PITCH
M1,V1,M2,V2,M3,V3,M4,V4,M5,TV,TM = 8,19,10,29,30,49,50,66,67,125,126
def pins():
    for i in range(N):
        yield f"sense_n[{i}]", "INPUT", Y0+(i//6)*PITCH+ROW_Y[i%6]
    for b in range(21):
        yield f"bank_en[{b}]", "OUTPUT", Y0+(b*8+3)*PITCH
    yield "excite", "OUTPUT", BIAS_Y+1680

def box(c,l,x1,y1,x2,y2,dt=0):
    assert x1 < x2 and y1 < y2 and all(t%5==0 for t in (x1,x2,y1,y2)), (l,x1,y1,x2,y2)
    c.shapes(c.layout().layer(l,dt)).insert(k.Box(x1,y1,x2,y2))
def label(c,l,x,y,name):
    c.shapes(c.layout().layer(l,25)).insert(k.Text(name,k.Trans(x,y)))
def via(c,l,x,y):
    box(c,l,x-95,y-95,x+95,y+95)
def inst(c,cell,x=0,y=0,fs=False):
    c.insert(k.CellInstArray(cell.cell_index(),k.Trans(0,fs,x,y+(PITCH if fs else 0))))
def write(c,path):
    opt=k.SaveLayoutOptions()
    opt.set_format_from_filename(str(path))
    opt.select_cell(c.cell_index())
    opt.gds2_write_timestamps=False
    # Level zero preserves redundant library shapes for exact GDS/OAS comparison.
    opt.oasis_compression_level=0
    c.layout().write(str(path),opt)

def make_frontend(ly):
    """The matrix and both banks are real conductive layers below the final top."""
    assert abs(ly.dbu-.001)<1e-12
    std=lambda cell:ly.cell('sg13g2_'+cell)
    tx,rx=build_analog(ly)
    front=ly.create_cell('OMEGA_FRONTEND')
    mat=ly.create_cell('OMEGA_GRID_1000X1000')
    tile=ly.create_cell('OMEGA_CROSS_V4')
    row=ly.create_cell('OMEGA_M4_ROW')
    col=ly.create_cell('OMEGA_M5_COL')
    array_x=FIRST
    array_y=Y0+DY//2
    last_x=FIRST+DX*(N-1)
    last_y=array_y+DY*(N-1)
    via(tile,V4,0,0)
    box(row,M4,-160,-130,DX*(N-1)+160,130)
    box(col,M5,-120,-150,120,DY*(N-1)+150)
    a=k.Vector(DX,0)
    b=k.Vector(0,DY)
    origin=k.Trans(array_x,array_y)
    for shape,nx,ny in [(row,1,N),(col,N,1),(tile,N,N)]:
        mat.insert(k.CellInstArray(shape.cell_index(),origin,a,b,nx,ny))
    inst(front,mat)
    # The sense detector A and its antenna diode share Metal1 before reaching M4.
    # B is vertical on M2. Y returns to the digital core on an M3 routing track.
    sense=ly.create_cell('OMEGA_RX_1000')
    for r in range(167):
        y=Y0+PITCH*r
        flip=bool(r%2)
        local=lambda offset:y+(PITCH-offset if flip else offset)
        count=min(6,N-r*6)
        for j in range(count):
            x=EDGE+LANE*j
            inst(sense,rx,x,y,flip)
            inst(sense,std('antennanp'),x+5280,y,flip)
            y_in=local(1680)
            y_out=local(1680)
            ty=y+ROW_Y[j]
            my=y+315+DY*j
            ax=x+5780
            qx=x+1295
            via(sense,V1,x+3720,y_in)
            box(sense,M1,x+4795,y_in-100,ax+105,y_in+100)
            for xx,yy in [(ax,y_in),(qx,y_out)]:
                via(sense,V1,xx,yy)
                lo,hi=min(ty,yy)-150,max(ty,yy)+150
                if hi-lo<660:
                    lo,hi=yy-330,yy+330
                box(sense,M2,xx-110,lo,xx+110,hi)
                via(sense,V2,xx,ty)
            box(sense,M3,EDGE-1440,ty-100,qx+150,ty+100)
            box(sense,M3,ax-370,ty-100,ax+370,ty+100)
            via(sense,V3,ax,ty)
            box(sense,M4,ax-155,my-130,FIRST,my+130)
            box(sense,M4,ax-155,min(my-130,ty-100),ax+200,max(my+130,ty+100))
        # Complete the final row without adding fictitious receivers.
        if count<6:
            for off,n in [(0,8),(3840,8),(7680,8),(11520,4)]:
                inst(sense,std('fill_'+str(n)),EDGE+LANE*count+off,y,flip)
    # Six local enables per bank. Each buffer drives at most eight B pins.
    bx=EDGE+6*LANE
    for group in range(21):
        yb=Y0+group*8*PITCH
        yy=yb+3*PITCH
        a=bx+1920
        q=bx+960
        box(sense,M3,EDGE-1440,yy-100,a+150,yy+100)
        via(sense,V2,a,yy)
        box(sense,M2,a-110,yb+1530,a+110,yb+5*PITCH+2250)
        for j in range(6):
            y=yb+j*PITCH
            flip=bool(j%2)
            inst(sense,std('buf_2'),bx,y,flip)
            inst(sense,std('fill_2'),bx+2400,y,flip)
            inp=y+(2100 if flip else 1680)
            t=y+(2520 if flip else 1260)
            via(sense,V1,a,inp)
            via(sense,V1,q,inp)
            box(sense,M2,q-110,min(inp,t)-150,q+110,max(inp,t)+150)
            via(sense,V2,q,t)
            xx=EDGE+LANE*j+3720
            last=min(8,1+(N-1-group*48-j)//6)
            end=yb+(last-1)*PITCH+(2100 if last%2==0 else 1680)
            box(sense,M2,xx-110,min(t-150,yb+1530),xx+110,max(t,end)+150)
            via(sense,V2,xx,t)
            box(sense,M3,xx-150,t-100,q+150,t+100)
        for j in range(6,7 if group==20 else 8):
            for off,width in [(0,4),(1920,2),(2880,1)]:
                inst(sense,std('fill_'+str(width)),bx+off,yb+j*PITCH,bool(j%2))
    inst(front,sense)
    # A single non-inverting driver injects an internally controlled step, with
    # sixteen parallel contacts to columns 0..15 below the first row. Never a rail.
    src=ly.create_cell('OMEGA_EXCITER')
    x=EDGE
    y=BIAS_Y
    inst(src,tx,x,y)
    box(src,M3,x-1440,y+1580,x+1110,y+1780)
    box(src,M2,x+850,y+1350,x+1070,y+2010)
    via(src,V1,x+960,y+1680)
    via(src,V2,x+960,y+1680)
    # Collect both edges of the output comb. Three short M1 landings
    # between the lower fingers complete sixteen stacked contacts.
    for xx in (3780,5740,7700):
        box(src,M1,x+xx-160,y+1050,x+xx+160,y+1340)
    pickups=[(xx,yy) for xx in (2800,4760,6720,8680) for yy in (815,2420,2910)]
    pickups.extend([(3780,1195),(5740,1195),(7700,1195),(8680,1700)])
    for xx,yy in pickups:
        for v in (V1,V2,V3):
            via(src,v,x+xx,y+yy)
    for m in (M2,M3):
        box(src,m,x+2270,y+640,x+8840,y+3060)
    box(src,M4,x+2270,y+640,FIRST+15*DX+160,y+3060)
    for j in range(16):
        xx=FIRST+j*DX
        via(src,V4,xx,y+1850)
        box(src,M5,xx-120,y+1700,xx+120,array_y)
    inst(front,src)
    # VDD/VSS are independent. Two vertical M2 buses short corresponding M1
    # rails inside this block. The rails abut the core at every powered row.
    for r in range(170):
        yy=BIAS_Y+r*PITCH
        box(front,M1,EDGE-2880,yy-220,RAIL,yy+220)
        xx=807360 if r%2 else 808800
        for ofs in (-240,240):
            via(front,V1,xx+ofs,yy)
    for j,xx in enumerate([808800,807360]):
        box(front,M2,xx-400,BIAS_Y+j*PITCH-200,xx+400,BIAS_Y+(168+j)*PITCH+200)
    # Single-ended M2 electrostatic shield below the experimental metal pair.
    # One landing on the dedicated VGND trunk. There are no vias to M4 / M5.
    shield=ly.create_cell('OMEGA_GROUND_SCREEN')
    box(shield,M2,808800,41400,1281600,42840)
    for j in range(196):
        xs=812160+j*2400
        box(shield,M2,xs,42840,xs+1440,671400)
    inst(front,shield)
    return front

def main():
    BUILD.mkdir(exist_ok=True)
    ly=k.Layout()
    ly.read(str(SCL/'gds/sg13g2_stdcell.gds'))
    front=make_frontend(ly)
    # Independent standalone test piece with explicit port markings.
    for name,_,yy in pins():
        label(front,M3,EDGE-720,yy,name)
        box(front,M3,EDGE-1440,yy-100,EDGE,yy+100,2)
    for j,(xx,name) in enumerate([(808800,'VGND'),(807360,'VDPWR')]):
        label(front,M2,xx,BIAS_Y+j*PITCH,name)
        box(front,M2,xx-400,BIAS_Y+j*PITCH-200,xx+400,BIAS_Y+j*PITCH+200,2)
    write(front,BUILD/'frontend.gds')
    print(f"{front.name} | {N} x {N}, {len(list(pins()))} digital connections")
if __name__=='__main__': main()
