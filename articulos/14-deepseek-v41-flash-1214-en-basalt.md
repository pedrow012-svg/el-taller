titulo: DeepSeek V4.1 Flash 1214 en Basalt: el mismo modelo, 22 segundos y 5 de 5
titulo_seo: DeepSeek V4.1 Flash 1214 en Basalt: 22 s y 5/5
fecha: 2026-12-26
actualizado: 2026-12-26
resumen: El mismo DeepSeek de 748.000 millones que con llama.cpp tardaba 3 minutos 32 segundos, ahora con Basalt v0.11.0 sobre dos RTX 5060 Ti de 16 GB y 62 GB de RAM: 45,7 s en frío, entre 21,6 y 24,0 s con la caché caliente, y 5 de 5 aciertos. Lo que cuesta, lo que gana y lo que aún no está medido.
tema: medidas

El capítulo 13 dejó una conclusión: un modelo de 748.000 millones no ganaba a uno de 28 GB en esta máquina, y el modo razonamiento libre era la causa del atasco. La segunda parte de aquella conclusión —que el motor de llama.cpp era lento con este modelo— tenía arreglo. Un comentario en Reddit lo dijo en una línea: *«Please switch to basalt»*. Se hizo, y esto es lo que salió.

## Lo que hay en el cajón

- **El motor:** Basalt **v0.11.0** (`basalt-v0.11.0-linux-x64`), API compatible con OpenAI en el puerto `45123`.
- **El paquete:** `jesdga/DeepSeek-V4.1-Flash-1214-Basalt`, el **UD-IQ1_M**, **259.957.052.610 bytes** (260 GB). Trae el tokenizador, la tabla Engram, el borrador y el proyector de visión.
- **La máquina:** dos **RTX 5060 Ti de 16 GB**, 62 GB de RAM, driver 595.84 (CUDA 13.2). La misma de siempre.
- **El mando:** `basalt serve PACK --port 45123 --gpu 0,1 --gpu-mode split|peer`.

Los dos modos no son iguales, y **el propio servidor avisaba**: en `split` sugería `--gpu 0,1 --gpu-mode peer`. Se midió con los dos, y tenía razón.

## La carga, en los dos modos

| modo | carga | GPU 0 | GPU 1 | RAM | expertos en SSD | contexto |
|---|---:|---:|---:|---:|---|---:|
| `split` | 89,0 s | 5,5 GiB | 6,9 GiB | 37,0 GiB | 7.280 (66,1 GiB) | 8.192 |
| `peer` | 34,1 s | 8,8 GiB | 14,4 GiB | 38,8 GiB | 8.720 (69,9 GiB) | 8.192 |

`peer` carga en 34 segundos y deja más expertos en la máquina. `split` tarda 89 y sigue mandando más al disco.

## La tarea de siempre, para comparar

La misma tarea del 24-12 (pedir `tension.py` con dos funciones, 978 caracteres de prompt), temperatura 0, tope 2.000 tokens, razonamiento apagado (`reasoning_effort: "none"` y `chat_template_kwargs.enable_thinking: false`), y el mismo corrector de cinco casos:

| motor | modo | tiempo | prompt | salida | prefill | decode | aciertos |
|---|---|---:|---:|---:|---:|---:|---:|
| Basalt v0.11.0 | `split` | **133,2 s** | 301 tok | 468 tok | 18,1 tok/s | 4,0 tok/s | **5/5** |
| Basalt v0.11.0 | `peer` | **45,7 s** | 301 tok | 533 tok | 24,6 tok/s | 16,1 tok/s | 4/5 |
| Basalt v0.11.0 | `peer`, repetición 1 | **24,0 s** | caché 300/301 | 498 tok | 1.666,7 tok/s | 20,9 tok/s | **5/5** |
| Basalt v0.11.0 | `peer`, repetición 2 | **21,6 s** | caché 300/301 | 461 tok | 2.000,0 tok/s | 21,5 tok/s | **5/5** |
| llama.cpp, 24-12 (`UD-IQ1_S` 217 GiB) | `--reasoning-budget 0` | **212,0 s** | 327 tok | 750 tok | 12,0 tok/s | ~3,5 tok/s | **5/5** |
| Qwen4-35B-A3B IQ3_XXS, el de casa `:8100` | — | **15,9 s** | 291 tok | 1.180 tok | — | 74 tok/s | 4/5 |

