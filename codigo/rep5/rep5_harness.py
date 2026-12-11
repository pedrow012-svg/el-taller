#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rep5_harness — corre N arranques x M semillas x K modelos y vuelca los valores crudos.

El instrumento que produjo las tablas de este repo, despojado de la casa: aquí no hay
arquitectura propia ni tokenizador propio, sólo `transformers`. La vara se IMPORTA de
`rep5_metric` — no se reimplementa: una vara con dos implementaciones son dos varas.

USO
    # un modelo cualquiera de HuggingFace, greedy y muestreo, 12 arranques
    python3 rep5_harness.py --modelos roneneldan/TinyStories-33M \
                            --arranques datos/PROMPTS_REP5.txt \
                            --palabras 130 --semillas 5 --salida /tmp/rep5.json

    # sólo greedy (determinista: con 1 semilla basta y sobra)
    python3 rep5_harness.py --modelos ... --temperaturas 0 --semillas 1

QUÉ CUENTA
    Por cada (modelo, temperatura, semilla, arranque) guarda el rep5 y la variedad de
    4-gramas, y al final un resumen por celda. Nada se filtra: el JSON es la prueba, y
    sirve para que otro cuerpo lo recalcule sin creerme.

⚠️ DOS COSAS QUE NO HACE, dichas antes de que las busques:
    · NO decide si el texto es bueno. `rep5 = 1` significa «no repite», no «escribe bien».
    · NO compara longitudes distintas. La unidad es la PALABRA (`--palabras`), porque dos
      textos de distinto largo dan rep5 distinto aunque el modelo sea el mismo.

    Y su semilla: con `--temperaturas 0` el resultado es el mismo con cualquier semilla
    (argmax no tiene dado). Si dos tiradas de greedy no salen idénticas, algo más se está
    moviendo en el motor: eso es un hallazgo, no un ruido.
"""
import argparse
import json
import os
import statistics as st
import sys

import torch

from rep5_metric import mide


def lee_arranques(ruta):
    out = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.rstrip("\n")
            if not linea or linea.startswith("#"):
                continue
            out.append(linea)
    return out


def carga_modelo(ruta, dev):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(ruta)
    mod = AutoModelForCausalLM.from_pretrained(
        ruta, torch_dtype=torch.bfloat16 if dev == "cuda" else torch.float32
    ).to(dev).eval()
    return mod, tok


def genera(mod, tok, arranque, temperatura, dev, palabras=130, max_ctx=512):
    """Hasta `palabras` palabras. `temperatura <= 0` = greedy (argmax)."""
    ids = tok(arranque, return_tensors="pt").input_ids.to(dev)
    largo_inicial = len(tok.decode(ids[0].tolist()))
    with torch.no_grad():
        for _ in range(palabras * 3):
            if ids.shape[1] >= max_ctx:
                break
            logits = mod(ids).logits[0, -1].float()
            if temperatura <= 0:
                siguiente = torch.argmax(logits).view(1, 1)
            else:
                siguiente = torch.multinomial(
                    torch.softmax(logits / temperatura, dim=-1), 1
                ).view(1, 1)
            ids = torch.cat([ids, siguiente], dim=1)
            texto = tok.decode(ids[0].tolist())[largo_inicial:]
            if len(texto.split()) >= palabras:
                break
    return tok.decode(ids[0].tolist())[largo_inicial:]


def resumen(vals):
    return {
        "mediana": st.median(vals),
        "media": round(st.mean(vals), 1),
        "min": min(vals),
        "max": max(vals),
        "n40": sum(1 for v in vals if v >= 40),
        "n80": sum(1 for v in vals if v >= 80),
        "n": len(vals),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modelos", nargs="+", required=True,
                   help="rutas locales o ids de HuggingFace")
    p.add_argument("--arranques", default="datos/PROMPTS_REP5.txt",
                   help="un arranque por línea; '#' = comentario")
    p.add_argument("--palabras", type=int, default=130)
    p.add_argument("--temperaturas", nargs="+", type=float, default=[0.0, 0.8])
    p.add_argument("--semillas", type=int, default=5)
    p.add_argument("--dev", default="cuda" if torch.cuda.is_available() else "cpu")
    p.add_argument("--salida", default="rep5_salida.json")
    p.add_argument("--textos", action="store_true",
                   help="guarda además el texto de cada generación (para citarlo)")
    a = p.parse_args()

    arranques = lee_arranques(a.arranques)
    print(f"══ rep5_harness · {len(arranques)} arranques · {a.palabras} palabras · "
          f"T {a.temperaturas} · {a.semillas} semillas · {a.dev}")

    salida = {"palabras": a.palabras, "temperaturas": a.temperaturas,
              "semillas": a.semillas, "arranques": a.arranques, "modelos": {}}

    for nombre in a.modelos:
        print(f"── {nombre}")
        mod, tok = carga_modelo(nombre, a.dev)
        celdas = {}
        for T in a.temperaturas:
            etiqueta = "greedy" if T <= 0 else f"T {T:.1f}"
            reps, unos, textos = [], [], []
            semillas = 1 if T <= 0 else a.semillas  # argmax no tiene semilla
            for s in range(semillas):
                torch.manual_seed(2000 + s)
                if a.dev == "cuda":
                    torch.cuda.manual_seed_all(2000 + s)
                for arr in arranques:
                    txt = genera(mod, tok, arr, T, a.dev, palabras=a.palabras)
                    r, u = mide(txt)
                    reps.append(r)
                    unos.append(u)
                    if a.textos:
                        textos.append({"arranque": arr, "semilla": s,
                                       "rep5": r, "texto": txt})
            r = resumen(reps)
            r["unicos_mediana"] = round(st.median(unos), 2)
            r["identicas_todas_las_semillas"] = len(set(reps)) == 1
            if textos:
                r["textos"] = textos
            celdas[etiqueta] = r
            print(f"   {etiqueta:<8} rep5 mediana {r['mediana']:>5} · media {r['media']:>6} · "
                  f"max {r['max']:>4} · n>=80 {r['n80']:>3} de {r['n']}")
        salida["modelos"][nombre] = celdas
        del mod
        if a.dev == "cuda":
            torch.cuda.empty_cache()

    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    print(f"\n📄 {a.salida}")
    print("   📌 rep5 = veces que se repite la frase de 5 palabras más repetida (1 = ninguna).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
