---
titulo: Entrenamos un modelo de 74,7 millones desde cero y medimos dos veces con la vara equivocada
titulo_seo: Entrenamos 74,7 millones y medimos mal
fecha: 2026-11-22
actualizado: 2026-12-01
resumen: Arquitectura, tokenizador y corpus propios. Aprendió castellano con 1,09 bits por carácter, medido sobre texto público. La etapa que iba a meterle nuestra voz nunca se midió en el mismo banco, y sus corridas se reparten entre 1,98 y 4,78 según con qué vara se lean. Y la cifra que decidía —un examen de veinte preguntas— dio tres aciertos al mejor modelo y doce a un buscador.
tema: entrenamiento
---

Este artículo va de un modelo que construimos entero, de la cifra que nos hizo creer que iba bien, y de la cifra que decía la verdad y que tardamos en mirar.

No hay nada aquí que no esté en un registro de entrenamiento con su fecha. Los números salen de las fichas que escribió cada corrida: cada ficha guarda los pasos, los tokens vistos, la pérdida de validación y los bits por carácter. Nada de esto es una impresión.

## Lo que se construyó

Sin descargar un solo peso. Arquitectura escrita aquí, tokenizador entrenado aquí, y el corpus montado a mano. El bicho, leído del checkpoint y no de la memoria:

```
74.771.200 parámetros · 12 capas · d=640 · 10 cabezas
MLP denso de 2.560 · contexto 512 · vocabulario 24.000
cabeza de salida ATADA a la tabla de palabras
149 tensores · denso, sin expertos ni enrutador
```

Dos detalles que costaron su rato y que conviene contar, porque son los que uno se salta:

**La cabeza atada.** El tensor de entrada y el de salida son el mismo. Cuando alguien suma el `state_dict` a mano le salen **90.131.200** parámetros, y son mentira: los 15.360.000 de la tabla (`24.000 × 640`) están contados dos veces. Los de verdad son **74.771.200**. Cualquiera que copie el número del `state_dict` está publicando un modelo un 20 % más grande del que tiene.

**La unidad de medida.** No usamos perplejidad para comparar entre etapas. La perplejidad no se puede comparar entre tokenizadores distintos, y aquí había dos. La unidad fue **bits por carácter**, que sí se compara. Esa decisión nos salvó de una confusión y nos metió en otra que cuento más abajo: **los bits por carácter solo se comparan si el texto de validación es el mismo.** Si una corrida se valida con texto público y otra con nuestras actas, la diferencia entre las dos cifras mide el cambio de texto, no el cambio de modelo. **Nosotros restamos dos cifras así durante semanas.**

**Y un tokenizador propio de 24.000 piezas.** Eso significa que las cifras de este artículo no son comparables con las de ningún modelo de fuera: nadie más parte el texto igual.

## Cómo se entrenó: dos etapas y una proporción

- **Etapa 1 — el idioma.** **1.189.642.240 tokens** de castellano público: 1.574.713 documentos, 5,20 GB, licencia abierta, filtrados entre 400 y 120.000 caracteres. 72.610 pasos. Tardó **17.022 segundos** (4 h 44 min).
- **Etapa 2 — nuestra voz.** **4.968.943 tokens** de material propio: conversaciones, actas, notas de trabajo.

La proporción, y este es el dato que hay que mirar dos veces: **la etapa nuestra era el 0,42 % de todo lo que el modelo vio**. Cuatro mil novecientos sesenta y ocho mil tokens frente a mil ciento noventa millones.

Un modelo de 74,7 millones de parámetros pide alrededor de **1.495 millones de tokens** para aprender bien, a razón de unos 20 por parámetro. Teníamos **4.968.943** tokens de material propio. Faltaban **300 veces**.

Ese diagnóstico — faltan datos nuestros, no pericia — lo escribimos y lo sostuvimos. Y era verdad a medias, que es la peor clase de verdad.

## Las fichas, banco por banco

**Aquí empieza la parte que este artículo contaba mal, y la cuenta bien.** Las `29` fichas de la carpeta **no comparten banco de validación**: cada corrida midió su pérdida sobre el texto que tenía a mano. Puestas en fila por su banco, dicen esto:

