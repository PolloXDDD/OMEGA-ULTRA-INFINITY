#!/usr/bin/env python3
"""Write the GDSII counterpart of the independent fill study. Excluded from TT."""
from argparse import ArgumentParser
from pathlib import Path

import klayout.db as k
from compare import compare, scan
from masks import FILL

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--gds',type=Path,default=Path('study/omega_fill_study.gds'))
    parser.add_argument('--report',type=Path,default=Path('reports/fill/streams.json'))
    opt=parser.parse_args()
    source=Path('study/omega_fill_study.oas')
    db=scan(source)
    assert db.top_cell().name=='tt_um_polloxddd_omega' and db.dbu==0.001
    assert FILL <= {(ly.layer,ly.datatype) for ly in db.layer_infos()}
    assert opt.gds.name=='omega_fill_study.gds'
    assert not opt.gds.resolve().is_relative_to(Path('gds').resolve())
    options=k.SaveLayoutOptions()
    options.format='GDS2'
    options.gds2_write_timestamps=False
    options.gds2_max_cellname_length=128
    options.gds2_max_vertex_count=8191
    opt.gds.parent.mkdir(parents=True,exist_ok=True)
    opt.report.parent.mkdir(parents=True,exist_ok=True)
    db.write(str(opt.gds),options)
    compare(opt.gds,source,opt.report)

if __name__=='__main__':
    main()
