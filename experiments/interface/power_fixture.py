#!/usr/bin/env python3
"""Exercise the two extra supply straps on the standalone receiver layout."""
from pathlib import Path
from frontend import k,write
from receiver_power import reinforce

def main():
    ly=k.Layout()
    ly.read('reports/interface/frontend.gds')
    top=ly.top_cell()
    # Only the stripe heights and widths are required from the core DEF.
    pins={'VDPWR':[(711220,3560,713420,707080)],'VGND':[(717460,3150,719660,707490)]}
    reinforce(top,pins)
    # Retain the standalone supply pins at M2. Full assembly uses TM1.
    top.shapes(ly.layer(126,2)).clear()
    path=Path('build/pg/powered.gds')
    path.parent.mkdir(exist_ok=True,parents=True)
    write(top,path)

if __name__=='__main__':main()
