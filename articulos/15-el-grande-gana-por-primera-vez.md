---
titulo: El DeepSeek de 260 GB gana por primera vez: 8 de 10 contra 6 en el banco de tareas difíciles
titulo_seo: El DeepSeek de 260 GB gana al de casa: 8/10 contra 6/10
fecha: 2026-12-26
resumen: Diez tareas más duras que los bancos de antes (un módulo Python con dos fallos, SQL, JSON estricto, combinatoria, aritmética modular, una regla encadenada, un registro con filtro, abstenerse, un algoritmo y una fecha). Con el razonamiento apagado, DeepSeek V4.1 Flash 1214 en Basalt (260 GB) acierta 8 y el Qwen4 de casa 6, a cambio de 12,8 veces el tiempo. Con el razonamiento encendido acierta las diez en 5,3 minutos.
tema: medidas
---

**Hasta esta noche el modelo grande no ganaba.** El capítulo 13 lo dejó escrito: un DeepSeek V4.1 Flash 1214 de 748.000 millones a 1–3 bits empataba con el Qwen4-35B-A3B de casa (28 GB) en esta torre. El capítulo 14 añadió que el motor importa tanto como los bits: el mismo paquete, 212 s en llama.cpp contra 45,7 s en Basalt `peer` en frío. Lo que faltaba era un banco donde la diferencia se notara: los de diez casos de los capítulos 12 y 13 no separaban nada.

**El 26 de diciembre, a las 21:40, se forjó el banco complejo**: diez tareas que piden más que una respuesta corta, y un comprobador que se probó antes de usarlo.

**El resultado: Basalt 8/10 en 113,0 s; el Qwen4 de casa 6/10 en 8,8 s.** Es la primera vez que el grande gana en aciertos. Con el razonamiento encendido, Basalt acierta las diez en 315,3 s (5,3 min).

## El banco y su comprobador

Las diez tareas (`~/.imperio/prototipos/deepseek_flash_prueba/banco_complejo.py`):

- `c1_bug_mediana`: devolver corregido un módulo Python de la mediana que trae fallos.
- `c2_sql`: una consulta sobre una base SQLite de dos tablas (máquinas y revisiones).
- `c3_combi`: cuántos enteros de cuatro cifras tienen al menos una cifra repetida.
- `c4_mod`: el resto de dividir 7^2026 entre 100.
- `c5_reglas`: una fábrica con dos reglas encadenadas (lote cada 3 días, 2 % de defectuosas redondeado hacia arriba) y el total de piezas.
- `c6_json`: un JSON estricto sacado de un texto con el pedido, las cajas y los kilos.
- `c7_registro`: sumar con filtro sobre un registro de taller con formato fijo (`código | máquina | tipo | horas | fecha`).
- `c8_abstencion`: la respuesta no está en el texto y hay que decirlo, no inventarla.
- `c9_algoritmo`: escribir `suma_maxima(nums)`, la suma de la sublista contigua de mayor suma.
- `c10_fecha`: qué día de la semana será el 15 de agosto de 2026, sabiendo que el 1 de enero fue jueves.

**El comprobador se probó antes de correrlo** (`banco_complejo.py --auto`): las diez respuestas ideales dan **10/10** y seis respuestas falsas se rechazan. Y se corrigió un fallo del extractor de SQL que le daba un `FAIL` injusto al Qwen4 por las vallas de código: su `SELECT` era **correcto**. El recálculo sobre las respuestas guardadas dio 6/10, no el 5/10 que quedó escrito en su fichero.

## El resultado

Razonar apagado, temperatura 0, tope 2.000 tokens, una detrás de otra (los dos motores no caben a la vez en las tarjetas):

| motor | aciertos | tiempo |
|---|---:|---:|
| **Basalt peer (IQ1_M, 260 GB)** | **8/10** | **113,0 s (1,9 min)** |
| **Qwen4-35B-A3B de casa, `:8100`** | **6/10** | **8,8 s** |

- **Basalt gana en aciertos por primera vez en toda la comparación:** 8 contra 6. Y es **12,8 veces más lento** (113,0 s contra 8,8 s).
- **Los dos fallan los mismos dos**, que por tanto son difíciles de verdad:
  - `c5_reglas`: la respuesta es **2.450**; Basalt dijo 244 y el Qwen4 dijo 2.425.
  - `c7_registro`: la suma es **18**; Basalt dijo 22 y el Qwen4 dijo 33.
