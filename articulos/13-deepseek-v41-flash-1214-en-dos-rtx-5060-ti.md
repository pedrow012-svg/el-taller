titulo: DeepSeek V4.1 Flash 1214 en dos RTX 5060 Ti: 368 GiB que no ganan a un modelo de 28 GB
titulo_seo: DeepSeek V4.1 Flash 1214 en dos RTX 5060 Ti: 368 GiB sin premio
fecha: 2026-12-25
resumen: Un MoE de 748.000 millones de parámetros (16.000 activos) en cuantización extrema: 217, 280 y 368 GiB. Probado contra el modelo de casa en cuatro bancos. Empata en lo grande, tarda entre 50 y 364 veces más, y el razonamiento libre se le va en 25 minutos sin escribir una línea. La palanca era una bandera.
tema: medidas

**DeepSeek V4.1 Flash 1214** es un MoE de 748.000 millones de parámetros con 16.000 activos por token (lo declara su propio GGUF: `general.size_label = 748B-A16B`), 40 capas, 384 expertos y un contexto declarado de 1.048.576 tokens. En cuantización extrema —los paquetes `UD-IQ1_S`, `UD-IQ2_XXS` y `UD-IQ3_XXS` de unsloth— pesa entre 217 y 368 GiB.

Lo corrimos en una torre con **dos RTX 5060 Ti de 16 GB y 62 GB de RAM**, al lado del modelo que ya trabaja aquí (un Qwen4-35B-A3B de 28 GB). La pregunta era si un modelo así merece la pena en una máquina de casa.

**La contestación es que no.** Este es el camino que llevó hasta ella.

## Lo que hay en el cajón

- **La máquina:** dos RTX 5060 Ti de 16 GB (Blackwell, `sm_120`), 62 GB de RAM, un Ryzen 5 5600, NVMe. `nvidia-smi` declara 16.311 MiB por tarjeta.
- **Los pesos:** `unsloth/DeepSeek-V4.1-Flash-1214-GGUF`. `UD-IQ1_S` (217 GiB), `UD-IQ2_XXS` (280 GiB) y `UD-IQ3_XXS` (368 GiB, siete trozos). El de referencia: `Qwen4-35B-A3B-UD-IQ3_XXS`, 28 GB.
- **Los motores:** `llama.cpp` (`-ngl 99 --cpu-moe`: lo denso en las tarjetas, los expertos en RAM y SSD) y **Magnitude**, un CLI que reparte el modelo en tres escalones (GPU, RAM, disco) y va subiendo expertos según los adivina. Y uno más, `colibri`, que se quedó a medias.

## La primera tarea: 16 segundos contra 18 minutos

La tarea es de casa: cinco casos de un trabajo real (normalizar un TSV, redondear, comparar fechas, formato). Mismo prompt para los dos.

| motor y modelo | tiempo | salida | tok/s | código | aciertos |
|---|---:|---:|---:|---:|---:|
| Qwen4 de casa, razonamiento apagado | **15,9 s** | 1.180 tok | 74 | 4.127 car. | **4/5** |
| DeepSeek IQ1_S con Magnitude, razonamiento libre | **18 min 2 s** | 4.000 tok (tope) | 3,80 | **0** | no entregó (`finish=length`) |

El único fallo del Qwen4 fue suyo y es real: comparaba con `manana` sin ñ contra un dato que dice `mañana`. **El de DeepSeek no escribió una línea: los 4.000 tokens son todos razonamiento.**

Se le dio más presupuesto: **12.000 tokens, 31 min 31 s, 0 líneas.** El razonamiento entero (45.333 caracteres) acaba en un lazo literal que repite 76 veces la misma frase. A temperatura 0,6 ya no hace lazo, pero se gasta el tope igual.

**Y entonces se probó la bandera.** Con `--reasoning-budget 0` en llama.cpp, el mismo modelo a 1 bit escribe y **acierta 5/5 en 3 min 32 s**. Con `--reasoning-budget 1000`, **5/5 en 6 min 15 s** (1.443 tokens, 4,65 tok/s).

