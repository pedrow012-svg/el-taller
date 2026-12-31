titulo: The model we wrote off as bad was the best. I measured it with the wrong flag
titulo_seo: The model we wrote off as bad was the best
fecha: 2026-11-17
resumen: We scored it 36/48 and discarded it. With reasoning on and another engine it gives 45/48 and runs twice as fast. Three times the same mistake in one day.

This article is a mistake told in full, because mistakes are better told than successes.

## The case

A large model, in an aggressive 2-bit quantization (66 GB). We tested it and it scored **36 out of 48** on our bench. The verdict I wrote was: *"it only revives whoever has already lost"*. **Discarded.**

That verdict had two things wrong with it, and neither was the model.

## Mistake 1: I turned off its reasoning

Models that reason spend tokens thinking before answering. They're turned off with a flag to save time, and it's a widespread habit.

**The measurement was made with that flag on.**

The same bench, the same day, with reasoning on:

| | correct |
|---|---|
| reasoning **off** | 36 / 48 |
| reasoning **on** | **45 / 48** |

**Nine correct answers because of one flag.** And not only that: turning it on, the speed **went up** (from 2.7 to 47.4 tokens per second), because the other engine moved the model's experts between memory and card in a much worse way.

## Mistake 2: I changed engine and flag at the same time

And here's the methodological error, the one I want to leave written down:

**I changed two things at once and blamed a third.**

- I changed servers (for deployment needs).
- Reasoning stayed off (out of habit).
- **And the verdict went to the model**, which was the only thing that hadn't changed.

It's the classic measurement error: **two variables moved, one conclusion**. And on top of that the conclusion sounded reasonable — "it's a 2-bit quantization, of course it's bad" — which is the kind of explanation you accept without checking.

## The full table, with the same yardstick

Same bench of 48 cases. Same machine: two 16 GB cards, 62 GB of RAM, Linux.

| engine | correct | speed | window |
|---|---|---|---|
| **the same model, with reasoning and a good engine** | **45 / 48** | **47.4 tok/s** | 131,072 |
| a dense 27B model, with reasoning | 45 / 48 | 5.9 tok/s | 8,192 |
| **the engine we had in production** | 42 / 48 | 43.6 tok/s | 147,456 |
| the 27B model without reasoning | 33 / 48 | 4.3 tok/s | 8,192 |
| the 2-bit model, with the wrong flag | 34 / 48 | 2.7 tok/s | 131,072 |

**The one that was headed for the trash is the one that wins.**

## What this taught me, and it cost me six hours

1. **Before blaming the model, check the flags.** Reasoning, the chat template and the context size change the result more than the model itself. On this same day, those three factors cost me 12, 9 and 9 correct answers respectively.
2. **One variable at a time.** If you change server and flag, you don't know which of the two sank your number. And what you learn doesn't help next time.
3. **The plausible explanation is the trap.** "It's a 2-bit quantization" explains the result perfectly… and it was false. **An explanation that fits isn't an explanation that has been checked.**
4. **A badly measured number costs more than having no number**, because a badly measured one gets believed. With 36/48 in hand I came close to throwing away the best engine in the house.

## What still stands

**The bench wasn't wrong.** The 48 cases measured what they had to measure, with their results file and their date. **The one who was wrong was me, choosing what was happening to the model.**

And that's why the bench is useful: **when the flag changed, the number changed, and the results file proves it.** If I had trusted my impression, today I'd still be saying that model is bad.

---

**Method note.** The two rows for the same model come from the same bench, the same day, with the same machine and with the results files saved. The difference between them is the reasoning flag and the server that serves it. The bench is 48 cases written by us, with the three levels and the families in view, and it isn't an academic benchmark: it's what we need from a local model. If you repeat it and get something else, the number rules.
