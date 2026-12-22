#!/usr/bin/env python3
"""Compare all logic cones, cutting only at identical named flip-flops.
The comparison uses exact interned Python tuples, not simulation signatures.
No approximation for different topologies: an unrecognized rewrite is rejected.
"""
import json,re,hashlib,sys
from pathlib import Path
from functools import lru_cache

def graph(json_path,table):
    module=json.loads(json_path.read_text())['modules']['omega_core']
    inputs={}; launch={}; sinks={}; regs={}; buffers=0; dummy=[]
    def intern(key):
        return table.setdefault(key,len(table))
    for name,port in module['ports'].items():
        for i,bit in enumerate(port['bits']):
            n=(name,i)
            if port['direction']=='input':
                assert bit not in inputs
                inputs[bit]=intern(('port',n))
            else:
                assert port['direction']=='output'
                sinks[('pin',name,i)]=bit
    for name,c in module['cells'].items():
        cell=re.sub(r'_\d+$','',c['type'])
        directions=c['port_directions']
        edges=c['connections']
        assert c['type'].startswith('sg13g2_') and all(len(x)==1 for x in edges.values())
        args={p:bits[0] for p,bits in edges.items() if directions[p]=='input'}
        outs=[bits[0] for p,bits in edges.items() if directions[p]=='output']
        if not outs:
            assert name.startswith('clkload') and cell in ('sg13g2_inv','sg13g2_buf')
            dummy.append(name)
            continue
        q,=outs
        assert q not in launch and q not in inputs
        if cell=='sg13g2_dfrbpq':
            assert set(args)=={'D','CLK','RESET_B'}
            inputs[q]=intern(('ff',name))
            regs[name]=c['type']
            for p,wire in args.items():sinks[('ff',name,p)]=wire
        else:
            if cell=='sg13g2_buf':buffers+=1
            launch[q]=(cell,tuple(sorted(args.items())))
    @lru_cache(maxsize=None)
    def code(bit):
        if bit in inputs:return inputs[bit]
        if isinstance(bit,str):
            assert bit in ('0','1')
            return intern(('constant',bit))
        cell,args=launch[bit]
        if cell=='sg13g2_buf':
            assert len(args)==1 and args[0][0]=='A'
            return code(args[0][1])
        return intern((cell,tuple((p,code(src)) for p,src in args)))
    enc={k:code(w) for k,w in sinks.items()}
    assert len(regs)==3984
    return enc,regs,dict(input_bits=len(inputs)-len(regs),output_bits=len(sinks)-3*len(regs),
           registers=len(regs),clock_loads_without_output=len(dummy),noninverting_buffers=buffers)

def main(folder,out):
    table={}
    a,regs0,c0=graph(folder/'core_read.json',table)
    b,regs1,c1=graph(folder/'route_read.json',table)
    assert regs0.keys()==regs1.keys()
    assert a.keys()==b.keys()
    mismatches=[k for k in a if a[k]!=b[k]]
    assert not mismatches,mismatches[:20]
    report=dict(method='Exact per-pin logic DAGs. Same named state boundaries. Strip only non-inverting buffers and SG13G2 drive-strength suffixes.',
        inputs={f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in ['core.v','route.v']},
        mapped=c0,routed=c1,resized_registers=sum(regs0[r]!=regs1[r] for r in regs0),
        matched_sink_pins=len(a),matched_data=len(regs0),matched_clock=len(regs0),matched_reset=len(regs0),
        matched_output_bits=c0['output_bits'],mismatches=0)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