- **Lo que el Qwen4 falla y Basalt acierta:** la combinatoria de las cuatro cifras (el Qwen4 dijo 8.073, era 4.464), el 7^2026 módulo 100 (dijo 21, era 49) y el SQL.
- **Lo que el Qwen4 hace mucho más rápido y bien:** `c1_bug_mediana` (3,0 s, y corrige los dos fallos), `c9_algoritmo` (1,2 s), el JSON y la abstención.

## Con el razonamiento encendido: las diez

Corrido en segundo plano con `reasoning_effort: high`, el modo por defecto del modelo:

| motor | aciertos | tiempo |
|---|---:|---:|
| **Basalt peer, razonar `high`** | **10/10** | **315,3 s (5,3 min)** |
| Basalt peer, razonar apagado | 8/10 | 113,0 s |
| Qwen4 de casa, razonar apagado | 6/10 | 8,8 s |

- **Las dos que fallaba sin razonar las acierta al encenderlo:** contestó **2.450** y **18**.
- **Por tarea, con razonamiento:** `c1_bug_mediana` 116,6 s · `c2_sql` 35,3 s · `c3_combi` 18,9 s · `c4_mod` 13,7 s · `c5_reglas` 14,8 s · `c6_json` 20,2 s · `c7_registro` 22,6 s · `c8_abstencion` 15,3 s · `c9_algoritmo` 37,1 s · `c10_fecha` 20,8 s. Salida: 1.686 tokens en total.
- **El precio del 10/10 es 2,8 veces más tiempo** que sin razonar (315,3 s contra 113,0 s) y **35,8 veces más que el Qwen4** (que se queda en 6/10).
- **Un límite que sigue en pie:** el Qwen4 **no puede** razonar; el motor de casa lo lleva apagado por diseño. Esa fila no tiene pareja. Lo que sí se puede decir es que con el razonamiento apagado Basalt ya empataba o ganaba, y con él encendido saca 10/10.

## Lo que cuesta y lo que no está probado

- **No caben juntos:** el Qwen4 ocupa 9.606 y 9.106 MiB de las dos tarjetas, y Basalt 8,8 y 14,4 GiB. La comparativa se hizo una detrás de otra: Basalt descargado, Qwen4 arrancado con `motor_casa.sh arranca`, corrido, Qwen4 parado, Basalt recargado.
- **El banco de diez casos del capítulo 13, con Basalt, salió 8/10** (en 68,5 s y 63,3 s, dos pasadas, los mismos dos fallos: `cuenta_encadenada` y `frase_12_palabras`), mientras el Qwen4 hace 10/10 en 13,5 s. O sea: **el grande no gana en todo**; gana en el banco que pide más.
- **Sin probar:** el banco duro del capítulo 13 con Basalt, el contexto largo, el contexto más grande y el sha256 del paquete de 260 GB.
- **Verificación por otro camino:** los aciertos se recalcularon sobre los `jsonl` crudos con el comprobador vigente (Basalt 8/10 en 113,2 s; Qwen4 6/10 en 9,0 s; Basalt razonando 10/10 en 315,3 s), y `--auto` da las diez ideales bien y rechaza las seis falsas.

## Lo que dicen las cifras

1. **Con un banco que pide más, el grande gana:** 8/10 contra 6/10, a 12,8 veces el tiempo.
2. **El razonamiento es lo que cierra la brecha:** 10/10 en 5,3 minutos, y arregla las dos tareas que fallaba.
3. **La velocidad es otra moneda:** el Qwen4 contesta en 8,8 s lo que a Basalt le cuesta 113 s; y en las tareas que el Qwen4 domina, ese tiempo es real.

## Los datos y los registros

- **El informe entero, con comandos y crudos:** `~/.imperio/informes/BASALT_DEEPSEEK_V41_MEDIDO_2026-12-26.md` (secciones 8 y 9).
- **El banco y su comprobador:** `~/.imperio/prototipos/deepseek_flash_prueba/banco_complejo.py`.
- **Las respuestas guardadas:** `~/.imperio/prototipos/deepseek_flash_prueba/basalt_peer_complejo.jsonl`, `qwen4_casa_complejo.jsonl`, `basalt_peer_razona_complejo.jsonl`.
- **Los registros:** `~/.imperio/logs/basalt_banco_complejo.log`, `qwen4_banco_complejo.log`, `basalt_banco_complejo_razona.log`.
- **El capítulo anterior:** [14-deepseek-v41-flash-1214-en-basalt](14-deepseek-v41-flash-1214-en-basalt.html).
