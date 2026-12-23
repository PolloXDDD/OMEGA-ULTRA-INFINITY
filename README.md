# OMEGA ULTRA INFINITY

Macro experimental para Tiny Tapeout en IHP SG13G2 de 130 nm. La interfaz externa es digital y la red pasiva está integrada en las máscaras del chip.

**Estado de la macro.** Pasaron el DRC principal, el LVS de puertos estrictos y las diez comprobaciones de Tiny Tapeout en [local](reports/tiny/results.md) y en [GitHub](reports/actions/51183281286/results.md). Se verificaron un millón de uniones físicas y mil caminos hasta registros distintos. No se ha fabricado ni medido en silicio.

**Densidad.** La macro previa al relleno presenta [nueve mínimos incumplidos](reports/physical/density_status.log). La [copia de estudio](study/README.md) pasó el análisis local con [cero marcadores](reports/fill/density_status.log). Sus nueve capas de relleno están [excluidas por Tiny Tapeout](reports/fill/layer_policy.json). Se requiere repetir la verificación en el chip completo.

[Informe técnico en PDF](output/pdf/OMEGA_ULTRA_INFINITY.pdf) · [Resultados verificables](reports/validation.json) · [Manifiesto](SHA256SUMS)

[Descargar GDSII](gds/tt_um_polloxddd_omega.gds) · [OASIS](oasis/tt_um_polloxddd_omega.oas) · [RTL](rtl/omega_core.v) · [Visor interactivo descargable](figures/omega.html) · [Modelo 3D completo](figures/grid_1000x1000.glb)

![Plano de la macro y detalle de los cruces M4, V4 y M5](figures/plano.png)

[Resultados y límites](docs/VALIDACION.md) · [Arquitectura e inspección en KLayout](docs/ARQUITECTURA.md) · [Protocolo digital](docs/PROTOCOLO.md) · [Reproducción del diseño](docs/REPRODUCIR.md)

## Evidencia física

- [Metrología de los dos formatos](reports/geometry.json) y [comparación geométrica](reports/streams.json). Hay 1.000 pistas M4, 1.000 pistas M5 y 1.000.000 de cortes V4 únicos. Las 16 vías del excitador se cuentan aparte.
- [Conectividad](reports/connectivity.json) y [trazado de las 1.000 filas hasta sus registros](reports/taps.csv). El conductor experimental está separado de VDPWR y VGND.
- [DRC principal](reports/physical/drc.log), [LVS estricto](reports/physical/lvs.log) y [prueba de las 24.868 celdas extraídas](reports/logic/lvs_results.json).
- [Simulaciones de proceso](reports/electrical) y [pruebas digitales](reports/logic).

La matriz ocupa 599,72 × 629,67 µm. La plantilla original de 1 × 2 no admite esas dimensiones. El diseño utiliza el contorno 8 × 4 de Tiny Tapeout, de 1.724,16 × 710,64 µm. La disponibilidad de esa superficie en una lanzadera requiere confirmación.

## Circuit-SAT

Los 21 bancos capturan 1.000 entradas. Dos páginas permiten comprobar una asignación de hasta 2.000 variables. Un fallo del candidato deja el resultado indeterminado. Solo el modo exhaustivo, limitado a 12 variables y 64 instrucciones, puede devolver UNSAT. La malla es una sola red eléctrica. En las simulaciones, las mil lecturas estabilizadas coincidieron para cada nivel de excitación. No hay evidencia de una aceleración de Circuit-SAT por la malla.

El [barrido sobre las conexiones extraídas](reports/logic/acquisition.json) verificó 64.000 lecturas por los pines digitales, cubriendo las cuatro combinaciones de nivel y pulso para cada una de las 16 esperas.

En la [prueba de límites](reports/logic/bounds.json), el RTL verificó un testigo completo de 2.000 bits en un programa de 76.492 instrucciones. Las dos búsquedas exhaustivas de 4.096 asignaciones alcanzaron 266.240 ciclos cada una.

Consulta el [protocolo de pines en español](docs/PROTOCOLO.md) y los [ejemplos AIGER](examples). El flujo usa la plantilla analógica de GDS personalizado con cero puertos analógicos. El módulo en src/project.v declara la interfaz para Tiny Tapeout. El procesador sintetizable está en rtl/omega_core.v.

![Respuesta de la interfaz en ngspice](figures/respuesta.png)

La [comparación de dos secuencias de lectura](docs/VALIDACION.md#efecto-del-instante-de-excitación) detectó transiciones más lentas que el límite de la biblioteca, aunque el bit capturado fue correcto en los casos simulados. La excitación previa mejora las transiciones en el registro. Queda pendiente caracterizar el receptor analógico.

## GitHub Actions

Se incluyen los informes de Tiny Tapeout de [la primera ejecución](reports/actions/51183281286/) y [la segunda](reports/actions/51184475850/). El [flujo de comprobaciones físicas de IHP](.github/workflows/ihp-checks.yaml) ejecuta por separado las reglas adicionales, antena, el LVS de la copia comprimida y los ensayos de la copia de relleno.

Se conservan los [ZIP de las reglas de IHP](reports/actions/ihp/), incluidos el LVS del OASIS comprimido y el DRC principal, la densidad y el LVS de la copia de estudio. Las pruebas de Circuit-SAT incluyen [4.096 programas](reports/logic/tables.json) para todas las funciones booleanas de tres entradas, las ocho semillas y los dos modos de evaluación.

La [compilación con la prueba de límites](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51185887572) terminó correctamente. El [trabajo de empaquetado](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51184475850/job/158087230148) verificó las dos representaciones de la malla en la entrega de Tiny Tapeout. Los [informes generados en el servidor](reports/actions/submission) coinciden con la medición local.

La [compilación con pruebas de la extracción LVS](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51184475899) pasó ambas tareas. Los [extractos de los registros](reports/actions/processor.json) incluyen 17.488 ciclos de simulación, los 21 bancos y los tres controles negativos de geometría y conectividad.

La [síntesis y auditoría remotas](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51183281261) terminaron correctamente. Al descargar los artefactos se verificó la [identidad de ocho archivos](reports/actions/identity.json), incluidos el GDSII y el procesador sintetizado. El OASIS que Tiny Tapeout comprime al empaquetar elimina duplicados idénticos. La [comparación de máscaras](reports/actions/tt_masks.json) y la [extracción de las conexiones](reports/actions/tt_connectivity.json) se realizaron sobre ese nuevo archivo.
