#!/usr/bin/env python3
"""Bind the GDS-extracted KLayout SPICE connectivity to SG13G2 Verilog models.
No DEF, intentional CDL pin order, hand-written receive path or sense stimulus.
Only supplies are implicit. Probe numbering is local, unrelated to the row number.
"""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,re,sys

def translate(src,models,dest,output):
    text=src.read_text().replace('\n+ ',' ')
    blocks=re.findall(r'(?ims)^\.SUBCKT (\S+) ([^\n]+)\n(.*?)^\.ENDS',text)
    pinout={name:pins.split() for name,pins,_ in blocks}
    assert len(blocks)==len(pinout)==52
    top,ports,body=blocks[0]
    assert top=='tt_um_polloxddd_omega'
    lib=models.read_text()
    buses=['ui_in','uio_in','uo_out','uio_out','uio_oe']
    ext={f'{b}[{i}]' for i in range(8) for b in buses}|{'clk','rst_n','ena'}
    assert set(ports.split())==ext|{'VGND','VDPWR'}
    for name in list(pinout)[1:]:
        pins=re.search(r'module\s+'+name+r'\s*\((.*?)\)',lib,re.S)[1].replace(',',' ').split()
        assert set(pins)==set(pinout[name])-{'VSS','VDD'},(name,pins)
    cells=[]
    counts=Counter()
    refs=defaultdict(list)
    for ln in body.splitlines():
        if not ln.strip() or ln.startswith('*'):continue
        inst,*nets,cell=ln.split()
        assert inst.startswith('X') and cell.startswith('sg13g2_')
        pins=dict(zip(pinout[cell],nets,strict=True))
        assert pins.pop('VSS')=='VGND' and pins.pop('VDD')=='VDPWR'
        counts[cell]+=1
        for p,n in pins.items():
            assert n not in {'VGND','VDPWR'}
            refs[n].append((cell,p))
        cells.append((cell,pins))
    assert len(cells)==24868
    mesh,= [net for net,pins in refs.items() if len(pins)==2001]
    assert mesh not in ext
    assert Counter(refs[mesh])=={('sg13g2_buf_8','X'):1,('sg13g2_antennanp','A'):1000,
                                 ('sg13g2_nand2_1','A'):1000}
    ctrl,=[p['A'] for c,p in cells if c=='sg13g2_buf_8' and p['X']==mesh]
    assert ctrl=='uo_out[6]'
    receivers=[p for c,p in cells if c=='sg13g2_nand2_1' and p['A']==mesh]
    selections=Counter(p['B'] for p in receivers)
    banks=Counter()
    for c,p in cells:
        if c=='sg13g2_buf_2' and p['X'] in selections:
            banks[p['A']]+=selections[p['X']]
    assert len(selections)==126 and sorted(banks.values())==[40]+[48]*20
    # The net and cell labels are arbitrary. Retain connectivity and exact pin names.
    aliases={n:f'n{i}' for i,n in enumerate(sorted(set(refs)-ext))}
    lines=['// Derived from KLayout LVS. For zero-delay simulation only.',
           '`default_nettype none',
           'module omega_from_gds(input wire clk, rst_n, ena, input wire [7:0] ui_in, uio_in,',
           '    output wire [7:0] uo_out, uio_out, uio_oe);']
    lines += [f'wire {n};' for n in aliases.values()]
    for i,(c,pins) in enumerate(cells):
        p=', '.join(f'.{p}({aliases.get(net,net)})' for p,net in pins.items())
        lines.append(f'{c} c{i} ({p});')
    lines += ['wire [20:0] en_probe = {'+', '.join(aliases[n] for n in sorted(banks))+'};',
              'wire [999:0] rx_probe = {'+', '.join(aliases[p['Y']] for p in receivers)+'};',
              'wire step_probe = '+aliases[mesh]+';', 'endmodule','`default_nettype wire']
    dest.write_text('\n'.join(lines)+'\n')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    result=dict(source=str(src),source_sha256=sha(src),verilog_library_sha256=sha(models),
                bound_verilog_sha256=sha(dest),instances=len(cells),masters=dict(sorted(counts.items())),
                all_supply_pairs_checked=True,mesh=mesh,mesh_terminals=len(refs[mesh]),
                selected_bank_sizes=sorted(banks.values()),distinct_receivers=len(receivers))
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(f'LVS SPICE -> SG13G2 Verilog, {len(cells)} cells and {len(refs[mesh])} mesh terminals.')
if __name__=='__main__':translate(*map(Path,sys.argv[1:]))
