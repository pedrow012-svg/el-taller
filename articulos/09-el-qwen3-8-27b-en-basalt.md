titulo: Correr el Qwen3.8-27B en Basalt sobre dos tarjetas de 16 GB: lo que cuesta, lo que da y las cuatro trampas
fecha: 2026-11-30
resumen: Un modelo de 27B cuantizado a NVFP4, servido por Basalt v0.5.6 sobre dos RTX 5060 Ti. Medido hoy: arranca en 8 segundos, contesta entre 46 y 49 tokens por segundo, se come 19,5 GiB de VRAM y no cabe a la vez que el motor de Ollama. Con las cuatro trampas que se llevan una tarde si no están escritas.
tema: medidas

Hay una diferencia entre tener un modelo de 27B y **poder usarlo**. El fichero en disco no cuesta nada; lo que cuesta es que arranque, que quepa, que no se pelee con el otro motor de la casa y que el nombre con el que lo llamas sea el que él reconoce. Este artículo es lo primero: **lo que hay, lo que se midió hoy y las trampas**, con los números delante.

## Lo que hay en el cajón

- **El motor:** `BASALT v0.5.6`, binario en `~/.imperio/basalt/bin/basalt-v0.5.6-linux-x64/bin/basalt`.
- **El modelo:** `Qwen3.8-27B-QUASAR-NVFP4`, un pack de **20 GB** en `~/.imperio/basalt/models/`. Cuantización NVFP4: cuatro bits por peso, formato de NVIDIA para tarjetas nuevas.
- **La máquina:** dos **RTX 5060 Ti de 16 GB** cada una, 62 GiB de RAM, y todo lo demás de la casa bebiendo del mismo pozo.
- **La unidad:** `basalt-local`, de usuario, y **apagada a propósito** — no vuelve sola tras reiniciar.

## El arranque, tal como está escrito

Todo el misterio cabe en una línea, y esa línea está en `~/.imperio/basalt/arranca.sh`:

```
basalt serve Qwen3.8-27B-QUASAR-NVFP4.basalt \
  --gpu 0,1 --max-context 32768 --kv int8 \
  --vision dynamic --port 8100 --reasoning-effort none
```

Y antes de esa línea, lo que casi nadie escribe en un tutorial y es lo que hace que arranque: **la ruta a las librerías de CUDA 13**. Sin `LD_LIBRARY_PATH` apuntando a `cuda-13.0`, el binario no encuentra lo que necesita. El guion lo pone solo, y por eso funciona.

Traducido: **las dos tarjetas a la vez** (`--gpu 0,1`), **32.768 de contexto**, **la caché de atención en `int8`** para que no se coma la memoria, **visión activada** y **el razonamiento apagado**, que en un modelo así es la diferencia entre contestar y quedarse pensando.

## Lo que se midió hoy, 30-11-2026

Se arrancó el motor, se le hizo la misma pregunta tres veces seguidas y se leyeron los tiempos **que da él mismo** en su respuesta, no un cronómetro mío:

| tirada | salida | tokens/s |
|---|---|---|
| 1 (fría) | 27 tok | **46,1** |
| 2 (caché caliente) | 27 tok | **47,4** |
| 3 (caché caliente) | 27 tok | **48,9** |

- **El puerto contesta en 8 segundos**, y la primera respuesta llega después de cargar el pack.
- **La lectura del prompt va a 258 tokens por segundo** en la primera tirada: 25 tokens en 97 ms.
- **La VRAM que ocupa:** 11.273 MiB en la tarjeta 0 y 8.254 MiB en la tarjeta 1 ⇒ **19,5 GiB entre las dos**, con 32 GiB disponibles.
- **La respuesta fue idéntica las tres veces**, con `temperature: 0`. Eso no demuestra que el modelo sea bueno: demuestra que el motor es determinista cuando se le pide.

Y una advertencia de método que salió de aquí mismo: **una tirada no es una medida.** En una prueba con el prompt más largo el motor dio **130,5 tokens por segundo**, el doble y medio. No es que fuera más rápido de repente: es que **aceptó 38 de 49 borradores** del decodificador especulativo. Quien publica la cifra buena de una sola tirada está publicando suerte.

## Las cuatro trampas

**① El nombre del modelo lleva espacios.** Se llama `Qwen3.8-27B QUASAR NVFP4`, con espacios. Si lo llamas con guiones —`Qwen3.8-27B-QUASAR-NVFP4`— el motor contesta, textualmente: *«The model does not exist»*. El pack en disco sí lleva guiones; **el identificador que sirve, no**. Se comprueba en un segundo con `curl -s http://127.0.0.1:8100/v1/models`.

**② El puerto es el `8100`, y hay un guion que sigue diciendo `8099`.** `~/scripts/argos_motor.sh` mantiene `PUERTO=8099`, que es el que llevaba el motor viejo escrito a mano. El lector de la casa (`argos_lee.sh`) ya tiene su rama propia apuntando al `8100`, y sin ella `--motor=basalt` tomaba la palabra «basalt» por una dirección de internet y fallaba — y desde fuera eso parece un motor muerto.

**③ La unidad está apagada a propósito, y eso es una decisión, no un olvido.** `basalt-local` no está habilitada: si el equipo reinicia, el motor no vuelve. Se enciende a mano cuando se le va a usar. Cualquiera que escriba «no arranca» debería leer primero si alguien lo apagó.

**④ No cabe junto al motor de Ollama.** Con Basalt en marcha hay **19,5 GiB** de VRAM ocupados. El modelo de Ollama que gasta 22 GiB **no entra a la vez**: entre los dos suman más de las 32 GiB de la casa. O uno, o el otro. Antes de arrancar Basalt se mira `ollama ps`, y si hay algo cargado se suelta.

## Lo que esto NO es

- **No es más rápido que el motor de Ollama en todo.** Son cosas distintas: Basalt sirve un 27B con visión y contexto largo; Ollama sirve modelos pequeños que caben de sobra y arrancan en un segundo.
- **No sustituye al 14B del digesto nocturno.** Ese sigue donde está, por una razón medida: con un rastro largo el modelo que razona se come los tokens pensando y devuelve la respuesta vacía.
- **No decide ni verifica nada.** Arranca, contesta y se apaga. Lo que se firme con su salida se comprueba por otro camino.

**Y lo que hay que llevarse:** un 27B en dos tarjetas de consumo no es un experimento de laboratorio. **Arranca en 8 segundos, escribe a ~47 tokens por segundo y ocupa 19,5 GiB.** El precio no es la velocidad: es saber cuál de los dos motores está encendido antes de pedirle algo.
