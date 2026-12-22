#!/usr/bin/env python3
"""Complex AC solution on 2*N*N metal nodes. Neumann ends. No resistor coarsening.
The rank-one correction at each vertical frequency includes a tap on each row.
The 16 drive leads share a resistive M4 bus. All quantities in SI unless marked.
"""
import argparse, json, os, re
from pathlib import Path
import numpy as np
from scipy.fft import idct
from scipy.sparse import diags, eye, kron, bmat, coo_matrix
from scipy.sparse.linalg import spsolve

NF=16

def feeds(q):
    # M1..M4 through 16 contact stacks, common horizontal stripe, 16 M5 stubs.
    common=q['rv']*3/q['pickups']+q['rs4']*q['bus_squares']
    lead=q['rv']+q['rs5']*q['stub_squares']
    seg=q['rs4']*q['seg_squares']
    bus=np.minimum.outer(np.arange(NF),np.arange(NF))*seg
    return bus+common+lead*np.eye(NF)
def model(n,q,f):
    s=2j*np.pi*f
    k=np.arange(n)
    d=2-2*np.cos(np.pi*k/n)
    # Rows are on M4, columns on M5. The via at every coordinate is explicit.
    basis=np.sqrt(2/n)*np.cos(np.pi/n*k[:,None]*(np.arange(NF)+.5))
    basis[0,:]=1/np.sqrt(n)
    b0=basis[:,0]
    ax=d[None,:]/q['rx']+s*q['c4']
    ay=d[:,None]/q['ry']+s*q['c5']
    v=1/q['rv']
    inv=1/(ax*ay+v*(ax+ay))
    f44=(ay+v)*inv
    f55=(ax+v)*inv
    f45=v*inv
    # Apply shunt loads on M4 x=0 using Sherman-Morrison, one per y mode.
    yc=s*q['ce']
    correction=1/(1+yc*(f44@np.square(b0)))
    cross=f45@(basis*b0[:,None])
    z=basis.T@(((np.square(b0)@f55)[:,None])*basis)
    z-=cross.T@((np.square(b0)*yc*correction)[:,None]*cross)
    i=np.linalg.solve(z+feeds(q),np.ones(NF))
    zin=1/i.sum()
    w=i*zin
    edge=idct(b0*correction*(cross@w),type=2,norm='ortho')
    return zin,edge,w

def direct(n,q,f):
    # Independent nodal solve of a small test system checks the modal algebra.
    D=diags([-np.ones(n-1),np.r_[1,2*np.ones(n-2),1],-np.ones(n-1)],[-1,0,1])
    I=eye(n*n);v=I/q['rv'];s=2j*np.pi*f
    h=kron(eye(n),D)/q['rx']+s*q['c4']*I+v
    h+=diags((np.arange(n*n)%n==0)*(s*q['ce']))
    a=kron(D,eye(n))/q['ry']+s*q['c5']*I+v
    B=coo_matrix((np.ones(NF),(n*n+np.arange(NF),np.arange(NF))),shape=(2*n*n,NF)).tocsr()
    F=np.linalg.inv(feeds(q))
    system=bmat([[h,-v],[-v,a]],format="csr")+B@coo_matrix(F)@B.T
    x=spsolve(system,B@(F@np.ones(NF)))
    ips=F@(1-B.T@x)
    return 1/ips.sum(),x[:n*n:n]/ips.sum(),ips/ips.sum()

