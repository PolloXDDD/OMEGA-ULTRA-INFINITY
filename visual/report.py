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
c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
c.setTitle('OMEGA ULTRA INFINITY | Diseño y verificación')
c.setAuthor('PolloXDDD')
c.setSubject('IHP SG13G2 de 130 nm. Malla pasiva y verificador CMOS de Circuit-SAT.')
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

def footer(link,label='Abrir evidencia',dark=False):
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

def num(x,n=2):return f'{x:.{n}f}'.replace('.',',')

# Cover
c.bookmarkPage('s1')
c.addOutlineEntry('OMEGA ULTRA INFINITY','s1')
rect(0,0,W,H,navy)
txt(X,34,'INFORME DE DISEÑO Y VERIFICACIÓN',9.6,'B',mint)
txt(W-X,34,'IHP SG13G2     /     130 nm',9.4,'B',white,'right')
line(60,col='#304563')
txt(X,80,'OMEGA ULTRA INFINITY',34.5,'B',white,maxw=A)
txt(X,136,'Malla metálica pasiva y verificador CMOS de Circuit-SAT',15.3,'N',white,maxw=A)
img('crop3d',165,(W-389)/2,389)
txt(W/2,462,'Recorte físico de 8 filas y 10 columnas reconstruido desde el GDSII',9.3,'N',dim,'center')
for i,(k,col) in enumerate([('M4   Filas',mint),('V4   Uniones','#f95c94'),('M5   Columnas',gold)]):
    x=X+82+i*128
    rect(x,489,10,7,col);txt(x+16,486,k,9.2,'B',white)
line(518,col='#304563')
for i,(q,lab) in enumerate([('1.000.000','uniones físicas V4'),('1.000','registros de captura'),('21','bancos de lectura')]):
    x=X+int(A/3)*i
    txt(x,536,q,23,'B',white)
    txt(x,571,lab,10.1,'N',dim)
line(608,col='#304563')
txt(X,630,'Qué demuestran las pruebas',15,'B',mint)
para(660,'El GDSII y el OASIS contienen la malla y sus conexiones hasta los registros. La simulación predice lecturas muy correlacionadas. El circuito digital verifica un candidato de hasta 2.000 variables y limita la búsqueda exhaustiva a 12.',size=11.5,lh=17.5,col=white,limit=722)
para(733,'Prototipo previo a fabricación. La integración en la lanzadera, las densidades del chip completo y la respuesta en silicio siguen pendientes.',size=10.1,lh=15,col=dim,limit=780)
footer(repo,'Repositorio del diseño',True)

# Dimensions
header('01   /   Integración','Dónde está la malla')
bottom=img('plano',108)
t=table(bottom+13,['Elemento','Máscara','Cantidad','Ancho','Paso'],
        [['Fila M4','50/0','1.000','260 nm','630 nm'],['Columna M5','67/0','1.000','240 nm','600 nm'],
         ['Corte V4','66/0','1.000.000','190 nm','En cada cruce']],
        [139,80,100,80,120],step=20)
para(t+13,'La matriz ocupa <b>599,72 × 629,67 µm</b>. El bloque inicial de 1 × 2 mide 202,08 × 313,74 µm. Para conservar todos los cruces se usó el contorno Tiny Tapeout de 8 × 4, con 32 unidades de área. La disponibilidad de ese espacio depende de la lanzadera.',size=10.1,lh=14.6)
footer('reports/geometry.json','Mediciones de los dos formatos')

# Interface
header('02   /   Conectividad','De la excitación a la captura')
t=img('interfaz',108)+16
t=para(t,'Un único búfer CMOS aplica la señal a un bus M4 de 2,42 µm. Las <b>16 vías de inyección</b> quedan fuera de la cuenta de cruces. La extracción distingue el conductor de prueba de VDPWR y VGND. La macro expone 43 señales digitales y dos alimentaciones.',size=10.2,lh=14.5)
t=para(t+10,'Cada fila llega a una entrada de NAND y a su protección de antena. La otra entrada habilita el banco. Hay 884 enlaces directos al registro de captura y 116 con un búfer intermedio. Los 21 bancos reúnen 20 grupos de 48 filas y uno de 40.',size=10.2,lh=14.5)
note(t+14,'Prueba de continuidad','El trazado por polígonos consultó 20.365 puntos. Se rechazaron tres copias de control con una vía desplazada, un cortocircuito a la alimentación y una toma interrumpida.',h=63)
footer('reports/taps.csv','Mapa de las 1.000 filas')

