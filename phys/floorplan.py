"""Import the 8x4 no-analog-pin TT template, including absolute M4 pin boxes."""
from pathlib import Path
import re, os, yaml
from frontend import pins,EDGE,W,H
template=Path(os.environ['TT_TOOLS'])/'tech/ihp-sg13g2/def/tt_block_8x4_pgvdd.def'
def boundary():
    text=template.read_text()
    assert f'DIEAREA ( 0 0 ) ( {W} {H} )' in text
    ports={}
    pattern=r'- (\S+) \+ NET \S+ \+ DIRECTION (INPUT|OUTPUT) \+ USE SIGNAL\s+\+ PORT\s+\+ LAYER (Metal\d) \( (-?\d+) (-?\d+) \) \( (\d+) (\d+) \)\s+\+ PLACED \( (\d+) (\d+) \) N ;'
    for name,d,layer,*coords in re.findall(pattern,text):
        x0,y0,x1,y1,x,y=map(int,coords)
        assert layer=='Metal4'
        ports[name]=(d,layer,x+x0,y+y0,x+x1,y+y1)
    assert len(ports)==43
    return ports
if __name__=='__main__':
    Path("build").mkdir(exist_ok=True)
    ports=boundary()
    ports.update({n:(d,'Metal3',EDGE-1440,y-100,EDGE,y+100) for n,d,y in pins()})
    with open('build/pins.tcl','w') as f:
        for n,(d,l,x0,y0,x1,y1) in ports.items():
            print(f'place_pin -pin_name {{{n}}} -layer {l} -location {{{(x0+x1)/2000:.3f} {(y0+y1)/2000:.3f}}} -pin_size {{{(x1-x0)/1000:.3f} {(y1-y0)/1000:.3f}}}',file=f)
