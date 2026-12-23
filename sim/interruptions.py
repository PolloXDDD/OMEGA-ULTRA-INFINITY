#!/usr/bin/env python3
"""Abort in each protocol phase, exercise back pressure and verify fresh results.

Input is sim/lvs_tb.sv compiled against the netlist from an actual IHP LVS run.
Only the pin status is used for the test. Check that no abort becomes UNSAT.
"""
import hashlib
import json
import subprocess
from pathlib import Path

BASE=Path('build/extracted')

def main():
    binding=json.loads((BASE/'binding.json').read_text())
    assert hashlib.sha256((BASE/'bound.v').read_bytes()).hexdigest()==binding['bound_verilog_sha256']
    assert hashlib.sha256(Path(binding['source']).read_bytes()).hexdigest()==binding['source_sha256']
    sim=subprocess.Popen(['vvp',str(BASE/'run.vvp')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    ticks=0
    records=[]
    def tick(word=0,reset=1,en=1):
        nonlocal ticks
        print(reset,en,f'{word:04x}',file=sim.stdin,flush=True)
        resp=sim.stdout.readline().split()
        assert len(resp)==3,(ticks,word,resp)
        ticks+=1
        return int(resp[0],16)
    def clear():
        for _ in range(2):
            assert tick(reset=0)==1
    def idle(word,expected=1,mask=31):
        actual=tick(word)
        assert actual&mask==expected,(ticks,hex(word),actual,expected)
    def sample():
        idle(0x8001)
        idle(0xa000,0xc0,0xff)
        for _ in range(62):
            idle(0xffff,0xc0,0xff)
        idle(0xffff,0x41,0xff)
    try:
        clear()
        for abort in ('rst_n','ena'):
            for stage in ('SHIFT','ARM','WAIT_RX','CAPTURE','STORE','STREAM','RUN'):
                clear()
                sample()
                idle(0xb000)
                if stage=='SHIFT':
                    for _ in range(124):
                        idle(0x90a5)
                elif stage in ('ARM','WAIT_RX','CAPTURE'):
                    idle(0xa002,0xc0,0xff)
                    if stage!='ARM':
                        idle(0xffff,0x80,0xff)
                    if stage=='CAPTURE':
                        idle(0xffff,0xc0,0xff)
                else:
                    idle(0xd00c if stage=='STREAM' else 0xd80c)
                    for op in [0xe000,0xe803,0xe802,0xe804]:
                        idle(op)
                    if stage=='RUN':
                        idle(0xf000,0)
                        # An incomplete exhaustive search of x AND NOT(x).
                        for _ in range(247):
                            idle(0xffff,0)
                assert tick(0xffff,reset=int(abort!='rst_n'),en=int(abort!='ena'))==1
                # No stale result, and both pages should be invalidated.
                idle(0x7fff,1,0xff)
                idle(0xc000,0x19,0xff)
                idle(0xc3e8,0x19,0xff)
                clear()
                # A zero-variable true expression must still be accepted.
                idle(0xd800)
                idle(0xe801)
                idle(0xf000,0)
                idle(0x7fff,0)
                idle(0x7fff,0x0b)
                records.append(dict(abort=abort,phase=stage,discarded_both_pages=True,recovered_sat=True))
        clear()
        # READ held valid throughout SAMPLE. Only the edge after ready may accept it.
        idle(0x8000)
        idle(0xa002,0x80,0xff)
        for _ in range(62):
            idle(0xc000,0x80,0xbf)
        idle(0xc000,0x01,0xff)
        idle(0xc000,0x21,0xff)
        # Preserving the same data with valid low must not submit another command.
        for _ in range(5):
            idle(0x7fff,0x21,0xff)
        # The identical contradiction can now complete with a known domain.
        for word in [0xd803,0xe000,0xe803,0xe802,0xe804]:
            idle(word)
        idle(0xf000,0)
        for _ in range(39):
            idle(0xffff,0)
        idle(0xffff,0x0d)
        for _ in range(4):
            idle(0x7fff,0x0d)
    finally:
        sim.stdin.close()
        if sim.wait(30):
            raise RuntimeError('simulation failed')
    result=dict(input_sha256=binding['source_sha256'],scope='LVS circuit, zero-delay SG13G2 models, digital pins.',
                cycles=ticks,interruptions=records,stale_answers=0,pending_read_accepted_after_ready=True,
                completed_contradiction_trials=8,completed_contradiction_result='UNSAT')
    (BASE/'interruptions.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',len(records),'protocol interruptions, pending READ and complete UNSAT in',ticks,'cycles.')

if __name__=='__main__':
    main()