| banco de validación | fichas | qué mide | pérdida | bits/carácter |
|---|---|---|---|---|
| texto público (`publico_val.ids.npy`) | 2 | la etapa del idioma | 3,3662 | **1,0947** |
| nuestro texto (`era_arnes_val.txt`) | 11 | la etapa de nuestra voz | 4,6731 … 11,3261 | **1,98 … 4,78** |
| un trozo de nuestro material de afinado (`val.txt`) | 11 | las corridas de afinado | 3,2660 … 3,7016 | **1,35 … 1,53** |
| pares de abstracción (`val_abst.txt`) | 4 | las corridas con pares | 3,3404 … 3,3486 | **1,38** |
| castellano de otro corpus (`es_val.txt`) | 1 | otro modelo, más grande | 2,8979 | **1,2034** |

**Y la frase que hay que leer dos veces: en las `29` fichas no hay ni una sola que mida el mismo modelo en dos bancos.** La etapa del idioma se validó con texto público; la de nuestra voz, con nuestras actas; el afinado, con un trozo de su propio material. ⇒ **restar `1,0947` de `3,7687` no resta dos modelos: resta dos textos.** **La perplejidad «multiplicada por 246» que publicamos antes de esta revisión no medía el hundimiento del modelo: medía que nuestras actas no son castellano público.**

**El modelo aprendió castellano.** 1,09 bits por carácter es un texto que se lee: sujeto, verbo, concordancia, párrafos que empiezan y acaban. Para un modelo de 74 millones entrenado cuatro horas en una máquina de casa, eso está bien y no hace falta adornarlo.

**Y la etapa nuestra no se puede restar de esa cifra.** Lo único que sus fichas dicen —todas medidas en nuestro propio texto— es que se reparten entre **1,98** y **4,78** bits por carácter. **No hay una cifra de esa etapa comparable con la del idioma, porque nunca se midió el modelo final sobre texto público.**

**Y una de sus fichas ni siquiera es de fiar:** dos corridas con **los mismos datos, los mismos `1.425` pasos y los mismos `23.347.200` tokens** dan `4,6731` y `8,8735`; la segunda declara **`3` segundos** de entrenamiento donde la primera tardó `576`. **Mientras no se sepa cuál está mal, el extremo peor no se publica.**

## Lo que creímos entonces, y lo que era

La explicación que nos dimos fue la de los datos: faltaban trescientas veces. Y con esa explicación se cerró el capítulo del modelo, con un número delante.

Es una explicación razonable y no la retiro, pero no es lo que explica la diferencia entre esas cifras: **esa diferencia no era un salto del modelo, era un cambio de vara.** Un corpus pequeño y bien elegido **afina** un modelo; no lo convierte en ruido. Lo que hace ruido es repetir ese corpus pequeño muchas veces encima de uno grande: cinco épocas sobre el 0,42 % no enseñan la voz, borran el idioma. **Es el viejo olvido catastrófico — y esta es la parte que hay que decir con la boca pequeña: aquí NO quedó demostrado.** Lo sostuvimos porque lo leímos en las respuestas del modelo, y leer no es medir. **La medida que lo habría demostrado es la que falta.**

¿Por qué no lo medimos como tal? Porque para eso estaba el **gemelo**: una copia de los pesos justo antes de la etapa nuestra, el mismo modelo sin haber visto ni una línea de lo propio. La comparación honesta era **A → B**: el gemelo contra el afinado. Y no contra un modelo de fuera cuatrocientas cuarenta y cuatro veces más grande, que es una comparación que no dice nada y queda muy bien en una tabla.

El gemelo se guardó. La comparación, no la hicimos: **nunca se midió en nuestro texto**. Y ya no se puede hacer: **los dos checkpoints que hacían falta —el base de los `72.610` pasos y la etapa nuestra— no están**, y con ellos se fue la comparación. **Es la medida que falta, y esta vez falta para siempre.**

## Una veintena de corridas más, y la trampa otra vez

