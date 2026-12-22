#!/usr/bin/env python3
"""Drive the digital pads of the GDS-derived circuit. Verify bank coverage and answers."""
from pathlib import Path
from collections import Counter
import sys,subprocess,json
sys.path.insert(0,'tools')
from omega import AIG,transact
def main(exe,output):
    proc=subprocess.Popen(['vvp',exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    all_bits=(1<<1000)-1
    hits={}
    count=0
    def tick(word,rst=1):
        nonlocal count
        print(rst,1,f'{word:04x}',file=proc.stdin,flush=True)
        count+=1
        status,en,rx=(int(x,16) for x in proc.stdout.readline().split())
        assert en.bit_count()<=1
        active=rx^all_bits
        if en and status&64:
            assert active.bit_count() in (40,48)
            if en in hits: assert hits[en]==active
            else:
                assert all(active&other==0 for other in hits.values())
                hits[en]=active
        else: assert active==0
        return status
    cases=[]
    try:
        for _ in range(2):assert tick(0,0)==1
        for name,mode,opts,want in [
          ('contradiction','exact',dict(source='raw',pulse=True),'UNSAT'),
          ('shared','exact',dict(source='raw',wait=16),'SAT'),
          ('shared','stream',dict(source='mix',assignment=2),'INDETERMINATE'),
          ('and2000','stream',dict(source='raw',pulse=True),'SAT'),
          ('and2000','stream',dict(source='mix',drive=1,assignment=1<<1723),'INDETERMINATE'),
          ('and2000','stream',dict(assignment=(1<<2000)-1),'SAT')]:
            circ=AIG.parse(Path(f'examples/{name}.aag').read_text())
            result,witness=transact(tick,circ,mode,**opts)
            assert result==want
            if name=='and2000' and want=='SAT':assert witness==(1<<2000)-1
            cases.append(dict(name=name,mode=mode,source=opts.get('source','shift'),result=result,
                              verified_witness_bits=0 if witness is None else circ.n))
        assert sum(hits.values())==all_bits and len(hits)==21
        # A rejected oversized exact request must give fault and UNKNOWN.
        assert tick(0xd80d)&31==0x19
    finally:
        proc.stdin.close()
        if proc.wait(30):raise RuntimeError('simulation failed')
    data=dict(method='KLayout extracted SPICE, bound to IHP zero-delay gate models. No imposed sense inputs.',
              cycles=count,passes=cases,outcomes=dict(Counter(c['result'] for c in cases)),
              disjoint_banks=len(hits),observed_receiver_transitions=sum(v.bit_count() for v in hits.values()),
              oversized_exact_rejected=True)
    output.write_text(json.dumps(data,indent=2)+'\n')
    print(f'PASS extracted gates, {count} cycles, {len(hits)} banks, all 1000 receive outputs switched.')
if __name__=='__main__':main(sys.argv[1],Path(sys.argv[2]))
