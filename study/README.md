# Estudio local de relleno

Este OASIS separado agrega nueve capas de tipo 22. El precheck de la macro de Tiny Tapeout limita las capas admitidas y la integración de la lanzadera cambia el entorno. El archivo para entrega se encuentra en [gds](../gds). Mantén este estudio fuera de esa carpeta.

La primera ejecución dejó Metal2 en 34,24 % con una separación de 0,75 µm. Se conserva el [resultado original](../reports/fill/trial/density.log). La siguiente ejecución utilizó 0,61 µm. La [comparación de máscaras](../reports/fill/masks.json) elimina únicamente las capas nuevas en memoria y comprueba las coordenadas, jerarquía y multiplicidad de todas las figuras originales.

La separación de 0,61 µm llevó Metal2 al 36,52 %. La [tabla de densidades](../reports/fill/density.log) de esta copia terminó con [cero marcadores](../reports/fill/density_status.log). La [comparación con la lista de Tiny Tapeout](../reports/fill/layer_policy.json) verifica que la macro usa 25 pares de capa y tipo admitidos. Los nueve pares nuevos del estudio no están permitidos en la entrega de bloque individual.
