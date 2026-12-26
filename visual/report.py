#!/usr/bin/env python3
"""Render a portable verification dossier using only the archived masks and data."""
from pathlib import Path
import json, os, sys, textwrap
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

sys.path.insert(0,'tools')
from check_release import load, file_sha, db, density

root=Path('output/pdf')
root.mkdir(parents=True,exist_ok=True)
target = root/'OMEGA_ULTRA_INFINITY.pdf'
s=load('validation')
geo=load('geometry')['streams'][0]
assert s['streams']['gds_sha256']==geo['sha256']==file_sha(geo['path'])
for name,path in {'N':'noto/NotoSans-Regular','B':'noto/NotoSans-Bold',
                  'M':'dejavu/DejaVuSansMono'}.items():
    fonts.registerFont(TTFont(name, '/usr/share/fonts/truetype/'+path+'.ttf'))
fonts.registerFontFamily('N',normal='N',bold='B')
W,H=A4
X=38
A=W-2*X
navy='#0a1424'
ink='#11233a'
blue='#305ab5'
teal='#006c66'
mint='#29e0c4'
gold='#ffbb4d'
pale='#eaf4f5'
white='#ffffff'
gray='#52677d'
rule='#d2dfeb'
dim='#9eb3cb'
rose='#a6374a'
repo='https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY'
fileurl=repo+'/blob/main/'
# Fixed metadata for byte-identical rendering from the same sources.
os.environ.setdefault('SOURCE_DATE_EPOCH','1797976800')
c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1,lang='en')
c.setTitle('OMEGA ULTRA INFINITY | Design and verification')
c.setAuthor('PolloXDDD')
c.setSubject('IHP SG13G2 at 130 nm. Passive metal grid and CMOS Circuit-SAT verifier.')
c.setCreator('OMEGA ULTRA INFINITY / visual/report.py')
N=9

def rect(x,t,w,h,fill):
    c.setFillColor(HexColor(fill));c.rect(x,H-t-h,w,h,stroke=0,fill=1)

def line(t,x=X,w=A,col=rule,weight=.6):
    rect(x,t,w,weight,col)

def txt(x,t,value,size=10,f='N',col=ink,align='left',maxw=None):
    value=str(value)
    w=fonts.stringWidth(value,f,size)
    assert maxw is None or w<=maxw+.01,(c.getPageNumber(),value,w,maxw)
    if align=='right':x-=w
    if align=='center':x-=w/2
    assert -.1<=x and x+w<=W+.1 and t+size<H,(value,x,t,w)
    c.setFont(f,size);c.setFillColor(HexColor(col));c.drawString(x,H-t-size,value)
    return w

def jump(x,t,word,url,size=9,color=blue,f='B'):
    w=txt(x,t,word,size,f,color)
    line(t+size+2,x,w,color,.45)
    c.linkURL(url,(x,H-t-size-5,x+w,H-t+2),relative=0,thickness=0)
    return x+w

def para(t,value,x=X,w=A,size=10.4,lh=15,col=ink,limit=784):
    p=Paragraph(value,ParagraphStyle('p',fontName='N',fontSize=size,leading=lh,
                textColor=HexColor(col),spaceAfter=0,spaceBefore=0,splitLongWords=0))
    _,h=p.wrap(w,2000)
    assert t+h<limit+.3,(c.getPageNumber(),value[:40],t+h,limit)
    p.drawOn(c,x,H-t-h)
    return t+h

def img(name,t,x=X,w=A):
    image=ImageReader('figures/'+name+'.png')
    wi,hi=image.getSize()
    h=hi/wi*w
    c.drawImage(image,x,H-t-h,width=w,height=h,mask='auto')
    return t+h

def header(section,title):
    n=c.getPageNumber()
    c.bookmarkPage('s'+str(n))
    c.addOutlineEntry(title,'s'+str(n))
    txt(X,28,'OMEGA ULTRA INFINITY',9.2,'B',teal)
    txt(W-X,28,section.upper(),8.5,'B',gray,'right')
    line(50)
    txt(X,62,title,24.5,'B',ink,maxw=A)

def footer(link,label='Open evidence',dark=False):
    n=c.getPageNumber()
    line(794,col='#304563' if dark else rule)
    jump(X,805,label,fileurl+link if '://' not in link else link,8.4,mint if dark else teal)
    txt(W/2,805,'GDS   '+geo['sha256'][:16],8.0,'M',dim if dark else gray,'center')
    txt(W-X,804,f'{n:02d}    /    {N:02d}',9,'B',white if dark else ink,'right')
    c.showPage()

