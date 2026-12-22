titulo: Muse Glimmer 1.5 30B en dos tarjetas de 16 GB: el millón de contexto sí cabe, con tres condiciones
titulo_seo: Muse Glimmer 1.5 30B en dos RTX 5060 Ti: 46 tok/s y el millón de contexto
fecha: 2026-12-22
resumen: Corrimos el modelo abierto de Meta (30B, Q4_K) en dos RTX 5060 Ti de 16 GB con llama.cpp. Con el borrador DFlash-2 da 46,6 tokens por segundo a contexto corto y 39,3 a 512K; el millón de tokens carga sólo con la caché global en 4 bits (un PR que aún no está en master), la visión en la CPU y sin borrador: 30.381 MiB de VRAM, y a 940.843 tokens de prompt acierta la aguja a 5,9 tokens por segundo.
tema: medidas

Muse Glimmer 1.5 30B es un modelo abierto de Meta, con visión y un borrador de decodificación especulativa (DFlash-2) en el mismo paquete, y la promesa es la de siempre: correr un modelo grande en una máquina de casa. **La promesa se cumple en dos tarjetas de 16 GB**, pero el millón de contexto que anuncia la ficha no sale de fábrica: sale con tres condiciones, y las tres se midieron.

## Lo que hay en el cajón

- **El modelo:** `Muse-Glimmer-1.5-30B-GGUF`, el paquete INT4 que Meta recomienda para llama.cpp — `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (14,60 GiB), el `mmproj` de visión (1,55 GiB) y el borrador `dflash` (1,75 GiB). Los tres con su sha256 comprobado contra el repositorio.
- **La máquina:** dos RTX 5060 Ti de 16 GB (Blackwell, `sm_120`); `nvidia-smi` declara 16.311 MiB por tarjeta (32.622 MiB, 31,9 GiB) y llama.cpp ve 31.691 MiB de total; 62 GB de RAM, CUDA 13.0.
- **El motor:** llama.cpp `master` del 22-12-2026 (`127699c`), compilado con `sm_120`, más los tres commits del PR abierto **#35154** (tipos de caché KV para las capas SWA) aplicados encima del master; hubo un choque de cinco líneas en `src/llama-context.cpp`. Sin ese PR no hay forma de pedir la caché de 4 bits.

## La velocidad

| prueba | tokens/s |
|---|---:|
| `llama-bench`, prompt de 512 tokens | 1.205 |
| `llama-bench`, generación sin borrador | 23,84 |
| chat con el borrador DFlash-2, contexto corto | 46,6 |
| chat con el borrador, contexto de 512K | 39,3 |
| visión: página escaneada (3.450 tokens de prompt) | 423 de prompt · 66,4 generando |

El borrador aceptó 57 tokens de 480 propuestos en la prueba de contexto corto. **El borrador no es adorno: dobla la decodificación** (`23,84` → `46,6`). En la prueba de visión, el modelo leyó el código impreso y la fecha de una página escaneada: la imagen la procesa la CPU cuando no hay sitio en la tarjeta.

La salida de `llama-bench` guardada en el repositorio es una repetición de las 13:16 sobre el mismo build: `1.206,00 ± 11,30` y `23,82 ± 0,03`, que reproduce las dos sesiones de la mañana (`1.205,46 ± 8,07` y `23,84 ± 0,01`; `1.222,46 ± 7,53` y `24,14 ± 0,02`).

## El millón de contexto, con sus tres condiciones

Con la caché KV en `f16` y la visión en la GPU, **512K no carga**: el `mmproj` no encuentra sitio en la primera tarjeta. Lo que sí funciona, medido:

1. **La caché global en 4 bits** — `-ctk q4_1 -ctv q4_1`, con las capas SWA en `f16` (`--cache-type-k-swa f16 --cache-type-v-swa f16`). Es el PR **#35154**, **que no está en master**.
2. **La visión en la CPU** — `--no-mmproj-offload`.
3. **Sin el borrador** — con él, a 1M, el servidor pide un buffer de cálculo de `5.320` MiB por tarjeta y falla al cargar.

Con las tres: `-c 1048576` carga, **`n_ctx_slot = 1048576`**, y ocupa **`30.381` MiB** de memoria de vídeo (`15.015 + 15.366`, 29,7 GiB), el **95,9 %** de los `31.691` MiB que declara llama.cpp.

### La aguja, en dos tamaños

Texto repetido con una clave escondida en el medio y la pregunta al final:

| tokens de prompt | acierto | prompt (tok/s) | generación (tok/s) |
|---:|---|---:|---:|
| 313.788 | sí | 1.308 (241 s) | 11,6 |
| 940.843 | sí | 704 (1.340 s) | 5,9 |

Lo más largo que se probó son **940.843 tokens**, no el millón exacto. Y a esa profundidad la generación es lenta (5,9 tokens/s) porque ahí va sin el borrador: **la ventana grande se paga en velocidad de salida.**

## Las trampas

**① El borrador y el millón no caben juntos** en 31,7 GiB: a 1M cada tarjeta necesita `5.320` MiB sólo de buffers de cálculo con el borrador puesto. A 512K sí cogieron los dos, y ahí da `39,3` tok/s.

**② El modelo razona antes de contestar.** Con el presupuesto de tokens corto, la respuesta llega en `reasoning_content` y `content` vuelve vacío: parece que falló y no falló. Con `max_tokens` de 600 contestó. Es la misma trampa del artículo 05, con otro modelo.

**③ Dos cuentas del mismo total.** `nvidia-smi` da 16.311 MiB por tarjeta (32.622 MiB, 31,9 GiB); llama.cpp declara 31.691 MiB (30,95 GiB). Las dos son ciertas y no son la misma cifra: conviene decir cuál se usó, o la cuenta no cuadra.

## Cómo se comprobó

- **Dos sesiones de medida independientes en la misma máquina**, una por cada cuerpo: `pp512` 1.205 y 1.222 tok/s, `tg128` 23,84 y 24,14; una aguja distinta de `317.510` tokens acertada a `1.324` tok/s de prompt y `11,8` generando.
- **Lo que se midió en una sola sesión** (la primera): el borrador (`46,6`), la visión, la aguja de `940.843` tokens y el buffer de cálculo de `5.320,72` MiB por tarjeta. La segunda sesión volvió a medir el bench y la aguja de `317.510`.
- **Los ficheros:** `sha256sum` de los tres GGUF igual que el registro de la bajada (`ded20b3b…`, `7b7ccaf0…`, `f60ab6de…`).
- **El motor:** la rama es `127699c` más los tres commits del PR (`a0c02d421`, `4f6244586`, `882f32fcf`), y en `CMakeCache.txt` están `CMAKE_CUDA_ARCHITECTURES=120` y `nvcc /usr/local/cuda/bin/nvcc`.
- **La aguja:** `prompt_n` y `predicted_per_second` leídos de la respuesta del servidor; el acierto, el texto de la respuesta.
- **Los comandos, para rehacerlo:**

```bash
# llama.cpp con CUDA para Blackwell, y el PR #35154 encima de master
git clone --depth 1 https://github.com/ggml-org/llama.cpp
cd llama.cpp
git fetch origin pull/35154/head:pr35154
git checkout -b master_mas_35154 origin/master
git cherry-pick a0c02d421 4f6244586 882f32fcf
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_COMPILER=/usr/local/cuda/bin/nvcc \
  -DCMAKE_CUDA_ARCHITECTURES=120 -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release \
  '-DGGML_CUDA_FA_QUANTS=f16-f16;bf16-bf16;q4_0-q4_0;q8_0-q8_0;q4_1-q4_1'