def params(m,field,corner,screen):
    p=field['itf'][corner]
    factor=p['er']/4.1
    f=next(s for s in field['solutions'] if s['screen']==screen and s['step_nm']==10)
    assert m['injection_V4']==NF
    drive=m['exciter']
    x1,y1,x2,y2=drive['M4_bus_nm']
    width=y2-y1
    points=drive['V1_V2_V3_centers_nm']
    x0,y0=m['first_center_nm']
    # Approximate current collection to the last pickup as equipotential.
    # The forward part of the bus and each of the 16 stubs are explicit.
    bus=(x0-max(x for x,y in points))/width
    stub=(y0-drive['feed_y_nm'])/drive['M5_stub_width_nm']
    rx=p['r4']*m['pitch_x_nm']/m['row_width_nm']
    ry=p['r5']*m['pitch_y_nm']/m['column_width_nm']
    # Lead capacitance, from the LEF CperSQDIST and fringe model. Include
    # the M4 extensions to the receivers and the small M1/M2/M3 landings.
    length=np.mean(1104.0-(1082.420+3.360*(np.arange(1000)%6)))
    clead=(length*(.26*.00894+2*.045)+.74*(.2*.012+2*.0448)+
           1.35*(.22*.0181+2*.0447)+1.1*(.2*.0349+2*.0316))*factor # fF/receiver
    # Linear AC calculation only. Nonlinear transients instantiate PSP devices and
    # the two PDK protection diodes separately, without re-adding this gate load.
    gate={'min':3.07279,'typ':2.88593,'max':2.72248}[corner]
    # Mid-bias small-signal junction capacitances for dantenna and dpantenna.
    mid={'min':.66,'typ':.60,'max':.54}[corner]
    diode=sum(a*c/(1+mid/u)**g for a,c,u,g in [(0.6084,.9371,.696,.3036),(3.12,.01821,.598,.01923),
        (4,.005,.7,.5),(1.407,.8252,.6628,.3171),(4.78,.03657,.5241,.1512),(4,.003,.7,.5)])
    return dict(pickups=len(points),bus_squares=bus,stub_squares=stub,
                seg_squares=m['pitch_x_nm']/width,rs4=p['r4'],rs5=p['r5'],rx=rx,ry=ry,rv=p['via'],c4=f['M4_pF']*1e-18*factor,
                c5=f['M5_pF']*1e-18*factor,ce=(gate+diode+clead)*1e-15,
                lead_fF=float(clead),liberty_fF=gate,diode_fF=diode)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('geometry',type=Path)
    ap.add_argument('field',type=Path)
    ap.add_argument('dest',type=Path)
    args=ap.parse_args()
    m=json.loads(args.geometry.read_text())['streams'][0]
    field=json.loads(args.field.read_text())
    assert field['grid_hash']==m['grid_hash_sorted_nm']
    n=m['columns_M5']; assert n==m['rows_M4']==1000
    data={'grid_hash':field['grid_hash'],'layout_sha256':m['sha256'],'injections':NF,'nodes':2*n*n,'line_segments':2*n*(n-1),'via_branches':n*n}
    q=params(m,field,'typ','open')
    a=model(23,q,1e10);b=direct(23,q,1e10)
    data['max_relative_error_n23']=float(max(np.max(np.abs(x/y-1)) for x,y in zip(a,b)))
    assert data['max_relative_error_n23']<1e-7
    data['cases']=[]
    args.dest.mkdir(exist_ok=True)
    for corner,screen in [('min','open'),('typ','open'),('typ','lower'),('typ','both'),('max','both')]:
        q=params(m,field,corner,screen)
        cmetal=(q['c4']+q['c5'])*n*n
        ct=cmetal+n*q['ce']
        case=dict(corner=corner,screen=screen,parameters=q,grid_pF=cmetal*1e12,total_ac_pF=ct*1e12,ac=[])
        for f in (1e6,10e6,100e6,1.e9):
            z,taps,w=model(n,q,f)
            if f==1.e6:
                r=float(z.real)
                assert abs(z.imag*2*np.pi*f*ct+1)<1e-4
                case['r_equiv_ohm']=r
                case['current_split']=list(w.real)
                assert all(w.real>0)
                out=np.c_[np.arange(n),taps.real,taps.imag]
                np.savetxt(args.dest/f'edge_{corner}_{screen}.csv',out,delimiter=',',fmt=['%d','%.9g','%.9g'],
                           header='row,real_Z_ohm,imag_Z_ohm',comments='')
            zeq=r+1/(2j*np.pi*f*ct)
            case['ac'].append(dict(f_Hz=f,real_Z_ohm=float(z.real),imag_Z_ohm=float(z.imag),
                input_model_error=float(abs((zeq-z)/z)),tap_spread_ohm=float(np.max(abs(taps-taps[0]))),
                tap0_real_ohm=float(taps[0].real),tap999_real_ohm=float(taps[-1].real)))
        data['cases'].append(case)
        print(corner,screen,round(ct*1e12,4),'pF',round(r,6),'ohm',case['ac'][-1],flush=True)
    (args.dest/'modal.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
