#!/usr/bin/env python3
"""Publication figures from the measured mask rasters, SPEF table and ngspice samples."""
import os,json,hashlib,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter
figures=Path('figures'); reports=Path('reports'); sim=reports/'electrical'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rgb(name):return np.asarray(Image.open(figures/(name+'.png')))
g=read(reports/'geometry.json')['streams'][0]
r=read(reports/'renders.json')
assert g['sha256']==r['sha256']==sha(Path(g['path']))
assert g['grid_hash_sorted_nm']==read(sim/'heavy.json')['grid_hash']
assert g['sha256']==read(sim/'spatial.json')['layout_sha256']
assert g['injection_V4']==16
layers=r['colors']
navy='#0a1424';ink='#11233a'; blue='#3061bd';teal='#008678'; coral='#b82858'
gray='#51677c';paper='#f7f9fc';soft='#abbed5'
aqua=layers['50'][1];gold=layers['67'][1];pink=layers['66'][1];violet=layers['126'][1]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'figure.dpi':110,'savefig.dpi':170,
                     'axes.titleweight':'bold','axes.labelcolor':gray,'xtick.color':gray,'ytick.color':gray})
def text(f,x,y,msg,size,color='white',weight='normal',align='left',**kw):
    f.text(x,y,msg,fontsize=size,color=color,weight=weight,ha=align,va='center',**kw)
def title(f,key,name,note):
    text(f,.046,.961,key,10,aqua,'bold')
    text(f,.046,.913,name,24,'#f4f8ff','bold')
    text(f,.952,.918,note,11,soft,align='right')
def save(f,name):
    f.savefig(figures/(name+'.png'),facecolor=f.get_facecolor())
    plt.close(f)
def line(f,x,y,w,color='#304563',h=.0015):
    f.add_artist(Rectangle((x,y),w,h,transform=f.transFigure,facecolor=color,edgecolor='none'))
def layout():
    f=plt.figure(figsize=(14,13.4),facecolor=navy)
    title(f,'OMEGA ULTRA INFINITY     /     IHP SG13G2     /     130 nm','El chip y sus conexiones','GDSII  ·  Tiny Tapeout 8 × 4')
    ax=f.add_axes([.046,.449,.908,.399])
    w,h=np.array(g['bbox_nm'][1])*.001
    ax.imshow(rgb('macro'),extent=(0,w,0,h),interpolation='hanning',origin='upper')
    ax.set_axis_off()
    cx,cy=np.array(g['first_center_nm'])*.001
    ax.add_patch(Rectangle((cx-.16,cy-.15),g['row_span_nm']/1000,g['column_span_nm']/1000,
                         ec=aqua,lw=1.7,fc='none'))
    ax.add_patch(Rectangle((1080,41.58),23.52,631.26,ec='white',lw=.8,ls='--',fc='none'))
    text(f,.046,.865,'01   Núcleo digital y líneas de alimentación',12,'white','bold')
    text(f,.645,.865,'02   Malla pasiva',12,aqua,'bold')
    text(f,.954,.865,'1.000 × 1.000',12,gold,'bold',align='right')
    # Scale relative to the measured die extent and the effective axes width.
    f.canvas.draw()
    box=ax.get_position()
    line(f,box.x0,.426,box.width*200/w,'white',.003)
    text(f,box.x0+box.width*200/w+.011,.427,'200 µm',10)
    text(f,.26,.427,'Línea discontinua     1.000 receptores CMOS',10,soft)
    text(f,.954,.427,'Malla     599,72 × 629,67 µm',10,soft,align='right')
    line(f,.046,.397,.908)
    text(f,.046,.365,'03   Planta de 80 cruces',13,'white','bold')
    text(f,.508,.365,'04   El mismo recorte en 3D',13,'white','bold')
    text(f,.046,.335,'Ventana de 6,00 × 5,04 µm',10,soft)
    text(f,.508,.335,'Alturas de proceso D25, sin exageración vertical',10,soft)
    a=f.add_axes([.046,.079,.397,.229])
    a.imshow(rgb('crossings'),interpolation='hanning');a.axis('off')
    b=f.add_axes([.476,.051,.484,.287])
    b.imshow(rgb('crop3d'),interpolation='hanning');b.axis('off')
    line(f,.046,.063,.908)
    for x,label,color in [(.046,'M4  ·  filas',aqua),(.243,'V4  ·  uniones',pink),(.46,'M5  ·  columnas',gold),(.728,'TM1  ·  alimentación',violet)]:
        line(f,x,.0295,.022,color,.009);text(f,x+.031,.034,label,11,'#eef5fe','bold')
    save(f,'plano')
