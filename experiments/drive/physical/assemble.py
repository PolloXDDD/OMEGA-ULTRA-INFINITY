"""Resolve routed DEF to physical IHP library GDS, join analogue block, emit both streams."""
import re
from pathlib import Path
import klayout.db as k
from frontend import (make_frontend,box,inst,write,PDK,SCL,TOP,BUILD,EDGE,W,H,M3,M4,TM,pins)
from floorplan import boundary
from receiver_power import reinforce

def load_def(f):
    layout=k.Layout()
    opts=k.LoadLayoutOptions()
    cfg=opts.lefdef_config
    cfg.map_file=str(PDK/'libs.tech/klayout/tech/sg13g2.map')
    cfg.lef_files=[str(SCL/'lef'/x) for x in ('sg13g2_tech.lef','sg13g2_stdcell.lef')]
    cfg.macro_layout_files=[str(SCL/'gds/sg13g2_stdcell.gds')]
    cfg.macro_resolution_mode=2
    cfg.produce_cell_outlines=False
    cfg.net_property_name=None
    cfg.instance_property_name=None
    opts.lefdef_config=cfg
    layout.read(str(f),opts)
    # Only used macros were imported. Complete the library for the custom bank.
    lib=k.Layout()
    lib.read(str(SCL/'gds/sg13g2_stdcell.gds'))
    for name in ('buf_8','buf_2','nand2_1','antennanp','fill_1','fill_2','fill_4','fill_8'):
        n='sg13g2_'+name
        if not layout.cell(n):
            layout.create_cell(n).copy_tree(lib.cell(n))
    return layout

def read_power(def_path):
    src=def_path.read_text().split('\nPINS ')[1].split('END PINS')[0]
    ports={}
    for name in ('VDPWR','VGND'):
        section=src.split(f'- {name} + NET')[1].split(';')[0]
        ox,oy=map(int,re.search(r'FIXED \( (\d+) (\d+) \)',section).groups())
        rects=[]
        for x,y,xx,yy in re.findall(r'LAYER TopMetal1 \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)',section):
            rects.append((ox+int(x),oy+int(y),ox+int(xx),oy+int(yy)))
        assert len(rects)==15
        ports[name]=rects
    return ports

def lef(powers,output):
    def rect(coords):
        return '        RECT '+' '.join(f'{v/1000:.3f}' for v in coords)+' ;'
    lines=['VERSION 5.8 ;','DIVIDERCHAR "/" ;','BUSBITCHARS "[]" ;',f'MACRO {TOP}',
           '  CLASS BLOCK ;',f'  FOREIGN {TOP} 0 0 ;','  ORIGIN 0.000 0.000 ;',
           f'  SIZE {W/1000:.3f} BY {H/1000:.3f} ;','  SYMMETRY X Y ;']
    def emit(name,direction,use,layer,rectangles):
        lines.extend([f'  PIN {name}',f'    DIRECTION {direction} ;',f'    USE {use} ;',
                      '    PORT',f'      LAYER {layer} ;',*map(rect,rectangles),'    END',f'  END {name}'])
    for n,(d,l,*b) in boundary().items():
        emit(n,d,'SIGNAL',l,[b])
    for n in powers:
        emit(n,'INOUT','POWER' if n=='VDPWR' else 'GROUND','TopMetal1',powers[n])
    # Keep through-routing out of all private conductors. Open channels over
    # the TT pin shapes by subtracting them (and a guard) from obstructions.
    lines+=['  OBS']
    for layer in ['Metal1','Metal2','Metal3','Metal4','Metal5','TopMetal1']:
        obs=k.Region(k.Box(0,0,W,H))
        if layer=='Metal4':
            for _,_,*b in boundary().values(): obs-=k.Region(k.Box(*b).enlarged(250))
        if layer=='TopMetal1':
            for rects in powers.values():
                for b in rects: obs-=k.Region(k.Box(*b).enlarged(1640))
        lines.append(f'      LAYER {layer} ;')
        for s in obs.decompose_trapezoids_to_region().each():
            b=s.bbox()
            assert s.area()==b.area()
            lines.append(rect([b.left,b.bottom,b.right,b.top]))
    lines+=['  END',f'END {TOP}','END LIBRARY']
    output.write_text('\n'.join(lines)+'\n')

def assemble(path,layout,powers):
    top=layout.cell('omega_core')
    assert top is not None
    top.name=TOP
    shapes=lambda l,dt: top.shapes(layout.layer(l,dt))
    # Validate all abutments before dropping only the internal pin markers.
    pin_bboxes={(s.bbox().left,s.bbox().bottom,s.bbox().right,s.bbox().top) for s in shapes(M3,2).each()}
    assert pin_bboxes=={(EDGE-1440,y-100,EDGE,y+100) for _,_,y in pins()}
    assert {s.text.string for s in shapes(M3,25).each()}=={n for n,_,_ in pins()}
    assert {s.text.string for s in shapes(M4,25).each()}==set(boundary())
    assert {s.text.string for s in shapes(TM,25).each()}==set(powers)
    assert {s.bbox().to_s() for s in shapes(TM,2).each()}=={k.Box(*b).to_s() for rs in powers.values() for b in rs}
    shapes(M3,2).clear()
    shapes(M3,25).clear()
    shapes(189,4).clear()
    box(top,189,0,0,W,H,4)
    for cell in layout.each_cell():
        if cell.name.startswith('VIA_') or len(cell.name)>32:
            cell.name='OMEGA_VIA_'+str(cell.cell_index())
        assert not cell.is_empty(), cell.name
        assert re.fullmatch(r'[A-Za-z0-9_$-]{1,32}',cell.name),cell.name
    assert layout.cell('sg13g2_dfrbpq_1').shapes(layout.layer(5,0)).size()>0
    front=make_frontend(layout)
    inst(top,front)
    reinforce(top,powers)
    # The TT SG13G2 assembly flow treats an absent Activ:nofill as a
    # full-macro keepout. Protect all devices while leaving the passive
    # region to the shuttle-level Activ and GatPoly fill generators.
    box(top,1,0,0,807840,H,23)
    assert top.bbox()==k.Box(0,0,W,H)
    return top

def export_oasis(target):
    gds=k.Layout()
    gds.read(str(Path('gds')/(TOP+'.gds')))
    write(gds.top_cell(),target)

def main():
    path=BUILD/'route.def'
    layout=load_def(path)
    powers=read_power(path)
    top=assemble(path,layout,powers)
    for sub,ext in [('gds','gds'),('oasis','oas'),('lef','lef')]:
        Path(sub).mkdir(exist_ok=True)
        target=Path(sub)/(TOP+'.'+ext)
        if ext=='lef':
            lef(powers,target)
        elif ext=='oas':
            # Re-read the GDS stream to omit unused layers declared only in LEF.
            export_oasis(target)
        else:
            write(top,target)
        print(target,target.stat().st_size,'bytes')
if __name__=='__main__': main()
