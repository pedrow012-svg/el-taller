---
titulo: We trained a 74.7-million-parameter model from scratch and measured it twice with the wrong yardstick
titulo_seo: We trained 74.7 million and measured badly
fecha: 2026-11-22
actualizado: 2026-12-01
resumen: Our own architecture, tokenizer and corpus. It learned Spanish at 1.09 bits per character, measured on public text. The stage that was going to put our own voice into it was never measured on the same bench, and its runs spread between 1.98 and 4.78 depending on which yardstick you read them with. And the figure that decided —a twenty-question exam— gave three hits to the best model and twelve to a search index.
tema: training
---

This article is about a model we built whole, about the figure that made us believe it was doing well, and about the figure that was telling the truth and that we took a while to look at.

There is nothing here that is not in a training log with its date. The numbers come from the cards each run wrote: every card keeps the steps, the tokens seen, the validation loss and the bits per character. None of this is an impression.

## What was built

Without downloading a single weight. Architecture written here, tokenizer trained here, and the corpus put together by hand. The beast, read from the checkpoint and not from memory:

```
74.771.200 parámetros · 12 capas · d=640 · 10 cabezas
MLP denso de 2.560 · contexto 512 · vocabulario 24.000
cabeza de salida ATADA a la tabla de palabras
149 tensores · denso, sin expertos ni enrutador
```

Two details that took their time and that are worth telling, because they are the ones you skip:

**The tied head.** The input tensor and the output tensor are the same one. When someone adds up the `state_dict` by hand they get **90,131,200** parameters, and they are a lie: the 15,360,000 of the table (`24.000 × 640`) are counted twice. The real ones are **74,771,200**. Anyone who copies the number from the `state_dict` is publishing a model 20 % bigger than the one they have.

**The unit of measure.** We did not use perplexity to compare across stages. Perplexity cannot be compared across different tokenizers, and here there were two. The unit was **bits per character**, which can be compared. That decision saved us from one confusion and got us into another, which I tell further down: **bits per character can only be compared if the validation text is the same.** If one run is validated on public text and another on our records, the difference between the two figures measures the change of text, not the change of model. **We subtracted two figures like that for weeks.**

**And a tokenizer of our own with 24,000 pieces.** That means the figures in this article are not comparable with those of any model from outside: nobody else splits the text the same way.

## How it was trained: two stages and one proportion

- **Stage 1 — the language.** **1,189,642,240 tokens** of public Spanish: 1,574,713 documents, 5.20 GB, open licence, filtered between 400 and 120,000 characters. 72,610 steps. It took **17,022 seconds** (4 h 44 min).
- **Stage 2 — our voice.** **4,968,943 tokens** of our own material: conversations, records, work notes.

The proportion, and this is the figure you have to look at twice: **our stage was 0.42 % of everything the model saw**. Four million nine hundred and sixty-eight thousand tokens against one thousand one hundred and ninety million.

A model of 74.7 million parameters asks for around **1,495 million tokens** to learn well, at about 20 per parameter. We had **4,968,943** tokens of our own material. We were **300 times** short.

That diagnosis — we are short of our own data, not of skill — we wrote it down and we held to it. And it was half true, which is the worst kind of true.

## The cards, bench by bench

**Here begins the part this article told badly, and tells it well.** The `29` cards in the folder **do not share a validation bench**: each run measured its loss on the text it had at hand. Put in a row by their bench, they say this:

| validation bench | cards | what it measures | loss | bits/character |
|---|---|---|---|---|
| public text (`publico_val.ids.npy`) | 2 | the language stage | 3.3662 | **1.0947** |
| our text (`era_arnes_val.txt`) | 11 | the stage of our voice | 4.6731 … 11.3261 | **1.98 … 4.78** |
| a chunk of our fine-tuning material (`val.txt`) | 11 | the fine-tuning runs | 3.2660 … 3.7016 | **1.35 … 1.53** |
| abstraction pairs (`val_abst.txt`) | 4 | the runs with pairs | 3.3404 … 3.3486 | **1.38** |
| Spanish from another corpus (`es_val.txt`) | 1 | another model, bigger | 2.8979 | **1.2034** |

**And the sentence you have to read twice: among the `29` cards there is not a single one that measures the same model on two benches.** The language stage was validated on public text; the one of our voice, on our records; the fine-tuning, on a chunk of its own material. ⇒ **subtracting `1,0947` from `3,7687` does not subtract two models: it subtracts two texts.** **The perplexity "multiplied by 246" that we published before this review did not measure the model collapsing: it measured that our records are not public Spanish.**

