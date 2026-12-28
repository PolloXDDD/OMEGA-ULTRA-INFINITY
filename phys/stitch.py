#!/usr/bin/env python3
"""Select vertical M2 straps in vacant tracks in the routed SG13G2 core.

Use nm throughout. Each strap must join at least two M1 rails of the same
supply, with a Via1_XY at every such rail. No cuts cross to the other supply.
The original pin, component, and signal sections are frozen during this ECO.
"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys
import klayout.db as k
import numpy as np

B = Path("build")
D = B / "before"
PITCH = 3780
WIDTH = 260
EXT = 150
CLEARANCE = 240
PLANS = B / 'bridges.tsv'
NETS = ('VDPWR', 'VGND')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rails(text):
    result = {}
    specials = text.split('\nSPECIALNETS 2 ;')[1].split('END SPECIALNETS')[0]
    for entry in re.split(r'\n    - ', specials)[1:]:
        name = entry.split()[0]
        for v, y in re.findall(r'Metal1 440 \+ SHAPE FOLLOWPIN \( 2880 (\d+) \) \( 759360 (\d+) \)', entry):
            i, rem = divmod(int(v), PITCH)
            assert rem == 0 and v == y and NETS[i % 2] == name and i not in result
            result[i] = name
    assert sorted(result) == list(range(1, 188))
    return result

def choose(rects, supply):
    # For each M2 obstacle, block the ranges of tracks and inter-rail spans
    # it would touch. Two prefix sums form the occupancy bitmap. Use the
    # complete bbox for nonrectangular shapes, conservatively.
    l, b, r, t = rects.T
    xx = np.arange(3360, 759360, 480)
    xlo = np.searchsorted(xx, l-WIDTH//2-CLEARANCE, side="right")
    xhi = np.searchsorted(xx, r+WIDTH//2+CLEARANCE)
    ylo = np.clip((b-EXT-CLEARANCE)//PITCH, 1, 187)
    yhi = np.clip((t+EXT+CLEARANCE+PITCH-1)//PITCH, 1, 187)
    box = np.zeros((len(xx)+1, 188), dtype=int)
    for x,y,sign in [(xlo,ylo,1),(xhi,ylo,-1),(xlo,yhi,-1),(xhi,yhi,1)]:
        np.add.at(box,(x,y),sign)
    free = box.cumsum(0).cumsum(1)[:-1,:] == 0
    free[:,0] = free[:,-1] = False
    tracks, start = np.nonzero(free[:,1:] & ~free[:,:-1])
    end_tracks, end = np.nonzero(free[:,:-1] & ~free[:,1:])
    assert np.array_equal(tracks, end_tracks)
    for track, a, z in zip(tracks, start+1, end+1, strict=True):
        if z-a < 2:
            continue
        # In an odd number of free spans, pick the polarity on alternate tracks.
        if (z-a)%2 and (track+a)%2:
            a += 1
        z -= (z-a)%2
        assert z>a and supply[a]==supply[z]
        yield supply[a],int(xx[track]),int(a*PITCH),int(z*PITCH)

def plan():
    from assemble import load_def
    src = D/'route.def'
    supply = rails(src.read_text())
    ly = load_def(src)
    assert ly.dbu == .001
    core = ly.cell('omega_core')
    shapes = k.Region(core.begin_shapes_rec(ly.layer(10,0)))
    rects = np.array([(b.left,b.bottom,b.right,b.top) for b in (p.bbox() for p in shapes.each())])
    with PLANS.open('w') as f:
        for net, x, a, z in choose(rects,supply):
            print(net, x, a, z, sep='\t',file=f)
    print('M2 conductors planned',len(PLANS.read_text().splitlines()))

def inspect():
    d1, d2 = (p/'route.def' for p in [D,B])
    a, b = d1.read_text(), d2.read_text()
    supply = rails(a)
    assert rails(b)==supply
    def fixed(s):
        return s.split('\nSPECIALNETS ')[0],s.split('END SPECIALNETS\n')[1]
    assert fixed(a)==fixed(b) and a!=b
    assert (D/'route.v').read_bytes()==(B/'route.v').read_bytes()
    def records(s):
        sections = s.split('\nSPECIALNETS 2 ;')[1].split('END SPECIALNETS')[0]
        return {n.split()[0]: Counter(re.sub(r'^\s*(?:\+ ROUTED|NEW) ', '', ln).rstrip(' ;')
          for ln in n.splitlines()[1:] if ln.strip(' ;')) for n in re.split(r'\n    - ',sections)[1:]}
    before, after = records(a),records(b)
    assert before.keys()==after.keys()==set(NETS)
    totals = {}
    for net in NETS:
        assert not (before[net]-after[net])
        expected = Counter()
        count=cuts=area=0
        for line in PLANS.read_text().splitlines():
            n,x,start,stop=line.split()
            if n!=net:continue
            x,start,stop=map(int,(x,start,stop))
            assert stop>start and supply[start//PITCH]==supply[stop//PITCH]==n
            count+=1
            area+=WIDTH*(stop-start+2*EXT)
            expected[f'Metal2 {WIDTH} + SHAPE STRIPE ( {x} {start-EXT} ) ( {x} {stop+EXT} )']+=1
            for y in range(start,stop+1,2*PITCH):
                expected[f'Metal1 0 + SHAPE STRIPE ( {x} {y} ) Via1_XY']+=1
                cuts+=1
        actual=after[net]-before[net]
        assert actual==expected, (list((actual-expected).items())[:3],list((expected-actual).items())[:3])
        assert set(expected.values())=={1}
        totals[net]=dict(straps=count,cuts=cuts,added_area_nm2=area)
    report=dict(before_def=sha(d1),after_def=sha(d2),netlist_sha256=sha(B/'route.v'),plan_sha256=sha(PLANS),
        width_nm=WIDTH,extension_nm=EXT,track_pitch_nm=480,clearance_to_old_M2_nm=CLEARANCE,
        unchanged_except_specialnets=True,preserved_all_power_records=True,nets=totals,
        straps=sum(d['straps'] for d in totals.values()),cuts=sum(d['cuts'] for d in totals.values()))
    print(json.dumps(report,indent=2))
    (B/'stitch.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    {'plan':plan,'check':inspect}[sys.argv[1]]()
