# Uso digital de OMEGA ULTRA INFINITY

## Sincronización

Usa un reloj de 1 MHz como punto de partida y mantén `ena=1`. Con `valid=0`, aplica `rst_n=0` durante al menos dos flancos ascendentes y libera el reset de forma síncrona. La lógica también se reinicia en un flanco con `ena=0`. Las páginas y registros de datos se invalidan. No se presupone su contenido tras encender el chip.

Cada paquete consta de 16 bits. El host coloca `uio_in` en el byte alto y `ui_in` en el bajo. El dispositivo acepta el paquete al flanco ascendente en que `ready` y `valid` valen uno. Mientras esté ocupado, mantén `valid=0` o conserva el paquete hasta que se acepte. Baja `valid` antes del siguiente flanco para evitar repetir una orden. El bus bidireccional siempre opera como entrada. No hay puertos de usuario analógicos.

| Bits de entrada | Contenido |
|---|---|
| 15 | `valid` |
| 14 a 12 | Código de orden |
| 11 a 0 | Datos. Deja en cero los campos reservados. |

| Bit de `uo_out` | Interpretación |
|---|---|
| 0 | `ready` permite enviar un paquete. Puede estar activo durante la recepción de un programa. |
| 2 a 1 | 0 indeterminado, 1 SAT, 2 UNSAT, 3 reservado. Consultar con `done=1`. |
| 3 | `done` se mantiene para leer la solución. |
| 4 | `fault` indica rechazo. Descarta el resultado y reinicia antes de repetir. |
| 5 | `read_data` es el bit solicitado por READ. |
| 6 | Orden digital de excitación. El valor analógico queda dentro del chip. |
| 7 | Adquisición de la malla en curso. |

## Órdenes

El primer dígito hexadecimal de la columna paquete incluye el bit válido. El identificador de fila empieza en cero.

| Código | Paquete | Función |
|---|---|---|
| 0 DRIVE | `8000` o `8001` | Fija el nivel en reposo del excitador y reinicia el contador de bytes. |
| 1 SHIFT | `90bb` | Introduce 125 bytes consecutivos en la página 0. Envía primero el menos significativo. La página solo se valida en el byte 125. |
| 2 SAMPLE | `A0ww` | Bit 0 para XOR con una página válida, bit 1 para invertir temporalmente la excitación, bits 5 a 2 para elegir de 0 a 15 ciclos adicionales. |
| 3 COPY | `B000` | Copia la página 0 válida a la 1. |
| 4 READ | `Ciii` | Índice decimal 0 a 1999 codificado en hexadecimal. La página debe estar validada. Conserva el resultado y aplica la máscara del ensayo exhaustivo al leer el testigo. |
| 5 BEGIN | `Dnnn` | Bit 11 para modo exhaustivo. Los 11 bits bajos indican el número de variables. |
| 6 TOKEN | `Ettt` | Añade o ejecuta una instrucción posfija. |
| 7 FINISH | `F000` | Termina el flujo o inicia la búsqueda interna. |

La adquisición procesa 20 bancos de 48 y un banco final de 40 filas. SAMPLE selecciona un banco y ARM aplica la excitación programada. Tras `1+k` ciclos de espera, los registros capturan la salida activa en bajo. CAPTURE la invierte y escribe el segmento de página al flanco siguiente. El tiempo adicional hasta `ready` es `21 × (3+k)` ciclos, de 63 a 378 µs con el reloj indicado. En modo XOR, un nivel alto de la malla invierte el bit digital previo. La fila 0 corresponde al bit 0.

Para 1001 a 2000 variables, forma primero los bits 1000 a 1999 en la página 0, ejecuta COPY y prepara los bits 0 a 999 en la página 0. Se puede usar SHIFT, SAMPLE o ambos. El circuito solo accede a los índices declarados. Ambas páginas comparten el mismo bloque físico de captura en momentos distintos.

## Programa y resultado

La salida es la única expresión que queda en la pila después de FINISH. Se admiten 32 posiciones de pila y 32 registros temporales de un bit. Un acceso a un temporal sin inicializar, una operación sin operandos, un índice fuera de rango o una pila final incorrecta producen `done=1, fault=1, result=0`. Una instancia truncada sin FINISH queda esperando datos y debe abortarse con reset.

| Token hexadecimal | Efecto |
|---|---|
| 000–7CF | Apila una variable de índice inferior a la cantidad declarada. |
| 800, 801 | Apila 0 o 1. |
| 802, 803 | Invierte o duplica el elemento superior. |
| 804, 805, 806, 807 | Extrae dos bits y apila AND, OR, XOR o NAND. |
| 900–91F | Extrae un bit y lo guarda en el registro indicado por los cinco bits bajos. |
| 920–93F | Apila el registro indicado. |

