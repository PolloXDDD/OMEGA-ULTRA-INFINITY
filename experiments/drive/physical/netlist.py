#!/usr/bin/env python3
"""Intended connectivity, specified independently of polygon coordinates."""
import os,re
from pathlib import Path
from collections import OrderedDict

PDK=Path(os.environ["PDK_ROOT"])/"ihp-sg13g2"
SCL=PDK/"libs.ref/sg13g2_stdcell"
CDL=(SCL/"cdl/sg13g2_stdcell.cdl").read_text()
CDL+="\n"+Path(__file__).with_name("analog.cdl").read_text()
LIBRARY={m[1]: (m[2].split(),m[0]) for m in re.finditer(r"(?mis)^\.SUBCKT (\S+) ([^\n]+)\n.*?^\.ENDS[^\n]*",CDL)}
def subckt(name,ports,lines):
    header = f".SUBCKT {name}"
    for i,p in enumerate(ports):
        header += ('\n+ ' if i%10==0 else ' ')+p
    return header+'\n'+'\n'.join(lines)+'\n.ENDS\n'
def cells(used):
    return '* SG13G2 CDL excerpts, copyright IHP PDK Authors, Apache-2.0\n'+'\n'.join(LIBRARY[c][1] for c in sorted(used))+'\n'
def frontend():
    sc=['Xstep mesh excite VDPWR VGND OMEGA_TX']
    for group in range(21):
        for j in range(6):
            sc.append(f'Xselect{group}_{j} select_{group}_{j} bank_en[{group}] VDPWR VGND sg13g2_buf_2')
    for i in range(1000):
        sc += [f'Xrx{i} sense_n[{i}] mesh select_{i//48}_{i%6} VDPWR VGND OMEGA_RX',
               f'Xclamp{i} mesh VDPWR VGND sg13g2_antennanp']
    return sc
FE_CELLS={'sg13g2_buf_2','OMEGA_TX','OMEGA_RX','sg13g2_antennanp'}
if __name__ == "__main__":
    ports=['VDPWR','VGND','excite']+[f'bank_en[{i}]' for i in range(21)]+[f'sense_n[{i}]' for i in range(1000)]
    Path('build/frontend.cdl').write_text(cells(FE_CELLS)+subckt('OMEGA_FRONTEND',ports,frontend()))

def chip(defpath,output):
    """Use the placed net connectivity, without routes, plus the intended frontend.
    Cross-check all cell names and pin signatures against IHP's master CDL.
    """
    src=defpath.read_text()
    components=src.split('\nCOMPONENTS ')[1].split('END COMPONENTS')[0]
    insts=dict(re.findall(r'^\s*- (\S+) (sg13g2_\w+) ',components,re.M))
    assert len(insts)==int(components.split()[0])
    nets=src.split('\nNETS ')[1].split('END NETS')[0]
    internal={f'sense_n[{i}]' for i in range(1000)}|{f'bank_en[{i}]' for i in range(21)}|{'excite'}
    external={'clk','ena','rst_n'} | {f'{bus}[{i}]' for bus in ('ui_in','uo_out','uio_in','uio_out','uio_oe') for i in range(8)}
    pins={}; terms={}; connections={}; used=set(FE_CELLS)
    # Explicit feedthrough on uo_out[6] maps the control, never the mesh.
    entries=re.split(r'\n\s*- ',nets)[1:]
    assert len(entries)==int(nets.split()[0])
    for j,entry in enumerate(entries):
        terminals=re.findall(r'\( (\S+) (\S+) \)',entry.split('+')[0].split(';')[0])
        ports={p for i,p in terminals if i=='PIN'}
        assert ports<=external|internal,ports
        assert len(ports)<=1 or ports=={'uo_out[6]','excite'},ports
        wire=next(iter(ports&external),next(iter(ports),'n'+str(j)))
        for inst,p in terminals:
            assert (inst,p) not in connections
            if inst=='PIN':
                assert p not in pins
                pins[p]=wire
            else:
                assert p in LIBRARY[insts[inst]][0],(inst,p)
                connections[inst,p]=wire
    assert set(pins)==internal|external and pins['excite']=='uo_out[6]'
    lines=[line.replace(' excite ',' '+pins['excite']+' ') for line in frontend()]
    for j,(inst,ref) in enumerate(insts.items()):
        if ref.startswith('sg13g2_fill_'): continue  # no devices
        used.add(ref)
        conns=[]
        for p in LIBRARY[ref][0]:
            if p in ('VDD','VSS'): net={'VDD':'VDPWR','VSS':'VGND'}[p]
            elif (inst,p) in connections: net=connections[inst,p]
            else:
                assert inst.startswith('clkload') and p in ('X','Y'),(inst,p)
                net=f'floating{j}'
            conns.append(net)
        lines.append(' '.join([f'Xdig{j}',*conns,ref]))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(cells(used)+subckt('tt_um_polloxddd_omega',['VDPWR','VGND',*sorted(external)],lines))
    print(output,len(lines),'non-empty subcircuit instances,',len(used),'masters,',len(external)+2,'external pins')
if __name__=='__main__':
    import sys
    if len(sys.argv)>1: chip(Path(sys.argv[1]),Path(sys.argv[2]))
