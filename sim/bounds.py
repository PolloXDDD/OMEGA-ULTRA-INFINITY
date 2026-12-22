#!/usr/bin/env python3
"""Simultaneously stress the declared input, stack, scratch and replay limits."""
from pathlib import Path
import hashlib,json,random,subprocess
from vectors import truth,AND,XOR,DUP,INV,ZERO,ONE
B=Path('build/bounds')
B.mkdir(parents=True,exist_ok=True)
commands=[]
cases=[]
def issue(word,expect=1,cycles=0,mask=31,reset=1):
    commands.append(f'{reset} 1 0 {word:04x} {mask:02x} {expect:02x} {cycles}')
def page(word):
    for i in range(125):issue(0x9000+((word>>(8*i))&255))
def evaluate(desc,n,ops,exact,vec):
    if exact:
        hits=[a for a in range(1<<n) if truth(ops,a)]
        assert (not hits) or hits==[(1<<n)-1]
        assert vec==0 and len(ops)==64 and n==12
        trials=1<<n
    else:
        hits=[vec] if truth(ops,vec) else []
        trials=1
    result='SAT' if hits else 'UNSAT' if exact else 'INDETERMINATE'
    status={'SAT':11,'UNSAT':13,'INDETERMINATE':9}[result]
    issue(0xd000+n+(0x800 if exact else 0))
    for op in ops:issue(0xe000+op)
    latency=(len(ops)+1)*trials if exact else 0
    issue(0xf000,status,latency)
    if hits:
        for i in range(n):issue(0xc000+i,status|(((hits[0]>>i)&1)<<5),mask=63)
    cases.append(dict(name=desc,variables=n,tokens=len(ops),trials=trials,
            cycles_after_finish=latency,expected=result,verified_witness_bits=n if hits else 0))
def main():
    issue(0,reset=0);issue(0,reset=0);page(0)
    parity=[0];conj=[0]
    for i in range(1,12):parity.extend([i,XOR]);conj.extend([i,AND])
    evaluate('parity and its complement',12,parity+[DUP,INV,AND]+[INV]*38,True,0)
    evaluate('only the last trial satisfies',12,conj+[ONE,XOR,INV]+[ZERO,XOR]*19,True,0)
    vector=random.Random(1724160).getrandbits(2000)
    page(vector>>1000);issue(0xb000);page(vector)
    def literal(i):return [i]+([] if (vector>>i)&1 else [INV])
    ops=[]
    # Use all 32 scratch registers as accumulators, checking all 2,000 inputs.
    for r in range(32):
        for i in range(r,2000,32):
            ops.extend(literal(i))
            if i!=r:ops.append(AND)
        ops.append(0x900+r)
    # A deterministic sequence of extra constraints, with continuing fan-out
    # and dependency across the 16-bit packet-count boundary.
    for i in range(11000):
        a=i%32;b=(a+7)%32
        ops.extend([0x920+a,0x920+b,AND]+literal((337*i+13)%2000)+[AND,0x900+a])
    # The reduction fills all 32 stack entries at once.
    ops.extend([0x920+i for i in range(32)]+[AND]*31)
    assert len(ops)>65536
    evaluate('long stream, 32 live registers and depth 32',2000,ops,False,vector)
    page(vector^1)
    evaluate('same program, one changed bit',2000,ops,False,vector^1)
    vectors=B/'limits.vec'
    vectors.write_text('\n'.join(commands)+'\n')
    subprocess.run(['iverilog','-g2012','-s','tb','-o',str(B/'test.vvp'),'sim/tb.sv','rtl/omega_core.v'],check=True)
    sim=subprocess.run(['vvp',str(B/'test.vvp'),'+vectors='+str(vectors)],check=True,capture_output=True,text=True)
    total=len(commands)+sum(c['cycles_after_finish'] for c in cases)
    assert f'PASS packets={len(commands)} cycles={total}' in sim.stdout
    report=dict(testbench='sim/tb.sv + rtl/omega_core.v',vector_sha256=hashlib.sha256(vectors.read_bytes()).hexdigest(),
                packets=len(commands),cycles=total,results=cases,passed=True)
    (B/'bounds.json').write_text(json.dumps(report,indent=2)+'\n')
    print(sim.stdout.strip(),flush=True)
if __name__=='__main__':main()