**Flujo continuo.** Hasta 2000 variables por candidato. Cada token se procesa al aceptarlo y no se almacena el programa completo. Una salida verdadera devuelve SAT y una falsa devuelve indeterminado. El host puede ensayar otra asignación enviando de nuevo el programa. La [prueba de límites](../reports/logic/bounds.json) ejercitó 76.492 tokens en una instancia con 2.000 variables, los 32 temporales y profundidad de pila 32. Un candidato satisfizo el programa. Al cambiar un solo bit, el resultado fue indeterminado. Ancho de banda, pila, almacenamiento y tiempo siguen siendo limitados.

**Búsqueda exhaustiva.** De 0 a 12 variables y de 1 a 64 tokens. Cada ensayo combina la semilla con el contador mediante XOR. Los valores del contador desde 0 hasta `2^n−1` permutan las asignaciones sin repeticiones. Se invalidan los temporales y se vacía la pila entre ensayos. En el peor caso, después de FINISH transcurren `(longitud+1) × 2^n` ciclos. Con 12 variables y 64 tokens, la simulación confirmó el límite de 266.240 ciclos, unos 266,24 ms a 1 MHz, tanto para una contradicción como para un único testigo en el último ensayo. UNSAT requiere haber agotado todo el rango. El reloj de referencia y las pruebas de RTL no garantizan el comportamiento en silicio.

Un READ válido conserva `done` y el resultado. Lee los bits del testigo antes de enviar otra orden. Comprueba el testigo sobre el circuito original. Un resultado indeterminado con `fault=0` es un candidato que no satisface la instancia.

## Prueba mínima

1. Después del reset, envía `8000 A002`. Espera `ready` y usa `C000` para leer el primer bit. Repite con `A000 C000`, respetando la espera. El modelo prevé uno y cero respectivamente.
2. Para evaluar `x0 AND NOT x0`, envía `D801 E000 E803 E802 E804 F000`. Espera `done`. Se espera UNSAT, con los cinco bits inferiores de salida en `0x0D`.
3. Sustituye `E804` por `E805` para evaluar la tautología. Se espera SAT y `0x0B`. Lee el testigo con `C000`.
4. Con la página a cero, `D001 E000 F000` comprueba el candidato cero para `x0` en flujo continuo. Se espera indeterminado y `0x09`.

## Controlador AIGER

El programa [omega.py](../tools/omega.py) acepta el subconjunto ASCII AAG combinacional con una salida, entradas y compuertas AND ordenadas. Rechaza registros secuenciales, propiedades adicionales, ciclos, referencias adelantadas y programas que excedan los recursos. Compila solo la lógica que alimenta la salida y reutiliza temporales tras el último uso.

```bash
python3 tools/omega.py examples/contradiction.aag --mode exact --source raw --pulse
python3 tools/omega.py examples/shared.aag --mode stream --assignment 3 --readback
python3 tools/omega.py examples/and2000.aag --mode stream --source raw --pulse --readback -o build/and2000.hex
```

Crea `build/` antes del último comando. Las líneas son paquetes que deben respetar el protocolo de aceptación. Para un controlador real, importa `AIG` y `transact`. Proporciona una función `tick(paquete)` que devuelva el byte de salida después de un flanco. El controlador verifica cada SAT releyendo el testigo sobre el grafo AAG original. La prueba [host_test.py](../sim/host_test.py) ilustra el enlace.

## Selección del instante de excitación

Para comenzar, envía `8001 A000` y, cuando vuelva `ready`, lee la página. Usa `8000 A000` como referencia baja. Estas parejas fijan la excitación antes de escoger el primer banco. Compara el resultado alto con `8000 A002`, que invierte durante la adquisición. En la [simulación de los receptores](VALIDACION.md#efecto-del-instante-de-excitación), la excitación previa reduce los tiempos de transición en D. El flanco de entrada de la NAND continúa fuera del rango Liberty en varios casos. Mantén separadas las observaciones de los dos modos.

## Barrido por los pines digitales

El controlador [acquire.py](../tools/acquire.py) recorre los 16 tiempos de espera y las cuatro combinaciones de nivel de reposo e inversión. Un barrido comprende 64 adquisiciones y 64.000 lecturas individuales. La función recibe una interfaz síncrona y solo observa los ocho bits de salida. Acepta diferencias respecto al nivel de continua y las registra por fila. Un error de protocolo interrumpe la medición. El controlador termina dejando el excitador en cero.

```python
# El controlador de placa debe aplicar el reset síncrono antes de llamar a sweep.
# Añade tools al directorio de búsqueda de Python.
from acquire import sweep
datos = sweep(tick, repetitions=1)
```

Cada registro contiene la palabra completa en hexadecimal, con la fila cero en el bit menos significativo, el peso por banco, el número de lecturas altas y las diferencias respecto al nivel de excitación previsto. La función opcional `save` recibe cada registro terminado para poder conservar mediciones anteriores ante una interrupción. Los ensayos digitales usan el netlist extraído por LVS con celdas sin retardo. El método se puede reutilizar con un controlador de placa sustituyendo `tick`.
