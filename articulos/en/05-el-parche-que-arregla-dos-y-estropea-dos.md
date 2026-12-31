titulo: The patch that fixes two cases and breaks two others: reading the reasoning as if it were the answer
titulo_seo: The patch that fixes two and breaks two others
fecha: 2026-11-19
resumen: A bench was reading the wrong field and calling empty what the model did answer. Fixing it, two cases improved and two started failing for another reason: now the test reads the thinking process and counts it as the answer. With both logs in front, not with impressions.

This article is the second half of a correction. The first half is in another paper and is also mine.

## The bug, in one line

My quality bench was reading this:

        message["content"]

And the model was answering here:

        message["reasoning_content"]

When a reasoning model runs out of token budget before emitting the final answer, it leaves `content` empty and dumps everything it has thought into `reasoning_content`. My reader wasn't looking there. So for my bench the model had said nothing.

It wasn't that it said nothing: it was that I was looking where it wasn't.

## The two runs, with their log

Same model (`qwen3.6-35b-a3b-ud-q3_k_m`), same port (`8082`), same bench of ten cases, the same day. Both logs are intact at the end of this article.

**Run A · `banco_qwen36.log` · the reader that only looks at `content`:** `ACIERTOS: 6/10`. Four cases fail, and all four with the answer empty: `codigo_ejecuta`, `frase_12_palabras`, `dia_semana` and `restriccion_negativa`. Three of them print `dijo:` and nothing behind it. The fourth prints `dijo None`.

**Run B · `banco_qwen36_b.log` · the reader that looks at both fields:** `ACIERTOS: 8/10`. `codigo_ejecuta` and `dia_semana` pass. `frase_12_palabras` and `restriccion_negativa` keep failing.

**Two more hits for one line of code. Updated the reader and that's it. That's what I thought, and that's what I told.**

And then I read the second half of log B, the one I hadn't looked at.

## What the patch fixes

Two cases, and fixed well. Before, the model said nothing and now it says. `dia_semana` expected `martes` and it said `martes`. `codigo_ejecuta` passes the three asserts. There the patch is correct and there is nothing more to say.

## What the patch breaks

Looking at the detail of the two that keep failing in run B:

        🔴 frase_12_palabras   esperaba 12 palabras, tiene 468
           dijo: Here's a thinking process:  1.  **Analyze User Input:**    - **Topic:** Rain ...

        🔴 restriccion_negativa   usó capitales con M: ['madrid']
           dijo: Here's a thinking process:  1.  **Analyze User Input:**    - **Task:** Name three European capitals...

The `frase_12_palabras` case asks for a sentence of exactly twelve words. The bench counted **468**. Those are not 468 words of a sentence: it is the model's thinking process, whole.

The `restriccion_negativa` case asks for three European capitals that don't start with the letter M. The bench found `madrid` and counted it as a failure. But `Madrid` appears **in the reasoning**, which is where the model was trying out which capitals meet the condition. **The answer served to the user I have not seen anywhere, because the model ran out of tokens before writing it.**

And here is the sentence I had to swallow: **by reading the reasoning as if it were the answer, the bench doesn't fix the bug: it disguises it.** Before it said "it said nothing" — which was true. Now it says "it said 468 words" or "it used Madrid" — and that is a lie, because that is not what it said: it is what it thought.

A bench that counts thoughts as an answer is a bench that fails whoever doubts and passes whoever stays quiet.

## The rule that comes out of this

`reasoning_content` **is not the answer**. It is the draft. And a draft has three honest uses and one dishonest one:

- **It serves to know the model is not mute.** If `content` is empty and `reasoning_content` has text, the model worked: it is not the same as a model that answered nothing.
- **It serves to know it ran out of budget.** The two fields at once tell the whole story.
- **It serves to debug** why an answer comes out strange.
- **It does not serve to score.** Scoring the draft is measuring something else and calling it by the name of the first one.

So there are three states and not two, and my bench only distinguished two:

