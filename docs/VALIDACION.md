# Resultados y límites experimentales

El objeto de esta revisión es la macro `tt_um_polloxddd_omega` con 16 vías de inyección. Las máscaras, los ensayos eléctricos y el verificador digital tienen criterios de aceptación distintos. No se ha fabricado ni medido una oblea.

## 1. Evidencia en las máscaras

La [metrología](../reports/geometry.json) con gdstk parte de la raíz única, expande las matrices y mide áreas, cajas y pasos sin importar los nombres de las celdas de la malla. Obtuvo los siguientes resultados en los dos archivos del repositorio.

| Medida | Resultado |
|---|---|
| Extensión de la macro | 1724,16 × 710,64 µm |
| M4, M5 y V4 de la matriz | 1.000 filas, 1.000 columnas y 1.000.000 de uniones únicas |
| Pares de índices ausentes o repetidos | 0 y 0 |
| Conductor de inyección | 16 pilas V1–V3 y 16 V4 adicionales |
| Recubrimiento mínimo M4 y M5 | 35 nm y 25 nm |
| Igualdad GDSII y OASIS | 74 celdas comparadas a tolerancia de 0 nm |
| Lecturas | 1.000 salidas de NAND distintas y 1.000 registros de captura distintos |
| Puertos de la macro | 43 señales digitales y dos redes de alimentación |

La [segunda inspección](../reports/connectivity.json) usa KLayout LayoutToNetlist, reconstruye la continuidad por solape entre metales y vías y consulta 20.365 puntos. Distingue la red de prueba, la alimentación y la masa. El conductor experimental no llega a un pin exterior. Las [coordenadas de lectura](../reports/taps.csv) son idénticas en GDSII y OASIS. Las dos comprobaciones utilizan implementaciones distintas de los lectores y están disponibles para inspección externa. No constituyen una certificación de terceros.

Los [controles negativos](../reports/negative_controls.json) emplean copias temporales. Un cambio duplica una vía sobre la vecina, conservando la cantidad total de cortes. Otro conecta la malla a la alimentación y el tercero interrumpe una toma. El auditor rechazó las tres copias. El [GLB de la malla](../reports/glb.json) también se volvió a leer y se compararon las cajas a resolución de 1 nm.

**Resultados de trazado.** La última iteración del [enrutador](../reports/implementation/route.log) terminó con cero infracciones. La [comparación LVS](../reports/physical/lvs.log) usó el CDL y el GDSII con coincidencia estricta de puertos. Los mensajes con `build/drive16` corresponden al directorio de ensamblaje de esta revisión. El [ensamblaje a partir del DEF](../reports/implementation/rebuild.log) recupera los mismos bytes. El análisis de conectividad de OpenROAD en la partición digital se complementa con la extracción conductora en todo el conjunto.

**Antena.** El estimador de OpenROAD señaló 694 redes en el abstracto. Usa una razón límite de 200 sin reconocer toda la difusión física y notificó una razón máxima de 1083,99. La [revisión de los puntos de conexión](../reports/physical/antenna_review.json) relacionó 396 con el receptor, 295 con el excitador de una red y 3 con protección de entrada. La menor difusión de salida medida fue 0,6772 µm². Este análisis explica la discrepancia. La comprobación que cuenta las uniones y la geometría completa es la regla específica de antena del PDK.

La [primera base de antena](../reports/physical/antenna.lyrdb) contiene 31 categorías y cero marcadores. El proceso que la generó devolvió un código de error tras ejecutar Ant.i. La [repetición local](../reports/physical/antenna_repeat/) registró código 0 de KLayout y la misma base byte a byte. La [ejecución independiente de GitHub](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51248400581/job/158301499744) también pasó con cero marcadores. Su XML solo cambia en la ruta de instalación del deck.

### Reglas del bloque y estudio de relleno

