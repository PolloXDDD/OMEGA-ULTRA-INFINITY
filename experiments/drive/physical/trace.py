#!/usr/bin/env python3
"""Probe conductor components without connecting any labels, pins or implicit nets.
Read all physical layers from disk. For full-chip mode compare receiver destinations
with the synthesized DFF instance map and the corresponding physical placements.
"""
import argparse,csv,hashlib,json,re
from pathlib import Path
import klayout.db as k

def check(value,msg):
    if not value: raise RuntimeError(msg)

def iter_stdcells(layout,top):
    # Walk references, including arrays. No unreferenced library cells are counted.
    def descend(c,tf):
        for inst in c.each_inst():
            name=inst.cell.name
            if not (name.startswith('sg13g2_') or name in ('OMEGA_RX','OMEGA_TX') or inst.cell.child_instances()):continue
            for t in inst.cell_inst.each_trans():
                full=tf*t
                if name.startswith('sg13g2_') or name in ('OMEGA_RX','OMEGA_TX'):yield inst.cell,full
                else:yield from descend(inst.cell,full)
    yield from descend(top,k.Trans())

def extract(path,standalone,outdir,net_dir=Path('build')):
    layout=k.Layout()
    layout.read(str(path))
    top=layout.top_cell()
    check(layout.dbu==.001,"unexpected DBU")
    graph=k.LayoutToNetlist(k.RecursiveShapeIterator(layout,top,[]))
    layers={}
    previous=None
    # Active is NOT shorted across gates. Only metal, contacts and poly.
    fixture=layout.cell('OMEGA_TT26_POWER_TEST')
    upper=(133,134) if fixture is not None else ()
    for mask in (5,6,8,19,10,29,30,49,50,66,67,125,126,*upper):
        p=graph.make_polygon_layer(layout.layer(mask,0),"mask_"+str(mask))
        layers[mask]=p; graph.connect(p)
        if previous is not None: graph.connect(previous,p)
        previous=p
    graph.extract_netlist()
    cache={}
    def probe(layer,x,y):
        if (layer,x,y) not in cache:
            net=graph.probe_net(layers[layer],k.Point(x,y))
            check(net is not None,f'no net {layer} / {x},{y}')
            cache[layer,x,y]=net.qname()
        return cache[layer,x,y]
    def get(l,p):return probe(l,p.x,p.y)
    def pin(cell,T,label):
        if (cell.name,label) not in labels:
            for m in (8,10):
                for sh in cell.shapes(layout.layer(m,25)).each():
                    if sh.is_text():labels[cell.name,sh.text.string]=(m,k.Point(sh.text.x,sh.text.y))
        m,pt=labels[cell.name,label]
        return m,T*pt
    def port(cell,T,name):
        return get(*pin(cell,T,name))
    labels={}
    cells=list(iter_stdcells(layout,top))
    print('Referenced devices and cells',len(cells),flush=True)
    vss=probe(8,808800,34020);vdd=probe(8,807360,37800)
    mesh=probe(50,804240,41895)
    check(len({mesh,vss,vdd})==3,'mesh to PDN short')
    check(probe(67,1283760,671265)==mesh,'far corner disconnected')
    for j in range(1000):
        check(probe(67,804240+j*480,671265)==mesh,f'open column {j}')
    # Trace both sides of every source stack, independently of the CDL.
    # Grounded screen on a lower layer. Probe both ends independently
    # of cell names and confirm that no experimental conductor reaches it.
    for j in range(196):
        x=812880+j*2400
        for y in [42120,44000,670680]:
            check(probe(10,x,y)==vss,'screen open or shorted')
    # The two added post-assembly straps must contact only the intended
    # supply. Probe every cut stack and every TopVia1 from the stream itself.
    added={};tv_count=0
    if not standalone or layout.cell('OMEGA_RECEIVER_POWER') is not None:
        for name,rail,parity,locations,center in (
                ('VDPWR',vdd,1,[762620,763030,764250,764660],763580),
                ('VGND',vss,0,[766480,766890,767300],768740)):
            count=0
            for r in range(parity,170,2):
                if r%8==5:continue
                y=34020+3780*r
                for x in locations:
                    for mask in (8,19,10,29,30,49,50,66,67):
                        check(probe(mask,x,y)==rail,'receiver power stack')
                    count+=1
                for x in (center-420,center+420):
                    for mask in (67,125,126):
                        check(probe(mask,x,y)==rail,'receiver top via')
                    tv_count+=1
            added[name]=count
        check(added=={'VDPWR':256,'VGND':255} and tv_count==298,'receiver power taps')
    if fixture is not None:
        terminal_cuts={}
        for sh in top.shapes(layout.layer(126,2)).each():
            point=sh.bbox().center()
            net=get(126,point)
            check(net in (vss,vdd) and point.x not in terminal_cuts,'invalid terminal')
            terminal_cuts[point.x]=(net,set())
        count=0
        for sh in fixture.shapes(layout.layer(133,0)).each():
            box=sh.bbox()
            pt=box.center()
            check(box.width()==box.height()==900,'TopVia2 dimensions')
            rail,positions=terminal_cuts[pt.x]
            check(pt.y not in positions,'duplicate upper cut')
            positions.add(pt.y)
            check(all(get(m,pt)==rail for m in (126,133,134)),'wrapper power short or open')
            count+=1
        check(len(terminal_cuts)==32 and count==2256,'wrapper via count')
        for net,positions in terminal_cuts.values():
            base,n,rows=(37800,9,5) if net==vss else (77490,8,12)
            check(positions=={base+i*79380+(2*j+1-rows)*980 for i in range(n) for j in range(rows)},'upper via pitch')
    pickups=[]
    for mask in (19,29,49):
        centers=set()
        itr=top.begin_shapes_rec_overlapping(layout.layer(mask,0),k.Box(764240,34660,772240,37080))
        while not itr.at_end():
            loc=itr.trans()*itr.shape().bbox().center()
            if 764240<=loc.x<=772240 and 34660<=loc.y<=37080:
                centers.add((loc.x,loc.y))
            itr.next()
        check(len(centers)==16,'pickup count')
        pickups.append(centers)
    check(pickups[0]==pickups[1]==pickups[2],'misaligned source stacks')
    for x,y in pickups[0]:
        for m in (8,19,10,29,30,49,50):
            check(probe(m,x,y)==mesh,'disconnected pickup')
    for j in range(16):
        x=804240+j*480
        for m in (50,66,67):
            check(probe(m,x,35870)==mesh,'disconnected injection via')
    selectors={}; rx={}; clamps=set(); drive=[];buffers={}; outputs={}; placements={}
    for cell,t in cells:
        x,y=t.disp.x,t.disp.y
        n=cell.name
        placements[n,x,y,t.rot]=cell,t
        if x>=762240:
            if n=='OMEGA_RX':
                yy=t*k.Point(0,1890)
                idx=((yy.y-41580)//3780)*6+(x-762240)//6720
                check(idx not in rx,'duplicate sensor')
                rx[idx]=(cell,t)
            elif n=='sg13g2_antennanp':
                check(port(cell,t,'A')==mesh,'antenna diode not connected')
                clamps.add((x,y,t.rot))
            elif n=='sg13g2_buf_2':
                src=port(cell,t,'A')
                dst=port(cell,t,'X')
                check(dst not in selectors,'shared select buffer output')
                selectors[dst]=src
            elif n=='OMEGA_TX':
                check(port(cell,t,'X')==mesh and port(cell,t,'A')!=mesh,'exciter not connected')
                drive.append(port(cell,t,'A'))
            check(port(cell,t,'VSS')==vss and port(cell,t,'VDD')==vdd,'front end missing rail')
        elif not standalone and n.startswith('sg13g2_buf_'):
            src=port(cell,t,'A')
            buffers.setdefault(src,[]).append((port(cell,t,'X'),x,y))
    check(len(set(clamps))==1000 and len(drive)==1,'missing protection or driver')
    check(set(rx)==set(range(1000)),'incomplete receiver index set')
    enables=[probe(30,761520,41580+(b*8+3)*3780) for b in range(21)]
    check(len(set(enables)|set(drive)|{vss,vdd,mesh})==25,'control short')
    check(probe(30,761520,35700)==drive[0],'exciter input discontinuity')
    check(len(selectors)==126 and set(selectors.values())==set(enables),'incomplete enable tree')
    check(not set(selectors).intersection(set(enables)|set(drive)|{mesh,vdd,vss}),'selector short')
    lanes={}
    external={}
    power_shapes=0
    if not standalone:
        for mask in (50,126):
            for label in top.shapes(layout.layer(mask,25)).each():
                if label.is_text():
                    external[label.text.string]=probe(mask,label.text.x,label.text.y)
        check(len(external)==45 and mesh not in external.values(),'mesh exposed externally')
        check(external['VDPWR']==vdd and external['VGND']==vss,'rail assignment')
        check(external['uo_out[6]']==drive[0],'exciter monitoring bit')
        for sh in top.shapes(layout.layer(126,2)).each():
            b=sh.bbox()
            check(get(126,b.center()) in (vss,vdd),'disconnected power strap')
            power_shapes+=1
        check(power_shapes==32,'power straps')
        deftext=(net_dir/'route.def').read_text().split('END COMPONENTS')[0]
        ffmap={}
        for n,c,x,y,rot in re.findall(r'^\s*- (\S+) (sg13g2_dfrbpq_\d+) [^;]*?\+ (?:PLACED|FIXED) \( (\d+) (\d+) \) (\w+) ;',deftext,re.M):
            x,y=int(x),int(y)
            # DEF is lower-left based, GDS is origin based.
            width={'sg13g2_dfrbpq_1':12960,'sg13g2_dfrbpq_2':13440}[c]
            transform={'N':(x,y,0),'FS':(x,y+3780,4),'S':(x+width,y+3780,2),'FN':(x+width,y,6)}[rot]
            ffmap[n]=placements[(c,*transform)]
        synth=(net_dir/'core.v').read_text()
        for name,body in re.findall(r'sg13g2_dfrbpq_\d+\s+(\S+)\s*\((.*?)\);',synth,re.S):
            i=re.search(r'\.D\(sense_n\[(\d+)\]\)',body)
            if not i:continue
            i=int(i[1])
            check(f'sense_ff[{i}]' in body,f'wrong Q mapping {i}')
            ff,t=ffmap[name]
            mask,pt=pin(ff,t,'D')
            outputs[i]=(get(mask,pt),name,pt.x,pt.y)
        check(len(outputs)==1000 and len(set(e[0] for e in outputs.values()))==1000,'1000 distinct sampling FF required')
    gate_area=k.Region(layout.cell('OMEGA_RX').shapes(layout.layer(5,0))) & k.Region(layout.cell('OMEGA_RX').shapes(layout.layer(1,0)))
    agates=[p.bbox().center() for p in gate_area.each() if p.bbox().width()==250]
    check(len(agates)==2,'need physical nMOS and pMOS gates')
    checked=[]; sense=set(); path_net=set()
    for i in range(1000):
        cell,t=rx[i]
        row=probe(50,804240,41895+i*630)
        check(row==mesh==port(cell,t,'A'),f'disconnected tap {i}')
        check(all(get(5,t*c)==row for c in agates),f'no poly contact {i}')
        b=port(cell,t,'B')
        lane=(i//48,i%6)
        check(selectors[b]==enables[i//48] and lanes.setdefault(lane,b)==b,f'wrong enable {i}')
        q=port(cell,t,'Y')
        check(q not in sense and q not in (mesh,vdd,vss,*enables,*drive),f'short at Y {i}')
        sense.add(q)
        y=41580+(i//6)*3780+(420,840,1680,2100,2940,3360)[i%6]
        check(probe(30,761520,y)==q,f'open at east edge {i}')
        ga=t*agates[0]; gb=t*agates[1]
        dest,inst_id,dx,dy=outputs.get(i,(q,'standalone',0,0))
        depth=0
        while q!=dest:
            check(q in buffers and len(buffers[q])==1 and depth<16,f'broken path to D[{i}] from {q}')
            check(q not in path_net,'aliased paths')
            path_net.add(q)
            q,*_=buffers[q][0]; depth+=1
        check(q not in path_net,'aliased FF inputs'); path_net.add(q)
        checked.append([i,41895+i*630,i//48,ga.x,ga.y,gb.x,gb.y,y,depth,inst_id,dx,dy])
    check(len(set(lanes.values()))==126,"shorted enables")
    outdir.mkdir(exist_ok=True,parents=True)
    with (outdir/'taps.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['row','M4_y_nm','bank','gate1_x_nm','gate1_y_nm','gate2_x_nm','gate2_y_nm','interface_y_nm','buffers','ff','D_x_nm','D_y_nm'])
        w.writerows(checked)
    result=dict(input=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        extractor=f'KLayout {k.__version__} LayoutToNetlist, polygons only',probes=len(cache),
        root=top.name,front_end_only=standalone,distinct_PD_and_grid=True,
        external_pin_count=len(external),straps=power_shapes,mesh_on_external_pin=False if not standalone else None,
        grounded_M2_fingers=196,components_local_ids={'mesh':mesh,'VDPWR':vdd,'VGND':vss},exciter_count=len(drive),
        pickup_stacks=len(pickups[0]),connected_feed_vias=16,
        unique_row_receiver_paths=len(checked),distinct_Y=len(sense),connected_gate_crossings=2*len(checked),
        bank_nets=len(enables),local_select_buffers=len(selectors),protected_taps=len(clamps),verified_distinct_sampling_flops=len(outputs),
        paths_with_buffers=sum(a[8]>0 for a in checked),max_buffers=max(a[8] for a in checked))
    if fixture is not None:result.update(wrapper_top_vias=2256)
    if added:result.update(receiver_supply_stacks=added,receiver_top_vias=tv_count)
    (outdir/'connectivity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('layout',type=Path)
    ap.add_argument('outdir',type=Path)
    ap.add_argument('--standalone',action='store_true')
    ap.add_argument('--net-dir',type=Path,default=Path('build'))
    args=ap.parse_args()
    extract(args.layout,args.standalone,args.outdir,args.net_dir)