def interface():
    f=plt.figure(figsize=(14,12.5),facecolor=navy)
    title(f,'OMEGA ULTRA INFINITY     /     INTERFAZ ANALÓGICA','Excitación y lectura','Geometría del GDSII en planta')
    for name,y,caption,note in [('excitation',.49,'01   Inyección en 16 columnas','Un único excitador interno alimenta el bus M4. Las vías V4 distribuyen la señal a las columnas M5.'),
                                ('receivers',.065,'02   Extremo de las filas','Las 18 filas visibles llegan a tres hileras de seis puertas NAND. Sus salidas vuelven al núcleo por M3.')]:
        record=next(v for v in r['images'] if Path(v['file']).stem==name)
        x1,y1,x2,y2=[a/1.e3 for a in record['window_nm']]
        text(f,.047,y+.36,caption,14,'white','bold')
        text(f,.953,y+.36,(f'X  {x1:.2f}–{x2:.2f}   ·   Y  {y1:.2f}–{y2:.2f} µm').replace('.',','),10,soft,align='right')
        a=f.add_axes([.047,y+.04,.906,.294])
        a.imshow(rgb(name),extent=(x1,x2,y1,y2),interpolation='hanning')
        a.axis('off');f.canvas.draw();bb=a.get_position()
        line(f,bb.x0,y+.024,bb.width*5/(x2-x1),'white',.0028)
        text(f,bb.x0+bb.width*5/(x2-x1)+.012,y+.025,'5 µm',10)
        text(f,.047,y-.009,note,11,soft)
    line(f,.047,.446,.906)
    save(f,'interfaz')
def signals():
    f=plt.figure(figsize=(14,8.3),facecolor=paper)
    text(f,.053,.949,'OMEGA ULTRA INFINITY     /     SIMULACIÓN ELÉCTRICA',10,teal,'bold')
    text(f,.053,.882,'Respuesta al pulso interno',24,ink,'bold')
    text(f,.948,.887,'PSP103   ·   carga de 150 fF por salida',11,gray,align='right')
    ax=f.add_axes([.086,.247,.414,.493]);bx=f.add_axes([.575,.247,.374,.493])
    names={'min_open':('FF · abierto','#187cba'),'typ_open':('TT · abierto',teal),
          'typ_lower':('TT · inferior','#6844a1'),'typ_both':('TT · doble','#bc7329'),'max_both':('SS · doble',coral)}
    heavy=read(sim/'heavy.json')['cases']
    for entry in heavy:
        name=entry['name'];label,color=names[name];v=entry['VDD']
        d=np.loadtxt(sim/'waves/heavy'/(name+'.dat.gz'),skiprows=1)
        t=d[:,0]*1e9-20.25
        ax.plot(t,d[:,3]/v,lw=2.3,color=color,label=label)
        bx.plot(t,d[:,4]/v,lw=2.3,color=color)
    for a,title,xm in [(ax,'Tensión en la malla',85),(bx,'Salida invertida del receptor',52)]:
        a.set_title(title,loc='left',pad=12,fontsize=14,color=ink)
        a.set_facecolor('white');a.tick_params(labelsize=10,length=0,pad=8)
        a.set_xlim(-2,xm);a.set_ylim(-.05,1.06);a.set_yticks([0,.25,.5,.75,1])
        a.yaxis.set_major_formatter(FuncFormatter(lambda y,_:f'{round(100*y)} %'))
        a.grid(True,color='#dce4ee',linewidth=.7);a.axhline(.5,color=gray,lw=.9,ls='--')
        a.set_xlabel('Tiempo desde el flanco al 50 % (ns)',fontsize=10,labelpad=9)
        for side in a.spines.values():side.set_visible(False)
    f.legend(*ax.get_legend_handles_labels(),ncol=5,loc='center',bbox_to_anchor=(.518,.126),frameon=False,
           fontsize=11,columnspacing=2.2,handlelength=2.1,labelcolor=ink)
    text(f,.055,.054,'Tensiones relativas a VDD. Los escenarios de apantallamiento representan tres entornos electrostáticos idealizados.',10,gray)
    save(f,'respuesta')
