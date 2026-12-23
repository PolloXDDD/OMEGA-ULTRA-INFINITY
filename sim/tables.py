#!/usr/bin/env python3
"""Check every 3-input truth table at every seed through the external protocol.

The DUT receives a disjunction of minterms. The oracle only reads truth-table
bits. Test complete searches and single-candidate streaming, with idle cycles
inside the input stream. All three bits of every claimed witness are observed.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess

WORK=Path('build/tables')

def compile_table(value):
    tokens=[]
    for assignment in range(8):
        if not (value>>assignment)&1:
            continue
        merge=bool(tokens)
        for index in range(3):
            tokens.append(index)
            if not (assignment>>index)&1:
                tokens.append(0x802)
            if index:
                tokens.append(0x804)
        if merge:
            tokens.append(0x805)
    return tokens or [0x800]

def main():
    WORK.mkdir(parents=True,exist_ok=True)
    counts={'exact':Counter(),'stream':Counter()}
    vectors=[]
    witnesses=[]
    delays=0
    idle=0
    def send(cmd,status=1,mask=0x1f,cycles=0,reset=1):
        nonlocal delays
        vectors.append(f'{reset} 1 0 {cmd:04x} {mask:02x} {status:02x} {cycles}')
        delays+=cycles
    for _ in range(2):
        send(0,mask=0xff,reset=0)
    by_trials=Counter()
    for seed in range(8):
        # Exercise both drives, inversion modes, and page XOR. At the
        # digital test fixture the selected row reads drive XOR pulse.
        base=seed&1
        pulse=(seed>>1)&1
        send(0x8000|base)
        packed=seed^(((1<<1000)-1) if base^pulse else 0)
        for i in range(125):
            send(0x9000|((packed>>(8*i))&255))
        wait=(seed*5)%16
        send(0xa001|(pulse<<1)|(wait<<2),cycles=21*(3+wait))
        for i in range(3):
            send(0xc000|i,1|(((seed>>i)&1)<<5),mask=0x3f)
        for value in range(256):
            tokens=compile_table(value)
            assert 1<=len(tokens)<=64
            for exact in (True,False):
                mode='exact' if exact else 'stream'
                send(0xd803 if exact else 0xd003)
                for j,op in enumerate(tokens):
                    if (j+seed+value)%11==0:
                        # valid low, nonzero data including a spurious FINISH.
                        send(0x7fff)
                        idle+=1
                    send(0xe000|op)
                n=8 if exact else 1
                hit=next((i for i in range(n) if (value>>(seed^i))&1),None)
                state='SAT' if hit is not None else ('UNSAT' if exact else 'INDETERMINATE')
                counts[mode][state]+=1
                status={'SAT':11,'UNSAT':13,'INDETERMINATE':9}[state]
                tries=hit+1 if hit is not None else n
                latency=(1+len(tokens))*tries if exact else 0
                send(0xf000,status,cycles=latency)
                if exact:
                    by_trials[tries]+=1
                if hit is not None:
                    word=seed^hit
                    assert (value>>word)&1
                    for i in range(3):
                        send(0xc000|i,status|(((word>>i)&1)<<5),mask=0x3f)
                    witnesses.append(word)
    assert counts=={'exact':{'SAT':2040,'UNSAT':8},'stream':{'SAT':1024,'INDETERMINATE':1024}}
    vec=WORK/'tables.vec'
    vec.write_text('\n'.join(vectors)+'\n')
    subprocess.run(['iverilog','-g2012','-s','tb','-o',str(WORK/'tables.vvp'),
                    'sim/tb.sv','rtl/omega_core.v'],check=True)
    proc=subprocess.run(['vvp',str(WORK/'tables.vvp'),'+vectors='+str(vec)],
                        capture_output=True,text=True)
    clocks=delays+len(vectors)
    line=f'PASS packets={len(vectors)} cycles={clocks}'
    if proc.returncode!=0 or line not in proc.stdout:
        raise ValueError(proc.stdout[-700:]+proc.stderr[-400:])
    digest=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
    result=dict(scope='All three-input truth functions and all initial assignments at the RTL interface.',
                rtl_sha256=digest('rtl/omega_core.v'),testbench_sha256=digest('sim/tb.sv'),
                stimulus_sha256=digest(vec),functions=256,seeds=8,programs=4096,
                longest_program=max(len(compile_table(x)) for x in range(256)),
                outcomes=counts,exact_trials=dict(sorted(by_trials.items())),idle_packets=idle,
                witness_bits_read=3*len(witnesses),clocks=clocks,passed=True)
    (WORK/'tables.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS all 256 three-input truth tables, 8 seeds, 2 modes,',clocks,'cycles,',
          3*len(witnesses),'verified witness bits.')

if __name__=='__main__':
    main()
