# Arquitectura física de OMEGA ULTRA INFINITY

El chip es una macro para investigar cómo se carga una malla metálica distribuida y qué patrones binarios obtiene un circuito CMOS al muestrearla. El circuito digital comparte recursos para evaluar una descripción de Circuit-SAT transmitida por paquetes. Los experimentos separan tres preguntas. ¿Qué se ha dibujado y conectado? ¿Qué señal cabe esperar en los receptores? ¿Qué se puede concluir de esa señal sobre una instancia lógica?

![Vista general y detalle de las capas físicas](../figures/plano.png)

## Área y contorno

La entrega usa el flujo de GDS personalizado de la plantilla analógica de Tiny Tapeout. El contorno corresponde al DEF `tt_block_8x4_pgvdd.def` de SG13G2. Se declararon cero terminales analógicos y se conservó la interfaz digital estándar. La reserva de 32 unidades físicas depende de la lanzadera.

| Contorno del bloque | Ancho × alto en µm | ¿Admite la malla de esta revisión? |
|---|---|---|
| Plantilla inicial 1 × 2 | 202,08 × 313,74 | No cabe en ninguno de los dos ejes. |
| Referencia 2 × 2 | 419,52 × 313,74 | No cabe en ninguno de los dos ejes. |
| Implementación 8 × 4 | 1724,16 × 710,64 | Sí, con el núcleo digital a la izquierda. |
| Malla sola | 599,72 × 629,67 | Área envolvente de las pistas, sin extensiones de lectura. |

Como comprobación de orden de magnitud, mil cortes V4 de 190 nm separados por el mínimo ordinario de 220 nm ya ocupan 409,78 µm en una dirección antes de los márgenes y de la regla especial para matrices. Aun ese límite inferior supera la altura inicial. La elección de 8 × 4 conserva las 1.000 filas y 1.000 columnas. No implica que el operador garantice un espacio de ese tamaño.

## Dónde está la malla

La única raíz de los dos archivos es `tt_um_polloxddd_omega`. Dentro de `OMEGA_FRONTEND`, la celda `OMEGA_GRID_1000X1000` contiene tres matrices jerárquicas. La jerarquía permite codificar un millón de vías sin un millón de definiciones distintas. Cada instancia ocupa una coordenada distinta en la expansión de las máscaras.

| Celda | Máscara GDS | Cantidad | Geometría física |
|---|---|---:|---|
| `OMEGA_M4_ROW` | 50/0 | 1.000 | 599,72 × 0,26 µm, paso vertical de 0,63 µm |
| `OMEGA_M5_COL` | 67/0 | 1.000 | 0,24 × 629,67 µm, paso horizontal de 0,60 µm |
| `OMEGA_CROSS_V4` | 66/0 | 1.000.000 | 0,19 × 0,19 µm, una vía por par de índices |
| V4 del excitador | 66/0 | 16 adicionales | Y de 35,870 µm, columnas 0 a 15 |

Para la fila `i` y la columna `j`, con índices entre 0 y 999, la coordenada en nm es `(1104000 + 600 j, 41895 + 630 i)`. El primer centro está en (1104,000 y 41,895) µm. El último está en (1703,400 y 671,265) µm. La resolución del archivo es de 1 nm y las coordenadas se ajustan a una cuadrícula de 5 nm. El espacio entre pistas M4 es de 370 nm y entre pistas M5 de 360 nm. Las vías dejan 410 nm en X y 440 nm en Y. Los recubrimientos laterales mínimos son de 35 nm en M4 y 25 nm en M5. Los extremos dejan 65 y 55 nm respectivamente en la matriz.

## Excitación, protección y lectura

![Recortes reales de la inyección y los receptores](../figures/interfaz.png)

El controlador activa una celda `sg13g2_buf_8`. Su salida enlaza 16 pilas de V1, V2 y V3 con un bus M4 de 2,42 µm de ancho. Desde él, 16 vías V4 conducen a las primeras columnas. El único excitador evita la contención entre salidas lógicas dentro de la red. Una orden DRIVE puede mantener un nivel y SAMPLE puede invertirlo durante la adquisición. En continua y sin fugas, una red conductora sin otra carga resistiva tiende al potencial de su fuente. La información espacial procede de la distribución de resistencias y capacitancias durante la transición, de las fugas y de las diferencias entre dispositivos.

