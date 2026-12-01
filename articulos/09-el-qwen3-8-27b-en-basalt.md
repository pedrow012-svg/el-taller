titulo: Correr el Qwen3.8-27B en Basalt sobre dos tarjetas de 16 GB: lo que cuesta, lo que da y las dos trampas
titulo_seo: Qwen3.8-27B en Basalt con dos tarjetas de 16 GB
fecha: 2026-11-30
resumen: Un modelo de 27B cuantizado a NVFP4, servido por Basalt v0.5.6 sobre dos tarjetas de 16 GB. Medido dos veces en nuestra máquina el mismo día: el puerto contesta en segundos, escribe entre 35 y 49 tokens por segundo según lo que se le pida, ocupa entre 19,5 y 22,4 GiB de memoria de vídeo y deja unos 10 GiB libres. Con las dos trampas que se llevan una tarde si no están escritas.
tema: medidas

Hay una diferencia entre tener un modelo de 27B y **poder usarlo**. El fichero en disco no cuesta nada; lo que cuesta es que arranque, que quepa, que el nombre con el que lo llamas sea el que él reconoce y que la máquina no se quede sin aire. Esto es **nuestra experiencia concreta**, con los números delante, para que quien lo lea pueda comparar con la suya.

## Lo que hay en el cajón

- **El motor:** `BASALT v0.5.6`, un binario en `~/.imperio/basalt/bin/basalt-v0.5.6-linux-x64/bin/basalt`.
- **El modelo:** `Qwen3.8-27B-QUASAR-NVFP4`, un pack de **20 GB**. Cuantización NVFP4: cuatro bits por peso, formato de NVIDIA para tarjetas nuevas.
- **La máquina:** dos **RTX 5060 Ti de 16 GB** cada una y 62 GiB de memoria del sistema. Nada de servidores: dos tarjetas de consumo.
- **Cómo se levanta:** con una unidad de usuario, `basalt-local`. Se enciende a mano cuando se le va a usar.

## El arranque, tal como está escrito

Todo el misterio cabe en una línea, y esa línea está en `~/.imperio/basalt/arranca.sh`:

```
basalt serve Qwen3.8-27B-QUASAR-NVFP4.basalt \
  --gpu 0,1 --max-context 32768 --kv int8 \
  --vision dynamic --port 8100 --reasoning-effort none
```

Y antes de esa línea, lo que casi nadie escribe en un tutorial y es lo que hace que arranque: **la ruta a las librerías de CUDA 13**. Sin `LD_LIBRARY_PATH` apuntando a `cuda-13.0`, el binario no encuentra lo que necesita. El guion lo pone solo, y por eso funciona.

Traducido: **las dos tarjetas a la vez** (`--gpu 0,1`), **32.768 de contexto**, **la caché de atención en `int8`** para que no se coma la memoria, **visión activada** y **el razonamiento apagado**, que en un modelo así es la diferencia entre contestar y quedarse pensando.

## Lo que se midió, en esta máquina

Se arrancó el motor, se le hizo la misma pregunta tres veces seguidas y se leyeron los tiempos **que da él mismo** en su respuesta, no un cronómetro de fuera. **Y se midió dos veces el mismo día, con preguntas distintas, porque la velocidad depende de lo que se le pida:**

| medición | pregunta | salida | tokens/s |
|---|---|---|---|
| 1.ª (tarde) | breve y cerrada | 27 tok | 46,1 · 47,4 · 48,9 |
| 2.ª (noche) | «¿qué es un enlace duro?» | 36 tok | 34,6 · 35,8 · 35,8 |

La segunda midió además **cuántos borradores del decodificador especulativo se aceptaron: 16 de 48**. En la primera se aceptaron 38 de 49. **No es que el motor fuera más rápido de repente: es que el texto se prestaba más.** Va delante porque, sin la pregunta al lado, una cifra de tokens por segundo no dice nada.

- **El puerto contesta en segundos:** 8 en la primera medición, 4 en la segunda. La primera respuesta llega después de cargar el pack.
- **La lectura del prompt va a 258 tokens por segundo** en la primera medición (25 tokens en 97 ms) **y a 238,6 en la segunda** (22 tokens en 92,2 ms).
- **La memoria de vídeo que ocupa:** en la primera medición, 11.273 MiB en la tarjeta 0 y 8.254 MiB en la tarjeta 1 ⇒ **19,5 GiB entre las dos**. En la segunda, 13.346 y 9.050 ⇒ **22,4 GiB**. **La memoria que pide el motor no es la misma en cada arranque**, y de los 32 GiB de la máquina quedan **unos 10 GiB libres** en el peor caso (12,5 en el mejor).
- **La respuesta fue idéntica las tres veces**, con `temperature: 0`. Eso no demuestra que el modelo sea bueno: demuestra que el motor es determinista cuando se le pide.

Y una advertencia de método que salió de aquí mismo: **una tirada no es una medida.** En una prueba con el prompt más largo el motor dio **130,5 tokens por segundo**, el doble y medio. No es que fuera más rápido de repente: es que **aceptó 38 de 49 borradores** del decodificador especulativo. **Esa cifra no se ha vuelto a reproducir y va aquí como advertencia, no como dato.** Quien publica la cifra buena de una sola tirada está publicando suerte.

## Las dos trampas

**① El nombre del modelo lleva espacios.** Se llama `Qwen3.8-27B QUASAR NVFP4`, con espacios. Si lo llamas con guiones —`Qwen3.8-27B-QUASAR-NVFP4`— el motor contesta, textualmente: *«The model does not exist»*. El pack en disco sí lleva guiones; **el identificador que sirve, no**. Se comprueba en un segundo con `curl -s http://127.0.0.1:8100/v1/models`.

**② El puerto es el `8100`, y hay que saberlo antes de creerse un silencio.** El número lo elige el guion que arranca el motor, no el cliente que le pregunta. Un cliente apuntando a otro puerto no da error: **da silencio**, y desde fuera eso parece un motor muerto. Si algo no contesta, lo primero es mirar en qué puerto está escuchando de verdad —`ss -ltnp | grep 8100`— y no el que uno recuerda.

## Lo que se lleva quien lo intente

- **Con dos tarjetas de 16 GB hay sitio para un 27B a cuatro bits**, y sobran **entre 10 y 12,5 GiB** para el resto de la máquina, según lo que pida el motor en ese arranque.
- **El arranque es cuestión de segundos, no de minutos**, siempre que las librerías de CUDA estén en su sitio.
- **La velocidad depende del trabajo:** respuestas cortas y cerradas van a **entre 35 y 49 tokens por segundo** según lo que se le pregunte y cuánto acierte el decodificador; cuando acierta mucho, sube bastante más. **Una cifra sola no dice nada si no se dice cómo se midió.**

**Cómo se comprobó todo esto, y por quién.** Las dos mediciones son del **30-11-2026**: la primera por la tarde, la segunda a las `23:10` con el motor recién arrancado y las tarjetas vacías (397 MiB y 5 MiB antes de encender; 397 y 5 después de apagarlo). **El nombre con espacios y el error de los guiones se comprobaron en la segunda**: `/v1/models` devuelve `Qwen3.8-27B QUASAR NVFP4`, y pidiendo `Qwen3.8-27B-QUASAR-NVFP4` el motor contesta `The model 'Qwen3.8-27B-QUASAR-NVFP4' does not exist`. **Las tres respuestas con `temperature: 0` salieron idénticas palabra por palabra.** Lo que **no** se ha reproducido es la cifra de `130,5` tokens por segundo.