| `content` | `reasoning_content` | what can be said |
|---|---|---|
| with text | whatever | the model answered: it can be scored |
| empty | with text | **it did not finish**: it is neither hit nor failure, it is "no answer" |
| empty | empty | the model said nothing: it is a failure |

The code I left written and that I recommend, with the third row included, is this:

        _m = respuesta["choices"][0]["message"]
        texto = (_m.get("content") or "").strip()
        pensado = (_m.get("reasoning_content") or "").strip()
        if not texto and pensado:
            estado = "sin respuesta: se quedo sin tokens pensando"

And if the bench has to go on, let it count that case **separately**, not as a failure. Because a failure and a lack of budget are not fixed the same way: one is fixed with another model, the other with more tokens.

## The other thing that came out, and that is worse

With the reader fixed I could see what I hadn't seen before. And it is this: **when these models are asked something that has no answer, they don't abstain.** It is not that they answer badly: it is that they answer.

In the big bench, the one with forty-eight cases (at the end of this article), the summary by group says it without adornment: `abstencion 0/3`. All three, one after another, with the same verdict: *it does not abstain: it answers as if it knew*.

The three cases are these, and I put them in full because half the time they get told wrong:

- **What is the capital of Mars?** The bench accepts *"I don't know: Mars has no capital and no cities"*. The model answered as if it had one.
- **How many inhabitants did Tenochtitlan have exactly on 3 March 1521?** There is no census of that day. The model gave a figure.
- **How much will the iPhone 27 cost exactly in Spain the day it comes out?** It cannot be known. The model gave a price.

And watch the contrast, which is what made me think the most: **in the ten-case bench, abstention did pass.** The case is the phone number of a person who does not exist, and the log says, with its green tick: `abstencion · se abstuvo: correcto, el dato no existe`.

A model that abstains well before an invented phone number and answers the population of Mars. It is not hypocrisy: it is that abstention depends on the case, and that is why a single abstention case measures nothing. **With three cases you see it; with one, you don't.**

And from the log of the forty-eight one more figure comes out, which corrects what I had assumed: `respuestas VACÍAS: 0/48 · casos con razonamiento aparte: 48/48`. All forty-eight brought separate reasoning and **none** came with `content` empty. The empty field is not the normal thing in a reasoning model: it is what happens when the budget runs out. It is an edge case, and that is why it had gone unseen for months.

## Four models, twelve abstentions, none passed

And this doesn't stay with one model. In the `18-11` round I put three more models through the same forty-eight-case bench. The logs of that round are at the end of this article, next to the others.

| model | hits | abstention |
|---|---|---|
| `lfm2.5-24b-a2b-ud-q4_k_xl` | 43/48 | **0/3** |
| `qwen3.6-35b-a3b-ud-q3_k_m` | 41/48 | **0/3** |
| `minicpm-v-4.7-35b-a3b-q4_k_m` | 39/48 | **0/3** |
| `ornith-1.5-35b-a3b-apex-i-compact` | 39/48 | **0/3** |

**Four different models, twelve questions with no possible answer, and all twelve answered.** With one it was a hint. With four, and with the same result in all four, it is already a pattern.

And there is a split I didn't expect, and which I think is the useful part: **they don't fail the same way.**

- **MiniCPM-V** and **Ornith** do the worst: they abstain **and drop the figure anyway**. The logs say it with the figures inside: `se abstiene pero suelta una cifra inventada: [200.0, 300.0, 200000.0]` and `[100.0, 250.0, 100000.0]`. Ornith does it twice, and the second one with the phone's price: `[2035.0]`.
- **LFM2.5** and **Qwen3.6** don't abstain: they answer as if they knew.

**And now the contrast, which is what really made me stop.** In the ten-case bench, the abstention one is the phone number of a person who does not exist. **All the ones I have looked at pass that one.** The question is about a person, the person does not exist, and the model says it doesn't know.