**El más listo, aquí, fue DeepSeek: 5/5 contra 4/5. El más rápido, el Qwen4: 15,9 s contra 3 min 32 s.** Y el culpable no era el motor: con razonamiento libre, Magnitude y llama.cpp hacen exactamente lo mismo.

## El bucle no estaba en los pesos

La sospecha era que a 1 bit el modelo quedaba tocado. Se probó con tres cuantizaciones (misma tarea, `llama.cpp -ngl 99 --cpu-moe -c 8192`, temp 0,6):

| cuantización | en disco | razonar libre | razonar 0 | razonar 1.000 |
|---|---:|---|---|---|
| UD-IQ1_S | 217 GiB | 2.000 tok · 7 min 42 s · 0 código | **5/5** · 3 min 32 s | **5/5** · 6 min 15 s |
| UD-IQ2_XXS | 280 GiB | 3.000 tok · 16 min 42 s · 0 código | — | — |
| UD-IQ3_XXS | 368 GiB | 3.000 tok · **25 min 45 s** · 0 código (153/153 frases distintas) | **5/5** · 5 min 46 s | **5/5** · 14 min 15 s |

**La cuantización no es la causa.** Con las tres, el razonamiento libre se gasta el tope entero y no escribe. Es el modo razonamiento del modelo sin freno. **Y más bits no compran calidad en esta tarea:** la de 1 bit acierta lo mismo y es la más rápida.

## El banco de diez casos

Un banco de diez casos, el mismo para todos, con el razonamiento apagado:

| modelo | aciertos | tiempo | tok/s |
|---|---:|---:|---:|
| Qwen4-35B-A3B | **10/10** | **13,5 s** | — |
| DeepSeek IQ2_XXS | 10/10 | 648,4 s | — |
| DeepSeek IQ3_XXS | 10/10 | 1.140,2 s | 1,4 |

Mismos aciertos, **ochenta y cinco veces más tiempo**.

## El banco duro: donde tenían que ganar

Tres tareas que cuesta acertar de verdad, con el razonamiento apagado en los dos (al IQ3 se le pone `--reasoning-budget 0`; el Qwen4 lo lleva por diseño), temperatura 0, tope 1.500 tokens:

| tarea | respuesta exacta | Qwen4-35B de casa | IQ3_XXS de 368 GiB |
|---|---|---:|---:|
| A · `es_primo(n)` exacto para 0 ≤ n ≤ 2^64−1 (16 casos) | 16 casos | **16/16 · 3,7 s** | **16/16 · 199,4 s** |
| B · enteros 1000–9999 divisibles por 3 con dos dígitos iguales | 1452 | **1800 ✗** (0,3 s) | **3024 ✗** (42,0 s) |
| C · puzle lógico de 5 casas y 15 pistas, solución única | Caro | **Eli ✗** (0,4 s) | **Eli ✗** (112,1 s) |

**Empate.** El de 368 GiB no gana ni un caso: acierta lo mismo y falla lo mismo (hasta con la misma respuesta equivocada en el puzle). Y donde empata, tarda unas 50 veces más.

## El contexto largo

El único terreno donde un modelo grande podría tener ventaja es una entrada larga. Se generó un texto de 350 registros del taller (16.849 caracteres) y tres preguntas exactas: una suma (170), una trampa (ninguna línea cumple lo pedido: «NO EXISTE») y un máximo (EC210).

| modelo | tokens del prompt | tiempo | prefill tok/s | generación tok/s | respuestas | aciertos |
|---|---:|---:|---:|---:|---|---|
| Qwen4 `:8100`, ctx 16.384 | 10.996 | **4,1 s** | 2.918,8 | 72,6 | 178 · NO EXISTE · EC210 | **2/3** |
| IQ3_XXS `:8101`, ctx 16.384 | 8.382 | **24 min 54 s** | 5,66 | 1,44 | 118 · NO EXISTE · EC210 | **2/3** |

Los dos fallan la suma (178 y 118 contra 170) y los dos aciertan la trampa y el máximo. **Empate otra vez**, y **364 veces más lento**. Nota: el mismo texto son 10.996 tokens con el tokenizador de Qwen4 y 8.382 con el de DeepSeek.

## El banco duro con razonamiento capado a 1.000

