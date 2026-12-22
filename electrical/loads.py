#!/usr/bin/env python3
"""Load of each NAND Y. Nominal SPEF, pin capacitance at three corners and LEF extension."""
import argparse,csv,hashlib,json,os,math,re
from pathlib import Path
import numpy as np

def characterize(file):
    sc=Path(os.environ['PDK_ROOT'])/'ihp-sg13g2/libs.ref/sg13g2_stdcell'
    libs={'ff':'fast_1p32V_m40C','tt':'typ_1p20V_25C','ss':'slow_1p08V_125C'}
    caps={}; limits={}
    for corner,name in libs.items():
        t=(sc/'lib'/f'sg13g2_stdcell_{name}.lib').read_text()
        assert 'capacitive_load_unit (1,pf);' in t
        for c in t.split('  cell (')[1:]:
            cell=c.split(')')[0]
            for p in c.split('    pin (')[1:]:
                pin=p.split(')')[0]
                v=re.search(r'(?m)^\s+capacitance : (.+);',p)
                if v: caps[corner,cell,pin]=float(v[1])*1e3
            if cell=='sg13g2_nand2_1':
                limits[corner]=1e3*float(re.search(r'max_capacitance : (.*);',c)[1])
    text=file.read_text()
    assert '*C_UNIT 1 PF' in text and '"PIN_CAP NONE"' in text
    entries=text.split('\n*D_NET ')
    lut=dict(re.findall(r'^(\*\d+) (sense_n\[\d+\])$',entries[0],re.M))
    records=[]
    for seg in entries[1:]:
        key,load=seg.splitlines()[0].split()
        if key not in lut:continue
        name=lut[key]
        i=int(name[8:-1])
        assert f'*P {name} I' in seg
        sinks=re.findall(r'^\*I [^:]+:(\w+) I \*D (sg13g2_\w+)$',seg,re.M)
        assert len(sinks)==1,(name,sinks)
        pin,cell=sinks[0]
        # First-order length of the extension inside the custom receiver (um).
        # Includes vertical M2 and horizontal M3 from the NAND output to the DEF port.
        j=i%6
        via_y=(.420,.840,1.680,2.100,2.940,3.360)[j]
        ypin=1.68 if i//6%2 else 2.1
        dl3=2.55+3.36*j
        dl2=max(.66,abs(via_y-ypin)+.30)
        ext=dl3*(.2*.012+2*.0448)+dl2*(.22*.0181+2*.0447)
        s=float(load)*1e3
        record=dict(row=i,bank=i//48,first_load=f'{cell}/{pin}',spef_fF=s,extension_est_fF=ext)
        for corner in libs:
            record[f'{corner}_pin_fF']=caps[corner,cell,pin]
            record[f'{corner}_total_fF']=s+ext+caps[corner,cell,pin]
        records.append(record)
    records.sort(key=lambda x:x['row'])
    assert [x['row'] for x in records]==list(range(1000))
    summary={'spef_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'lines':len(records),
             'liberty_max_output_fF':limits}
    allmax=0
    for col in ['spef_fF','ff_total_fF','tt_total_fF','ss_total_fF']:
        arr=np.array([r[col] for r in records])
        stats=dict(zip(['min','p50','p90','p95','p99','max'],np.percentile(arr,[0,50,90,95,99,100])))
        stats['row_max']=int(arr.argmax())
        stats['mean']=float(arr.mean())
        summary[col]=stats
        allmax=max(allmax,stats['max'])
    summary['stress_load_fF']=10*math.ceil(allmax/10)
    summary['within_liberty_load']=bool(allmax<=min(limits.values()))
    return records,summary

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('spef',type=Path)
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    a.dest.mkdir(parents=True,exist_ok=True)
    table,summary=characterize(a.spef)
    with (a.dest/'loads.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=table[0])
        w.writeheader()
        w.writerows(table)
    (a.dest/'loads.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
