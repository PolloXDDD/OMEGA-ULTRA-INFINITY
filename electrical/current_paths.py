#!/usr/bin/env python3
"""Resolve drain-contact and via current division from the exciter layout.

Cell-centered sheet resistors on an exact partition of the drawn rectangles.
Every cut is distributed over its area. Drain fingers are equally loaded.
The M4 cross-section four micrometres past the topmost stack is equipotential.
The two unit-current solutions scale the signed current into the passive mesh.
This omits intradevice displacement and crowbar current, AC skin effects,
junction spreading within each drain island, self-heating and supply routing.
"""
import argparse
from pathlib import Path
import gzip, hashlib, io, json, os
import klayout.db as k
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

SHEET=('M1','M2','M3','M4')
CUT=('Contact','Via1','Via2','Via3')
ROOT=Path('reports/electrical')
RULES='libs.doc/doc/SG13G2_os_process_spec.pdf'
SHA_SPEC='974d505886ee62932a50c52c22fbc290db4a70d8a7ce129c0ca8d7934aee160e'
# Tables 2.13 and 2.14, nominal drawn widths, no linewidth compensation.
# Sheet values in ohms per square. Contact and via values in ohms per cut.
PROCESS={
    'min':(-40.,.085,.073,8.,5.),
    'typ':(25.,.110,.088,17.,9.),
    'max':(125.,.135,.103,22.,20.),
}

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def extract(layout):
    ly=k.Layout()
    ly.read(str(layout))
    source=ly.cell('OMEGA_EXCITER')
    assert ly.dbu==.001 and source is not None
    def region(n):
        return k.Region(source.begin_shapes_rec(ly.layer(n,0))).merged()
    via3=region(49)
    plates=[region(i).interacting(via3) for i in (8,10,30,50)]
    assert all(r.size()==1 for r in plates)
    out=plates[-1].bbox()
    wall=via3.bbox().right+4000
    assert wall<out.right and out.height()==2420
    plates[-1]&=k.Region(k.Box(out.left,out.bottom,wall,out.top))
    cuts=[region(6).inside(plates[0]),region(19).inside(plates[1]),
          region(29).inside(plates[2]),via3]
    assert [r.size() for r in cuts]==[20,16,16,16]
    assert all((r-plates[i]).is_empty() and (not i or (r-plates[i-1]).is_empty())
               for i,r in enumerate(cuts))
    def rects(region):
        boxes=[]
        for p in region.decompose_trapezoids_to_region().each():
            assert p.is_box()
            b=p.bbox()
            boxes.append((b.left,b.bottom,b.right,b.top))
        assert sum((x2-x)*(y2-y) for x,y,x2,y2 in boxes)==region.area()
        return sorted(boxes)
    contacts=rects(cuts[0])
    assert all(x2-x==y2-y==160 for x,y,x2,y2 in contacts)
    assert all(x2-x==y2-y==190 for layer in cuts[1:] for x,y,x2,y2 in rects(layer))
    assert len(set(x for x,*_ in contacts))==4
    return [rects(r) for r in plates],[rects(r) for r in cuts],wall

def partition(rects,step):
    # All metal edges and via edges lie exactly on a finite-volume boundary.
    def axis(i):
        fixed=sorted({val for b in rects for val in (b[i],b[i+2])})
        seq=[]
        for a,b in zip(fixed,fixed[1:]):
            seq.extend(range(a,b,step))
        return np.array(seq+[fixed[-1]])
    return axis(0),axis(1)

