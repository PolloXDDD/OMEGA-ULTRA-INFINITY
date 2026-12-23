# Reproducción de OMEGA ULTRA INFINITY

Usa la raíz del repositorio en Linux x86-64 y una ruta sin espacios. Los objetivos que generan máscaras, informes o figuras escriben en el árbol de trabajo. Usa una copia limpia para regenerar y conserva los originales para comparar. Los programas usan aserciones de Python. Deja la optimización de Python desactivada.

## Comprobación independiente sin volver a enrutar

Instala Python 3.12, Git, GNU Make, Bash, gzip e Icarus Verilog 12 con `vvp`. Las dependencias mínimas incluyen dos lectores de máscaras. El paquete Python de KLayout y el ejecutable de escritorio se instalan por separado.

```bash
python3.12 -m venv ../omega-env
source ../omega-env/bin/activate
python -m pip install -r config/verification-requirements.txt
make test
make bounds
make tables
make audit
```

- `make test` genera vectores con un evaluador independiente. Comprueba estados, tiempos de espera y testigos del RTL.
- `make tables` contrasta 4.096 evaluaciones, con todas las funciones de tres entradas y todas sus semillas, frente a los bits de cada tabla.
- `make bounds` compara el ensayo de 688.115 ciclos con [el registro de referencia](../reports/logic/bounds.json).
- `make audit` expande ambos archivos desde la única raíz con gdstk, mide todas las intersecciones, compara las jerarquías con KLayout y reconstruye los conductores hasta los registros a partir de las pistas y vías. Contrasta el destino de cada fila con el DEF y el netlist. Tres copias dañadas deben ser rechazadas. Las salidas nuevas quedan en `build/audit`.

## PDK y reconstrucción