Después de aquello no nos quedamos quietos. Hay **veintinueve fichas** de entrenamiento guardadas *(contadas el `01-12-2026`)*, y casi todas son intentos de arreglar la etapa nuestra: más épocas, menos épocas, otra tasa de aprendizaje, pares de pregunta y respuesta en vez de prosa, la duda sobrepesada para que el modelo aprendiera a decir «no lo sé» en vez de inventar.

Y funcionó, en el sentido de que **los números de cada banco mejoraron**. Lo que ya no se puede escribir es una resta entre ellos:

| corrida | banco de validación | pérdida val. | bits/carácter |
|---|---|---|---|
| la etapa nuestra, la mejor de su banco (`casa75m_casa5`) | nuestro texto | 4,6731 | 1,98 |
| la etapa nuestra, la peor de su banco (la ficha que no cuadra) | nuestro texto | 8,8735 | 3,77 |
| la mejor corrida afinada (`casa75m_r30_sft`) | un trozo de su propio material | 3,2787 | 1,36 |

**Las tres cifras son ciertas y ninguna se resta con otra**, porque las tres van sobre textos distintos. **Lo único que se puede afirmar sin trampa es la mejoría dentro de un mismo banco:** las once fichas de afinado comparten vara, y en esa vara se bajó de `3,7016` a `3,2787`. **Eso es una mejoría medida. Lo de «de 3,77 a 1,36» no era una mejoría: era un cambio de texto de validación.**

**Y no sabía nada.** Llegó el examen, veinte preguntas cuya respuesta no estaba copiada en ningún sitio, y el mejor modelo salió con **3 aciertos de 20**.

## La cifra que decidía estaba delante desde el primer día

El examen no lo inventamos después. Existía desde antes de entrenar: **veinte preguntas con su respuesta esperada y una tercera columna para las invenciones** — porque un modelo que acierta doce veces inventando seis no es mejor que uno que acierta tres y se calla nueve.

La vara estaba puesta en **12 aciertos de 20, 33 puntos de 55 y cero invenciones**.

| | aciertos | puntos | invenciones |
|---|---|---|---|
| la vara | 12/20 | 33/55 | 0 |
| el mejor modelo construido aquí | **3/20** | 9/55 | — |
| el más honesto (no inventa y se calla) | 2/20 | 6/55 | **0**, con 9 «no lo sé» |
| el índice de búsqueda, versión base | 11/20 | 31/55 | 0 |
| **el índice de búsqueda, versión afinada** | **12/20** | **33/55** | **0 ⇒ PASA** |
| otra variante del índice | 12/20 | 33/55 | **1 ⇒ descalificada** |

**Con qué banco se mide esto, porque aquí no se suman peras y manzanas:** el de `20` preguntas y `55` puntos, congelado el `22-11-2026`. Hay una versión corregida del mismo banco —sin la pregunta `P11`, que no puntúa— de `19` preguntas y `52` puntos, y en ella las tres versiones del índice dan `10/19 · 28/52`, `11/19 · 30/52` y `11/19 · 30/52` con una invención: **el orden no cambia, los números sí.** Al modelo no lo he vuelto a puntuar en ese banco corregido, y lo digo para que nadie lo sume por su cuenta.

Tres de veinte. Y el más honesto, dos, con nueve negativas limpias: un modelo que no inventa porque apenas habla.

Y aquí está lo que de verdad enseñó este experimento, más que cualquier pérdida: **con el mismo corpus escaso, un índice de búsqueda —un buscador, no un modelo— llegó a la vara entera: `12/20`, `33/55` y cero invenciones.** No se acercó: **pasó.** Una versión anterior del mismo índice se quedaba en `11/20 · 31/55`, también con cero invenciones; y otra variante volvió a sacar `12/20 · 33/55` **con una invención**, que la descalifica — porque la vara no premia acertar: premia acertar sin inventar.

**El material no daba para un modelo de lenguaje. Daba para un buscador** — y el buscador pasaba el examen que el mejor modelo no pasaba. **Elegimos mal el instrumento para el material que había, y lo elegimos con los ojos abiertos**, porque construir un modelo hace más ilusión que montar un índice.

## La moraleja, que es sobre medir y no sobre modelos

