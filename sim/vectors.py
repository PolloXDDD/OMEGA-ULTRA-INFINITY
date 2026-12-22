#!/usr/bin/env python3
"""Build deterministic packet / answer pairs. Oracle evaluates truth tables in Python."""
from pathlib import Path
from collections import Counter
from itertools import product
import json,random,sys
MASK=(1<<1000)-1
PAT=sum(((((i*13+i//7)%29)<12))<<i for i in range(1000))
ZERO,ONE,INV,DUP,AND,OR,XOR,NAND=range(0x800,0x808)
OP={AND:lambda a,b:a and b,OR:lambda a,b:a or b,XOR:lambda a,b:a!=b,NAND:lambda a,b:not(a and b)}
def truth(ops,vec):
    stack=[]; regs={}
    for tok in ops:
        if tok<2000:stack.append(bool((vec>>tok)&1))
        elif tok==DUP:stack.append(stack[-1])
        elif tok==INV:stack[-1]=not stack[-1]
        elif tok in (ZERO,ONE):stack.append(tok==ONE)
        elif tok in OP:stack.append(OP[tok](stack.pop(),stack.pop()))
        elif 0x900<=tok<=0x91f:regs[tok-0x900]=stack.pop()
        elif 0x920<=tok<=0x93f:stack.append(regs[tok-0x920])
        else:raise ValueError(tok)
    assert len(stack)==1
    return bool(stack[0])
def program(n,r,depth):
    if depth==0 or r.random()<.22:
        return [r.randrange(n)] if r.random()<.9 else [r.choice([ONE,ZERO])]
    if r.random()<.20: return program(n,r,depth-1)+[INV]
    return program(n,r,depth-1)+program(n,r,depth-1)+[r.choice(list(OP))]

def run(short=False):
    f=Path('build'); f.mkdir(exist_ok=True)
    tag='quick' if short else 'full'
    counts=Counter(); lines=[]; stats=[]
    def issue(command=0,arg=0,status=1,mask=0x1f,ticks=0,pattern=0,rst=1,en=1):
        assert 0<=arg<4096
        lines.append(f'{rst:x} {en:x} {pattern:x} {0x8000 | (command<<12) | arg:04x} {mask:02x} {status:02x} {ticks:d}')
    def reset():
        issue(rst=0,mask=0xff)
        issue(en=0,mask=0xff)
    def error(cmd,arg=0,ticks=0):
        issue(cmd,arg,0x19,ticks=ticks); counts['rejected']+=1
    def load(bits):
        for i in range(125): issue(1,(bits>>(8*i))&255)
    def read(i,bit,code=0):
        issue(4,i,code|1|int(bit)<<5,0x3f)
        counts['readback']+=1
    def sample(v,pat=0):
        issue(2,v,1,0x9f,21*(3+(v>>2)),pat)
        counts['captures']+=1
    def solve(n,ops,vec,exact=True,verify_witness=True):
        assert all(t>=0x800 or t<n for t in ops) and (not exact or len(ops)<=64)
        issue(5,n|(0x800 if exact else 0))
        for tok in ops:issue(6,tok)
        tries=(1<<n) if exact else 1
        # Enumerate the Boolean space in a different order from the DUT.
        good=[a for a in range(tries) if truth(ops,a if exact else vec)]
        sat=bool(good)
        seed=vec&((1<<n)-1)
        step=min((a^seed for a in good),default=tries-1) if exact else 0
        code=0x08|(2 if sat else 4 if exact else 0)
        issue(7,0,code|1,ticks=(step+1)*(1+len(ops)) if exact else 0)
        counts['SAT' if sat else 'UNSAT' if exact else 'INDETERMINATE']+=1
        counts['exact' if exact else 'stream']+=1
        stats.append(dict(n=n,words=len(ops),exact=exact,trials=step+1,result=('SAT' if sat else 'UNSAT' if exact else 'UNKNOWN')))
        if sat and verify_witness:
            wit=vec^step
            assert truth(ops,wit)
            for idx in range(n) if n<=12 else (0,1,998,999,1000,1001,1998,1999):
                read(idx,(wit>>idx)&1,code)
    rng=random.Random(1301000)
    reset()
    error(4);error(5,1);error(2,1);error(3);error(5,2001);error(0,2)
    solve(0,[ZERO],0);solve(0,[ONE],0)
    issue(0,0)
    sample(0,1)
    pick=range(1000) if not short else (0,1,47,48,49,951,959,960,998,999)
    for i in pick:read(i,(PAT>>i)&1)
    error(5,1001); error(4,1000);error(4,2000)
    issue(0,1,status=0x41,mask=0xff)
    sample(0)
    for i in (0,48,999):read(i,1)
    issue(3)
    sample(2|4,0)
    read(0,0);read(999,0);read(1000,1);read(1999,1)
    issue(0,0)
    a=rng.getrandbits(1000)
    b=rng.getrandbits(1000)
    load(b);sample(1,1);issue(3)
    load(a);sample(0x3f,1)
    vec=(a^MASK^PAT)|((b^PAT)<<1000)
    for i in (range(2000) if not short else [0,37,123,999,1000,1517,1999]):
        read(i,(vec>>i)&1)
    # A real 2,000-variable conjunction, with every literal checked, then a miss.
    ops=[]
    for idx in range(2000):
        ops+=[idx]
        if not ((vec>>idx)&1):ops+=[INV]
        if idx: ops+=[AND]
    solve(2000,ops,vec,False)
    solve(2000,ops+[INV],vec,False)
    solve(3,[0,1,AND,0x91f,0x93f,2,OR,0x93f,XOR],vec)
    solve(2,[1,DUP,INV,AND],vec)
    solve(2,[0,1,NAND,DUP,XOR],vec,False)
    for _ in range(8 if short else 180):
        n=rng.randint(1,4 if short else 7)
        p=program(n,rng,4)
        solve(n,p,vec,True)
        solve(n,p,vec,False)
    solve(1,[0]+[INV]*63,vec)
    if not short:
        # A complete 12-variable UNSAT and a last-assignment SAT.
        solve(12,[11,DUP,INV,AND],vec)
        p=[]
        for idx in range(12):
            p+=[idx]+([INV] if (vec>>idx)&1 else [])+([AND] if idx else [])
        solve(12,p,vec)
    for bad in (INV,DUP,XOR,0x900,0x920,0xfff,0x7d0,1):
        issue(5,1);error(6,bad)
        issue(5,0x801);issue(6,bad);error(7,ticks=1)
    issue(5,0x801);error(7)
    issue(5,1);issue(6,0);issue(6,0);error(7)
    issue(5,0x801);issue(6,0);issue(6,0);error(7,ticks=3)
    error(5,0x80d);error(2,64);error(1,256);error(6,0);error(7)
    issue(5,0x801)
    for _ in range(64): issue(6,ONE)
    error(6,INV)
    issue(5,1)
    for _ in range(32):issue(6,ONE)
    error(6,ONE)
    issue(5,1);error(1,42)
    issue(1,0);error(5,1)
    reset()
    error(4,0);error(3)
    (f/(tag+'.vec')).write_text('\n'.join(lines)+'\n')
    data=dict(kind=tag,packets=len(lines),counts=dict(counts),max_stream_words=max(x['words'] for x in stats),cases=stats)
    (f/(tag+'.json')).write_text(json.dumps(data,indent=1)+'\n')
    print({k:v for k,v in data.items() if k!='cases'})
if __name__=='__main__':run('--quick' in sys.argv)