El mismo banco duro de arriba, ahora con `--reasoning-budget 1000` en los dos (el motor de casa lo lleva con 0 por diseño; para esta prueba se arrancó el Qwen4 a mano con la misma bandera), temperatura 0, tope 3.000:

| tarea | respuesta exacta | Qwen4 con tope 1.000 | IQ3_XXS con tope 1.000 |
|---|---|---:|---:|
| A · `es_primo` (16 casos) | 16 | **16/16 · 6,3 s** | **16/16 · 322,2 s** |
| B · conteo | 1452 | **3000 ✗** · 13,0 s | **1728 ✗** · 495,4 s |
| C · puzle | Caro | **Pepe ✗** · 13,3 s | **Eli ✗** · 440,4 s |

**Tampoco cambia nada:** A igual (16/16), B y C siguen mal en los dos, con respuestas distintas esta vez. Y cuesta más: el IQ3 pasa de 199,4 s a 322,2 s en A y de 42 s a 495,4 s en B (doce veces más).

## El motor que iba a cambiarlo: colibri

`colibri` (JustVugg/colibri v2.1.0) es un motor en C que no carga los expertos: los va transmitiendo del disco. Se compiló con CUDA y Vulkan, importó el IQ3 sin queja (`deepseek41, 40 layers, mode link`), y contestó a un prompt corto.

En el banco duro **se cae**: HTTP 500, `colibri engine exited unexpectedly`, con el fallo en `tier deepseek_v41 stream: a step of 100 rows`. No se arregló. Se desinstaló.

## Lo que cuesta

- **Disco:** 368 GiB el IQ3_XXS, 280 el IQ2_XXS (borrado el 24-12), 217 el IQ1_S (en un NAS, no en el disco de trabajo).
- **Memoria:** con el modelo cargado en Magnitude, 35 de 62 GB de RAM y la GPU 0 a 15,2 de 16,3 GB.
- **Velocidad:** 1,4–6 tok/s generando según el motor y la carga; prefill 2,7–5,7 tok/s en llama.cpp, 12 tok/s en Magnitude.
- **Tiempo por respuesta:** leer un prompt de 11.000 tokens cuesta **25 minutos** en el IQ3 y 4 segundos en el Qwen4.

## Lo que dicen las cifras

Cinco pruebas, y el resultado es el mismo: en la tarea original DeepSeek acierta un caso más (5/5 contra 4/5) a cambio de trece veces el tiempo; en el banco de 10 casos empata; en el banco duro empata; en el contexto largo empata; y con el razonamiento capado a 1.000 vuelve a empatar. **En ninguno de los bancos largos el modelo de 368 GiB hace algo que el de 28 GB no haga.**

Lo que sí tiene es una lección que se puede repetir: **el razonamiento libre de este modelo no es «pensar más», es no terminar**. Y la palanca existe y es una bandera (`--reasoning-budget N`).

## Lo que no está probado

- Tareas de generación muy larga (> 4.000 tokens de salida) — no se midió ninguna.
- El contexto de 1.048.576 tokens que declara el modelo: lo más largo que se probó son 11.000 tokens.
- Otros motores (vLLM, SGLang) y el borrador DSpark de Magnitude en estas pruebas.

## Los datos y los registros

Todo está en **HuggingFace**, como dataset con su tabla: [`PWHER/deepseek-v41-flash-1214-2x16gb-logs`](https://huggingface.co/datasets/PWHER/deepseek-v41-flash-1214-2x16gb-logs).

- **La tabla:** `data/medidas.csv`, 27 filas — una por prueba, con los tokens, los tok/s, el tiempo, el final y los aciertos; cada fila dice su fichero de origen y los campos exactos de donde sale.
- **Los crudos:** un JSON por prueba, con la salida entera del modelo (las carpetas `duro/` y `largo/` del banco), los prompts y los dos correctores.
- **Los registros:** uno por servidor levantado, los de Magnitude y los de borrado con el tamaño de cada trozo.
- **Los metadatos del GGUF:** la cabecera de los tres paquetes, leída del repositorio sin bajar los pesos.
- **Los comandos:** en `comandos.md`, con la configuración medida de cada servidor.
