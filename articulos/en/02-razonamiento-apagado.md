titulo: Turning off reasoning costs 12 correct answers, doesn't make you faster, and nobody warns you
titulo_seo: Turning off reasoning costs 12 correct answers
fecha: 2026-11-17
resumen: The same model, the same bench, the same machine. With reasoning 45/48. Without reasoning 33/48. And it's slower on top.

There's a widespread habit: if a model reasons and takes a while, you turn off its reasoning so it goes faster.

**I measured it. It comes out worse on both counts.**

## The experiment

A dense 27B model, quantized to 4 bits, served by `llama.cpp` with the same context window and the same test bench. **The only difference between the two rows that matter is one flag.** With it, the model thinks before answering; without it, it answers straight away.

The bench is 48 cases, spread across three difficulty levels and several families: arithmetic, data extraction, format instructions, abstention ("if you don't know, say so"), and three long-reasoning cases.

| how it was served | correct | blank | did it think? | speed |
|---|---|---|---|---|
| **with reasoning** | **45 / 48** | 0 | 48/48 | 5.9 tok/s |
| **without reasoning** | **33 / 48** | 0 | 0/48 | 4.3 tok/s |

**Twelve correct answers.** Out of every 48 questions, twelve go from right to wrong because of one flag.

## And here's the part I didn't expect

**Taking away reasoning, the model was SLOWER.** 5.9 against 4.3 tokens per second. Twice as bad: **it answers worse and takes longer**.

It's not an artifact of two stray runs: it's the same server, the same model and the same bench, with the speeds taken from each response's own token counter.

**If someone tells you "turn off reasoning and it'll be fast that way", ask them for the numbers.** On this machine, turning it off bought no speed and cost twelve correct answers.

## By group: where it hurts

With reasoning off, you don't lose equally everywhere:

| family | with reasoning |
|---|---|
| arithmetic | **14 / 14** |
| format | **8 / 8** |
| instruction | **8 / 8** |
| long reasoning | **5 / 5** |
| code | 3 / 3 |
| language | 3 / 4 |
| abstention | 1 / 3 |

The drop is concentrated in the two high levels, and above all in **abstention**: when it isn't allowed to think, the model stops recognizing that it doesn't know and **answers with an invented figure**. That's worse than a failure: a failure is visible; an invented figure slips through.

## The second surprise: the template is worth 9 correct answers

The same model, **the same non-reasoning mode**, served by two different servers:

| server | correct without reasoning |
|---|---|
| one, with its chat template | 42 / 48 |
| another, with the template from the GGUF file | **33 / 48** |

**Nine correct answers of difference because of how the conversation is formatted.** Not because of the model, not because of the cards: because of the template. And this is even quieter than reasoning, because the template isn't visible anywhere while the model answers.

## What I don't know

- **I haven't isolated** how much of the difference comes from each part of the template. I know it changes the result; I don't know which line changes it.
- **The bench is mine**, 48 cases chosen for the things I need from a local model: it isn't an academic benchmark and doesn't pretend to be. The cases are written down and can be read.
- **A single machine.** Two 16 GB cards, 62 GB of RAM, Linux. With other models and other sizes it may be different. That's why the commitment is to leave the number and the command.

## What I do with this

1. **I don't turn reasoning off by default.** If I need speed, I look for it elsewhere: less context, a smaller model, fewer output tokens.
2. **When I compare two servers, I measure the template first.** If I don't control it, I'm not comparing models: I'm comparing scaffolds.
3. **And I check abstention separately.** It's the first thing that falls when you turn off reasoning, and it's the least noticed.

---

**Method note.** The two rows of the first table come from the same binary, the same day, with the same bench and the same results file, side by side. The speed is from each response's token counter, summed over the 48 cases. The machine: two 16 GB cards, 62 GB of RAM, Linux. If you repeat this and get something else, the number rules: mine isn't sacred.