# Physical verification
header('03   /   Verificación física','Qué comprueban las reglas de IHP')
t=para(108,'Se compararon 74 celdas con tolerancia de 0 nm. El GDSII y el OASIS publicados tienen las mismas figuras y multiplicidades. El OASIS comprimido por Tiny Tapeout conserva las máscaras y elimina registros idénticos repetidos.')
t=table(t+14,['Comprobación','Evidencia','Resultado'],
        [['DRC principal','KLayout, 560 categorías','0 marcadores'],
         ['DRC ampliado','272 categorías, incluidas 5 LU','0 marcadores'],
         ['LVS estricto','GDSII y OASIS de Tiny Tapeout','Coinciden los puertos y las redes'],
         ['Antena','31 categorías de IHP','0 marcadores en local y GitHub'],
         ['Geometría','1.000 × 1.000 coordenadas','Sin huecos ni repeticiones']],
        [125,182,212],align=['left']*3,step=21,size=9)
t=title(t+19,'Densidad global por capa')
t=para(t,'El diseño de entrega está en la etapa previa al relleno. Para estudiar el margen se generó otra copia con los generadores de IHP. El estudio agrega nueve máscaras de tipo 22 y deja intactas las figuras originales.',size=10.1,lh=14.5)
before=s['prefill_percent']
after=s['study_percent']
layers=[('Activ','Activa',35,55),('GatPoly','Polisilicio',15,None)]+[(f'Metal{i}',f'Metal{i}',35,60) for i in range(1,6)]+[(f'TopMetal{i}',f'TopMetal{i}',25,70) for i in [1,2]]
rows=[]
for layer,label,low,hi in layers:
    band=f'{low} a {hi} %' if hi is not None else f'Mínimo {low} %'
    new=num(after[layer])+' %'
    rows.append([label,band,num(before[layer])+' %',new])
t=table(t+11,['Capa','Intervalo del PDK','Macro publicada','Estudio local'],rows,[122,130,135,132],step=19.3,size=9.3,highlight=True)
t=para(t+13,'El precheck de Tiny Tapeout limita las capas admisibles en la macro. La integración final incluye el entorno del chip, el anillo y la distribución de alimentación. Se debe verificar de nuevo tras integrar y rellenar el conjunto.',size=10,lh=14.4)
note(t+13,'Criterio de entrega','La copia de estudio pasa el DRC principal, la densidad y el LVS. Tiny Tapeout excluye sus nueve capas adicionales. La macro publicada en la carpeta gds conserva nueve incumplimientos de densidad antes del relleno.',h=73)
para(t+103,'Se verificaron los diez controles de Tiny Tapeout. Los siete informes de IHP conservan los archivos originales, sus huellas y la revisión del PDK. Las reglas LU comprueban la geometría de las tomas de pozo y sustrato.',size=9.6,lh=13.7,col=gray)
footer('docs/VALIDACION.md','DRC, LVS y criterios de revisión')

# ngspice
header('04   /   Comportamiento eléctrico','Cómo responde la red pasiva')
t=para(107,'El análisis AC conserva dos millones de nodos metálicos, 1.998.000 segmentos y un millón de ramas de vía. El transitorio usa una reducción de modo común con modelos PSP103, 48 receptores habilitados, 952 inhibidos y 1.000 protecciones de antena.',size=10.2,lh=14.7)
t=img('respuesta',t+13)
modal=load('electrical/modal')
light=load('electrical/typical')
heavy=load('electrical/heavy')
names=['FF abierto','TT abierto','TT inferior','TT doble','SS doble']
rows=[]
for name,m,l,h in zip(names,modal['cases'],light['cases'],heavy['cases'],strict=True):
    assert l['name']==h['name']==m['corner']+'_'+m['screen']
    rows.append([name,num(h['VDD'])+' V',str(h['temp_C']).replace('-','−')+' °C',
                 num(m['total_ac_pF'])+' pF',num(m['r_equiv_ohm'])+' Ω',
                 num(l['sense_fall50_ns'])+' ns',num(h['sense_fall50_ns'])+' ns'])
