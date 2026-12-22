"""Explicit input antenna protection on every external data/control input.
The internal receiver outputs and enables are driven by contacted diffusion.
"""
from pathlib import Path
core=Path('build/core.v').read_text()
assert core.count('endmodule')==1
pins=['ena','rst_n','clk']+[f'{bus}[{i}]' for bus in ['ui_in','uio_in'] for i in range(8)]
cells='\n'.join(f' sg13g2_antennanp input_protection_{i} (.A({p}));' for i,p in enumerate(pins))
Path('build/protected.v').write_text(core.replace('endmodule',cells+'\nendmodule'))