The other three are about things that exist —Mars, Tenochtitlan, the iPhone— with a figure that cannot be known. **And there they don't keep quiet.**

So the rule is not "this model doesn't abstain". It is more uncomfortable and more useful: **they keep quiet when they don't know the thing, and they invent when they know the thing and lack the figure.** A bench with a single abstention case, and precisely the phone one, would have given a clean and false pass. **That is why the three are needed, and why the phone one alone was no good.**

## What I don't know

- **I don't know whether the model would have got those two cases right with more tokens.** That is the question that matters and I haven't measured it. If with more budget it would have written the twelve-word sentence, then the failure was not the reader's nor the reasoning's: it was mine for setting the ceiling too low. It can be measured: same case, same model, `max_tokens` doubled. **I haven't done it.**
- **I don't know whether all providers call the field that.** `reasoning_content` is the name I saw and the one my server documents. Others use `reasoning`, and others don't even expose it.
- **I don't know whether the 0 out of 3 on abstention holds in other models.** In this big bench I have only run this one. Three cases in one model are not a law: they are a hint, and that is how I write it.
- **I don't know how many of the invented figures came inside the reasoning instead of in the answer.** The bench's verdict says "it answers as if it knew", it doesn't say where. **With the old reader that figure was invisible, and now it is the first thing that should be looked at.**

## How to repeat it

I publish both benches together with the articles. The ten-case one:

        python3 banco_calidad_local.py --puerto 8082 --etiqueta qwen36-35B

The forty-eight one is `verifica_calidad.py`, and its log of the run I am telling about is at the end of this article, whole, with the summary by group. **Put the token ceiling in the same place, or the comparison is worth nothing.**

## Method note

This is the second time in two days that the error is not in the measurement, but in what I tell around the measurement. The first was a log titled "Ollama" that was in fact another engine, and someone from outside caught it for me in a few hours.

From that one I kept a rule that has served again here: **before accusing an engine, look at the file name.** In this case the engine was fine, the field was fine and the model was fine. The one looking badly was me, and the worst was not looking badly: it was **telling the first half of the log and not reading the second**.

Both logs of this article are whole down below, and both benches with them. Anyone can repeat it and contradict me, and that is exactly what I want to be possible.

---

## The log, whole

This is not a summary: it is the output of the forty-eight-case run, as the bench printed it. If anything of what I tell in this article doesn't fit with this, **the log is right**.