t=table(t+10,['Escenario','VDD','Temp.','C total','R a 1 MHz','Y a 25 fF','Y a 150 fF'],rows,
        [98,57,57,76,77,73,81],size=8.6,step=20.3)
t=para(t+10,'Las columnas Y miden el retardo al 50 % de la salida invertida. Los escenarios representan entornos electrostáticos idealizados con sustrato, plano inferior próximo o dos planos de referencia. Las cinco combinaciones usan resistencias y modelos de proceso de IHP.',size=9.85,lh=14.1)
note(t+13,'Qué se puede inferir','La diferencia simultánea entre filas alcanzó 2,04 mV en el cálculo espacial. En los cinco escenarios, las 1.000 filas coincidieron una vez estabilizadas. No hay evidencia de 1.000 fuentes independientes de aleatoriedad.',h=76)
footer('reports/electrical/waveforms.json','Serie inicial de 22 transitorios')

# Timing
header('05   /   Muestreo y temporización','Qué llega al registro de captura')
t=img('muestreo',106)+11
t=para(t,'Se midieron en SPEF las conexiones enrutadas del núcleo. Las cargas estimadas incluyen las extensiones locales y las entradas de las celdas. La mediana en TT es 20,23 fF. El máximo de las tres esquinas es 149,93 fF.',size=10.1,lh=14.6)
t=para(t+9,'Las filas 475, 534 y 326 representan una ruta larga, una corta y una con repetidor. Las ocho pruebas PSP capturaron el valor previsto. La entrada D tardó como máximo <b>40,63 ns</b> en alcanzar la banda del 10 % del nivel final. El período del reloj es 1.000 ns.',size=10.1,lh=14.6)
t=title(t+14,'Análisis temporal estático del núcleo a 1 MHz')
t=table(t,['Esquina','Establecimiento','Retención','TNS'],
        [['TT','974,463 ns','0,224 ns','0 ns'],['SS','971,685 ns','0,385 ns','0 ns'],['FF','976,106 ns','0,134 ns','0 ns']],
        [95,173,147,104],step=20.5,size=9.1)
t=para(t+12,'Se usó la misma extracción típica de interconexión en las tres esquinas. Las advertencias corresponden a 16 salidas constantes de los puertos bidireccionales y 41 salidas sin carga del árbol de reloj. Los ensayos de frontera incluyen una llegada de 100 ns.',size=9.9,lh=14)
note(t+12,'Límite de la caracterización','Una captura correcta en el modelo no garantiza el cumplimiento de los límites de transición. El análisis de frontera supone 2,5 ns en la entrada. Se deben revisar ruido, metaestabilidad, consumo y extracción del bloque mixto.',h=73)
footer('reports/electrical/paths.json','Pruebas de los caminos físicos')

# Compare both sample timings and the directly coupled neighbors.
header('06   /   Límites eléctricos','Qué cambia al adelantar la excitación')
t=img('secuencia',107)
t=para(t+10,'Se compararon 24 capturas en seis escenarios. El primer modo fija el nivel un ciclo antes de seleccionar el banco. El segundo invierte la excitación con el banco seleccionado. El registro devolvió el bit previsto en todos los casos. Al refinar el paso en dos ensayos, el caso de margen más estrecho cambió de lado respecto al límite.',size=10,lh=14)
t=title(t+13,'Qué ocurre al incluir las señales vecinas')
t=para(t,'La fila 475 tiene tres acoplamientos directos en el SPEF. Se incluyeron la línea de la fila 474, la del banco inactivo en la fila 483 y la salida del registro 478. El modelo conserva 28 resistencias y 44 condensadores de cableado. Las demás líneas acopladas se suponen quietas.',size=10,lh=14)
cc=load('electrical/coupled')
assert cc['layout_sha256']==geo['sha256'] and s['coupled']['captures']==32
def dtime(tag):
    row,=[x for x in cc['experiments'] if x['run']==tag]
    return num(max(row['D_ns_20_80'].values()),3)+' ns' if row['D_ns_20_80'] else 'Sin flanco'