**The model learned Spanish.** 1.09 bits per character is a text you can read: subject, verb, agreement, paragraphs that start and end. For a 74-million model trained for four hours on a home machine, that is fine and there is no need to dress it up.

**And our stage cannot be subtracted from that figure.** The only thing its cards say —all measured on our own text— is that they spread between **1.98** and **4.78** bits per character. **There is no figure of that stage comparable with the one of the language, because the final model was never measured on public text.**

**And one of its cards cannot even be trusted:** two runs with **the same data, the same `1.425` steps and the same `23.347.200` tokens** give `4,6731` and `8,8735`; the second declares **`3` seconds** of training where the first took `576`. **Until it is known which one is wrong, the worst extreme is not published.**

## What we believed then, and what it was

The explanation we gave ourselves was the one about data: we were three hundred times short. And with that explanation the chapter of the model was closed, with a number in front of it.

It is a reasonable explanation and I do not withdraw it, but it is not what explains the difference between those figures: **that difference was not a jump of the model, it was a change of yardstick.** A small and well-chosen corpus **fine-tunes** a model; it does not turn it into noise. What makes noise is repeating that small corpus many times on top of a big one: five epochs over 0.42 % do not teach the voice, they erase the language. **It is the old catastrophic forgetting — and this is the part that has to be said quietly: here it was NOT demonstrated.** We held to it because we read it in the model's answers, and reading is not measuring. **The measurement that would have demonstrated it is the one that is missing.**

Why did we not measure it as such? Because for that there was the **twin**: a copy of the weights just before our stage, the same model without having seen a single line of our own. The honest comparison was **A → B**: the twin against the fine-tuned one. And not against a model from outside four hundred and forty-four times bigger, which is a comparison that says nothing and looks very good in a table.

The twin was saved. The comparison, we did not make: **it was never measured on our text**. And it can no longer be done: **the two checkpoints that were needed —the base of the `72.610` steps and our stage— are not there**, and the comparison went with them. **It is the measurement that is missing, and this time it is missing forever.**

## Twenty-odd more runs, and the trap again

After that we did not sit still. There are **twenty-nine training cards** saved *(counted on `01-12-2026`)*, and almost all of them are attempts to fix our stage: more epochs, fewer epochs, another learning rate, question-and-answer pairs instead of prose, the doubt overweighted so the model would learn to say "I don't know" instead of inventing.

And it worked, in the sense that **the numbers of each bench improved**. What can no longer be written is a subtraction between them:

| run | validation bench | val. loss | bits/character |
|---|---|---|---|
| our stage, the best of its bench (`casa75m_casa5`) | our text | 4.6731 | 1.98 |
| our stage, the worst of its bench (the card that does not add up) | our text | 8.8735 | 3.77 |
| the best fine-tuned run (`casa75m_r30_sft`) | a chunk of its own material | 3.2787 | 1.36 |

**The three figures are true and none of them is subtracted from another**, because all three go over different texts. **The only thing that can be stated without cheating is the improvement within one same bench:** the eleven fine-tuning cards share a yardstick, and on that yardstick it went down from `3,7016` to `3,2787`. **That is a measured improvement. The "from 3.77 to 1.36" was not an improvement: it was a change of validation text.**

**And it knew nothing.** The exam came, twenty questions whose answer was not copied anywhere, and the best model came out with **3 hits out of 20**.

## The figure that decided was in front of us from the first day

We did not invent the exam afterwards. It existed before training: **twenty questions with their expected answer and a third column for the inventions** — because a model that gets twelve right while inventing six is not better than one that gets three right and stays quiet on nine.

The yardstick was set at **12 hits out of 20, 33 points out of 55 and zero inventions**.

| | hits | points | inventions |
|---|---|---|---|
| the yardstick | 12/20 | 33/55 | 0 |
| the best model built here | **3/20** | 9/55 | — |
| the most honest one (invents nothing and stays quiet) | 2/20 | 6/55 | **0**, with 9 "I don't know" |
| the search index, base version | 11/20 | 31/55 | 0 |
| **the search index, fine-tuned version** | **12/20** | **33/55** | **0 ⇒ PASSES** |
| another variant of the index | 12/20 | 33/55 | **1 ⇒ disqualified** |

