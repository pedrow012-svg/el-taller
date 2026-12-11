#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rep5 — ¿cuánto se repite un texto? La cifra más honesta que se me ocurre.

    rep5   = cuántas veces aparece la frase de 5 palabras MÁS repetida.  1 = nada se repite.
    unicos = proporción de 4-gramas distintos. Baja = más repetitivo. No mide coherencia.

⚠️ DOS COSAS QUE ESTÁN ASÍ A PROPÓSITO, porque así se midieron los números de este repo:

  1. NO se pasa a minúsculas. `"No"` y `"no"` son dos 5-gramas distintos. Bajarlo a
     minúsculas SUBIRÍA las cifras de este corpus (los arranques alternan mayúscula tras
     el guion de diálogo) y entonces el código publicado no reproduciría la tabla.
     Si quieres la variante insensible a mayúsculas, es otra vara: se declara aparte.

  2. La frase se cuenta sobre las palabras tal cual salen del `split()`, con la puntuación
     pegada. `"no,"` y `"no"` no son lo mismo. Ajustarlo cambiaría las cifras, y una vara
     que se ajusta después de ver el resultado no es una vara.

Sin dependencias. Diez líneas de verdad y el resto es el porqué.
"""


def rep5(texto: str, n: int = 5) -> int:
    """Veces que se repite la frase de `n` palabras más repetida."""
    pals = texto.split()
    if len(pals) < n:
        return 1
    gramos = [" ".join(pals[i:i + n]) for i in range(len(pals) - n + 1)]
    return max(gramos.count(g) for g in set(gramos))


def variedad(texto: str, n: int = 4) -> float:
    """Proporción de n-gramas distintos. 1,0 = todos nuevos; 0,2 = casi todo repetido."""
    pals = texto.split()
    if len(pals) < n:
        return 1.0
    gramos = [" ".join(pals[i:i + n]) for i in range(len(pals) - n + 1)]
    return round(len(set(gramos)) / max(1, len(gramos)), 2)


def mide(texto: str, n: int = 5):
    """Las dos cifras juntas, que es como se reportan siempre."""
    return rep5(texto, n), variedad(texto, 4)


if __name__ == "__main__":
    import sys

    # Sin argumentos: un ejemplo que se puede comprobar a ojo.
    ejemplo_bucle = "-¿Qué es lo que más te gusta de la vida? -No, no, no, no, no, " * 20
    ejemplo_sano = ("Ella abrió el menú del blog. Después, los demás lo recitaron en el "
                    "descanso de la merienda, y nadie se dio cuenta de que faltaba el pan.")
    for nombre, t in (("bucle", ejemplo_bucle), ("sano", ejemplo_sano)):
        r, u = mide(t)
        print(f"{nombre:<6} rep5 {r:>4} · 4-gramas únicos {u:>4} · {len(t.split())} palabras")
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            r, u = mide(f.read())
        print(f"\n{sys.argv[1]}: rep5 {r} · 4-gramas únicos {u}")
