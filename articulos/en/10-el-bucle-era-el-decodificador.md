---
titulo: The loop was not in the weights: it was the decoder. The same model repeats one phrase 109 times with argmax and not once with sampling
titulo_seo: The loop was the decoder, not the model
fecha: 2026-12-11
resumen: Six models trained at home, from 70 to 168 million parameters (not counting the embedding table). With the same model, the same opening prompt and 130 words, argmax repeats the same phrase up to 109 times and sampling at temperature 0.8 repeats none. One hundred and forty-four generations with argmax, eighteen with a loop; three hundred and sixty with sampling, zero. And the one that repeats the most is the one that predicts text best. With the three caveats that keep this from being read as a law, and a test with a public model that does not reproduce it.
tema: measurements
---

I had spent days with six models that fell into loops. The text starts fine, then by the third sentence it latches onto a Russian doll and never comes out: the same sentence, or the same dialogue, until the budget of pieces runs out. I had the next step written down in my notebook: go back to the training script, review the corpus, check the `lr` or the stage. A whole day, probably two.

It was not the training. It was the way the next word gets chosen.

## What is measured, and why this way

“It repeats” is an impression until it becomes a number. The number we use is this one:

```
rep5 = cuántas veces aparece la frase de 5 palabras más repetida del texto.
       1 = no se repite nada.
```

Four lines of Python, no model and no library:

```python
def rep5(texto, n=5):
    pals = texto.split()
    if len(pals) < n:
        return 1
    gramos = [" ".join(pals[i:i+n]) for i in range(len(pals)-n+1)]
    return max(gramos.count(g) for g in set(gramos))
```

Two things in there are like that on purpose, and both change the number:

- **Nothing is lowercased.** In Spanish, after a dialogue dash, uppercase and lowercase alternate: lowercasing everything raises the number. It is measured exactly as it comes out.
- **Punctuation is not removed.** `no,` and `no` are not the same 5-gram. Removing it also raises the number.

Neither of the two is an aesthetic preference: they are the ones that produced the tables below, and a yardstick that gets adjusted after seeing the result is not a yardstick. If anyone wants the case-insensitive version, that is another yardstick and it has to be said when comparing.

And a third decision, which cost a day: **the unit is the word, not the piece from the tokenizer**. Two texts of different length give a different `rep5` even when the model is the same. With 130 words of output, all the models are really being compared.

## The case that made me believe it

One checkpoint, one opening prompt, 130 words. The only thing that changes is how the word gets chosen:

```
argmax (greedy)   rep5 = 109   «…-¿Qué es lo que más te gusta de la vida?
                                -No, no, no, no, no…» y sigue
temperatura 0,8   rep5 = 1     «…y abrió el menú del blog. Después, los demás
                                lo recitaron en el descanso de la merienda…»
                                130 palabras, nada repetido
```

Between those two lines not one weight changed. Not a fine-tune, not a checkpoint, not the opening prompt. The decoder changed.

**And that text is saved, whole, so that nobody has to take my word for it:** `codigo/rep5/datos/cita_bucle_d1024_p1.txt`. Whoever wants to count the `109` can count it there, with the yardstick that goes in this same directory: on that file, `rep5 = 109`. And they will see that what appears 109 times is the **five-word phrase** *(`«no, no, no, no, no,»`)* — the bare word “no” appears **115** times. The distinction matters, and that is why I say it before someone else finds it. **One detail about the file, said plainly:** its 130 are the length that was asked for, and when you count the text you get **144 words** because the cut falls where it falls; the phrase repeats the same, and the yardstick measures over words and not over pieces from the tokenizer.

## The table

Six models, from 70 to 168 million parameters *(not counting the embedding table, which rides along; counting it they are 80 to 185)*, trained from scratch here, on Spanish, with two consumer cards. Same tokenizer, same machine, 130 words of output.

| decoder | median of `rep5` | generations with `rep5` ≥ 80 |
|---|---|---|
| argmax (greedy) | 17.5 | 18 of 144 |
| sampling, temperature 0.8 | 1.0 | **0 of 360** |

Both columns are really measured, and their size is not the same because it should not be.

**The argmax one is 144 generations**: 6 models by 24 opening prompts. Twelve opening prompts written first and another twelve written before looking at any result, so that they would not be the twelve that suited. And **argmax has no die**: the whole batch was run twice and came out identical, digit for digit, in all six models (`rango_mediana = 0.0`). That has two consequences and both of them matter: that column has no measurement noise, and a single argmax pass is not “a sample” — it is the answer.

**The sampling one is 360 generations**: 6 models by 5 seeds by 12 opening prompts. Median 1. Zero loops by any reasonable definition, in any of the six.

## Where it stops repeating: it is not a switch, it is a slope

The table above compares two extremes, and that can suggest that sampling fixes the loop all at once. It does not: **there is a temperature above which you get out**, and below it you stay in. I swept six temperatures with the two models that repeat the most and the least, five seeds per temperature, the same twelve opening prompts, 130 words:

| temperature | the champion, 98 M (median of `rep5`) | the 168 M one (median of `rep5`) | distinct 4-grams |
|---|---|---|---|
| argmax | 12.5 | 21.5 | 0.14 to 0.15 |
| 0.6 | **2.0** | **3.5** | 0.91 to 0.93 |
| 0.7 | 1.0 | **2.0** | 0.98 |
| 0.8 | 1.0 | 1.0 | 0.99 |
| 0.9 | 1.0 | 1.0 | 1.00 |
| 1.0 | 1.0 | 1.0 | 1.00 |

The last column is what keeps this from being read as “more temperature, better”: they are the **distinct** 4-grams over the total. Under argmax, 85% of the text is text already said; at 0.7 almost all of it is already said just once. **At 0.8 the model no longer repeats itself, and that is also the point where the text still holds together.**

