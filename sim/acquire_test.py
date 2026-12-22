#!/usr/bin/env python3
"""Exercise a physical readout protocol against the circuit extracted by LVS."""
import hashlib, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, 'tools')
from acquire import sweep

folder = Path('build/extracted')
binding = json.loads((folder/'binding.json').read_text())
assert hashlib.sha256(Path(binding['source']).read_bytes()).hexdigest() == binding['source_sha256']
assert hashlib.sha256((folder/'bound.v').read_bytes()).hexdigest() == binding['bound_verilog_sha256']
p = subprocess.Popen(['vvp', str(folder/'run.vvp')], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, text=True, bufsize=1)

def tick(word, reset_n=1):
    print(reset_n, 1, f'{word:04x}', file=p.stdin, flush=True)
    # Only read the external byte, ignoring internal debug fields.
    return int(p.stdout.readline().split()[0], 16)

def progress(r):
    if r['baseline'] and r['invert']:
        print('Completed wait setting', r['wait_clocks'], flush=True)

try:
    for _ in range(2):
        assert tick(0, 0) == 1
    data = sweep(tick, save=progress)
finally:
    p.stdin.close()
    if p.wait(30):
        raise RuntimeError('extracted simulator failed')

assert data['acquisition_count'] == 64 and data['bits_read'] == 64000
assert data['distinct_observed_words'] == 2 and data['mismatches'] == 0
assert all(r['busy_clocks'] == 21*(2+r['wait_clocks']) for r in data['records'])
assert all(r['bank_high_rows'] == [48*r['target_level']]*20+[40*r['target_level']] for r in data['records'])
report = dict(source_sha256=binding['source_sha256'],
              model='IHP zero-delay cells bound to KLayout SPICE. Digital acquisition after two reset clocks. No analog or silicon measurement.',
              **data)
(folder/'acquisition.json').write_text(json.dumps(report, indent=2)+'\n')
print('PASS', data['clocks'], 'clocks after reset, 64 acquisitions, 64000 READs through digital pins.')