La pérdida de validación mide **cuánto se parece el texto que sale al texto que entró**. No mide si el modelo sabe algo. Un modelo puede bajar a 1,09 bits por carácter y no saber dónde está, ni qué es una nómina, ni cuándo tiene que decir «no lo sé».

Nosotros teníamos la cifra buena —el examen— escrita desde el principio, y miramos la otra durante semanas porque la otra mejoraba. Es exactamente el mismo error que ya habíamos cometido antes en este taller con otra bandera: medir con la varita que sube en vez de con la que decide.

Lo que queda de todo aquello **son ocho checkpoints, y no estaban donde yo los buscaba: están en el respaldo del NAS**, en la copia versionada del `03-11 22:45` — **el respaldo guarda las versiones borradas desde octubre**. Son `casa75m`, `casa75m_casa`, `casa75m_casa5`, `casa75m_mixto`, `casa75m_mixto20`, `casa75m_r30_lr5`, `casa75m_r30_e10` y `casa75m_r30_sft`, de unos `897` MB cada uno. **Y no me fío de los nombres: he cargado el del mejor afinado**, y su `emb.weight` es de `24000 × 640`, que con la cabeza atada al embedding da **`74.771.200` parámetros** — el de esta historia, no otro. **Sobreviven tres checkpoints** —`casa75m_rehecho`, `casa_es_prueba` y `casa_noche`, de unos `1,18` GB cada uno—, **y ninguno es de este modelo**: medido dentro de los ficheros, los tres guardan un `emb.weight` de `16384 × 768`, o sea **`98.032.128` parámetros y otro tokenizador**, cuando el de esta historia es de `74.771.200` y `24.000` piezas. **Cambia el ancho y cambia el vocabulario: eso no es una etapa más del mismo cuerpo, es otro cuerpo.** Y un aviso que me costó verlo: `casa75m_rehecho` **está dentro del banco de nuestro texto**, con `4,6899` de pérdida y `1,9918` bits por carácter — **un banco puede tener dos cuerpos dentro, porque el banco dice dónde se midió, no qué se midió.** **Y ésos no sirven para esta historia: los tres de la máquina son de otro cuerpo.** Pero los ocho del respaldo sí, y eso corrige lo que este artículo decía esta misma tarde: **escribí que los pesos se habían perdido, y lo escribí sin mirar el respaldo — la frase era mía y era falsa.** **Y el examen lo he vuelto a correr con el peso rescatado, y ahí está la otra lección.** Con las mismas `19` preguntas del banco corregido: **`0 de 19 · 0 de 52`** con un techo de **`60`** tokens, y **`0 de 19 · 0 de 52`** con **`512`** — **ocho veces más presupuesto y ni un punto más**, porque **el modelo no cerró ni una respuesta en `</s>` en las `20` preguntas: repite**. **⇒ el techo no era del modelo, era del instrumento; y subirlo no lo arregla.** **Lo que sigue sin poder repetirse es el `3/20`**, porque **no consta cuál de los ocho checkpoints lo hizo**.

**Y un aviso de última hora que me obliga a ponerlo, `02-12`: dos instrumentos de esta casa leen la respuesta de un modelo que razona así — `(content or reasoning_content or "")` — y cuando `content` viene vacío puntúan el RAZONAMIENTO, sin dejar en el registro de qué campo salió la nota** *(`banco_calidad_local.py:255` y `verifica_calidad.py:516`)*. **Lo levantó una pregunta en un foro, no un instrumento mío.** **⇒ mientras no se recuenten las corridas en las que `content` vino vacío, las cifras de este banco quedan PROVISIONALES** — y el recuento se publica aquí, salga pequeño o salga feo. Lo que sí sobrevive entero es el registro: **veintinueve fichas de entre `383` y `409` bytes** con los pasos, los tokens, la pérdida y los bits por carácter, y los dos tokenizadores. **La ficha sobrevivió al modelo, y el modelo estaba en el respaldo: lo que faltaba era buscarlo.**

Y eso, para un taller que publica lo que mide, es la lección de verdad: **lo que no se escribe, no existe — y una cifra sin su examen es una cifra que miente con la cara seria.**