El [DRC principal](../reports/physical/drc.lyrdb) de IHP dejó cero marcadores en 560 categorías. Tiene su propia base de resultados, separada de los informes de antena, de reglas adicionales y de densidad. El [precheck de Tiny Tapeout](../reports/actions/51183281286/results.md) pasó diez comprobaciones, entre ellas el DRC de SG13G2, el contorno, los pines, las capas y la interfaz Verilog. Se conservan el [archivo ZIP original del precheck](../reports/actions/51183281286/precheck_reports.zip) y [su identidad](../reports/actions/51183281286/summary.json).

La macro previa al relleno presenta [nueve marcadores globales de densidad](../reports/physical/density_status.log). El [estudio local](../study/omega_fill_study.oas) sustituye en las macros generadoras el interior del anillo de sellado por el contorno del bloque reducido 3,2 µm por lado. Las separaciones de relleno usadas en M1 a M5 son 1,20, 0,61, 0,75, 1,10 y 0,85 µm. La primera separación de Metal2 ensayada fue 0,75 µm y dio 34,24 %. La tabla compara los resultados de los dos juegos de máscaras con los mismos decks de IHP.

| Capa | Macro sin relleno | Estudio local | Intervalo del PDK |
|---|---:|---:|---:|
| Activa | 22,65 % | 38,96 % | 35 a 55 % |
| Polisilicio | 14,68 % | 24,55 % | 15 % mínimo |
| Metal1 | 17,90 % | 36,77 % | 35 a 60 % |
| Metal2 | 7,47 % | 36,52 % | 35 a 60 % |
| Metal3 | 11,49 % | 37,84 % | 35 a 60 % |
| Metal4 | 14,18 % | 37,05 % | 35 a 60 % |
| Metal5 | 18,07 % | 36,31 % | 35 a 60 % |
| TopMetal1 | 5,56 % | 38,22 % | 25 a 70 % |
| TopMetal2 | 0,00 % | 45,85 % | 25 a 70 % |

El [análisis de densidad del estudio](../reports/fill/density.log) dio cero marcadores. Se comprobó la [identidad de las figuras originales](../reports/fill/masks.json) y la [lista de capas de la lanzadera](../reports/fill/layer_policy.json). Los nueve pares de tipo 22 añadidos al estudio están excluidos de la entrega del bloque. El GDSII de la carpeta gds permanece sin ese relleno. La comprobación de densidad en el chip completo, con sus vecinos y distribución final de energía, queda pendiente.

### Comprobación del paquete de entrega y del estudio

Se repitieron los siguientes análisis en [GitHub Actions](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51248400581). El [índice](../reports/actions/ihp/index.json) identifica cada trabajo, el tamaño y la huella del ZIP original. El script [ihp_evidence.py](../tools/ihp_evidence.py) coteja la revisión del PDK, la suma del archivo físico y la del CDL. También abre la base de marcadores o el registro de la comparación LVS.

| Archivo examinado | Informe original | Resultado |
|---|---|---|
| GDSII de la macro | [Reglas ampliadas](../reports/actions/ihp/macro-maximal.zip) | 272 categorías, cero marcadores |
| GDSII de la macro | [Antena](../reports/actions/ihp/macro-antenna.zip) | 31 categorías, cero marcadores |
| OASIS comprimido como en el paquete de TT | [LVS](../reports/actions/ihp/compressed-lvs.zip) | Puertos y redes coincidentes |
| OASIS del estudio de relleno | [DRC principal](../reports/actions/ihp/study-drc.zip) | 560 categorías, cero marcadores |
| OASIS del estudio de relleno | [Reglas ampliadas](../reports/actions/ihp/study-maximal.zip) | 272 categorías, cero marcadores |
| OASIS del estudio de relleno | [Densidad](../reports/actions/ihp/study-density.zip) | Cero marcadores |
| OASIS del estudio de relleno | [LVS](../reports/actions/ihp/study-lvs.zip) | Puertos y redes coincidentes |

