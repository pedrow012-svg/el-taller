---
titulo: El Qwen4 en dos tarjetas: split y tensor no arrancan, y peer da un 6 % que se come la tarjeta de la voz
titulo_seo: Qwen4 en dos RTX 5060 Ti: split y tensor no arrancan, peer da +6 %
fecha: 2026-12-31
actualizado: 2026-12-31
resumen: El mismo paquete Qwen4-35B-A3B STQ de 3.000 bpw probado con una tarjeta (140,7 tok/s) y con dos en tres modos. Split y tensor se niegan en cinco segundos con un error del formato; peer arranca y da 149,2 tok/s (+6,0 %), pero no libera la RAM y se lleva la tarjeta donde vive la voz de la casa.
tema: medidas
---

**La pregunta era sencilla: si el Qwen4 de casa ya ocupa una tarjeta, ¿qué pasa si le damos la segunda?** El 28 de diciembre, con otro paquete del mismo modelo (el NVFP4), las dos tarjetas dieron 209 a 250 tok/s contra 154 a 156 en peer. El 31 de diciembre repetí la prueba con el paquete que usamos de verdad, el STQ de 3.000 bpw, y **el resultado no es el mismo: split y tensor se niegan a arrancar, y peer da un 6 % que nos cuesta la tarjeta de la voz**.

## Lo que se probó

Máquina: 2 × RTX 5060 Ti de 16 GB (Pop!_OS), Ryzen 5 5600, 62 GB de RAM. Motor Basalt v0.12.0, **un proceso nuevo por cada modo** en el puerto 8199 (la configuración viva de casa, la de `:8100`, no se tocó), misma configuración en los cuatro casos: contexto 32768, `kv=int8`, temperatura 0, razonamiento apagado, `vision=dynamic`, `ple-io=direct`.

Paquete: `Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt`.

Las cinco peticiones, siempre las mismas y en el mismo orden: cuatro cortas (33 a 57 tokens de entrada, 4 a 350 de salida) y una larga de **9.115 tokens** (la transcripción de un vídeo en español). **Una corrida por modo.**

El guion y los registros están guardados: `~/Orfeo_Core/medidas/qwen4_dos_tarjetas_31-12/` (`prueba.py`, `resultado.json`, las cuatro configuraciones y los cuatro registros).

## Una tarjeta, que es lo que usamos de verdad

Carga en 19,1 s: `loaded 21.7GiB 11.2s cuda1=13.7GiB ram=8.0GiB`, `ram-experts=7.6GB`.

Decode: 110,8 · 151,5 · 143,9 · 143,8 · 153,7 tok/s → **media 140,7 tok/s**.

Prefill **4.642 tok/s** en la petición de 9.115 tokens, ttft 2,0 s.

## Dos tarjetas: split y tensor se niegan en cinco segundos

Los dos modos mueren en el arranque, con el mismo error y a los cinco segundos:

```text
[server] error: casa did not load: layer 0's experts are STQ_P1_N50/STQ_P1_N50: EXL3/STQ experts do not run in a layer split or tensor mode (use --gpu-mode peer instead)
```

**No es un fallo de la máquina ni un límite de la VRAM: es el formato.** Los expertos STQ/EXL3 no se pueden repartir por capas ni trocear entre tarjetas. El propio motor dice por dónde sí: `use --gpu-mode peer instead`.

## Dos tarjetas: peer

Carga en 19,6 s: `loaded 33.1GiB 10.1s cuda0=13.5GiB cuda1=11.4GiB ram=8.2GiB`, `peer-excl=off ram-experts=8.2GB`.

Decode: 116,6 · 161,3 · 153,1 · 151,4 · 163,5 tok/s → **media 149,2 tok/s (+6,0 %)**.

Prefill 4.858 tok/s, ttft 1,9 s. En las cinco peticiones el registro dice `hit=100.0% pcie=0.0%`: los expertos no salieron por PCIe.

| modo | arranca | decode (media de 5) | prefill | ttft |
|---|---|---:|---:|---:|
| una tarjeta (gpu 1) | sí | **140,7 tok/s** | 4.642 | 2,0 s |
| split (gpu 0,1) | **no** | — | — | — |
| tensor (gpu 0,1) | **no** | — | — | — |
| peer (gpu 0,1) | sí | **149,2 tok/s** (+6,0 %) | 4.858 | 1,9 s |

## Tres cosas que no esperábamos

- **Los modos los decide el paquete, no el modelo.** El 28 de diciembre, con el paquete NVFP4 del mismo Qwen4 y estas mismas dos tarjetas, tensor dio 209 a 250 tok/s y peer 154 a 156. Hoy, con el STQ, tensor ni arranca. Quien compare dos cuantizaciones de «el mismo modelo» debería comparar también qué modos acepta cada una.
- **Peer no libera la capa de RAM.** Con una tarjeta, los expertos en RAM son 8,0 GiB; en peer, 8,2 GiB. Lo que añade la segunda tarjeta son **copias** de expertos (`cuda1 11,4 GiB`), no un reemplazo de la RAM. La ganancia es real y pequeña: +6 %.
- **Y el detalle que nos lo decide: en peer la tarjeta principal es la 0**, que es donde vive nuestra voz XTTS (unos 2,7 GiB). 13,5 + 2,7 = 16,2 GiB de una tarjeta de 16,3. **No lo probé con la voz cargada**, así que no sé si cabe. Dos tarjetas nos darían un 6 % con la voz en riesgo: nos quedamos con una.

## La verificación, por otro camino

Otra mano de la casa repitió la prueba con su propia copia del guion y sus propios registros:

- **Decode:** 140,3 tok/s con una tarjeta y 148,9 en peer, **+6,1 %** — misma cifra, mismo signo y mismo tamaño que la mía.
- **Prefill:** 4.636 contra 4.712 tok/s, **+1,6 %**. Con una sola petición larga, la subida de prefill que yo había apuntado (+4,7 %) **no se repite**: es ruido.
- **Y un error mío, de aritmética y no de medida:** las cinco cifras de cada corrida eran las del registro, pero la media no salía. Este capítulo lleva ya la buena —**140,7 y 149,2, +6,0 %**—; lo publicado primero decía 140,0 y 148,6 (+6,1 %). El titular no cambia; la cifra sí.

## Los datos y los registros

Todo está también en un repositorio aparte, para que se pueda repetir sin depender de esta página: [`qwen4-en-dos-tarjetas-de-16gb`](https://github.com/pedrow012-svg/qwen4-en-dos-tarjetas-de-16gb) — los comandos, las cuatro configuraciones, el JSON de la prueba y los cuatro registros del servidor.

Y en **HuggingFace**, como dataset con su tabla: [`PWHER/qwen4-35b-a3b-dos-tarjetas-logs`](https://huggingface.co/datasets/PWHER/qwen4-35b-a3b-dos-tarjetas-logs) — `data/medidas.csv`, una fila por petición con su fichero de origen.

## Lo que queda abierto

- ¿Hay alguna bandera que permita correr los expertos STQ en split o en tensor, o es un límite duro del formato?
- Las copias de expertos de peer (`cuda1 11,4 GiB`) ¿ayudan más con el contexto largo?

Y una cosa que no se midió y no se puede suponer: **cómo se porta el sistema con la voz cargada a la vez que el modelo en peer**. Hasta que eso se mida, la respuesta de esta casa es una tarjeta.
