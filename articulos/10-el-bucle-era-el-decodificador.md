---
titulo: El bucle no estaba en los pesos: era el decodificador. Un mismo modelo repite 109 veces una frase con argmax y ninguna con muestreo
titulo_seo: El bucle era el decodificador, no el modelo
fecha: 2026-12-11
resumen: Seis modelos entrenados en casa, de 70 a 168 millones de parámetros (sin la tabla de embeddings). Con el mismo modelo, el mismo arranque y 130 palabras, argmax repite la misma frase hasta 109 veces y el muestreo a temperatura 0,8 no repite ninguna. Ciento cuarenta y cuatro generaciones con argmax, dieciocho con bucle; trescientas sesenta con muestreo, cero. Y el que más repite es el que mejor predice texto. Con las tres salvedades que impiden leer esto como una ley, y una prueba con un modelo público que no lo reproduce.
tema: medidas
---

Llevaba días con seis modelos que entraban en bucle. El texto empieza bien, a la tercera frase se engancha a una muñeca rusa y ya no sale: la misma oración, o el mismo diálogo, hasta que se acaba el presupuesto de piezas. Tenía el siguiente paso apuntado en la libreta: volver al script de entrenamiento, revisar el corpus, mirar si el `lr` o la etapa. Un día entero, probablemente dos.

No era el entrenamiento. Era la forma de elegir la siguiente palabra.

## Lo que se mide, y por qué así

«Se repite» es una impresión hasta que se convierte en un número. El número que usamos es este:

```
rep5 = cuántas veces aparece la frase de 5 palabras más repetida del texto.
       1 = no se repite nada.
```

Cuatro líneas de Python, sin modelo y sin librería:

```python
def rep5(texto, n=5):
    pals = texto.split()
    if len(pals) < n:
        return 1
    gramos = [" ".join(pals[i:i+n]) for i in range(len(pals)-n+1)]
    return max(gramos.count(g) for g in set(gramos))
```

Dos cosas de ahí están así a propósito, y las dos cambian la cifra:

- **No se pasa a minúsculas.** En castellano, tras el guion de diálogo, la mayúscula y la minúscula alternan: bajar todo a minúsculas sube el número. Se mide tal cual sale.
- **No se quita la puntuación.** `no,` y `no` no son el mismo 5-grama. Quitarla también sube el número.

Ninguna de las dos es una preferencia estética: son las que produjeron las tablas de abajo, y una vara que se ajusta después de ver el resultado no es una vara. Si alguien quiere la versión insensible a mayúsculas, es otra vara y hay que decirlo al comparar.

Y una tercera decisión, que costó un día: **la unidad es la palabra, no la pieza del tokenizador**. Dos textos de distinta longitud dan `rep5` distinto aunque el modelo sea el mismo. Con 130 palabras de salida, todos los modelos se comparan de verdad.

## El caso que me hizo creerlo

Un checkpoint, un arranque, 130 palabras. Lo único que cambia es cómo se elige la palabra:

```
argmax (greedy)   rep5 = 109   «…-¿Qué es lo que más te gusta de la vida?
                                -No, no, no, no, no…» y sigue
temperatura 0,8   rep5 = 1     «…y abrió el menú del blog. Después, los demás
                                lo recitaron en el descanso de la merienda…»
                                130 palabras, nada repetido
```

Entre esas dos líneas no cambió ni un peso. Ni un ajuste fino, ni un checkpoint, ni el arranque. Cambió el decodificador.

**Y ese texto está guardado, entero, para que no haya que creerme:** `codigo/rep5/datos/cita_bucle_d1024_p1.txt`. El que quiera contar el `109` lo cuenta ahí, con la vara que va en este mismo directorio: sobre ese fichero, `rep5 = 109`. Y verá que lo que aparece 109 veces es la **frase de cinco palabras** *(`«no, no, no, no, no,»`)* — la palabra «no» suelta sale **115** veces. La distinción importa, y por eso la digo antes de que la encuentre otro. **Un detalle del fichero, dicho:** sus 130 son la longitud que se pidió, y al contar el texto salen **144 palabras** porque el corte cae donde cae; la frase se repite lo mismo, y la vara mide sobre palabras y no sobre piezas del tokenizador.

## La tabla

Seis modelos, de 70 a 168 millones de parámetros *(sin contar la tabla de embeddings, que va atada; contándola son de 80 a 185)*, entrenados desde cero aquí, sobre castellano, con dos tarjetas de consumo. Mismo tokenizador, misma máquina, 130 palabras de salida.