Los dos registros del deck adicional [para la macro](../reports/physical/maximal.log) y [con relleno](../reports/fill/maximal.log) contienen 292 salidas de reglas agrupadas en 272 categorías. Incluyen LU.a, LU.c, LU.c1, LU.d y LU.d1. Las [bases de la macro](../reports/physical/maximal.lyrdb) y [del estudio](../reports/fill/maximal.lyrdb) se pueden abrir en KLayout. La densidad global se comprueba por separado.

La conversión independiente con `strm2oas` produjo el mismo SHA-256 que la [copia comprimida de Tiny Tapeout](../reports/actions/submission/artifacts.json). Se recuperaron los netlists de los dos ZIP de LVS y se leyeron las declaraciones de puertos de cada celda para resolver las diferencias de orden entre extracciones. Los ensayos sobre la [copia comprimida](../reports/actions/ihp/compressed-lvs/) y el [estudio](../reports/actions/ihp/study-lvs/) se ejecutaron localmente sobre celdas lógicas sin retardo. Las pruebas aplican señales solo a los pines digitales. En ambos se reprodujeron las seis pruebas de 17.488 ciclos y el barrido de 64 adquisiciones y 64.000 lecturas. Los resultados coinciden con la extracción del GDSII. El barrido digital no simula las tensiones del metal.

La copia de estudio también se exportó a [GDSII](../study/omega_fill_study.gds). La [comparación con su OASIS](../reports/fill/streams.json) cubre 88 celdas a 0 nm. La medición de [uniones](../reports/fill/geometry_gds.json), la prueba [de densidad del GDSII](../reports/fill/gds/density.log) y las extracciones conductoras de [GDSII](../reports/fill/gds/connectivity.json) y [OASIS](../reports/fill/oas/connectivity.json) son independientes de la conversión. Ambos formatos conservan las 1.000 rutas de captura de la macro sin relleno.

## 2. Red eléctrica y receptores

El [inventario de modelos](../reports/pdk.json) fija las entradas de dos revisiones públicas. La geometría y los decks de fabricación se tomaron de la versión que usa Tiny Tapeout para SG13G2. La revisión eléctrica suministra ITF mínimo, típico y máximo y actualiza las uniones de protección de ngspice. Las bibliotecas GDS, CDL, SPICE y la carpeta de fuentes PSP103 comparadas son idénticas entre las dos. El archivo de modelos de diodo cambia, incluida la parametrización para convergencia. Sustituir la versión de modelos modifica el experimento.

### Capacitancia y resistencia

El [modelo de campo](../electrical/field.py) resuelve el potencial en un cuarto del período M4–V4–M5 con simetría lateral y los metales de la malla al mismo potencial. La permitividad relativa típica es 4,1. Se estimó la carga hacia el entorno para tres condiciones idealizadas. Los planos de referencia adicionales representan escenarios de acoplamiento. El relleno físico real y el marco de la lanzadera tendrán otra distribución.

| Condición | Paso 40 nm | Paso 20 nm | Paso 10 nm |
|---|---:|---:|---:|
| Sustrato, parte superior abierta | 3,352 pF | 3,350 pF | 3,350 pF |
| Referencia inferior próxima | 23,911 pF | 23,838 pF | 23,807 pF |
| Referencias inferior y superior | 39,439 pF | 39,347 pF | 39,310 pF |

La [red distribuida](../reports/electrical/modal.json) tiene dos millones de nodos metálicos, 1.998.000 segmentos entre cruces y un millón de resistencias de vía. Se mantienen las 16 entradas de la rama de inyección y 1.000 cargas laterales. Las resistencias de hoja M4 y M5 son 0,073 / 0,088 / 0,103 Ω por cuadrado y las de V4 son 5 / 9 / 20 Ω. El cálculo por modos se contrastó con una matriz nodal directa de 23 × 23 a 10 GHz como prueba numérica. La diferencia relativa máxima fue 8,73 × 10⁻¹¹. La red física y el análisis de la matriz de 1.000 × 1.000 se conservan íntegros.