def title(t,word):
    txt(X,t,word,13.5,'B',ink,maxw=A)
    return t+23

def table(t,columns,rows,widths,align=None,step=22,size=9,highlight=False):
    widths=[A*q/sum(widths) for q in widths]
    assert len(columns)==len(widths)
    align=align or (['left']+['right']*(len(widths)-1))
    for index,row in enumerate([columns]+rows):
        assert len(row)==len(widths)
        bg=ink if not index else ('#eef4f8' if index%2 else white)
        rect(X,t,A,step,bg)
        x=X
        for j,(v,w) in enumerate(zip(row,widths)):
            a=align[j]
            pos=x+7 if a=='left' else x+w-7
            color=white if not index else (teal if highlight and j==len(row)-1 else ink)
            txt(pos,t+(step-size)/2-1,str(v),size-.25 if not index else size,
                'B' if (not index or j==0) else 'N',color,a,w-13)
            x+=w
        t+=step
    line(t)
    return t

def note(t,key,body,h=72):
    rect(X,t,A,h,pale);rect(X,t,3,h,teal)
    txt(X+13,t+8,key,10.5,'B',teal)
    para(t+26,body,X+13,A-24,9.6,13.6,ink,t+h-4)

def num(x,n=2):return f'{x:.{n}f}'

# Cover
c.bookmarkPage('s1')
c.addOutlineEntry('OMEGA ULTRA INFINITY','s1')
rect(0,0,W,H,navy)
txt(X,34,'DESIGN AND VERIFICATION REPORT',9.6,'B',mint)
txt(W-X,34,'IHP SG13G2     /     130 nm',9.4,'B',white,'right')
line(60,col='#304563')
txt(X,80,'OMEGA ULTRA INFINITY',34.5,'B',white,maxw=A)
txt(X,136,'Passive metal grid and CMOS Circuit-SAT verifier',15.3,'N',white,maxw=A)
img('crop3d',165,(W-389)/2,389)
txt(W/2,462,'Physical detail of 8 rows and 10 columns reconstructed from GDSII',9.3,'N',dim,'center')
for i,(k,col) in enumerate([('M4   Rows',mint),('V4   Joints','#f95c94'),('M5   Columns',gold)]):
    x=X+82+i*128
    rect(x,489,10,7,col);txt(x+16,486,k,9.2,'B',white)
line(518,col='#304563')
for i,(q,lab) in enumerate([('1,000,000','physical V4 joints'),('1,000','capture registers'),('21','readout banks')]):
    x=X+int(A/3)*i
    txt(x,536,q,23,'B',white)
    txt(x,571,lab,10.1,'N',dim)
line(608,col='#304563')
txt(X,630,'What the tests establish',15,'B',mint)
para(660,'Both layout streams contain the grid and the routes to its registers. Simulation predicts highly correlated readings. The digital circuit checks one candidate for up to 2,000 variables and limits exhaustive search to 12.',size=11.5,lh=17.5,col=white,limit=722)
para(733,'Pre-fabrication prototype. Shuttle integration, full-chip density checks and measurements on silicon remain outstanding.',size=10.1,lh=15,col=dim,limit=780)
footer(repo,'Design repository',True)

# Dimensions
header('01   /   Integration','Locating the grid')
bottom=img('layout',108)
t=table(bottom+13,['Feature','Mask','Count','Width','Pitch'],
        [['M4 row','50/0','1,000','260 nm','630 nm'],['M5 column','67/0','1,000','240 nm','600 nm'],
         ['V4 cut','66/0','1,000,000','190 nm','At every crossing']],
        [139,80,100,80,120],step=20)
para(t+13,'The grid occupies <b>599.72 × 629.67 µm</b>. The original 1 × 2 block measures only 202.08 × 313.74 µm. Preserving all the crossings required a Tiny Tapeout 8 × 4 outline with 32 tiles. The shuttle operator must confirm space availability.',size=10.1,lh=14.6)
footer('reports/geometry.json','Measurements of both streams')

# Interface
header('02   /   Connectivity','From drive to capture')
t=img('interface',108)+16
t=para(t,'A single CMOS buffer drives a 2.42 µm M4 bus. The <b>16 injection vias</b> are counted separately from the grid crossings. Extraction distinguishes the test conductor from VDPWR and VGND. The macro exposes 43 digital signals and two supplies.',size=10.2,lh=14.5)
t=para(t+10,'Each row reaches a protected NAND input. The other input enables the bank. Of the paths to capture registers, 884 are direct and 116 contain one buffer. The 21 banks comprise 20 groups of 48 rows and a final group of 40.',size=10.2,lh=14.5)
note(t+14,'Continuity test','Polygon tracing checked 20,365 points. The audit rejected three control copies with a misplaced via, a short to power and an interrupted tap.',h=63)
footer('reports/taps.csv','Map of all 1,000 rows')