Las [revisiones fijadas](../config/versions.env) corresponden al [PDK de IHP](https://github.com/IHP-GmbH/IHP-Open-PDK) y a [tt-support-tools](https://github.com/TinyTapeout/tt-support-tools). La descarga de bases de datos y modelos puede ocupar varios GB. El script valida cada revisión y evita sustituir repositorios existentes.

```bash
source config/environment.sh
bash tools/deps.sh
make restore
make rebuild
make cones
make extracted
```

- `restore` descomprime los checkpoints de síntesis, enrutado, DEF, OpenDB y SPEF dentro de `build`. No necesita el PDK.
- `rebuild` integra la macro analógica y el DEF congelado con las celdas reales. Genera GDSII, OASIS, LEF y CDL en `build/rebuilt` y exige igualdad byte por byte con la publicación.
- `cones` requiere Yosys 0.52. Compara la estructura combinacional de cada entrada de los registros y de cada salida antes y después del enrutado. Es una comprobación estructural acotada a esas fronteras.
- `extracted` simula las conexiones de [la extracción de KLayout](../reports/physical/lvs.extracted.cir) con modelos digitales de las celdas de IHP sin retardos. Para comprobar una extracción nueva ejecuta `bash sim/extracted.sh build/verify/lvs.extracted.cir` después de `make lvs`.

## Síntesis y diseño físico nuevos

Para el flujo completo se utilizaron Yosys 0.52, OpenROAD v2.0-17598-ga008522d8 e Icarus 12. Se pueden revisar los [registros de implementación](../reports/implementation). Con versiones distintas, el orden de las celdas y el trazado pueden cambiar. Cada cambio de geometría requiere repetir las verificaciones y el estudio eléctrico.

```bash
make physical
make geometry
make drc
make lvs
make antenna
make maximal
```

`physical` llama a síntesis, colocación, árbol de reloj, trazado, extracción, ensamblaje, STA, comparación de lógica y prueba de la red enrutada. Si solo quieres repetir el análisis temporal, ejecuta `make restore` y `make sta`. Los comandos de DRC y LVS requieren el ejecutable KLayout 0.30.12 con Ruby, Python y los scripts del PDK de la lanzadera. Se recomienda ejecutarlos uno por uno. El análisis de millones de polígonos puede tardar bastante.

Cada análisis de reglas escribe en `build/verify`. Para contar los objetos del archivo de resultados ejecuta por ejemplo `python3 phys/markers.py build/verify/drc.lyrdb`. El comando devuelve un error si hay marcadores. La base original de LVS se recupera con `zstd -dc reports/physical/lvs.lvsdb.zst >build/lvs.lvsdb` para abrirla junto al GDSII en KLayout.

`make density` comprueba la macro previa al relleno y devuelve error por mínimos de densidad. `make study` genera y comprueba una copia separada de investigación con relleno local. Los datos adicionales de tipo 22 quedan fuera de la entrega Tiny Tapeout. No sustituyas el GDS del proyecto con esa copia.

## Tiny Tapeout

El trabajo [gds](../.github/workflows/gds.yaml) usa `custom_gds` y `precheck` del flujo ttihp27a. Para repetir localmente las comprobaciones de documentación y precheck, usa dos entornos separados. Cada paquete de Tiny Tapeout fija versiones distintas de gdstk y KLayout. Se necesitan también el PDK físico, KLayout de línea de comandos y las utilidades del [entorno de precheck](https://github.com/TinyTapeout/tt-support-tools/blob/a329b99ef7e38e8c7953c06e2a02fb94bf67dbdd/precheck/default.nix).

```bash
python3.11 -m venv ../omega-docs
python3.11 -m venv ../omega-precheck
../omega-docs/bin/pip install -r "$TT_TOOLS/requirements.txt"
../omega-precheck/bin/pip install -r "$TT_TOOLS/precheck/requirements.txt"
export TT_DOCS_PYTHON="$(realpath ../omega-docs/bin)/python"
export TT_CHECK_PYTHON="$(realpath ../omega-precheck/bin)/python"
make precheck
```

Los resultados del chequeo local se guardan en `reports/tiny`. El flujo remoto añade la conversión del GDSII a OASIS con `strm2oas`. El comparador [masks.py](../phys/masks.py) verifica la igualdad de las figuras únicas aunque la compresión quite registros repetidos idénticos. La comparación entre los dos archivos de este repositorio exige además la misma multiplicidad.

## Revisión de los resultados de IHP

Ejecuta `python3 tools/ihp_evidence.py` desde la raíz para volver a leer las pruebas de IHP archivadas en [reports/actions/ihp](../reports/actions/ihp/). Cada ZIP conserva el flujo físico usado en `inputs.sha256`, la revisión de IHP, los registros de ejecución y la base de resultados. Para LVS, descomprime el fichero `lvs.lvsdb.zst` con `zstd -d` antes de abrirlo en KLayout. El circuito extraído en SPICE se incluye por separado dentro del ZIP.

Con el PDK físico instalado e Icarus Verilog disponible, `make replay-ihp` recupera los dos circuitos extraídos, genera el modelo con el orden de pines de cada subcircuito y repite la prueba de 17.488 ciclos, las 64 adquisiciones digitales y las 14 interrupciones de protocolo. Compara las salidas, las lecturas y el enlace de celdas con los registros publicados. Utiliza el directorio `build/extracted`. Evita ejecutar al mismo tiempo `make extracted` o `make sweep` en la misma copia.

Usa `make restore study-pair` para regenerar el GDSII de estudio, comparar sus 88 celdas con el OASIS, medir las vías y rastrear las tomas. `make study` vuelve a ejecutar también los generadores y las reglas de IHP. Para repetir la densidad directamente en ese GDSII usa `bash phys/check.sh density study/omega_fill_study.gds build/verify/study_gds_density`.

## Modelos y simulación

```bash
python -m pip install -r config/analysis-requirements.txt
make restore
make replay
```

`replay` valida las sumas de las 22 simulaciones archivadas, recupera los datos y vuelve a ejecutar el controlador AIGER en el RTL y en la red enrutada. No llama a ngspice. Para repetir el cálculo desde los modelos, instala ngspice 44.2 con OSDI y OpenVAF-R v24.0.2mob. El binario se puede indicar con la variable `OPENVAF`. Evita precargar dos veces los mismos modelos desde el archivo de inicio de ngspice.

```bash
bash tools/deps.sh --electrical
make electrical
make host
```

El flujo lee la geometría, calcula el campo electrostático, resuelve la red distribuida, evalúa los transitorios PSP103 y reconstruye la respuesta espacial. Usa la revisión del PDK físico indicada en el precheck. Para las simulaciones emplea la revisión eléctrica fijada aparte, con las tablas ITF de tres esquinas y una corrección del modelo de diodo que facilita la convergencia de ngspice. Se conservan los decks portátiles y las muestras de cada simulación en [waves](../reports/electrical/waves). Para repetir un solo caso ejecuta `python3 electrical/archive.py --restore` con el entorno eléctrico activo y lanza `ngspice -b -n nombre.cir` dentro de su carpeta en `build/replay`.

El objetivo `make sequence` incluido en `make electrical` compara la excitación previa y el pulso con los retardos de las rutas. Los [26 decks y trazas](../reports/electrical/sequence/) llevan sus propias huellas en [sequence.json](../reports/electrical/sequence.json). Con Python 3.12 y NumPy 2.3.5, `make review-sequence` mide otra vez las tensiones en el flanco y los tiempos del 20 % al 80 % sin ngspice ni PDK. Los archivos de entrada usan los marcadores `@PDK_ELECTRICAL@` y `@OSDI_DIR@` para poder cambiar las rutas de instalación.

Con el SPEF restaurado, `make coupled` parte de los decks anteriores y reconstruye los tres acoplamientos directos de la fila 475. Conserva los [ocho ensayos](../reports/electrical/coupled/) y sus [medidas](../reports/electrical/coupled.json). Se incluye en `make electrical`. El objetivo `make review-sequence` también comprueba las 32 capturas de esta segunda serie a partir de las formas de onda.

## Visualización

- Abre [omega.html](../figures/omega.html) descargado en un navegador. Todos sus datos están incluidos.
- `make plots` reconstruye las vistas del GDS, los modelos GLB y las láminas. Usa Blender 4.3.2, Noto Sans, DejaVu Sans Mono y las bibliotecas de análisis.
- Para comprobar el visor instala `playwright==1.62.0` y proporciona un Chromium local mediante `CHROMIUM`. Ejecuta `make viewer`. La prueba bloquea la red y verifica varias posiciones, tamaños de pantalla y capas.

## Integridad y documentación

Con Python 3.12, GNU Make y las utilidades de GNU coreutils se puede ejecutar `make verify` antes de instalar el PDK. Se verifican el [manifiesto de ficheros](../SHA256SUMS), las huellas de ambas máscaras, el inventario de conexiones, los resultados de precheck que se descargaron de GitHub y los datos de las simulaciones. La auditoría sobre los polígonos se ejecuta aparte con `make audit`. En una revisión nueva, conserva el informe de la versión anterior y regenera únicamente los datos cuya procedencia hayas comprobado.

Tras preparar el entorno eléctrico, `python3 tools/provenance.py > build/pdk.json` y `cmp reports/pdk.json build/pdk.json` contrastan las revisiones, las fuentes de PSP103 y las bibliotecas de IHP. La [lista de capas](../reports/fill/layer_policy.json) se vuelve a consultar con `python3 phys/layer_policy.py`, con las revisiones del PDK físico y de Tiny Tapeout activas.

Usa `make interruptions` para interrumpir el controlador en siete fases por reset y deshabilitación en el modelo extraído del GDS. Para repetir el barrido digital de las 64 combinaciones de lectura sobre el circuito extraído utiliza `make sweep`. El resultado nuevo se guarda en `build/extracted/acquisition.json`. Para reconstruir el [informe en PDF](../output/pdf/OMEGA_ULTRA_INFINITY.pdf) utiliza `make report` con las bibliotecas de análisis y las fuentes de letra indicadas.
