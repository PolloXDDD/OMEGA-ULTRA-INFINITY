# OMEGA ULTRA INFINITY

Macro experimental para Tiny Tapeout en IHP SG13G2 de 130 nm. La interfaz externa es digital y la red pasiva está integrada en las máscaras del chip.

**Avance publicado.** La revisión de 16 vías de inyección pasó el DRC principal de IHP y el LVS de puertos estrictos. La macro previa al relleno presenta [nueve mínimos de densidad](reports/physical/density_status.log). Se ha generado una [copia de estudio separada](study/omega_fill_study.oas) que agrega nueve máscaras de relleno. La [comparación de las figuras originales](reports/fill/masks.json) confirma que la malla y los conductores no cambiaron. Las comprobaciones de esa copia siguen en curso. El diseño todavía no tiene autorización de fabricación ni mediciones en silicio.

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

Los 21 bancos capturan 1.000 entradas. Dos páginas permiten comprobar una asignación de hasta 2.000 variables. Un fallo del candidato deja el resultado indeterminado. Solo el modo exhaustivo, limitado a 12 variables y 64 instrucciones, puede devolver UNSAT. La malla es una sola red eléctrica y sus lecturas pueden estar muy correlacionadas.

En la [prueba de límites](reports/logic/bounds.json), el RTL verificó un testigo completo de 2.000 bits en un programa de 76.492 instrucciones. Las dos búsquedas exhaustivas de 4.096 asignaciones alcanzaron 266.240 ciclos cada una.

Consulta el [protocolo de pines en español](docs/PROTOCOLO.md) y los [ejemplos AIGER](examples). El flujo usa la plantilla analógica de GDS personalizado con cero puertos analógicos. El módulo en src/project.v declara la interfaz para Tiny Tapeout. El procesador sintetizable está en rtl/omega_core.v.

![Respuesta de la interfaz en ngspice](figures/respuesta.png)

## GitHub Actions

La [compilación con la prueba de límites](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51185887572) terminó correctamente. El [trabajo de empaquetado](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51184475850/job/158087230148) verificó las dos representaciones de la malla en la entrega de Tiny Tapeout. Los [informes generados en el servidor](reports/actions/submission) coinciden con la medición local.

La [compilación con pruebas de la extracción LVS](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51184475899) pasó ambas tareas. Los [extractos de los registros](reports/actions/processor.json) incluyen 17.488 ciclos de simulación, los 21 bancos y los tres controles negativos de geometría y conectividad.

La [síntesis y auditoría remotas](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/51183281261) terminaron correctamente. Al descargar los artefactos se verificó la [identidad de ocho archivos](reports/actions/identity.json), incluidos el GDSII y el procesador sintetizado. El OASIS que Tiny Tapeout comprime al empaquetar elimina duplicados idénticos. La [comparación de máscaras](reports/actions/tt_masks.json) y la [extracción de las conexiones](reports/actions/tt_connectivity.json) se realizaron sobre ese nuevo archivo.