# Physical verification
header('03   /   Physical verification','IHP rule checks')
t=para(108,'The 74 cells were compared at 0 nm tolerance. The published GDSII and OASIS streams have identical shapes and multiplicities. Tiny Tapeout compression preserves the unique masks while removing identical repeated records.')
t=table(t+14,['Check','Evidence','Result'],
        [['Main DRC','KLayout, 560 categories','0 markers'],
         ['Extended DRC','272 categories, including 5 LU','0 markers'],
         ['Strict LVS','GDSII and Tiny Tapeout OASIS','Matching ports and nets'],
         ['Antenna','31 IHP categories','0 markers locally and on GitHub'],
         ['Geometry','1,000 × 1,000 positions','No missing or repeated coordinates']],
        [125,182,212],align=['left']*3,step=21,size=9)
t=title(t+19,'Global density by layer')
t=para(t,'The submission uses the pre-fill macro. A separate study with the IHP fill generators tests the remaining margin. It adds nine masks of datatype 22 and preserves all original shapes.',size=10.1,lh=14.5)
before=s['prefill_percent']
after=s['study_percent']
layers=[('Activ','Active',35,55),('GatPoly','Polysilicon',15,None)]+[(f'Metal{i}',f'Metal{i}',35,60) for i in range(1,6)]+[(f'TopMetal{i}',f'TopMetal{i}',25,70) for i in [1,2]]
rows=[]
for layer,label,low,hi in layers:
    band=f'{low} to {hi}%' if hi is not None else f'{low}% minimum'
    new=num(after[layer])+'%'
    rows.append([label,band,num(before[layer])+'%',new])
t=table(t+11,['Layer','PDK range','Published macro','Local fill study'],rows,[122,130,135,132],step=19.3,size=9.3,highlight=True)
t=para(t+13,'Tiny Tapeout restricts the layers allowed in the individual macro. Final integration adds neighboring blocks, the seal ring and power distribution. Repeat the checks after integration and full-chip fill.',size=10,lh=14.4)
note(t+13,'Submission status','The fill study passes main DRC, density and LVS. Tiny Tapeout excludes its nine additional layers. The submitted pre-fill macro in the gds directory has nine density violations.',h=73)
para(t+103,'All ten Tiny Tapeout checks passed. Seven archived IHP reports preserve the original files, hashes and PDK revision. The LU rules check well and substrate contact geometry.',size=9.6,lh=13.7,col=gray)
footer('docs/VALIDATION.md','DRC, LVS and review criteria')

# ngspice
header('04   /   Electrical behavior','Response of the passive grid')
t=para(107,'The AC analysis keeps two million metal nodes, 1,998,000 segments and one million via branches. Transient analysis uses a common-mode reduction with PSP103 models, 48 enabled receivers, 952 disabled receivers and 1,000 antenna protection devices.',size=10.2,lh=14.7)
t=img('response',t+13)
modal=load('electrical/modal')
light=load('electrical/typical')
heavy=load('electrical/heavy')
names=['FF open','TT open','TT lower plane','TT two planes','SS two planes']
rows=[]
for name,m,l,h in zip(names,modal['cases'],light['cases'],heavy['cases'],strict=True):
    assert l['name']==h['name']==m['corner']+'_'+m['screen']
    rows.append([name,num(h['VDD'])+' V',str(h['temp_C']).replace('-','−')+' °C',
                 num(m['total_ac_pF'])+' pF',num(m['r_equiv_ohm'])+' Ω',
                 num(l['sense_fall50_ns'])+' ns',num(h['sense_fall50_ns'])+' ns'])
t=table(t+10,['Case','VDD','Temp.','Total C','R at 1 MHz','Y at 25 fF','Y at 150 fF'],rows,
        [98,57,57,76,77,73,81],size=8.6,step=20.3)
t=para(t+10,'The Y columns give delays to the 50% crossing of the inverted output. The electrostatic environments use the substrate, a nearby lower plane or two reference planes. All five cases use IHP resistance values and process models.',size=9.85,lh=14.1)
note(t+13,'Interpreting the readings','Peak simultaneous row separation reached 2.04 mV in the spatial calculation. All 1,000 rows agreed once settled in all five cases. The results show no evidence of 1,000 independent sources of randomness.',h=76)
footer('reports/electrical/waveforms.json','Initial series of 22 transients')