def loading():
    f=plt.figure(figsize=(14,7.6),facecolor=paper)
    text(f,.05,.945,'OMEGA ULTRA INFINITY     /     CONECTIVIDAD Y MUESTREO',10,teal,'bold')
    text(f,.05,.872,'De la fila al registro de captura',23,ink,'bold')
    text(f,.946,.876,'1.000 filas   ·   21 bancos',11,gray,align='right')
    a=f.add_axes([.082,.23,.465,.478]);b=f.add_axes([.635,.23,.315,.478])
    db=list(csv.DictReader((sim/'loads.csv').open()))
    taps=list(csv.DictReader((reports/'taps.csv').open()))
    x=np.arange(len(db));y=np.array([float(z['tt_total_fF']) for z in db])
    buf=np.array([int(k['buffers']) for k in taps])
    assert len(x)==1000 and sum(buf)==116
    for count,color,label in [(0,blue,'Directa'),(1,teal,'Con un búfer')]:
        a.scatter(x[buf==count],y[buf==count],s=8,c=color,alpha=.8,linewidths=0,label=label)
    a.set_title('Carga estimada por salida · TT',loc='left',pad=14,color=ink,fontsize=14)
    a.set_xlim(0,999);a.set_ylim(0,165);a.set_xticks([0,250,500,750,999])
    a.set_xlabel('Índice de fila',labelpad=9);a.set_ylabel('Capacitancia (fF)',labelpad=9)
    a.annotate('Fila 475',xy=(475,y[475]),xytext=(620,150),color=ink,fontsize=10,arrowprops={'arrowstyle':'->','color':gray})
    a.legend(loc='upper left',fontsize=10,frameon=False,markerscale=2)
    q=read(sim/'paths.json')['experiments']
    for level,off,color in [(0,-.17,blue),(1,.17,teal)]:
        z=[d for d in q if d['pulse_level']==level]
        values=[s['D_enter_10pct_ns'] for s in z]
        bars=b.barh(np.arange(4)+off,values,height=.29,color=color,label='Nivel '+str(level))
        b.bar_label(bars,labels=[f'{v:.1f}'.replace('.',',') for v in values],fontsize=9,padding=4,color=ink)
    b.set_yticks(np.arange(4),['475 · TT','534 · FF','475 · SS','326 · SS']);b.invert_yaxis()
    b.set_xlim(0,49);b.set_title('Llegada a D · ocho ensayos',loc='left',pad=14,color=ink,fontsize=14)
    b.set_xlabel('Entrada en la banda del 10 % (ns)',labelpad=9)
    b.legend(loc='upper right',ncol=1,frameon=False,fontsize=10)
    for ax in (a,b):
        ax.tick_params(labelsize=10,length=0,pad=7);ax.set_axisbelow(True)
        ax.grid(True,axis='y' if ax==a else 'x',color='#dce4ee',lw=.7)
        for side in ax.spines.values():side.set_visible(False)
    text(f,.05,.069,'Las cargas combinan SPEF, la extensión local y el primer pin. Los retardos proceden de simulaciones PSP de tres trayectos físicos.',10,gray)
    save(f,'muestreo')
if __name__=='__main__':
    layout();interface();signals();loading()
    print('Rendered four plates from',g['sha256'])