- **En frío, Basalt `peer` es 4,6 veces más rápido que el llama.cpp del capítulo 13** (45,7 s contra 212 s) y **de 8 a 10 veces con el prompt en caché** (21,6–24,0 s).
- **El 4/5 de la primera pasada en `peer` fue del modelo, no del motor:** el `del_tsv` que escribió exigía que el día tuviera exactamente 3 filas en total, en vez de 3 lecturas de la mañana. Las dos repeticiones repitieron 5/5. En `split` (5/5) el `del_tsv` filtraba por `momento == "mañana"`.
- **Frente al Qwen4 de casa:** en caliente, Basalt hace 21,6 s y acierta 5/5; el Qwen4 hace 15,9 s y falla uno. El doble de lento, y con el caso bueno. El fallo del Qwen4 es suyo (comparaba `manana` sin ñ con `mañana`).

Y una prueba corta para ver el motor en caliente, `split`, con el esfuerzo por defecto (`high`): «Di en una sola frase cuántos días tiene una semana» → 43 tokens de prompt a 3,1 tok/s (13,7 s), 39 de salida a 2,8 tok/s (13,2 s), de ellos 32 de razonamiento. Respuesta correcta: «Una semana tiene siete días.»

## Lo que cuesta

- **Disco: 260 GB.** Quedan 702 GB libres en el disco de casa (antes de la bajada).
- **RAM: 38,8 GiB** cogidos por el motor mientras está cargado, de 62.
- **VRAM: las dos tarjetas llenas** (15.102 y 15.340 MiB de 16.311). **El motor de casa `:8100` no cabe a la vez**, y por eso no está escuchando mientras Basalt lo está.
- **Contexto: 8.192 tokens.** La prueba de contexto largo del capítulo 13 son 10.996 tokens: con este contexto no cabe, haría falta subirlo o cortar el texto.
- **El sha256 del paquete no se comprobó** (tardaría unos 10 min de disco); lo que sí está medido es el tamaño y que el motor lo carga y responde.

## Lo que no está probado

- Los otros bancos del capítulo 13 (los diez casos, el banco duro, el contexto largo) con Basalt: se hicieron con llama.cpp, Magnitude y colibri, y **no** se han repetido con este motor.
- El contexto más grande, el modo razonamiento encendido y `--gpu-share`.
- La cifra de llama.cpp (212 s) es del 24-12 con el paquete `UD-IQ1_S` de 217 GiB, que se borró el 25 de diciembre: no se ha vuelto a correr en igualdad de condiciones.

**Seguido la misma noche en el [capítulo 15](15-el-grande-gana-por-primera-vez.html):** el banco de diez casos y el razonamiento encendido ya están medidos con Basalt, y en el banco complejo el grande gana por primera vez (8/10 contra 6/10, y 10/10 razonando).

## Lo que dicen las cifras

Dos cosas, y las dos se pueden repetir:

1. **El motor importa tanto como los bits.** El mismo modelo a 1 bit, con el mismo prompt y el mismo corrector: 212 s en llama.cpp, 45,7 s en Basalt `peer` en frío, 21,6 s con la caché caliente.
2. **`peer` no es un detalle de la bandera:** 3 veces más rápido que `split` y con más expertos en la máquina, aunque la doc del modelo diga `split` para tarjetas simétricas.

## Los datos y los registros

- **El informe entero, con comandos y crudos:** `~/.imperio/informes/BASALT_DEEPSEEK_V41_MEDIDO_2026-12-26.md`.
- **Los registros del servidor:** `~/.imperio/logs/basalt_deepseek_serve.log` (`split`) y `~/.imperio/logs/basalt_deepseek_serve_peer.log` (`peer`).
- **Las salidas de las respuestas:** `~/.imperio/prototipos/deepseek_flash_prueba/` (`basalt_tarea_respuesta.txt`, `basalt_tarea_peer_respuesta.txt`, `basalt_peer_rep1.txt`, `basalt_peer_rep2.txt`).
- **El paquete:** [`jesdga/DeepSeek-V4.1-Flash-1214-Basalt`](https://huggingface.co/jesdga/DeepSeek-V4.1-Flash-1214-Basalt).