# Timing
header('05   /   Sampling and timing','Arrival at the capture register')
t=img('sampling',106)+11
t=para(t,'The SPEF records the core interconnect. Estimated loads include the local extensions and cell inputs. The TT median is 20.23 fF. The largest load across the three corners is 149.93 fF.',size=10.1,lh=14.6)
t=para(t+9,'Rows 475, 534 and 326 represent long, short and buffered paths. All eight PSP tests captured the expected value. The D input took at most <b>40.63 ns</b> to reach the 10% band around the final level. The clock period is 1,000 ns.',size=10.1,lh=14.6)
t=title(t+14,'Static timing analysis of the core at 1 MHz')
t=table(t,['Corner','Setup slack','Hold slack','TNS'],
        [['TT','974.463 ns','0.224 ns','0 ns'],['SS','971.685 ns','0.385 ns','0 ns'],['FF','976.106 ns','0.134 ns','0 ns']],
        [95,173,147,104],step=20.5,size=9.1)
t=para(t+12,'The three corners share one typical interconnect extraction. Warnings cover 16 constant outputs of bidirectional ports and 41 unloaded clock tree outputs. The boundary tests assume a 100 ns arrival time.',size=9.9,lh=14)
note(t+12,'Characterization limits','Successful capture in these models does not guarantee transition limits. The boundary analysis assumes 2.5 ns at the input. Review noise, metastability, power and full mixed-signal extraction.',h=73)
footer('reports/electrical/paths.json','Physical path experiments')

# Compare both sample timings and the directly coupled neighbors.
header('06   /   Electrical limits','Effect of precharging the grid')
t=img('sequence',107)
t=para(t+10,'Six scenarios produced 24 captures. Precharge sets the level one cycle before bank selection. Pulse mode inverts the drive with the bank selected. The register returned the expected bit every time. Refining the step in two additional runs moved the closest case across the limit.',size=10,lh=14)
t=title(t+13,'Including neighboring signals')
t=para(t,'The SPEF shows three direct couplings on row 475. The model includes row 474, row 483 in the disabled bank and register output 478. It retains 28 resistors and 44 wiring capacitors. Other coupled lines are assumed quiet.',size=10,lh=14)
cc=load('electrical/coupled')
assert cc['layout_sha256']==geo['sha256'] and s['coupled']['captures']==32
def dtime(tag):
    row,=[x for x in cc['experiments'] if x['run']==tag]
    return num(max(row['D_ns_20_80'].values()),3)+' ns' if row['D_ns_20_80'] else 'No edge'
t=table(t+10,['Slowest edge at D','TT at 1.20 V and 25 °C','SS at 1.08 V and 125 °C'],
        [[label,dtime('tt_both_'+key),dtime('ss_long_'+key)] for label,key in
         [('High precharge','static1'),('Low precharge','static0'),('Pulse to high','pulse1'),('Pulse to low','pulse0')]],
        [215,150,154],step=19,size=9.1)
t=para(t+11,'All 32 captures in this second test matched expectations. Both pulse polarities exceeded the Liberty limit of 2.5074 ns at both corners. This local study uses the same common-mode approximation for the metal grid.',size=9.9,lh=14)
note(t+12,'Suggested first test','Start with packets 8001 A000 and 8000 A000. Compare the high level with 8000 A002. Precharge improves the edge at D. The grid transition at the NAND input still falls outside digital tables in several cases.',h=75)
footer('reports/electrical/coupled.json','Couplings on row 475')

# Circuit-SAT
header('07   /   Computational capacity','Interpreting each result')
t=para(108,'The circuit processes single-output postfix programs. It stores two 1,000-bit pages and has a 32-entry stack and 32 temporary registers. The compiler accepts the combinational subset of AIGER in ASCII AAG format.')
t=table(t+15,['Output','When it occurs','What the host should check'],
        [['SAT','The expression evaluates to one.','Read back and evaluate the witness.'],
         ['UNSAT','Every assignment failed.','Verify the exhaustive search domain.'],
         ['Indeterminate','The streaming candidate failed.','Read fault and try another candidate.']],
        [106,194,219],align=['left']*3,size=8.8,step=26)
