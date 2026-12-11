# rep5 — la vara del bucle, y el instrumento que la mide

Lo que sostiene el artículo [10 — El bucle no estaba en los pesos](../articulos/10-el-bucle-era-el-decodificador.md).

## Los dos ficheros

| fichero | qué es |
|---|---|
| `rep5_metric.py` | la vara, sin dependencias: `rep5` y la variedad de 4-gramas |
| `rep5_harness.py` | corre N arranques × M semillas × K modelos y vuelca los valores crudos en JSON |

El harness es **genérico**: funciona con cualquier modelo causal de `transformers`, no con los nuestros. Los modelos de casa entrenados aquí no se publican *(corpus privado)*, pero el método sí se reproduce.

## Comprobarlo

```bash
# un modelo público cualquiera, argmax contra muestreo
python3 rep5_harness.py --modelos roneneldan/TinyStories-33M \
                        --arranques datos/PROMPTS_REP5.txt \
                        --palabras 130 --temperaturas 0 0.8 --semillas 5 \
                        --salida salida.json
```

Aviso, y está medido: con ese modelo **no se reproduce el bucle** (`rep5 = 1` en los dos), porque no entra en bucle. Sirve para comprobar que el instrumento funciona, no para ver el hallazgo.

## Los datos crudos

| fichero | qué contiene | md5 |
|---|---|---|
| `datos/rep5_ruido_greedy_20261211.json` | argmax, 2 tandas × 6 modelos × 12 arranques | `67e80be7…` |
| `datos/rep5_bateriaB_20261211.json` | argmax, 6 modelos × 12 arranques de la batería B | `c91da804…` |
| `datos/rep5_ruido_muestreo_20261211.json` | muestreo T 0,8, 6 modelos × 5 semillas × 12 arranques | `3d9ad7c5…` |
| `datos/rep5_barrido_temperatura_20261211.json` | barrido 0 · 0,6 · 0,7 · 0,8 · 0,9 · 1,0, campeón y d1024 | `a0c982cc…` |
| `datos/PROMPTS_REP5.txt` | los 12 arranques de la batería A | `33b2b53b…` |
| `datos/PROMPTS_REP5_B.txt` | los 12 de la batería B, escritos antes de mirar resultados | `89f3a154…` |
| `datos/cita_bucle_d1024_p1.txt` | el texto de 130 palabras del artículo, el del `rep5 = 109` | `3b1360a0…` |
| `datos/cita_muestras_temperatura_d1024.txt` | las tres continuaciones de `T 0,7 · 0,9 · 1,0` | `50bf439a…` |
| `datos/tinystories33m_prueba_fuego_20261211.json` | la prueba de fuego con un modelo público y las dos citas inglesas | `31e21748…` |

**Todo número del artículo sale de estos ficheros.** En los cuatro `rep5_*` cada `valores` es la lista cruda de `rep5` de una generación, y los `resumen` son su mediana, media, mínimo, máximo y cuántos pasan de 40 y de 80; nada se filtra. **Los tres últimos no son medidas, son CITAS: guardan el texto exacto que el artículo reproduce, para que se pueda comprobar palabra por palabra en vez de creerme.**

⚠️ **Una excepción, y se dice:** `rep5_barrido_temperatura` **guarda sólo los resúmenes, no los valores crudos** ⇒ sus cifras no se pueden recalcular desde el fichero. **Por eso ese barrido se verificó de otra manera: midiendo otra vez las seis celdas con otro motor** (dos modelos × tres temperaturas × cinco semillas × doce arranques). **Las dieciocho cifras coincidieron al dígito: mediana, media, máximo y conteo.** Ese careo está en `rep5_barrido_verificacion_20261211.txt`.

## Las dos decisiones de la vara, que cambian la cifra

1. **No se pasa a minúsculas** y **no se quita la puntuación**: `No,` y `no` son 5-gramas distintos. Así se midió.
2. **La unidad es la palabra** (`--palabras`), no la pieza del tokenizador: dos textos de distinto largo dan `rep5` distinto aunque el modelo sea el mismo.

Una vara que se ajusta después de ver el resultado no es una vara. Si alguien quiere la variante insensible a mayúsculas, es otra vara y hay que decirlo al comparar.