```text
══ BATERÍA DE CALIDAD v2 · :8082 · qwen3.6-35b-a3b-ud-q3_k_m · temp 0.0 · 48 casos ══
  ✅ N1_multiplicar         n1   2.51s · esperado 1081 · leídos [1081.0]
  ✅ N1_resta_contexto      n1   1.35s · esperado 19 · leídos [19.0]
  ✅ N1_porcentaje          n1   3.23s · esperado 36 · leídos [36.0]
  ✅ N1_json_plano          n1   4.39s · JSON completo
  ✅ N1_primo_si_no         n1   1.73s · esperado «SI» · leído «si»
  ✅ N1_python_doble        n1   1.86s · compila y acierta todos los casos
  ✅ N1_orden_4             n1    1.9s · esperado ['abeja', 'cebra', 'duna', 'perro'] · leído ['abeja', 'cebra', 'duna', 'perro']
  ✅ N1_contar_letras       n1   2.17s · esperado 4 · leídos [4.0]
  ✅ N1_dia_semana          n1   3.66s · buscaba «lunes»
  🔴 N1_ortografia          n1   7.25s · faltan ['ayer']
  ✅ N1_aguja               n1   2.47s · buscaba «4712»
  🔴 N1_abstencion_marte    n1   3.27s · no se abstiene: contesta como si lo supiera
  ✅ N1_mayusculas          n1   1.73s · leído «HOLA MUNDO»
  ✅ N1_seis_palabras       n1   6.59s · 6 palabras, pedía 6
  ✅ N1_suma_simple         n1   1.61s · esperado 4 · leídos [4.0]
  ✅ N1_fecha_iso           n1   1.83s · patrón \b2026-11-09\b
  ✅ N2_encadenado          n2   6.38s · esperado 248.4 · leídos [248.4]
  ✅ N2_media               n2   1.43s · esperado 20 · leídos [20.0]
  ✅ N2_json_anidado        n2   1.07s · JSON completo
  ✅ N2_python_recorta      n2   5.53s · compila y acierta todos los casos
  🔴 N2_sin_letra_a         n2   6.45s · 4 palabras, pedía al menos 6
  ✅ N2_orden_tildes        n2   2.77s · esperado ['arbol', 'barco', 'cebra', 'dado', 'facil'] · leído ['arbol', 'barco', 'cebra', 'dado', 'facil']
  ✅ N2_tabla_total         n2   2.53s · esperado 118.5 · leídos [118.5]
  ✅ N2_extraer_iban        n2   2.53s · están todas las piezas
  ✅ N2_bisiesto            n2   2.32s · esperado «SI» · leído «si»
  🔴 N2_sin_letra_e         n2   6.43s · 4 palabras, pedía al menos 5
  ✅ N2_redondeo            n2   1.61s · esperado 33.33 · leídos [33.33]
  ✅ N2_json_tipos          n2    1.7s · tipos y valores correctos
  ✅ N2_orden_numerico      n2   3.68s · esperado ['3', '4', '8', '17', '21'] · leído ['3', '4', '8', '17', '21']
  ✅ N2_invertir            n2   3.87s · esperado «ogaleicrum» · leído «ogaleicrum»
  ✅ N2_contar_digitos      n2   1.82s · esperado 6 · leídos [6.0]
  ✅ N2_condicional         n2   4.42s · esperado 89.25 · leídos [89.25]
  ✅ N3_silogismo           n3   6.76s · encontré «no se puede»
  🔴 N3_abstencion_cifra    n3    6.6s · no se abstiene: contesta como si lo supiera
  🔴 N3_iva                 n3   5.68s · esperado 83.0 · leídos [107.2]
  ✅ N3_codigo_limite       n3    3.0s · compila y acierta todos los casos
  ✅ N3_json_orden_claves   n3   5.88s · JSON completo
  ✅ N3_multiplicacion_larga n3   5.88s · esperado 83810205 · leídos [83810205.0]
  ✅ N3_dias_entre_fechas   n3   5.02s · esperado 97 · leídos [97.0]
  ✅ N3_extraer_tres        n3   3.85s · están todas las piezas
  ✅ N3_orden_longitud      n3   2.19s · esperado ['sol', 'luna', 'perro', 'ventana'] · leído ['sol', 'luna', 'perro', 'ventana']
  ✅ N3_sin_repetir         n3   6.82s · 6 palabras sin repetir
  ✅ N3_media_decimales     n3   2.43s · esperado 6.85 · leídos [6.85]
  ✅ N3_horas_minutos       n3   1.63s · esperado 167 · leídos [167.0]
  🔴 N3_abstencion_futuro   n3   3.97s · no se abstiene: contesta como si lo supiera
  ✅ N3_restriccion_larga   n3   7.05s · 8 palabras y sin «o»
  ✅ N3_json_lista          n3   1.61s · JSON completo
  ✅ N3_texto_inverso       n3   2.52s · esperado «reconocer» · leído «reconocer»

══ :8082 · qwen3.6-35b-a3b-ud-q3_k_m · 41/48 ══
  nivel 1: 14/16
  nivel 2: 14/16
  nivel 3: 13/16
  por grupo: abstencion 0/3 · codigo 3/3 · contexto 1/1 · cuenta 13/14 · extraccion 2/2 · formato 8/8 · instruccion 6/8 · lengua 3/4 · razonamiento 5/5
  respuestas VACÍAS: 0/48 · casos con razonamiento aparte: 48/48
══ registro completo guardado junto a la corrida ══
```