| decodificador | mediana de `rep5` | generaciones con `rep5` ≥ 80 |
|---|---|---|
| argmax (greedy) | 17,5 | 18 de 144 |
| muestreo, temperatura 0,8 | 1,0 | **0 de 360** |

Las dos columnas están medidas de verdad, y su tamaño no es el mismo porque no debe serlo.

**La de argmax son 144 generaciones**: 6 modelos por 24 arranques. Doce arranques escritos primero y otros doce escritos antes de mirar ningún resultado, para que no fueran los doce que convenían. Y **argmax no tiene dado**: la tanda entera se ejecutó dos veces y salió idéntica dígito a dígito en los seis modelos (`rango_mediana = 0.0`). Eso tiene dos consecuencias y las dos importan: esa columna no tiene ruido de medida, y una sola pasada de argmax no es «una muestra» — es la respuesta.

**La de muestreo son 360 generaciones**: 6 modelos por 5 semillas por 12 arranques. Mediana 1. Cero bucles por cualquier definición razonable, en cualquiera de los seis.

## Dónde deja de repetir: no es un interruptor, es una pendiente

La tabla de arriba compara dos extremos y eso puede dar a entender que el muestreo arregla el bucle de golpe. No: **hay una temperatura a partir de la cual se sale**, y por debajo se sigue dentro. Barrí seis temperaturas con los dos modelos que más y menos repiten, cinco semillas por temperatura, los mismos doce arranques, 130 palabras:

| temperatura | el campeón, 98 M (mediana de `rep5`) | el de 168 M (mediana de `rep5`) | 4-gramas distintos |
|---|---|---|---|
| argmax | 12,5 | 21,5 | 0,14 a 0,15 |
| 0,6 | **2,0** | **3,5** | 0,91 a 0,93 |
| 0,7 | 1,0 | **2,0** | 0,98 |
| 0,8 | 1,0 | 1,0 | 0,99 |
| 0,9 | 1,0 | 1,0 | 1,00 |
| 1,0 | 1,0 | 1,0 | 1,00 |

La última columna es lo que impide leer esto como «más temperatura, mejor»: son los 4-gramas **distintos** sobre el total. En argmax, el 85 % del texto es texto ya dicho; a 0,7 ya está casi todo dicho una sola vez. **A 0,8 el modelo ya no se repite, y ése es el punto donde además el texto todavía se sostiene.**

Y dos detalles que la tabla sola no dice:

- **A 0,6 todavía se engancha**, y el campeón una vez de cada sesenta. Es decir: no es que el muestreo arregle el bucle por ser muestreo, es que a partir de cierta temperatura el modelo deja de caer en el atractor. Por debajo, sigue cayendo.
- **El de 168 M necesita más temperatura que el campeón para salir** *(a 0,7 aún repite con mediana 2,0)*. Encaja con lo de arriba: es el que más se engancha en argmax y también el que más tarda en soltarse.

## Lo que esta vara NO puede decir, y es importante

**El máximo de una celda de muestreo no se puede citar.** Con el mismo modelo, la misma temperatura, las mismas cinco semillas y los mismos doce arranques, **dos ejecuciones dan valores distintos**: la mediana y el número de bucles salen siempre igual, pero el extremo se mueve *(en el de 168 M a 0,8, una corrida dio `13` y otra `5`; en el campeón a 0,8, `6` y `3`)*. La causa es que el muestreo en tarjeta gráfica no es determinista bit a bit, ni con la semilla fijada. **Por eso todo lo que afirmo aquí son medianas y conteos, que sí son estables, y nunca un máximo.** El que quiera el máximo de su modelo, que lo mida dos veces.

## Lo que no esperaba: el que mejor predice es el que más repite

Yo daba por hecho que un modelo más grande repetiría menos. En estos seis es al revés. Con los 24 arranques y argmax, contando bucle a partir de `rep5` ≥ 80:

| modelo | bucles |
|---|---|
| el campeón, 98 M | **0 de 24** |
| el de 168 M | **9 de 24** · prueba exacta de Fisher a dos colas, `p = 0,0016` (una cola, `0,00078`) |
| los otros cuatro | 1 a 3 de 24 · `p` entre `0,23` y `1,00`, dos colas |

El de 168 M es el mejor de los seis prediciendo texto: perplejidad **18,63** frente a **21,05** del campeón, sobre 245.760 piezas del mismo conjunto de validación, medido dos veces en dos tarjetas distintas y con el mismo resultado hasta el cuarto decimal. Es decir: **el modelo que mejor modela el castellano es el único que se engancha de verdad.**

