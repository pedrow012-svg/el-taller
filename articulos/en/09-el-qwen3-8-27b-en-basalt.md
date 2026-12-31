titulo: Running Qwen3.8-27B on Basalt over two 16 GB cards: what it costs, what it gives, and the two traps
titulo_seo: Qwen3.8-27B on Basalt with two 16 GB cards
fecha: 2026-11-30
resumen: A 27B model quantized to NVFP4, served by Basalt v0.5.6 over two 16 GB cards. Measured twice on our machine the same day: the port answers in seconds, it writes between 35 and 49 tokens per second depending on what it is asked, it takes between 19.5 and 22.4 GiB of video memory and leaves about 10 GiB free. With the two traps that cost you an afternoon if they are not written down.
tema: measurements

There is a difference between having a 27B model and **being able to use it**. The file on disk costs nothing; what costs is that it starts, that it fits, that the name you call it by is the one it recognizes and that the machine does not run out of air. This is **our concrete experience**, with the numbers in front, so that whoever reads it can compare with theirs.

## What is in the drawer

- **The engine:** `BASALT v0.5.6`, a binary at `~/.imperio/basalt/bin/basalt-v0.5.6-linux-x64/bin/basalt`.
- **The model:** `Qwen3.8-27B-QUASAR-NVFP4`, a pack of **20 GB**. NVFP4 quantization: four bits per weight, NVIDIA's format for new cards.
- **The machine:** two **RTX 5060 Ti of 16 GB** each and 62 GiB of system memory. No servers: two consumer cards.
- **How it is started:** with a user unit, `basalt-local`. It is switched on by hand when it is going to be used.

## The start-up, as it is written

All the mystery fits in one line, and that line is in `~/.imperio/basalt/arranca.sh`:

```
basalt serve Qwen3.8-27B-QUASAR-NVFP4.basalt \
  --gpu 0,1 --max-context 32768 --kv int8 \
  --vision dynamic --port 8100 --reasoning-effort none
```

And before that line, what almost nobody writes in a tutorial and is what makes it start: **the path to the CUDA 13 libraries**. Without `LD_LIBRARY_PATH` pointing at `cuda-13.0`, the binary does not find what it needs. The script sets it by itself, and that is why it works.

Translated: **the two cards at the same time** (`--gpu 0,1`), **32,768 of context**, **the attention cache in `int8`** so it does not eat the memory, **vision enabled** and **reasoning off**, which in a model like this is the difference between answering and staying there thinking.

## What was measured, on this machine

The engine was started, the same question was asked three times in a row and the times **that it gives itself** in its answer were read, not an outside stopwatch. **And it was measured twice the same day, with different questions, because the speed depends on what is asked of it:**

| measurement | question | output | tokens/s |
|---|---|---|---|
| 1st (afternoon) | short and closed | 27 tok | 46.1 · 47.4 · 48.9 |
| 2nd (night) | «¿qué es un enlace duro?» | 36 tok | 34.6 · 35.8 · 35.8 |

The second one also measured **how many drafts of the speculative decoder were accepted: 16 out of 48**. In the first one, 38 out of 49 were accepted. **It is not that the engine was suddenly faster: it is that the text lent itself more.** It goes in front because, without the question next to it, a figure of tokens per second says nothing.

- **The port answers in seconds:** 8 in the first measurement, 4 in the second. The first response arrives after loading the pack.
- **Reading the prompt goes at 258 tokens per second** in the first measurement (25 tokens in 97 ms) **and at 238.6 in the second** (22 tokens in 92.2 ms).
- **The video memory it takes:** in the first measurement, 11,273 MiB on card 0 and 8,254 MiB on card 1 ⇒ **19.5 GiB between the two**. In the second, 13,346 and 9,050 ⇒ **22.4 GiB**. **The memory the engine asks for is not the same on every start-up**, and of the 32 GiB of the machine **about 10 GiB are left free** in the worst case (12.5 in the best).
- **The answer was identical all three times**, with `temperature: 0`. That does not prove the model is good: it proves the engine is deterministic when it is asked to be.

And a warning about method that came out of here itself: **one shot is not a measurement.** In a test with the longer prompt the engine gave **130.5 tokens per second**, two and a half times as much. It is not that it was suddenly faster: it is that **it accepted 38 of 49 drafts** of the speculative decoder. **That figure has not been reproduced again and it goes here as a warning, not as data.** Whoever publishes the good figure from a single shot is publishing luck.

## The two traps

**① The model name has spaces.** It is called `Qwen3.8-27B QUASAR NVFP4`, with spaces. If you call it with hyphens —`Qwen3.8-27B-QUASAR-NVFP4`— the engine answers, textually: *«The model does not exist»*. The pack on disk does have hyphens; **the identifier that serves, does not**. It is checked in a second with `curl -s http://127.0.0.1:8100/v1/models`.

**② The port is `8100`, and you have to know it before believing a silence.** The number is chosen by the script that starts the engine, not by the client that asks it. A client pointing at another port gives no error: **it gives silence**, and from outside that looks like a dead engine. If something does not answer, the first thing is to look at which port it is really listening on —`ss -ltnp | grep 8100`— and not the one you remember.

## What whoever tries it takes away

- **With two 16 GB cards there is room for a 27B at four bits**, and **between 10 and 12.5 GiB** are left over for the rest of the machine, depending on what the engine asks for on that start-up.
- **The start-up is a matter of seconds, not minutes**, as long as the CUDA libraries are in their place.
- **The speed depends on the work:** short and closed answers go at **between 35 and 49 tokens per second** depending on what is asked and how much the decoder gets right; when it gets a lot right, it goes up quite a lot more. **A figure alone says nothing if it is not said how it was measured.**

**How all this was checked, and by whom.** The two measurements are from **30-11-2026**: the first in the afternoon, the second at `23:10` with the engine just started and the cards empty (397 MiB and 5 MiB before switching on; 397 and 5 after switching it off). **The name with spaces and the error of the hyphens were checked in the second one**: `/v1/models` returns `Qwen3.8-27B QUASAR NVFP4`, and asking for `Qwen3.8-27B-QUASAR-NVFP4` the engine answers `The model 'Qwen3.8-27B-QUASAR-NVFP4' does not exist`. **The three answers with `temperature: 0` came out identical word for word.** What **has not** been reproduced is the figure of `130,5` tokens per second.