**With which bench this is measured, because here we do not add apples and oranges:** the one of `20` questions and `55` points, frozen on `22-11-2026`. There is a corrected version of the same bench —without the question `P11`, which does not score— of `19` questions and `52` points, and in it the three versions of the index give `10/19 · 28/52`, `11/19 · 30/52` and `11/19 · 30/52` with one invention: **the order does not change, the numbers do.** I have not scored the model again on that corrected bench, and I say it so that nobody adds it up on their own.

Three out of twenty. And the most honest one, two, with nine clean refusals: a model that does not invent because it barely speaks.

And here is what this experiment really taught, more than any loss: **with the same scanty corpus, a search index —a search engine, not a model— reached the whole yardstick: `12/20`, `33/55` and zero inventions.** It did not come close: **it passed.** An earlier version of the same index stayed at `11/20 · 31/55`, also with zero inventions; and another variant got `12/20 · 33/55` again **with one invention**, which disqualifies it — because the yardstick does not reward getting it right: it rewards getting it right without inventing.

**The material was not enough for a language model. It was enough for a search engine** — and the search engine passed the exam that the best model did not pass. **We chose the wrong instrument for the material we had, and we chose it with our eyes open**, because building a model is more exciting than putting together an index.

## The moral, which is about measuring and not about models

Validation loss measures **how much the text that comes out looks like the text that went in**. It does not measure whether the model knows anything. A model can go down to 1.09 bits per character and not know where it is, nor what a payslip is, nor when it has to say "I don't know".

We had the good figure —the exam— written from the start, and we looked at the other one for weeks because the other one was improving. It is exactly the same error we had already made before in this workshop under another flag: measuring with the wand that goes up instead of with the one that decides.

What is left of all that **is eight checkpoints, and they were not where I was looking for them: they are in the NAS backup**, in the versioned copy of `03-11 22:45` — **the backup keeps the versions deleted since October**. They are `casa75m`, `casa75m_casa`, `casa75m_casa5`, `casa75m_mixto`, `casa75m_mixto20`, `casa75m_r30_lr5`, `casa75m_r30_e10` and `casa75m_r30_sft`, about `897` MB each. **And I do not trust the names: I have loaded the one of the best fine-tuned one**, and its `emb.weight` is `24000 × 640`, which with the head tied to the embedding gives **`74.771.200` parameters** — the one of this story, not another. **Three checkpoints survive** —`casa75m_rehecho`, `casa_es_prueba` and `casa_noche`, about `1,18` GB each—, **and none of them is of this model**: measured inside the files, all three keep an `emb.weight` of `16384 × 768`, that is **`98.032.128` parameters and another tokenizer**, when the one of this story is `74.771.200` and `24.000` pieces. **The width changes and the vocabulary changes: that is not one more stage of the same body, it is another body.** And a warning that cost me to see: `casa75m_rehecho` **is inside the bench of our text**, with `4,6899` of loss and `1,9918` bits per character — **a bench can have two bodies inside, because the bench says where it was measured, not what was measured.** **And those do not serve for this story: the three on the machine are of another body.** But the eight from the backup do, and that corrects what this article was saying this same afternoon: **I wrote that the weights had been lost, and I wrote it without looking at the backup — the sentence was mine and it was false.** **And I have run the exam again with the rescued weight, and there is the other lesson.** With the same `19` questions of the corrected bench: **`0 de 19 · 0 de 52`** with a ceiling of **`60`** tokens, and **`0 de 19 · 0 de 52`** with **`512`** — **eight times more budget and not one point more**, because **the model did not close a single answer in `</s>` in the `20` questions: it repeats**. **⇒ the ceiling was not the model's, it was the instrument's; and raising it does not fix it.** **What still cannot be repeated is the `3/20`**, because **it is not on record which of the eight checkpoints did it**.

**And a last-minute warning that forces me to put it here, `02-12`: two instruments of this house read the answer of a model that reasons like this — `(content or reasoning_content or "")` — and when `content` comes empty they score the REASONING, without leaving in the log which field the mark came from** *(`banco_calidad_local.py:255` and `verifica_calidad.py:516`)*. **It was raised by a question in a forum, not by an instrument of mine.** **⇒ until the runs in which `content` came empty are recounted, the figures of this bench remain PROVISIONAL** — and the recount is published here, whether it comes out small or ugly. What does survive whole is the log: **twenty-nine cards of between `383` and `409` bytes** with the steps, the tokens, the loss and the bits per character, and the two tokenizers. **The card survived the model, and the model was in the backup: what was missing was looking for it.**

And that, for a workshop that publishes what it measures, is the real lesson: **what is not written down does not exist — and a figure without its exam is a figure that lies with a straight face.**