Cada fila M4 alcanza, mediante V3, M3, V2, M2, V1 y M1, la entrada A de una `sg13g2_nand2_1` y una protección `sg13g2_antennanp`. El terminal B recibe una selección local. Con B bajo la salida Y se mantiene alta. Al habilitar el banco se obtiene la señal de la malla invertida. La salida Y vuelve por M3 al núcleo. El [mapa físico](../reports/taps.csv) conserva las coordenadas de las dos intersecciones de puerta por fila y del destino D. De los mil caminos, 884 son directos y 116 incluyen un búfer. Cada salida termina en un registro distinto.

Veintiuna señales de selección alimentan seis búferes `sg13g2_buf_2` por banco. Cada búfer conduce hasta ocho receptores. Hay 20 grupos de 48 bits y uno de 40. Se protege también cada una de las 19 señales digitales de entrada del núcleo contando reloj, reset y habilitación.

Las líneas de alimentación convencionales se distribuyen mediante M1 y M2 en la interfaz, bandas M5 en el núcleo y 44 bandas TopMetal1, 22 por red. Una red de alimentación y una señal pueden compartir el nombre de capa sin compartir el conductor. La [extracción por polígonos](../reports/connectivity.json) comprueba que los componentes de VDPWR, VGND y la malla son distintos. Las protecciones de antena conectan uniones semiconductoras a las fuentes y pueden aportar fuga o capacitancia. La independencia es galvánica entre pistas, sin negar ese acoplamiento. El bit externo 6 observa el mando digital previo al excitador.

## Evaluación digital

El [núcleo RTL](../rtl/omega_core.v) se sintetiza a celdas estándar. El motor tiene dos páginas de 1.000 bits, un registro de captura por fila, una pila de profundidad 32, 32 temporales de un bit y un almacén de 64 instrucciones de 12 bits para la búsqueda interna. En modalidad continua, un programa se consume instrucción a instrucción. La segunda página permite introducir otra tanda y mantener hasta dos mil valores. Las máscaras digitales permiten elegir bits distintos con independencia del estado común de la malla. Los tiempos y mensajes se especifican en el [protocolo](PROTOCOLO.md).

| Modo | Variables | Candidato | Significado de una evaluación falsa |
|---|---:|---|---|
| Flujo continuo | 0 a 2.000 | Dos páginas adquiridas o cargadas | Resultado indeterminado |
| Exhaustivo | 0 a 12 | Semilla XOR contador | Avanza al siguiente ensayo y devuelve UNSAT solo al agotar todos |

El millón de cruces forma una sola red eléctrica. Representar mil variables en registros individuales no aporta automáticamente mil grados de libertad eléctricos. En particular, un muestreo común y suficientemente tardío puede producir el mismo bit en todos los canales. El circuito digital vuelve a evaluar los candidatos. El orden de búsqueda puede variar con la semilla, mientras que el espacio exhaustivo continúa creciendo como 2 elevado al número de variables.

## Inspección reproducible

1. Abre el [GDSII](../gds/tt_um_polloxddd_omega.gds) o el [OASIS](../oasis/tt_um_polloxddd_omega.oas) en KLayout y carga [omega.lyp](../config/omega.lyp). Selecciona la raíz completa y muestra toda la jerarquía. Amplía el extremo derecho. A escala de chip resulta imposible resolver un millón de uniones en una pantalla ordinaria.
2. Aísla 50/0, 66/0 y 67/0. El recorte de referencia abarca X de 1104,300 a 1110,300 µm e Y de 42,210 a 47,250 µm. Las vías se ven al ocultar las columnas M5. Para ver la alimentación por separado elige 126/0.
3. Usa el archivo D25 [omega.lyd25](../config/omega.lyd25) con la función 2.5D de KLayout sobre ese recorte. Los espesores y alturas siguen la pila del proceso. Los colores identifican capas y carecen de significado óptico.
4. Descarga y abre [omega.html](../figures/omega.html) para inspeccionar sin conexión cualquier cruce y la posición del registro de la fila. El visor comprueba la recuperación de las 1.002.000 cajas a partir de las coordenadas medidas y el mapa de ocupación. Los demás metales aparecen en la vista general. El [GLB completo de la malla](../figures/grid_1000x1000.glb) requiere soporte de `EXT_mesh_gpu_instancing`. El [recorte GLB de 80 uniones](../figures/crossings.glb) funciona con nodos estándar.
5. Comprueba con `make audit` los dos archivos físicos, la unicidad de todas las coordenadas y la continuidad de los 1.000 caminos. Consulta la [reproducción](REPRODUCIR.md) para instalar las dependencias.

El HTML, los GLB y las vistas son representaciones derivadas. Las máscaras originales y los resultados de extracción constituyen la evidencia para la integración física.