### Simulación con el PDK

![Transitorios de ngspice en cinco escenarios](../figures/respuesta.png)

El ensayo de gran señal usa una reducción de modo común para el metal, un búfer de IHP, 48 NAND activas, 952 deshabilitadas y 1.000 protecciones. Los dispositivos se agrupan por multiplicidad bajo la hipótesis de simetría. Se contrastó esa agrupación con una prueba explícita de cuatro ramas. Los transitorios usan PSP103 y modelos de las uniones. Las cargas lineales de puerta y diodo de la solución AC se reemplazan por los dispositivos en ngspice para evitar duplicarlas.

Las dos últimas columnas miden el retardo hasta el 50 % de la caída de Y desde el cruce del 50 % de la subida de la orden de excitación. La resistencia es la parte real de la impedancia de entrada a 1 MHz. La capacitancia AC incluye la carga de las tomas.

| Esquina y entorno | Alimentación y temperatura | C total | R de entrada | Y a 25 fF | Y a 150 fF |
|---|---|---:|---:|---:|---:|
| FF abierto | 1,32 V y −40 °C | 9,426 pF | 2,468 Ω | 2,562 ns | 3,372 ns |
| TT abierto | 1,20 V y 25 °C | 9,379 pF | 3,725 Ω | 4,079 ns | 5,374 ns |
| TT inferior | 1,20 V y 25 °C | 29,836 pF | 3,759 Ω | 11,713 ns | 13,919 ns |
| TT doble | 1,20 V y 25 °C | 45,339 pF | 3,766 Ω | 17,355 ns | 20,006 ns |
| SS doble | 1,08 V y 125 °C | 46,194 pF | 6,792 Ω | 27,865 ns | 32,424 ns |

El [archivo de ondas](../reports/electrical/waveforms.json) registra 22 ensayos y 72.945 muestras. Los [decks y datos originales](../reports/electrical/waves) permiten contrastar los valores de la tabla. El peor retardo hasta el 10 % en Y fue de 36,32 ns. La transición más lenta entre 80 % y 20 % duró 6,74 ns. Excede el supuesto de transición de la prueba de frontera de 2,5 ns y parte de la caracterización de las celdas. Se necesita confirmar los márgenes eléctricos antes de fabricar.

### Variación entre filas y corriente

El [cálculo espacial](../reports/electrical/spatial.json) combina la tensión común no lineal de ngspice con las diferencias lineales de la red distribuida en 33 frecuencias. Se resta el término común y se aplica la respuesta a la corriente medida en la simulación. Se reconstruyen 16.384 instantes en 420 ns. La mayor separación simultánea entre filas es 2,04 mV. La máxima dispersión del cruce del 50 % en subida es 33,71 ps y en bajada 33,85 ps. La precisión de interpolación y las cargas idealizadas limitan estas estimaciones.

Con umbrales de observación del 20 % y 80 %, las mil tomas coincidieron en alto a 190 ns y en bajo a 410 ns en los cinco casos. Estos dos instantes pertenecen al estímulo de ngspice. El controlador a 1 MHz toma la muestra como mínimo un ciclo después del cambio de excitación. Esperar más facilita la estabilización y reduce la visibilidad de las diferencias transitorias. No se observó evidencia de 1.000 bits aleatorios independientes.

La [evaluación de corriente](../reports/electrical/current.json) estima picos de 3,813 mA en la excitación y 8,138 mA en la alimentación de los receptores. Con el reparto de corriente de 1 MHz el máximo por vía de inyección se estima en 0,2714 mA. Como referencias se usaron 4,84 mA para el bus M4 de 2,42 µm y 0,4 mA por V4 según la especificación del proceso Rev. 1.2, tabla 2.15 a 105 °C. No se han calificado electromigración, calentamiento, variación local, límites de pulsos, ruido de alimentación ni caída IR. La simulación de 125 °C queda fuera de la temperatura de esa referencia.