def solve(plates,cuts,wall,step,corner):
    temp,m1,m2,contact,via=PROCESS[corner]
    rho=[m1*(1+.0034*(temp-25))]+[m2*(1+.0035*(temp-25))]*3
    ax,ay=partition(sum(plates+cuts,[]),step)
    assert ax[-1]==wall
    dx,dy=np.diff(ax),np.diff(ay)
    X,Y=np.meshgrid(dx,dy)
    def span(b):
        x,y,xx,yy=b
        i,j=np.searchsorted(ax,[x,xx])
        u,v=np.searchsorted(ay,[y,yy])
        return np.s_[u:v,i:j]
    ids=[]
    count=0
    edges=[]
    def add(a,b,g):
        assert a.size==b.size==g.size and min(a.min(),b.min())>=0 and g.min()>0
        edges.append((a.ravel(),b.ravel(),g.ravel()))
        return len(edges)-1
    for rs,rects in zip(rho,plates,strict=True):
        q=np.full(X.shape,-1,dtype=int)
        for b in rects:q[span(b)]=0
        mask=q==0
        nn=mask.sum()
        q[mask]=np.arange(count,count+nn)
        count+=nn
        ids.append(q)
        for a,b,g in [
                (q[:,:-1],q[:,1:],2*Y[:,:-1]/(rs*(X[:,:-1]+X[:,1:]))),
                (q[:-1],q[1:],2*X[:-1]/(rs*(Y[:-1]+Y[1:])))]:
            both=(a>=0)&(b>=0)
            add(a[both],b[both],g[both])
    # The drain islands are isolated by the gates. Each has its own node.
    drain={}
    groups={}
    centers=[]
    for z,layer in enumerate(cuts):
        for b in layer:
            s=span(b)
            center=[(b[0]+b[2])//2,(b[1]+b[3])//2]
            terminal=ids[z][s]
            label=CUT[z]
            if z==0:
                key=(center[0],int(center[1]>(ay[0]+ay[-1])//2))
                drain.setdefault(key,count+len(drain))
                src=np.full_like(terminal,drain[key])
            else:src=ids[z-1][s]
            area=X[s]*Y[s]
            g=area/area.sum()/(contact if z==0 else via)
            edge=add(src,terminal,g)
            groups.setdefault(label,[]).append(edge)
            centers.append((label,center))
    assert len(drain)==8
    count+=len(drain)
    a,b,g=[np.concatenate(s) for s in zip(*edges)]
    matrix=coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(count,count)).tocsc()
    wall_cells=np.flatnonzero(ids[3][:,-1]>=0)
    sinks=ids[3][wall_cells,-1]
    gsink=2*dy[wall_cells]/(rho[-1]*dx[-1])
    matrix+=coo_matrix((gsink,(sinks,sinks)),shape=matrix.shape).tocsc()
    rhs=np.zeros((count,2))
    for (x,polarity),node in drain.items():rhs[node,polarity]=.25
    assert np.all(rhs.sum(axis=0)==1.)
    response=splu(matrix).solve(rhs)
    err=np.max(abs(matrix@response-rhs))
    assert err<2e-10
    assert np.max(abs(gsink@response[sinks]-1))<2e-10
    parts={}
    for label,indices in groups.items():
        flows=[]
        for index in indices:
            a,b,g=edges[index]
            flows.append(g@(response[a]-response[b]))
        parts[label]=np.array(flows)
        assert np.max(abs(parts[label].sum(axis=0)-1))<2e-10
    # Each layer's sum equals the unit load. Negative values allow return
    # current within a connected island, which the RMS measurement includes.
    return dict(nodes=int(count),step_nm=step,max_residual_A=float(err),
                equivalent_ohm=np.diag(rhs.T@response).tolist(),sheet_ohm=rho,
                contact_ohm=contact,via_ohm=via),np.vstack(list(parts.values())),centers

def refinement(shape,corner):
    levels=[]
    previous=None
    for step in (160,80,40):
        info,factors,centers=solve(*shape,step,corner)
        if previous is not None:
            info['max_change_in_current_fraction']=float(np.max(abs(factors-previous)))
        levels.append(info)
        previous=factors
        print(corner,step,info['nodes'],info.get('max_change_in_current_fraction'),flush=True)
    assert levels[-1]['max_change_in_current_fraction']<.002
    return levels,factors,centers

def measure(stream,weights,centers):
    a=np.loadtxt(io.BytesIO(gzip.decompress(stream.read_bytes())),skiprows=1)
    t=a[:,0]
    i=a[:,5]*1e3 # mA, >0 for sourcing current into the grid
    assert np.isfinite(a).all() and t[-1]>419.99e-9 and np.min(np.diff(t))>0 and i.min()<0<i.max()
    sources=np.column_stack((np.minimum(i,0),np.maximum(i,0)))
    currents=sources@weights.T
    per_cut=[]
    for (group,xy),wave in zip(centers,currents.T,strict=True):
        per_cut.append(dict(group=group,xy_nm=xy,peak_mA=float(np.max(abs(wave))),
                            rms_mA_per_2us=float(np.sqrt(np.trapezoid(wave**2,t)/2e-6)),
                            mean_abs_mA_per_2us=float(np.trapezoid(abs(wave),t)/2e-6)))
    groups={}
    for label in CUT:
        region=[r for r in per_cut if r['group']==label]
        limit=.3 if label=='Contact' else .4
        worst=max(region,key=lambda r:r['peak_mA'])
        groups[label]=dict(count=len(region),worst_peak_xy_nm=worst['xy_nm'],reference_mA=limit,
          peak_mA=worst['peak_mA'],rms_mA_per_2us=max(r['rms_mA_per_2us'] for r in region),
          mean_abs_mA_per_2us=max(r['mean_abs_mA_per_2us'] for r in region),
          count_pulse_above_reference=sum(r['peak_mA']>limit for r in region))
    return dict(trace_sha256=digest(stream),groups=groups,cuts=per_cut)

def compute(layout,evidence):
    shape=extract(layout)
    doc=Path(os.environ['PDK_ROOT'])/'ihp-sg13g2'/RULES
    assert digest(doc)==SHA_SPEC
    output=dict(layout_sha256=digest(layout),reference=RULES,reference_sha256=SHA_SPEC,
        scope='Grid charging current only. Four equipotential islands per polarity, equal finger drive. Drawn sheet widths. Estimates exclude crowbar current, local storage, package, thermal effects, pulse qualification and other nets.',
        direction=['nMOS discharge','pMOS charge'],wall_x_nm=shape[-1],cases={},solutions={})
    for corner in PROCESS:
        levels,weights,centers=refinement(shape,corner)
        output['solutions'][corner]=dict(steps=levels,
         transfer=[dict(group=g,xy_nm=p,fraction=f.tolist()) for (g,p),f in zip(centers,weights,strict=True)])
        for folder in ('typical','heavy'):
            for name in sorted((evidence/'waves'/folder).glob(corner+'_*.dat.gz')):
                output['cases'][folder+'/'+name.name.split('.')[0]]=measure(name,weights,centers)
    assert len(output['cases'])==10
    return output

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--layout',type=Path,default=Path('gds/tt_um_polloxddd_omega.gds'))
    ap.add_argument('--base',type=Path,default=ROOT)
    ap.add_argument('--out',type=Path,default=ROOT/'current_paths.json')
    args=ap.parse_args()
    data=compute(args.layout,args.base)
    args.out.write_text(json.dumps(data,indent=2)+'\n')
    for label in CUT:
        print(label,max(c['groups'][label]['peak_mA'] for c in data['cases'].values()))
