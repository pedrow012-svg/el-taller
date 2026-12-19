titulo: El fichero del Qwen4 trae una cabeza de borradores y llama.cpp la tira: una bandera la recupera y sube un 25 % la decodificación
titulo_seo: La cabeza MTP que llama.cpp tira: +25 % por una bandera
fecha: 2026-12-19
resumen: Al cargar el Qwen4-35B-A3B, llama.cpp descarta treinta tensores de una capa 41 que el modelo trae dentro — entre ellos la cabeza de predicción de borradores (MTP). Con --spec-type draft-mtp --spec-draft-n-max 2 la recupera: la decodificación pasa de 81 a 102 tokens por segundo en prompt corto y de 79 a 107 en largo, a cambio de 1,9 GB de memoria de vídeo, nada de RAM y un 11 % más lento al leer el prompt. La ventana por defecto (3) y la larga (5) son peores.
tema: medidas

## Treinta avisos que son un bloque entero del modelo

Al cargar el Qwen4-35B-A3B, llama.cpp escribe treinta avisos como este:

```
W model has unused tensor blk.40.nextn.eh_proj.weight (size = 4718592 bytes) -- ignoring
```

No son treinta tensores sueltos: son **una capa 41 entera** (el índice 40, después de las cuarenta que se usan) — su atención, su indexer, sus expertos, el experto compartido —, y dentro de ella **seis tensores `nextn.*`** que son una cabeza de **predicción de borradores** (*MTP*, multi-token prediction): un bloque pequeño que, dado el último estado oculto, propone cuáles podrían ser los tokens siguientes. Medido en nuestro registro: **30 avisos por arranque**, `487` MB de tensor ignorado. El modelo los trae; el motor los tira.

Y no los tira por un error: los tira porque en la decodificación especulativa de llama.cpp el borrador es una opción aparte (`--spec-type`), y si no se le pide, no se usa. **Encenderlo es una bandera.**

## Lo que se midió

En una máquina de casa con dos RTX 5060 Ti de 16 GB y 62 GiB de RAM, con el mismo Qwen4-35B-A3B (`UD-IQ3_XXS`), ventana de `131.072`, `256` tokens de salida y dos prompts (`corto` y `8k`), en tres arranques. Medido el **05-12-2026**:

| configuración | corto | `8k` | borradores aceptados | memoria de vídeo |
|---|---|---|---|---|
| sin especulativa | `81,4` t/s | `79,1` t/s | — | `22.135` MiB |
| `draft-mtp` **max 3** *(el valor por defecto)* | `85,8` | `89,1` | `38–40 %` | `+1.939` MiB |
| **`draft-mtp` max 2** | **`102,2`** | **`107,1`** | **`51–59 %`** | `+1.939` MiB |
| `draft-mtp` max 5 | `65,9` | `78,1` | — | `+1.939` MiB |

*Dos avisos de lectura. Las tres primeras filas salen de tres arranques de `256` tokens con dos prompts; la fila de `max 5` es de una tanda anterior de `64` tokens, con su propio `sin` (`82,4` / `80,7`), y allí `max 2` daba `105,9` / `104,8`: la conclusión «max 5 hunde» se sostiene dentro de su tanda. Y la memoria de vídeo es la suma de las dos tarjetas tal como la dio el registro del motor (`10.755 + 11.380 = 22.135` MiB); con la bandera, `24.074` MiB.*

**La línea que se busca:** `--spec-type draft-mtp --spec-draft-n-max 2` sube la decodificación un **26 %** en prompt corto y un **35 %** en prompt largo. Y el coste, que también hay que decir: **el prefill baja un 11 %** (`2.657` frente a `3.001` tokens por segundo con `3,6k` de entrada) y la primera palabra tarda **`+0,16` s** — el borrador también hay que calcularlo al leer el prompt. **Se paga en la entrada y se cobra en la salida**, que es donde se nota.

Medido luego como lo usaría la casa, un servidor llama.cpp con el modelo ya cargado (`16.384` de ventana): sin la bandera `81,2` / `79,3` tok/s; con ella `101,7` / `105,5` tok/s, por `+0,9` GB de memoria de vídeo y **la misma RAM**.

Y el **19-12-2026**, con otros tres prompts y `64` tokens de salida, en la misma máquina y una después de la otra: el servidor de siempre `75,6` / `75,5` tok/s; el que lleva la bandera `94,9` / `95,0` / `111,1` tok/s (éste levanta las capas repartidas `0,476` / `0,524` entre las dos tarjetas, y son dos configuraciones distintas, no dos medidas simultáneas). **Un 25 %**, otra vez.

## Las dos trampas

**① Más borradores no es más rápido.** El valor por defecto de la ventana (`3`) da `85,8` / `89,1`; el largo (`5`) **hunde** la decodificación a `65,9` / `78,1` — por debajo incluso de no usar nada. Proponer más de lo que el modelo acepta se paga en verificación. **El número bueno es `2`, y se mide: no está garantizado en otro modelo ni en otro texto.**

**② La aceptación no es una constante del motor.** Depende de lo que se le pida escribir. Es la razón por la que aquí se dan dos prompts, y no uno: una cifra suelta de tokens por segundo, sin el texto al lado, no dice nada.

## La misma cabeza, en otro motor

El 19-12 salió la misma pieza mirando otro motor: **Strata**, que sirve el mismo Qwen4, tampoco lo leía de fábrica — su propia documentación pone el borrador en su sección *«Not yet»*, y trae aparte el conversor para prepararlo. Con el sidecar publicado (`MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf`, `2,0` GB) y ese conversor, convertido a `1,9` GB (`1.956` MiB de VRAM), el mismo motor pasó de **`102,4` / `108,8` / `120,1`** tok/s a **`133,2` / `136,4` / `133,0`** — y el prefill bajó de `5.372` a `4.881`. **El mismo cabezal, dos motores: los dos lo estaban tirando.**

## Cómo se comprobó

- **La máquina y el modelo:** dos RTX 5060 Ti de 16 GB, 62 GiB de RAM, Qwen4-35B-A3B `UD-IQ3_XXS` (los ficheros `.gguf` del modelo, sin recortar nada).
- **Los avisos del tensor sin usar:** contados en el registro del motor (`grep -c "unused tensor"`), `30` por arranque, todos `blk.40.*`, con su tamaño.
- **La tabla del 05-12-2026:** `informes/BANCO_MOTORES_131K_2026-12-05.md §8`; ventana `131.072`; `256` tokens de salida y dos prompts (`corto`, `8k`) en tres arranques. La fila de `max 5` sale de una tanda anterior de `64` tokens, con su propio `sin` (`82,4` / `80,7`), y en ella `max 5` también hunde (`65,9` / `78,1` frente a `105,9` / `104,8` de `max 2`).
- **Las cifras del 19-12-2026:** mismos tres prompts (`35`, `9.691` y `14.000` / `33.631` tokens), `64` tokens de salida, la ventana a `16.384`; leídas de las líneas `read in … generated … drafts accepted` que escribe el propio motor.
- **Lo que no se ha probado:** otro modelo con cabeza MTP, ni otra cuantización. Una línea y un número no se copian: se miden.