## 3. Llegada a los registros

![Cargas de las mil filas y llegada a los registros](../figures/muestreo.png)

La [extracción OpenRCX](../reports/implementation/extract.log) cubre 23.700 redes del núcleo, 125.944 segmentos resistivos y 201.631 acoplamientos. Las [cargas por fila](../reports/electrical/loads.csv) combinan SPEF, la extensión local y la entrada del primer receptor digital. Se obtuvo una mediana de 20,23 fF en TT y un máximo de 149,93 fF considerando las tres esquinas.

Los [ocho ensayos de camino](../reports/electrical/paths.json) comprueban los dos niveles en un recorrido largo de la fila 475, uno corto de la 534 y uno con repetidor de la 326. Se probaron las tres esquinas y se duplicó la contribución de acoplamiento en el recorrido lento de la 475 para aproximar la conmutación opuesta. Los ocho capturaron el nivel esperado en Q. El mayor tiempo para entrar en el margen del 10 % en D fue de 40,63 ns al aplicar el estímulo. El intervalo de referencia es 1.000 ns.

| STA del núcleo a 1 MHz | Margen de establecimiento | Margen de retención | TNS |
|---|---:|---:|---:|
| [TT](../reports/timing/tt.log) | 974,463 ns | 0,224 ns | 0 ns |
| [SS](../reports/timing/ss.log) | 971,685 ns | 0,385 ns | 0 ns |
| [FF](../reports/timing/ff.log) | 976,106 ns | 0,134 ns | 0 ns |

Se usó el mismo SPEF típico con tres archivos Liberty. Los 16 extremos sin restricción corresponden a salidas y habilitaciones bidireccionales fijas a cero. Las 41 salidas sin carga de la compensación del árbol de reloj carecen de anotación. La [prueba de frontera](../reports/timing/boundary.json) introdujo una llegada de 100 ns a las entradas de captura y obtuvo un margen de al menos 899,06 ns en ese modelo. La STA del núcleo y la simulación de ocho recorridos dejan pendientes la extracción parasitaria completa del bloque mixto, variación entre dispositivos y verificación de metaestabilidad.

### Efecto del instante de excitación

![Pendiente en D y variación entre modos](../figures/secuencia.png)

La [comparación temporal](../reports/electrical/sequence.json) mide el intervalo del 20 % al 80 % de VDD en cada sentido. Los modelos Liberty de las tres esquinas especifican 2,5074 ns como transición máxima de los pines estudiados. Se ensayaron seis combinaciones de recorrido, esquina, apantallamiento y acoplamiento. Cada una se repitió para dos niveles y dos modos. El primer modo fija el nivel un ciclo antes de seleccionar el banco. El segundo invierte la malla con el banco seleccionado. Se usaron flancos de control de 250 ps, reloj de 1 MHz y un único banco activo, con la habilitación de ese banco en el tiempo de referencia. Cada experimento aísla un acceso, sin reproducir el barrido entero del controlador.

| Paso máximo de 0,5 ns | Nivel previo | Pulso |
|---|---:|---:|
| Capturas correctas en Q | 12 de 12 | 12 de 12 |
| Casos por encima de Liberty en la entrada A de la NAND | 11 de 12 | 11 de 12 |
| Casos por encima en la primera carga de la salida | 1 de 12 | 8 de 12 |
| Casos por encima en D del registro | 1 de 12 | 6 de 12 |
| Mayor transición en D | 2,519 ns | 8,716 ns |

En seis capturas a nivel previo bajo, D permaneció alto al seleccionar el banco. No se contabilizó un flanco en una señal constante. En la fila 475 con carga quieta en SS se midieron 1,394 ns con excitación previa y 6,794 ns con pulso para la caída en D. Duplicar el acoplamiento aproxima un vecino que conmuta en sentido opuesto. Al reducir el paso máximo a 0,1 ns para ese supuesto, la caída del modo previo cambió de 2,519 a 2,503 ns y la del pulso de 8,716 a 8,699 ns. El primer cambio cruza el límite. Con ese margen no se puede afirmar que el modo previo cumpla la especificación en todas las condiciones.