t=title(t+21,'Two processor modes')
t=para(t,'<b>Streaming.</b> The processor consumes instructions as they arrive. The two pages hold one candidate for up to 2,000 variables. The long test used all 32 stack slots and all 32 temporaries. The processor verified a 2,000-bit witness after 76,492 instructions. Flipping one bit gave an indeterminate result.')
t=para(t+11,'<b>Exhaustive search.</b> The engine supports up to 12 variables and 64 instructions. It XORs the seed with a counter. In the worst verified case, visiting 4,096 assignments took 266,240 cycles after FINISH, equivalent to 266.24 ms at 1 MHz.')
t=title(t+20,'RTL test results')
counts=s['logic']['rtl']
outcomes=[('SAT',counts['SAT'],teal),('UNSAT',counts['UNSAT'],rose),('Indeterminate',counts['INDETERMINATE'],blue)]
total=sum(x[1] for x in outcomes)
pos=X
for label,q,color in outcomes:
    width=A*q/total
    rect(pos,t+3,width,13,color)
    pos+=width
for j,(label,q,color) in enumerate(outcomes):
    x=X+[0,155,306][j]
    rect(x,t+30,9,9,color)
    txt(x+15,t+26,str(q)+'   '+label,10.3,'B',ink)
t=para(t+55,'The evaluator checked 187 exhaustive and 183 streaming programs and rejected 39 invalid sequences. A second test covered all 256 three-input functions with eight seeds and both modes. All 4,096 programs passed and 9,192 SAT witness bits were verified.',size=10.1,lh=14.5)
t=para(t+12,'The 24,868 cells from LVS extraction ran six cases over 17,488 cycles. Three returned SAT, one UNSAT and two indeterminate. Zero-delay digital models check the signal paths.',size=10.1,lh=14.5)
t=para(t+11,'A separate sweep read 64,000 bits through the digital outputs. It covered all 16 wait settings, both baseline levels and both inversion settings. A further 14 cases tested reset and disable during operation.',size=10.1,lh=14.5)
note(t+16,'Experimental capacity','Time multiplexing reuses the receivers. Assignment storage remains finite and exhaustive search grows exponentially. The tests establish no Circuit-SAT speedup from the grid.',h=74)
footer('reports/logic/bounds.json','Processor capacity tests')

# Reproduction, evidence
header('08   /   Delivery','Verifying this revision')
t=para(109,'The repository contains design files, inspection models, reports and reproduction code. Links on this page open GitHub. The hashes identify the two published layout streams.')
for key,value in [('GDSII',s['streams']['gds_sha256']),('OASIS',s['streams']['oas_sha256'])]:
    t+=13
    txt(X,t,key,9,'B',teal)
    txt(X+58,t,value,9,'M',ink,maxw=A-58)
    t+=14
t=title(t+17,'Files and procedures')
for label,path,desc in [
    ('Architecture','docs/ARCHITECTURE.md','Layers, coordinates and Tiny Tapeout outline.'),
    ('Interactive viewer','figures/omega.html','Download and open locally to inspect the grid and rows.'),
    ('RTL core','rtl/omega_core.v','Controller, memory and evaluation logic.'),
    ('Digital interface','docs/PROTOCOL.md','Packets, test commands and witness readback.'),
    ('Verification','docs/VALIDATION.md','Rules, connectivity, models and experimental limits.'),
    ('Reproduction','docs/REPRODUCE.md','Dependencies, simulations and reconstruction from DEF.'),
    ('GitHub Actions','actions','Synthesis, inspection and Tiny Tapeout workflows.')]:
    line(t)
    jump(X,t+7,label,repo+'/actions' if path=='actions' else fileurl+path,9.7,teal)
    txt(X+146,t+7,desc,9.45,'N',ink,maxw=A-146)
    t+=29
line(t)
t=title(t+18,'Quick check from a clean checkout')
rect(X,t,A,72,ink)
for j,row in enumerate(['python3.12 -m venv ../omega-env && source ../omega-env/bin/activate',
                        'python -m pip install -r config/verification-requirements.txt',
                        'make verify review-sequence test bounds tables audit']):
    txt(X+12,t+9+18*j,row,9.15,'M',white,maxw=A-24)
t=para(t+83,'Install Linux, Bash, GNU Make, gzip, Python and Icarus Verilog. The integrity check verifies published files. The audit measures the geometry again and reconstructs receiver paths in both streams.',size=10.1,lh=14.5)
t=title(t+18,'Before fabrication')
t=para(t,'Confirm shuttle space and repeat DRC, density and LVS with final surroundings. Complete mixed-signal extraction and review current limits and device variation. After fabrication, sweep drive levels and wait settings and save each complete sampled word.',size=10.1,lh=14.5)
para(t+12,'The layout files establish the physical presence of the tracks. Silicon operation requires measurements on fabricated devices.',size=10.3,lh=14.8,col=teal)
footer('reports/validation.json','Evidence summary')
c.save()
print('Wrote',target,target.stat().st_size,'bytes')
