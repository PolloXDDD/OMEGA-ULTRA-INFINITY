#!/usr/bin/env python3
"""Associate OpenSTA endpoints with physically traced taps. Units converted from seconds to ns."""
import json,csv,re
from pathlib import Path
from collections import Counter

def one(c,taps):
    def read(tag):
        return json.loads(Path(f'build/{c}_{tag}.json').read_text())['checks']
    sample=read('rx');assert len(sample)==1000
    start={r['endpoint']:1e9*r['data_arrival_time'] for r in read('arm')}
    stop={r['endpoint']:1e9*r['data_arrival_time'] for r in read('ready')}
    assert len(start)==len(stop)==22
    rows=[]
    for r in sample:
        i=int(r['startpoint'][8:-1])
        ff=taps[i]['ff']
        assert r['endpoint']==ff+'/D' and r['target_clock_path'][-1]['pin']==ff+'/CLK'
        clock=r['target_clock_path'][-1]['arrival']*1e9
        bank=f"bank_en[{i//48}]"
        first=min(start[bank],start['excite'])
        last=max(stop[bank],stop['excite'])
        # Pessimistic zero added data minimum delay from either changing control.
        # Use each path's propagated receive clock, hold requirement and uncertainty.
        required=(r['data_arrival_time']-r['slack'])*1e9
        rows.append(dict(row=i,bank=i//48,ff=ff,sample_clk_ns=clock,earliest_control_ns=first,
            latest_control_ns=last,hold_required_ns=required,zero_added_delay_hold_ns=first-required,
            earliest_control_after_sample_clk_ns=first-clock))
    rows.sort(key=lambda x:x['row'])
    assert [r['row'] for r in rows]==list(range(1000))
    out=Path('reports/timing')
    with (out/(c+'_boundary.csv')).open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    log=Path('build/arrival_'+c+'.log').read_text()
    unannotated=re.findall(r'(?m)^\s*(clkload\d+/[YX])\s*$',log)
    assert len(set(unannotated))==41 and 'Found 41 unannotated drivers.' in log
    setup=float(re.search(r'([\-0-9.]+)\s+slack \(MET\)',log)[1])
    (out/(c+'_boundary.log')).write_text(log)
    return dict(rows=len(rows),unloaded_clock_dummy_outputs=len(unannotated),
      min_control_after_sample_clock_ns=min(r['earliest_control_after_sample_clk_ns'] for r in rows),
      worst_hold_zero_added_delay_ns=min(r['zero_added_delay_hold_ns'] for r in rows),
      last_control_ns=max(r['latest_control_ns'] for r in rows),setup_slack_at_100ns_arrival_ns=setup)

if __name__=='__main__':
    taps=list(csv.DictReader(open('reports/taps.csv')))
    summary={c:one(c,taps) for c in ('ff','tt','ss')}
    Path('reports/timing/boundary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