t=table(t+10,['Transición más lenta en D','TT a 1,20 V y 25 °C','SS a 1,08 V y 125 °C'],
        [[label,dtime('tt_both_'+key),dtime('ss_long_'+key)] for label,key in
         [('Nivel alto previo','static1'),('Nivel bajo previo','static0'),('Pulso hacia nivel alto','pulse1'),('Pulso hacia nivel bajo','pulse0')]],
        [215,150,154],step=19,size=9.1)
t=para(t+11,'Las 32 capturas de esta segunda prueba coincidieron con lo previsto. Las dos polaridades del pulso excedieron los 2,5074 ns de Liberty en ambas esquinas. El estudio es local y usa la misma aproximación de modo común para el metal.',size=9.9,lh=14)
note(t+12,'Primera prueba sugerida','Comenzar con los paquetes 8001 A000 y 8000 A000. Comparar el nivel alto con 8000 A002. La excitación previa mejora el flanco en D. La transición de la malla a la entrada de la NAND sigue fuera de las tablas digitales en varios casos.',h=75)
footer('reports/electrical/coupled.json','Acoplamientos de la fila 475')

# Circuit-SAT
header('07   /   Capacidad computacional','Qué significa cada resultado')
t=para(108,'El circuito procesa programas de una sola salida en orden posfijo. Conserva dos páginas de 1.000 bits, usa una pila de 32 posiciones y dispone de 32 registros temporales. El compilador acepta el subconjunto combinacional de AIGER en formato AAG.')
t=table(t+15,['Salida','Cuándo se produce','Qué debe comprobar el host'],
        [['SAT','La expresión vale uno.','Releer y evaluar el testigo.'],
         ['UNSAT','Se agotaron todas las asignaciones.','Verificar el dominio exhaustivo.'],
         ['Indeterminado','El candidato dio cero en flujo.','Consultar fault y probar otro candidato.']],
        [106,194,219],align=['left']*3,size=8.8,step=26)
t=title(t+21,'Dos formas de usar el procesador')
t=para(t,'<b>Flujo continuo.</b> El código se consume al recibirlo. Las dos páginas permiten comprobar un candidato de hasta 2.000 variables. En el ensayo largo se usaron las 32 posiciones de pila y los 32 temporales. El procesador verificó un testigo de 2.000 bits tras 76.492 instrucciones. Al cambiar un único bit, devolvió indeterminado.')
t=para(t+11,'<b>Búsqueda exhaustiva.</b> Se admiten hasta 12 variables y 64 instrucciones. El candidato se obtiene mediante XOR de la semilla con un contador. En el peor caso verificado, recorrer 4.096 asignaciones consumió 266.240 ciclos tras FINISH, equivalentes a 266,24 ms a 1 MHz.')
t=title(t+20,'Resultados del banco de pruebas RTL')
counts=s['logic']['rtl']
outcomes=[('SAT',counts['SAT'],teal),('UNSAT',counts['UNSAT'],rose),('Indeterminado',counts['INDETERMINATE'],blue)]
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
t=para(t+55,'Se contrastaron 187 programas exhaustivos y 183 de flujo. Se rechazaron otras 39 secuencias inválidas. Una segunda prueba recorrió las 256 funciones de tres entradas con ocho semillas y dos modos. Pasaron 4.096 programas y se verificaron 9.192 bits de testigos SAT.',size=10.1,lh=14.5)
t=para(t+12,'El enlace a las 24.868 celdas de la extracción LVS ejecutó 17.488 ciclos para seis casos. Se observaron tres SAT, un UNSAT y dos resultados indeterminados. Los modelos digitales sin retardo permiten comprobar el recorrido de las señales.',size=10.1,lh=14.5)
t=para(t+11,'El barrido digital adicional leyó 64.000 bits por las salidas del bloque. Cubrió los 16 tiempos de espera, los dos niveles de reposo y las dos opciones de inversión.',size=10.1,lh=14.5)
note(t+16,'Capacidad experimental','El muestreo temporal reutiliza los receptores. El número de variables almacenables es finito y la búsqueda exhaustiva crece de forma exponencial. Las pruebas no demuestran aceleración de Circuit-SAT por la malla.',h=74)
footer('reports/logic/bounds.json','Pruebas de los límites del procesador')

