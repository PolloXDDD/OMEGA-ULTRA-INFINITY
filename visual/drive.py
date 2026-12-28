#!/usr/bin/env python3
"""Show the two actual exciter cells and the matched PSP discharge tests."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import klayout.db as k
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

DATA=Path('reports/drive')
BG='#f7f9fc'
INK='#11233a'
MUTED='#52677d'
TEAL='#007468'
BLUE='#365bb2'
GOLD='#efae43'
SHADES={'original':BLUE,'revised':TEAL}
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def draw(ax,file):
    design=k.Layout()
    design.read(str(file))
    c=design.cell('OMEGA_TX')
    assert design.dbu==.001
    for n,color in [(1,'#236b7b'),(5,'#9b70bd'),(8,'#5a769c'),(6,'#eff6ff')]:
        region=k.Region(c.begin_shapes_rec(design.layer(n,0))).merged()
        for p in region.decompose_trapezoids_to_region().each():
            coords=np.array([(v.x,v.y) for v in p.each_point_hull()])*design.dbu
            ax.add_artist(Polygon(coords,facecolor=color,ec='none',antialiased=False,alpha=1 if n!=8 else .8))
    r=k.Region(c.begin_shapes_rec(design.layer(1,0)))&k.Region(c.begin_shapes_rec(design.layer(5,0)))
    selected=[]
    for p in r.each():
        b=p.bbox()
        if b.left>=2000 and b.bottom<1500:
            selected.append(b.width())
            xy=np.array([(v.x,v.y) for v in p.each_point_hull()])*design.dbu
            ax.add_artist(Polygon(xy,facecolor=GOLD,ec='none'))
    assert len(selected)==8 and len(set(selected))==1
    ax.set_xlim(-.3,10.3)
    ax.set_ylim(-.48,4.26)
    ax.set_aspect('equal')
    ax.set_facecolor('#101f36')
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():s.set_visible(False)
    return selected[0]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--layout',type=Path,default=Path('reports/drive/revised/block/frontend.gds'))
    args=parser.parse_args()
    record=json.loads((DATA/'comparison.json').read_text())
    fig=plt.figure(figsize=(14,10.1),facecolor=BG)
    def text(x,y,s,size=11,c=INK,b=False,align='left'):
        fig.text(x,y,s,color=c,fontsize=size,ha=align,va='center',fontweight='bold' if b else 'normal')
    text(.048,.953,'OMEGA ULTRA INFINITY     /     EXCITER DESIGN',10,TEAL,True)
    text(.048,.897,'Reducing the discharge current',24,INK,True)
    text(.95,.898,'Same grid    ·    280 fF per output',11,MUTED,False,'right')
    axes=[fig.add_axes([x,.22,.384,.251]) for x in [.091,.56]]
    for index,(label,gds,heading) in enumerate([
           ('original',Path('experiments/drive/reference/frontend.gds'),'Reference'),
           ('revised',args.layout,'Revised')]):
        item=record[label]
        color=SHADES[label]
        assert digest(gds)==item['layout_sha256']
        x=.05+.466*index
        pic=fig.add_axes([x,.542,.433,.261])
        length=draw(pic,gds)
        assert length==item['discharge_length_nm']
        text(x,.827,heading+'     /     '+str(length)+' nm discharge channels',12,color,True)
        transient=DATA/label/'min_open.dat.gz'
        case=item['cases']['min_open']
        assert digest(transient)==case['wave_sha256']
        data=np.loadtxt(io.BytesIO(gzip.decompress(transient.read_bytes())),skiprows=1)
        t=(data[:,0]*1e9)-200.75
        for a,values in zip(axes,(-data[:,5]*1e3,data[:,3])):
            a.plot(t,values,color=color,label=heading,lw=2)
    text(.05,.519,'GDSII at the same scale. Gold marks the eight nMOS channels. Larger contact spacing accommodates the longer gates.',10.5,MUTED)
    for a,name,units in zip(axes,['Grid current during discharge','Grid voltage during discharge'],['Current (mA)','Voltage (V)']):
        a.set_facecolor(BG)
        a.set_title(name,loc='left',fontsize=12,pad=11,color=INK,fontweight='bold')
        a.set_xlim(-.5,16)
        a.set_xlabel('Time from command midpoint (ns)',labelpad=7,fontsize=10)
        a.set_ylabel(units,labelpad=7,fontsize=10)
        a.tick_params(labelsize=10,length=0,pad=6)
        a.set_axisbelow(True)
        a.grid(True,axis='y',color='#d7e1ec',lw=.8)
        for s in a.spines.values():s.set_visible(False)
        a.legend(loc='upper right',fontsize=10,frameon=False)
    text(.05,.121,'Peak discharge current by process corner',12,INK,True)
    for x,label,caption in [(.05,'min_open','Fast'),(.35,'typ_both','Typical'),(.65,'max_both','Slow')]:
        u,v=[record[version]['cases'][label]['discharge_mA'] for version in ('original','revised')]
        text(x,.082,f'{caption}     {u:.3f} → {v:.3f} mA    (−{100*(1-v/u):.1f}%)',11,TEAL,True)
    text(.05,.038,'Curves show the fast corner at 1.32 V and −40 °C with a distant reference plane. All runs use IHP PSP models and ideal supply rails.',10,MUTED)
    fig.savefig('figures/drive.png',facecolor=BG,dpi=170)
    plt.close(fig)

if __name__=='__main__':main()