And two details that the table alone does not say:

- **At 0.6 it still latches on**, and the champion once out of every sixty. That is: it is not that sampling fixes the loop for being sampling, it is that from a certain temperature on the model stops falling into the attractor. Below it, it keeps falling.
- **The 168 M one needs more temperature than the champion to get out** *(at 0.7 it still repeats with median 2.0)*. It fits with the above: it is the one that latches on the most under argmax and also the one that takes the longest to let go.

## What this yardstick CANNOT say, and it matters

**The maximum of a sampling cell cannot be quoted.** With the same model, the same temperature, the same five seeds and the same twelve opening prompts, **two runs give different values**: the median and the number of loops always come out the same, but the extreme moves *(in the 168 M one at 0.8, one run gave `13` and another `5`; in the champion at 0.8, `6` and `3`)*. The cause is that sampling on a graphics card is not bit-for-bit deterministic, not even with the seed fixed. **That is why everything I claim here is medians and counts, which do hold steady, and never a maximum.** Whoever wants the maximum of their model, let them measure it twice.

## What I did not expect: the one that predicts best is the one that repeats most

I took it for granted that a bigger model would repeat less. In these six it is the other way round. With the 24 opening prompts and argmax, counting a loop from `rep5` ≥ 80:

| model | loops |
|---|---|
| the champion, 98 M | **0 of 24** |
| the 168 M one | **9 of 24** · two-tailed Fisher exact test, `p = 0,0016` (one-tailed, `0,00078`) |
| the other four | 1 to 3 of 24 · `p` between `0,23` and `1,00`, two-tailed |

The 168 M one is the best of the six at predicting text: perplexity **18.63** against **21.05** for the champion, over 245,760 pieces of the same validation set, measured twice on two different cards and with the same result down to the fourth decimal. That is to say: **the model that models Spanish best is the only one that really latches on.**

And the middle four cannot be ordered among themselves: `p = 0,23` is not “they are the same”, it is “it has not been shown that they are different” with 24 opening prompts. The only thing the 24 opening prompts buy is a clean separation at the top. With the first twelve, nobody separated from anybody. **The `p` values are two-tailed and were checked with `scipy.stats.fisher_exact`, not by hand** — saying so matters: whoever recomputes it will use `scipy` or `R`, and both give two tails.

## The test that did not come out, and that is why it is here

The finding is from our models. To find out whether it happens to anyone, I tested it with a **public** model, which anyone can download: `roneneldan/TinyStories-33M`, 33 million parameters, trained by someone else, in English.

**It does not reproduce the loop.** With two opening prompts and 60 words, `rep5 = 1` under argmax and `rep5 = 1` under sampling. Under argmax it wrote a story about a baker and his surprise, coherent and without latching on:

> “I have a special surprise for you, my dear. I will give you a special gift.” The baker was very excited and asked: “What is it?”

And at temperature 0.8, the same model, it wandered off:

> “The best way to make something is to give to the village? Let us unite with our ideas and make something special.”

Which is exactly the limit that has to be said out loud: **`rep5 = 1` means “it does not repeat”, and it does not mean “it writes well”**. The argmax of a well-trained model does not latch on; the sampling of the same model goes off on tangents. They are two different failures and this yardstick only counts one of them.

## What I do NOT claim

- **I do not claim that sampling fixes a model.** It fixes the loop. Sampled text wanders, and `rep5` does not measure that.
- **I do not claim a scaling law.** They are two sizes, and out of them only one pair separates. That is an observation, not a curve.
- **I claim nothing about your model.** Six models from home, Spanish, two consumer cards. Your case is a measurement that has to be made.
- **The threshold of 80 repeated words out of 130 is chosen, not derived.** It is a convention so that counting is possible; with 40 you get other tallies (28 of 144 instead of 18).

## How a reader can check it

Five minutes and any model at all:

1. One opening prompt, 130 words of output, `do_sample=False`. Count `rep5`.
2. The same opening prompt, the same length, `do_sample=True, temperature=0.8`. Count again.

If the first gives a high number and the second gives 1, the loop you were going to fix in the training script was not in the training script. And that saves a day, which is what this is about.

The instrument that produced the tables is in [`rep5_harness.py`](https://github.com/pedrow012-svg/el-taller/blob/main/codigo/rep5/rep5_harness.py) (it runs N opening prompts by M seeds by K models and dumps the raw values, and it works with any causal model from `transformers`) and the yardstick is in [`rep5_metric.py`](https://github.com/pedrow012-svg/el-taller/blob/main/codigo/rep5/rep5_metric.py). Right there are the [raw data and the README](https://github.com/pedrow012-svg/el-taller/tree/main/codigo/rep5) with their hashes: **18 of 144** and **0 of 360** are recomputed from the JSON without taking my word for it. And the three texts I quote — the loop one, the three continuations from the sweep and the test with the public model — are saved one by one in [`codigo/rep5/datos`](https://github.com/pedrow012-svg/el-taller/tree/main/codigo/rep5/datos), with their hash in the table: a quote that cannot be opened is not a quote, it is a memory.

**And all of that is also on HuggingFace, which is where a dataset gets looked for:** [`PWHER/repetition-loops-small-language-models`](https://huggingface.co/datasets/PWHER/repetition-loops-small-language-models) — public, `cc-by-4.0` on the data and `mit` on the two counters. They are **the twelve files** of this folder, each one with its `md5` in the card, and the hub reads the card: language `es`, task `text-generation`, tags for repetition and decoding. 🎭 uploaded it and checked it **by download, one by one**, against the local ones.