# Reproduction, evidence
header('08   /   Entrega','Cómo comprobar esta revisión')
t=para(109,'El repositorio contiene el diseño, los modelos de inspección, los informes y el código de reproducción. Los enlaces de esta página abren los archivos en GitHub. Las sumas identifican las dos máscaras publicadas con esta revisión.')
for key,value in [('GDSII',s['streams']['gds_sha256']),('OASIS',s['streams']['oas_sha256'])]:
    t+=13
    txt(X,t,key,9,'B',teal)
    txt(X+58,t,value,9,'M',ink,maxw=A-58)
    t+=14
t=title(t+17,'Archivos y procedimientos')
for label,path,desc in [
    ('Arquitectura','docs/ARQUITECTURA.md','Capas, coordenadas y contorno de Tiny Tapeout.'),
    ('Visor interactivo','figures/omega.html','Descargar y abrir en local para recorrer la malla y las filas.'),
    ('Circuito RTL','rtl/omega_core.v','Lógica del controlador, memoria y evaluación.'),
    ('Interfaz digital','docs/PROTOCOLO.md','Paquetes, órdenes de prueba y lectura del testigo.'),
    ('Verificación','docs/VALIDACION.md','Reglas, conectividad, modelos y límites experimentales.'),
    ('Reproducción','docs/REPRODUCIR.md','Dependencias, simulación y reconstrucción desde DEF.'),
    ('GitHub Actions','actions','Ejecuciones de síntesis, auditoría y Tiny Tapeout.')]:
    line(t)
    jump(X,t+7,label,repo+'/actions' if path=='actions' else fileurl+path,9.7,teal)
    txt(X+146,t+7,desc,9.45,'N',ink,maxw=A-146)
    t+=29
line(t)
t=title(t+18,'Prueba mínima desde una copia limpia')
rect(X,t,A,72,ink)
for j,row in enumerate(['python3.12 -m venv ../omega-env && source ../omega-env/bin/activate',
                        'python -m pip install -r config/verification-requirements.txt',
                        'make verify review-sequence test bounds tables audit']):
    txt(X+12,t+9+18*j,row,9.15,'M',white,maxw=A-24)
t=para(t+83,'Se necesitan Linux, Bash, GNU Make, gzip, Python e Icarus Verilog. La comprobación de integridad contrasta los archivos publicados. La auditoría vuelve a medir la geometría y reconstruye los caminos a los receptores en ambos formatos.',size=10.1,lh=14.5)
t=title(t+18,'Antes de fabricar')
t=para(t,'Confirmar espacio en la lanzadera y repetir reglas, densidad y LVS con el entorno final. Completar la extracción del bloque mixto, revisar límites de corriente y variación de dispositivos. Tras fabricar, barrer niveles y tiempos de espera y guardar las palabras completas de cada muestra.',size=10.1,lh=14.5)
para(t+12,'La presencia de las pistas está demostrada en los archivos. La operación en silicio requiere medición sobre piezas fabricadas.',size=10.3,lh=14.8,col=teal)
footer('reports/validation.json','Resumen de evidencias')
c.save()
print('Wrote',target,target.stat().st_size,'bytes')