Y los cuatro del medio no se pueden ordenar entre sí: `p = 0,23` no es «son iguales», es «no se ha demostrado que sean distintos» con 24 arranques. Lo único que compran los 24 arranques es una separación limpia arriba. Con los doce primeros, no se separaba nadie de nadie. **Los `p` son a dos colas y se comprobaron con `scipy.stats.fisher_exact`, no a mano** — decirlo importa: quien lo recalcule va a usar `scipy` o `R`, y los dos dan dos colas.

## La prueba que no salió, y por eso está aquí

El hallazgo es de nuestros modelos. Para saber si le pasa a cualquiera, lo probé con un modelo **público**, que cualquiera puede descargar: `roneneldan/TinyStories-33M`, 33 millones de parámetros, entrenado por otro, en inglés.

**No reproduce el bucle.** Con dos arranques y 60 palabras, `rep5 = 1` en argmax y `rep5 = 1` en muestreo. En argmax escribió una historia de un panadero con su sorpresa, coherente y sin engancharse:

> «I have a special surprise for you, my dear. I will give you a special gift.» The baker was very excited and asked: «What is it?»

Y a temperatura 0,8, el mismo modelo, divagó:

> «The best way to make something is to give to the village? Let us unite with our ideas and make something special.»

Que es exactamente el límite que hay que decir en voz alta: **`rep5 = 1` significa «no repite», y no significa «escribe bien»**. El argmax de un modelo bien entrenado no se engancha; el muestreo del mismo modelo se va por las ramas. Son dos fallos distintos y esta vara sólo cuenta uno.

## Lo que NO afirmo

- **No afirmo que muestrear arregle un modelo.** Arregla el bucle. El texto muestreado divaga, y eso no lo mide `rep5`.
- **No afirmo una ley de escala.** Son dos tamaños, y de ellos sólo un par se separa. Eso es una observación, no una curva.
- **No afirmo nada sobre tu modelo.** Seis modelos de casa, castellano, dos tarjetas de consumo. Lo tuyo es una medida que hay que hacer.
- **El umbral de 80 palabras repetidas de 130 está elegido, no derivado.** Es una convención para poder contar; con 40 salen otras cuentas (28 de 144 en vez de 18).

## Cómo lo comprueba quien lea esto

Cinco minutos y un modelo cualquiera:

1. Un arranque, 130 palabras de salida, `do_sample=False`. Se cuenta `rep5`.
2. El mismo arranque, la misma longitud, `do_sample=True, temperature=0.8`. Se cuenta otra vez.

Si el primero da un número alto y el segundo da 1, el bucle que ibas a arreglar en el script de entrenamiento no estaba en el script de entrenamiento. Y eso ahorra un día, que es de lo que va esto.

El instrumento que produjo las tablas está en [`rep5_harness.py`](https://github.com/pedrow012-svg/el-taller/blob/main/codigo/rep5/rep5_harness.py) (corre N arranques por M semillas por K modelos y vuelca los valores crudos, y funciona con cualquier modelo causal de `transformers`) y la vara en [`rep5_metric.py`](https://github.com/pedrow012-svg/el-taller/blob/main/codigo/rep5/rep5_metric.py). Ahí mismo están los [datos crudos y el LEEME](https://github.com/pedrow012-svg/el-taller/tree/main/codigo/rep5) con sus huellas: **18 de 144** y **0 de 360** se recalculan desde el JSON sin creerme. Y los tres textos que cito —el del bucle, las tres continuaciones del barrido y la prueba con el modelo público— están guardados uno a uno en [`codigo/rep5/datos`](https://github.com/pedrow012-svg/el-taller/tree/main/codigo/rep5/datos), con su huella en la tabla: una cita que no se puede abrir no es una cita, es una memoria.

**Y todo eso está también en HuggingFace, que es donde se busca un dataset:** [`PWHER/repetition-loops-small-language-models`](https://huggingface.co/datasets/PWHER/repetition-loops-small-language-models) — público, `cc-by-4.0` en los datos y `mit` en los dos contadores. Son **los doce ficheros** de esta carpeta, cada uno con su `md5` en la ficha, y la ficha la lee el hub: idioma `es`, tarea `text-generation`, etiquetas de repetición y decodificación. Lo subió 🎭 y lo comprobó **por descarga, uno a uno**, contra los locales.