El flanco de la malla sigue siendo lento para la entrada de la NAND, incluso con el banco deshabilitado. El resultado en Q demuestra la captura en estos modelos. Falta caracterizar el receptor fuera de las tablas digitales, incluido el efecto sobre su consumo y la respuesta ante ruido. Alargar la espera permite que el nivel se estabilice, pero por sí solo no acorta el flanco.

### Acoplamientos explícitos de la fila 475

El [experimento de vecindad](../reports/electrical/coupled.json) sustituye el multiplicador de acoplamiento en la ruta larga por las tres conexiones capacitivas no nulas que registra el SPEF. La línea de la fila 475 se acopla a la salida del registro 478 en 61,4522 fF, a la línea 483 en 61,3425 fF y a la 474 en 0,225713 fF. Cada pareja aparece en ambos extremos del SPEF y se instancia una sola vez. El subcircuito conserva 28 resistencias, 44 condensadores de cableado, los cuatro registros y el repetidor de la fila 474. Se mantuvo activo el banco 9. La fila 483 pertenece al banco 10 y está inhibida.

Se repitieron los cuatro modos de nivel e inversión en TT y SS con dos planos de referencia. Los relojes de los registros incluyen diferencias de llegada de la STA. Se usó un paso máximo de 0,25 ns. El resto de acoplamientos se aproxima con capacidad a masa. La carga lógica de la salida 478 incluye la puerta XNOR con su segunda entrada fija en cero. Es una prueba local y conserva la reducción de modo común de la malla.

| Mayor intervalo del 20 % al 80 % en D de la fila 475 | TT | SS |
|---|---:|---:|
| Nivel alto previo | 0,871 ns | 1,419 ns |
| Pulso hacia nivel alto | 4,022 ns | 6,782 ns |
| Pulso hacia nivel bajo | 3,296 ns | 5,660 ns |
| Nivel bajo previo | Sin flanco | Sin flanco |

Las 32 capturas de los cuatro registros dieron el nivel previsto. En los ocho casos el mínimo en D de la fila inhibida se mantuvo por encima del 90 % de VDD a partir de 20 ns. Los cuatro ensayos con pulso superaron los 2,5074 ns de la biblioteca en D de la fila 475. Estas pruebas respaldan empezar por la excitación previa. El acoplamiento explícito de estos vecinos no cubre todos los posibles estados, cargas o desfases del chip.

## 4. Capacidad lógica observada

| Experimento | Cobertura y resultado |
|---|---|
| [RTL frente al evaluador](../reports/logic/full.json) | 187 instancias exhaustivas y 183 en flujo. Se observaron 260 SAT, 15 UNSAT y 95 indeterminadas. Se rechazaron 39 secuencias no válidas. |
| [Todas las tablas de tres entradas](../reports/logic/tables.json) | 256 funciones por ocho semillas en dos modos. 4.096 programas, 9.192 bits de testigos verificados y 10.798 ciclos con datos ignorados. |
| [Límites de recursos](../reports/logic/bounds.json) | 688.115 ciclos. Dos programas de 64 tokens recorrieron las 4.096 asignaciones. Un caso fue UNSAT y el otro satisfizo solo el último ensayo. |
| [Flujo de dos páginas](../reports/logic/bounds.json) | Se releyeron y comprobaron los 2.000 bits de un testigo en 76.492 instrucciones. Un bit cambiado produjo indeterminado. |
| [Equivalencia estructural](../reports/logic/cones.json) | 11.998 destinos comparados entre síntesis y enrutado. Coinciden datos, reloj y reset de 3.984 registros y 46 bits de salida. |
| [Controlador AIGER](../reports/logic/host_route.json) | 3.620 comparaciones de verdad del compilador y 23 transacciones por nivel de simulación. Se aplicaron los niveles estabilizados de las simulaciones eléctricas. |
| [Circuito extraído](../reports/logic/lvs_results.json) | 24.868 instancias enlazadas a modelos sin retardo. Se activaron todas las salidas de los 21 bancos. Tres SAT, un UNSAT y dos resultados indeterminados en 17.488 ciclos. |

