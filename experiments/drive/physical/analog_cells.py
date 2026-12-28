# SPDX-License-Identifier: Apache-2.0
# Adapted from IHP Open PDK sg13g2_stdcell (Apache-2.0, IHP PDK Authors).
"""Draw OMEGA's driver and gated analog receiver in the SG13G2 cell row.

Use the PDK's diffusion, contact and well templates. Extend the physical
channels, keep the contact cuts square and reroute the internal nodes.
Both cells have their own MOS schematic and a separate PSP characterization.
"""
import klayout.db as k


def build_analog(ly):
    tx=ly.create_cell('OMEGA_TX')
    rx=ly.create_cell('OMEGA_RX')
    def poly(dest,mask,x,y,xx,yy,datatype=0):
        dest.shapes(ly.layer(mask,datatype)).insert(k.Box(x,y,xx,yy))
    def port(dest,name,x,y):
        dest.shapes(ly.layer(8,25)).insert(k.Text(name,k.Trans(x,y)))
        poly(dest,8,x-80,y-80,x+80,y+80,2)
    def draw(dest,master,offset,cuts):
        base=ly.cell('sg13g2_'+master)
        def dx(x):
            return offset+sum(amount for cut,amount in cuts if x>cut)
        for mask in [1,5,6,8,14,31]:
            layer=ly.layer(mask,0)
            region=k.Region()
            for sh in base.shapes(layer).each():
                b=sh.bbox()
                if mask==6:
                    assert b.width()==b.height()==160
                    if master!='buf_8' and b.center().y in (0,3780):
                        # Body ties align with both neighboring rows, including filler cells.
                        continue
                    if master=='buf_2':
                        if b.center().x in (595,1105) and b.center().y==1180:
                            continue
                        if b.center()==k.Point(1615,835):
                            b=b.moved(0,-55)
                    if master=='nand2_1' and b.center()==k.Point(450,1145):
                        continue
                    region.insert(b.moved(dx(b.center().x),0))
                    continue
                def point(p):
                    y=p.y
                    if master=='nand2_1' and mask==8 and p.x in (320,580) and y==1275:
                        y=880
                    return k.Point(p.x+dx(p.x),y)
                shape=sh.polygon
                if master=='buf_2' and mask==1 and b.bottom==590:
                    # Each output nMOS is 360 nm wide. Preserve the 640 nm gain stage.
                    shape=k.Polygon([k.Point(x,y) for x,y in [
                        (445,590),(445,950),(1770,950),(1770,1330),
                        (2275,1330),(2275,690),(1770,690),(1770,590)]])
                assert shape.holes()==0
                region.insert(k.Polygon([point(p) for p in shape.each_point_hull()]))
            if master=='buf_8' and mask==5:
                # Restore the 230 nm p-channel where each expanded gate
                # crosses the upper active stripe. The n-channel is 600 nm.
                for j in range(8):
                    x=2010+980*j
                    region-=k.Region(k.Box(x+230,1850,x+600,3360))
            dest.shapes(layer).insert(region.merged())

    # Three 130 nm predriver fingers, eight longer output fingers per polarity.
    draw(tx,'buf_8',0,[(2075+510*i,470) for i in range(8)])
    for name,x,y in [('A',960,1680),('X',9420,1680),('VSS',950,0),('VDD',950,3780)]:
        port(tx,name,x,y)
    poly(tx,189,0,0,10000,3780,4)

    # Gated detector (A = 250 nm, B = 130 nm), 210 nm gain stage
    # and a two-finger, 320 nm output pair. No digital library boundary
    # inside the detector. The two high-impedance internal nodes stay local.
    draw(rx,'buf_2',0,[(850,190),(1360,190),(1780,220),(1870,80),(2380,160)])
    draw(rx,'nand2_1',3240,[(1215,120)])
    for x in range(240,5280,480):
        for y in (0,3780):
            poly(rx,6,x-80,y-80,x+80,y+80)
    # M1 from the detector drain to the gate of the gain stage.
    poly(rx,8,3180,1115,4230,1275)
    poly(rx,8,3180,1115,3340,1760)
    poly(rx,8,2400,1600,3340,1760)
    for name,x,y in [('A',4795,1680),('B',3720,1680),('Y',1295,1680),
                     ('VSS',950,0),('VDD',950,3780)]:
        port(rx,name,x,y)
    poly(rx,189,0,0,5280,3780,4)
    return tx,rx
