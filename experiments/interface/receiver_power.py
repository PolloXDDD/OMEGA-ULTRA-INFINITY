#!/usr/bin/env python3
"""Additional distribution from the wrapper-facing pins to receiver M1 rails.

The external connections use the same TopMetal1 width and vertical extent
as the digital stripe pairs. Keep M4 landing islands to the left of every
experimental wire. A bank control crosses M3 at 21 VDPWR rails, so those rails
retain their horizontal core feed and the existing companion M2 trunk.
"""
from frontend import EDGE,BIAS_Y,PITCH,box,via,inst,M2,M3,M4,M5,TV,TM,V1,V2,V3,V4

def reinforce(top,pins):
    layer=top.layout().create_cell('OMEGA_RECEIVER_POWER')
    for net,x0,x1,center,parity,groups in [
            ('VDPWR',225,2710,1340,1,((380,790),(2010,2420))),
            ('VGND',4010,7600,6500,0,((4240,4650,5060),))]:
        left,bottom,right,upper=pins[net][0]
        assert right-left==2200 and 0<bottom<10000 and upper>700000
        x=EDGE+center
        rect=x-1100,bottom,x+1100,upper
        box(layer,TM,*rect)
        box(top,TM,*rect,2)
        pins[net].append(rect)
        box(layer,M5,EDGE+x0,BIAS_Y-500,EDGE+x1,BIAS_Y+169*PITCH+500)
        stacks=0
        for r in range(parity,170,2):
            if r%8==5:
                continue
            y=BIAS_Y+r*PITCH
            for offsets in groups:
                # Two-cut VDD islands need 0.144 um² on M2 through M4.
                # Grow them horizontally to 0.150 um², preserving Y clearance.
                end=170 if parity else 150
                assert (offsets[-1]-offsets[0]+2*end)*200>=144000
                for mask in M2,M3,M4:
                    box(layer,mask,EDGE+offsets[0]-end,y-100,EDGE+offsets[-1]+end,y+100)
                for offset in offsets:
                    for v in V1,V2,V3,V4:
                        via(layer,v,EDGE+offset,y)
                    stacks+=1
            for xx in x-420,x+420:
                box(layer,TV,xx-210,y-210,xx+210,y+210)
        assert stacks==(256 if parity else 255)
    inst(top,layer)