La [prueba de tablas completas](../sim/tables.py) convierte cada una de las 256 tablas de verdad de tres entradas en una expresión de hasta 59 instrucciones. El evaluador de referencia solo consulta bits de esa tabla. En modo exhaustivo hubo 2.040 SAT y ocho UNSAT, uno por semilla para la función siempre falsa. En flujo continuo se obtuvieron 1.024 SAT y 1.024 indeterminados. Se contrastaron la latencia, los bits de cada testigo y el efecto de ciclos sin `valid`. La cobertura es completa para esas funciones y esas codificaciones de tres entradas.

Se probaron [14 interrupciones](../reports/logic/interruptions.json) en los circuitos extraídos de la macro, de su copia comprimida y del estudio. Se aplicaron por separado reset y deshabilitación durante SHIFT, ARM, WAIT_RX, CAPTURE, STORE, STREAM y RUN. En cada caso se descartaron las dos páginas y se aceptó una expresión verdadera nueva. Dos búsquedas se interrumpieron después de 247 ciclos de evaluación sin emitir UNSAT. Al final se completó una contradicción de tres variables en ocho ensayos y se comprobó UNSAT. Las tres extracciones coincidieron durante los 2.017 ciclos de este ensayo de protocolo.

El [barrido por los pines](../reports/logic/acquisition.json) del modelo de celdas extraído recorrió los 16 códigos de espera y los cuatro pares de nivel e inversión. En 78.241 ciclos tras el reset se leyeron 64.000 bits. Las 64 adquisiciones devolvieron dos palabras distintas, todo unos y todo ceros, sin discrepancias respecto al nivel ordenado. Esta comprobación observa el byte de salida. La respuesta eléctrica distribuida se estima en el estudio de ngspice.

Los ensayos de puerta emplean modelos digitales de IHP con las entradas de las comprobaciones temporales vinculadas a la señal sin retardo para Icarus. La prueba extraída deduce la conectividad de los receptores del netlist SPICE de KLayout. El valor lógico se propaga mediante celdas digitales. Los tiempos eléctricos se analizaron por separado.

Un testigo SAT se puede verificar evaluando el circuito de entrada. UNSAT se emite solo al recorrer el dominio completo de un programa válido de hasta 12 variables y 64 instrucciones. La multiplexación duplica la memoria de asignación accesible y conserva los límites de pila y de temporales. No se ha demostrado aceleración computacional por la malla ni un método general de búsqueda de capacidad ilimitada.

## 5. Ensayo propuesto en silicio

1. Tras la integración y revisión de la lanzadera, verificar tensiones, límites de corriente y reloj permitidos por la placa. Usar reset síncrono y empezar con una referencia constante.
2. Ejecutar el [barrido digital](PROTOCOLO.md#barrido-por-los-pines-digitales). Guardar las palabras de 1.000 bits, fecha, identificador de muestra, alimentación, temperatura, reloj y espera. Registrar fallos del protocolo por separado.
3. Repetir en varias muestras y condiciones autorizadas. Comparar las dos polaridades y las referencias constantes. Analizar tasa de error por fila, correlación entre bancos y dependencia del historial. Conservar también los barridos sin variación.
4. Cargar las mismas asignaciones con SHIFT y con SAMPLE más máscara. Comprobar en el host cada testigo y cada UNSAT acotado con una enumeración independiente. Mantener los casos indeterminados en el recuento.
5. Informar por separado errores de captura, errores del evaluador y porcentaje de candidatos satisfactorios. Sin mediciones sobre piezas físicas, las cifras de este informe describen resultados de diseño y simulación.
