#!/usr/bin/env python3
"""Correlate OpenROAD antenna flags with contacted driver diffusion in the GDS.
This is a diagnostic, distinct from the cumulative process-deck DRC.
"""
import csv,json,re,sys,os
from pathlib import Path
from collections import Counter
from functools import lru_cache
import klayout.db as k

def run(gds,routed,report,out):
    ly=k.Layout();ly.read(str(gds))
    assert ly.dbu==.001
    @lru_cache(None)
    def diffusion(cell,pin):
        c=ly.cell(cell)
        def r(i):return k.Region(c.begin_shapes_rec(ly.layer(i,0))).merged()
        label=next(s for s in c.shapes(ly.layer(8,25)).each() if s.is_text() and s.text.string==pin)
        x,y=label.text.x,label.text.y
        metal=r(8).interacting(k.Region(k.Box(x-1,y-1,x+1,y+1)))
        assert not metal.is_empty()
        contacts=r(6).interacting(metal)
        # No remote tracks, M2 bridges, or diffusion across a gate included.
        active=(r(1)-r(5)).interacting(contacts)
        return round(active.area()*ly.dbu**2,8)
    text=routed.read_text()
    inst=dict(re.findall(r'^\s*- (\S+) (sg13g2_\w+) ',text.split('\nCOMPONENTS ')[1].split('END COMPONENTS')[0],re.M))
    terms={}
    for s in re.split(r'\n\s*- ',text.split('\nNETS ')[1].split('END NETS')[0])[1:]:
        head=s.split('+')[0].split(';')[0]
        name=head.split()[0]
        terms[name]=re.findall(r'\( (\S+) (\S+) \)',head)
    rows=[]
    for sec in re.split('(?m)^Net: ',report.read_text())[1:]:
        name=sec.split()[0]
        flagged=[float(v) for v in re.findall(r'Cumulative area ratio:\s+([.\d]+)\s+Required ratio:\s+200.00 \(Cumulative area\) \(VIOLATED\)',sec)]
        assert len(flagged)==sec.count('(VIOLATED)')>0,name
        driver=[(inst[i],pin) for i,pin in terms[name] if i!='PIN' and (pin in ('X','Y','Q','L_LO','L_HI') or inst[i]=='sg13g2_antennanp')]
        kind='driver'
        if name.startswith('sense_n['):
            assert not driver
            driver=[('sg13g2_nand2_1','Y')];kind='receiver'
        if name.startswith(('ui_in[','uio_in[')):kind='input_protection'
        assert len(driver)==1,(name,driver)
        cell,pin=driver[0]
        area=diffusion(cell,pin)
        rows.append(dict(net=name,source=kind,cell=cell,pin=pin,openroad_peak_ratio=max(flagged),
            flagged_layers=len(flagged),physical_contacted_um2=area,above_016um2=area>.16))
    assert len(rows)==len(set(r['net'] for r in rows))
    with (out/'antenna_sources.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    summary=dict(flagged_nets=len(rows),flagged_layer_checks=sum(r['flagged_layers'] for r in rows),
        grouped_sources=Counter(r['source'] for r in rows),min_output_diffusion_um2=min(r['physical_contacted_um2'] for r in rows),
        above_threshold=sum(r['above_016um2'] for r in rows),openroad_unprotected_limit=200,
        largest_openroad_ratio=max(r['openroad_peak_ratio'] for r in rows),
        comment='Port-to-cell association from DEF, output diffusion in library geometries read from the delivered GDS. The IHP antenna deck determines final ratios.')
    (out/'antenna_review.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
