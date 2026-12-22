#!/usr/bin/env python3
"""Connect AAG host code to real RTL through a synchronous, packet-by-packet link.
Use selected-receiver plateaus from PSP, a conservative 0.2/0.8 VDD threshold
and the ideal disabled NAND level. This is a sampled interface regression.
"""
import random, subprocess, sys, json, argparse
from pathlib import Path
import numpy as np
sys.path[:0]=['tools','sim']
from omega import AIG,transact,packets
from vectors import truth

def check_compiler():
    rng=random.Random(630600)
    runs=0
    for test in range(160):
        n=rng.randrange(1,7)
        gates=[]
        for ident in range(n+1,n+1+rng.randrange(1,48)):
            a=rng.randrange(ident*2)
            b=rng.randrange(ident*2)
            gates.append((2*ident,max(a,b),min(a,b)))
        circuit=AIG(tuple(2*i for i in range(1,n+1)),tuple(gates),2*ident+rng.randrange(2))
        tokens=circuit.compile()
        for word in range(1<<n):
            runs+=1
            assert truth(tokens,word)==circuit.evaluate(word)
    for bad in ('aag 2 1 1 1 0','aag 1 1 0 1 0\n1\n2','aag 2 1 0 1 1\n2\n4\n4 4 1',
                'aag 0 0 0 2 0\n0\n1','aag 1 0 0 1 0\n2','aag 0 0 0 1 0 0 1\n0',
                'aag 2001 2001 0 1 0'):
        try: AIG.parse(bad)
        except ValueError: pass
        else: raise AssertionError(bad)
    return runs

def replay(source):
    waves=json.loads((source/'transient.json').read_text())
    plateaus=[]
    for r in waves['cases']:
        data=np.loadtxt(source/(r['name']+'.dat'),skiprows=1)
        ys=np.interp([410e-9,190e-9],data[:,0],data[:,4])/r['VDD']
        assert np.all((ys<.2)|(ys>.8))
        plateaus.append(dict(name=r['name'],receiver_VDD_fraction_at_low_and_high=ys.tolist(),
                             levels=[int(y>.8) for y in ys]))
    return plateaus

class Link:
    def __init__(self,hdl):
        self.proc=subprocess.Popen(['vvp',hdl],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                   text=True,bufsize=1)
        self.bank=self.drive=self.cycles=0
        self.levels=(1,0)
        self.enabled=set()
    def tick(self,word,rst_n=1,ena=1):
        y=(1<<1000)-1
        if self.bank:
            assert self.bank.bit_count()==1 and self.bank<1<<21
            b=self.bank.bit_length()-1
            self.enabled.add(b)
            if not self.levels[self.drive]:
                y^=((1<<min(48,1000-48*b))-1)<<(48*b)
        print(rst_n,ena,f'{word:04x}',f'{y:0250x}',file=self.proc.stdin,flush=True)
        line=self.proc.stdout.readline()
        if not line: raise RuntimeError("simulation stopped")
        status,self.bank,self.drive=(int(x,16) for x in line.split())
        assert self.drive==((status>>6)&1)
        self.cycles+=1
        return status
    def close(self):
        self.proc.stdin.close()
        if self.proc.wait(10): raise RuntimeError("vvp exit status")

def regression(hdl,plateaus):
    bridge=Link(hdl)
    tick=bridge.tick
    def reset():
        for _ in range(2): assert tick(0,0)==1
    def example(stem):
        return AIG.parse(Path('examples/'+stem+'.aag').read_text())
    results=[]
    try:
        reset()
        # Abort SAMPLE, partial SHIFT, STORE, STREAM, then an exhaustive RUN.
        assert tick(0xa03e)&0x80 and not tick(0xe000)&1
        reset()
        assert tick(0x9055)==1
        assert tick(0,1,0)==1 and tick(0xc000)==0x19
        for cmd in [0xd800,0xd000]:
            reset()
            assert tick(cmd)==1 and tick(0xe800)==1
            assert tick(0,1,0)==1 and tick(0xf000)==0x19
        reset()
        for _ in range(125): assert tick(0x9000)==1
        assert tick(0xd80c)==1 and tick(0xe800)==1 and tick(0xf000)==0
        for _ in range(77): assert tick(0)==0
        assert tick(0,1,0)==1 and tick(0xc000)==0x19
        for case in plateaus:
            reset()
            bridge.levels=case['levels']
            for name,mode,want,opts in [
                ('contradiction','exact','UNSAT',dict(source='raw',pulse=True)),
                ('shared','exact','SAT',dict(source='raw',wait=16)),
                ('shared','stream','INDETERMINATE',dict(source='mix',assignment=2)),
                ('shared','stream','SAT',dict(source='mix',drive=1))]:
                outcome,w=transact(tick,example(name),mode,**opts)
                assert outcome==want
                results.append(dict(case=case['name'],name=name,mode=mode,outcome=outcome,witness=w))
        many=example('and2000')
        for opts,want in [(dict(source='raw',pulse=True),'SAT'),
                          (dict(source='mix',pulse=True,assignment=1<<1723),'INDETERMINATE'),
                          (dict(assignment=(1<<2000)-1),'SAT')]:
            outcome,w=transact(tick,many,'stream',**opts)
            assert outcome==want
            if outcome=='SAT': assert w==(1<<2000)-1
            results.append(dict(case=plateaus[-1]['name'],name='and2000',mode='stream',outcome=outcome,
                                verified_witness_bits=2000 if w is not None else 0))
        try: packets(many,'exact')
        except ValueError: pass
        else: raise AssertionError('accepted oversized exact program')
        assert bridge.enabled==set(range(21))
    finally:
        bridge.close()
    return dict(cycles=bridge.cycles,banks=len(bridge.enabled),cases=results)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('hdl',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    runs=check_compiler()
    plateaus=replay(a.source)
    data=dict(executable=str(a.hdl),compiler_truth_cases=runs,plateaus=plateaus,
              **regression(a.hdl,plateaus))
    a.output.write_text(json.dumps(data,indent=2)+'\n')
    print('PASS',runs,'AAG truth cases,',len(data['cases']),'host runs,',data['cycles'],'clock cycles')