cmake --build build -j10 --target llama-server llama-cli llama-bench

# el servidor: 1M de contexto, KV global en 4 bits, visión en la CPU, sin borrador
llama-server -m Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
  --mmproj mmproj-Muse-Glimmer-1.5-30B-INT4.gguf --no-mmproj-offload \
  --image-max-tokens 4096 -ngl 999 -fa on -c 1048576 \
  -ctk q4_1 -ctv q4_1 --cache-type-k-swa f16 --cache-type-v-swa f16 \
  --host 127.0.0.1 --port 8080
```

## Los datos y los registros

Todo está también en un repositorio aparte, para que se pueda repetir sin depender de esta página: [`glimmer-1-5-30b-en-dos-tarjetas-de-16gb`](https://github.com/pedrow012-svg/glimmer-1-5-30b-en-dos-tarjetas-de-16gb) — los comandos, la salida de `llama-bench`, el JSON de la charla corta, las claves de las agujas y los registros de los servidores.

Y en **HuggingFace**, como dataset con su tabla: [`PWHER/muse-glimmer-1-5-30b-2x16gb-logs`](https://huggingface.co/datasets/PWHER/muse-glimmer-1-5-30b-2x16gb-logs) — `data/medidas.csv`, una fila por petición con su fichero y su línea de origen.

## Lo que no está probado

- Lo más largo son **940.843 tokens**, no el millón exacto.
- La aguja es una prueba de recuperación; no mide razonamiento ni calidad.
- No se ha comparado este modelo con ningún otro en estas mismas pruebas.
- No se ha probado el camino **NVFP4 nativo** (vLLM / SGLang) ni el motor `muse-inference`.
- El PR **#35154 no está en master** y puede cambiar; lo de arriba es lo que dio el **22-12-2026**.
- Muse Glimmer 1.5 es un modelo de Meta, con su licencia Apache 2.0 y su política de uso. Este escrito sólo mide cómo corre; no tiene relación con Meta.
