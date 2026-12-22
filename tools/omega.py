#!/usr/bin/env python3
"""OMEGA ULTRA INFINITY host, ASCII AIGER (one combinational output) to pin packets.

Only the standard library is required. For the physical interface call transact() with
a function that applies the packet before a rising edge and returns uo_out after it.
The caller controls synchronous reset and ena. Packets are uio_in followed by ui_in.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import argparse, json, sys

ZERO,ONE,INV,DUP,AND,OR,XOR,NAND=range(0x800,0x808)
DRIVE,SHIFT,SAMPLE,COPY,READ,BEGIN,TOKEN,FINISH=range(8)

@dataclass(frozen=True)
class AIG:
    inputs: tuple[int,...]
    gates: tuple[tuple[int,int,int],...]
    output: int

    @property
    def n(self):
        return len(self.inputs)

    @classmethod
    def parse(cls,text):
        """Read ordered AAG inputs and ANDs. Reject latches, constraints and properties."""
        lines=iter(text.splitlines())
        def take():
            s=next(lines,None)
            if s is None: raise ValueError("truncated AAG")
            return s.split()
        def uint(s):
            if not s.isascii() or not s.isdecimal(): raise ValueError("expected unsigned decimal")
            return int(s)
        sig,*params=take()
        if sig!='aag' or not 5<=len(params)<=9: raise ValueError("expected aag M I L O A [0 0 0 0]")
        m,i,l,o,a,*extended=map(uint,params)
        if l or o!=1 or any(extended): raise ValueError("one output, no latches or extra properties")
        if i>2000 or i+a>m: raise ValueError("invalid maximum ID or over 2000 inputs")
        def read(count):
            words=take()
            if len(words)!=count: raise ValueError("wrong number of literals")
            vals=tuple(map(uint,words))
            if any(v>2*m+1 for v in vals): raise ValueError("literal above maximum")
            return vals
        seen={0}
        def add(v):
            if v&1 or v in seen: raise ValueError("duplicate, zero or inverted definition")
            seen.add(v)
            return v
        inputs=tuple(add(read(1)[0]) for _ in range(i))
        output=read(1)[0]
        gates=[]
        for _ in range(a):
            lhs,x,y=read(3)
            if max(x,y)>=lhs or x&~1 not in seen or y&~1 not in seen:
                raise ValueError("unsupported forward reference or cycle")
            gates.append((add(lhs),x,y))
        if output&~1 not in seen: raise ValueError("undefined output")
        for line in lines:
            if line.strip()=='c': break
            if line.strip() and not (line[0] in 'io' and line.split()[0][1:].isdigit()):
                raise ValueError("unexpected extra AAG data")
        return cls(inputs,tuple(gates),output)

    def evaluate(self,assignment):
        """Independent, direct traversal of the input AAG for witness checking."""
        values={0:0}
        for i,v in enumerate(self.inputs): values[v]=(assignment>>i)&1
        def get(ref): return values[ref&~1]^(ref&1)
        for v,x,y in self.gates: values[v]=get(x)&get(y)
        return get(self.output)

    def compile(self):
        """Postfix, at most two operands on stack. Reuse scratch at last use.
        A single-use output consumed by the next AND remains on the stack.
        """
        counts=Counter([self.output&~1])
        active=[]
        for gate in reversed(self.gates):
            v,x,y=gate
            if counts[v]:
                counts.update((x&~1,y&~1))
                active.append(gate)
        active.reverse()
        source={0:ZERO,**{v:j for j,v in enumerate(self.inputs)}}
        live={}
        free=set(range(32))
        tokens=[]
        carry=None
        def consume(ref):
            nonlocal carry
            base=ref&~1
            if base==carry: carry=None
            elif base in source: tokens.append(source[base])
            else: tokens.append(0x920+live[base])
            if ref&1: tokens.append(INV)
            counts[base]-=1
            if base in live and not counts[base]: free.add(live.pop(base))
        for j,(v,x,y) in enumerate(active):
            if carry==y&~1: x,y=y,x
            consume(x)
            consume(y)
            tokens.append(AND)
            following=active[j+1][1:] if j+1<len(active) else (self.output,)
            if counts[v]==1 and v in {q&~1 for q in following}:
                carry=v
            else:
                if not free: raise ValueError("more than 32 simultaneously live intermediates")
                addr=min(free)
                free.remove(addr)
                live[v]=addr
                tokens.append(0x900+addr)
        consume(self.output)
        assert carry is None and not live
        return tokens

def packet(cmd,data=0):
    if not (0<=cmd<8 and 0<=data<4096): raise ValueError("packet field overflow")
    return 0x8000+(cmd<<12)+data

def packets(circuit,mode,assignment=0,source='shift',drive=0,pulse=False,wait=1):
    """Assemble one trial. wait is an integral number of clocks, 1 to 16."""
    if mode not in ('exact','stream'): raise ValueError("select exact or stream")
    if source not in ('shift','raw','mix'): raise ValueError("unknown acquisition source")
    if assignment<0 or assignment.bit_length()>circuit.n: raise ValueError("assignment out of range")
    if source=='raw' and assignment: raise ValueError("raw mode overwrites the assignment")
    if not 1<=wait<=16 or drive not in (0,1): raise ValueError("invalid wait or baseline")
    if source=='shift' and (pulse or wait!=1 or drive):
        raise ValueError("drive, pulse and wait apply only to acquisition")
    code=circuit.compile()
    if mode=='exact' and (circuit.n>12 or len(code)>64):
        raise ValueError("exact requires <=12 inputs and <=64 tokens")
    result=[]
    if source!='shift': result.append(packet(DRIVE,drive))
    # Prepare upper page first and preserve it before writing/sampling the lower page.
    for page in reversed(range((circuit.n+999)//1000)):
        if source!='raw':
            result.extend(packet(SHIFT,(assignment >> (page*1000+8*byte))&255)
                          for byte in range(125))
        if source!='shift':
            result.append(packet(SAMPLE,((wait-1)<<2) | (int(pulse)<<1) | int(source=='mix')))
        if page: result.append(packet(COPY))
    result.append(packet(BEGIN,circuit.n | (0x800 if mode=='exact' else 0)))
    result.extend(packet(TOKEN,t) for t in code)
    result.append(packet(FINISH))
    return result

def transact(tick,circuit,mode,**options):
    """tick(word) returns uo_out after a rising edge. A zero word deasserts valid."""
    words=packets(circuit,mode,**options)
    status=tick(0)
    def send(p,budget):
        nonlocal status
        if not status&1: raise RuntimeError("ready low before packet")
        status=tick(p)
        while not status&1:
            if not budget: raise TimeoutError("ready timeout")
            status=tick(0)
            budget-=1
        if status&0x10: raise RuntimeError(f"device rejected {p:04x}")
    for w in words:
        if w>>12==0xf: limit=(len(circuit.compile())+1)*(1<<circuit.n) if mode=='exact' else 0
        elif w>>12==0xa: limit=21*(3+((w&63)>>2))
        else: limit=0
        send(w,limit)
    if not status&8: raise RuntimeError("missing done")
    code=(status>>1)&3
    if code==3 or (code==2 and mode!='exact'): raise RuntimeError("invalid result code")
    witness=None
    if code==1:
        witness=0
        for j in range(circuit.n):
            send(packet(READ,j),0)
            if status&15!=11: raise RuntimeError("result changed during readback")
            witness|=((status>>5)&1)<<j
        if not circuit.evaluate(witness): raise RuntimeError("witness failed AAG replay")
    return ('INDETERMINATE','SAT','UNSAT')[code],witness

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--mode',choices=['stream','exact'],required=True)
    p.add_argument('--source',choices=['raw','mix','shift'],default='shift')
    p.add_argument('--assignment',type=lambda s:int(s,0),default=0)
    p.add_argument('--drive',type=int,default=0)
    p.add_argument('--pulse',action='store_true')
    p.add_argument('--wait',type=int,default=1)
    p.add_argument('--readback',action='store_true')
    p.add_argument('-o','--output',type=Path)
    args=vars(p.parse_args())
    dest=args.pop('output')
    readback=args.pop('readback')
    try:
        c=AIG.parse(args.pop('file').read_text(encoding='ascii'))
        stream=packets(c,**args)
    except (ValueError,OSError) as e: p.error(str(e))
    if readback: stream.extend(packet(READ,i) for i in range(c.n))
    text=''.join(f'{packet:04X}\n' for packet in stream)
    if dest: dest.write_text(text)
    else: sys.stdout.write(text)
    print(json.dumps(dict(inputs=c.n,tokens=len(c.compile()),packets=len(stream),mode=args['mode'],
        source=args['source'],handshake="wait for ready before each packet")),file=sys.stderr)
if __name__=='__main__': main()
