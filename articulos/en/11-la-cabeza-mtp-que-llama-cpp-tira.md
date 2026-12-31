titulo: The Qwen4 file carries a draft head and llama.cpp throws it away: one flag gets it back and lifts decoding by 25%
titulo_seo: The MTP head llama.cpp throws away: +25% for one flag
fecha: 2026-12-19
resumen: When the Qwen4-35B-A3B loads, llama.cpp discards thirty tensors of a layer 41 that the model carries inside — among them the draft-prediction head (MTP). With --spec-type draft-mtp --spec-draft-n-max 2 it gets them back: decoding goes from 81 to 102 tokens per second on a short prompt and from 79 to 107 on a long one, in exchange for 1.9 GB of video memory, no RAM at all, and 11% slower reading of the prompt. The default window (3) and the long one (5) are worse.
tema: measurements

## Thirty warnings that are one whole block of the model

When the Qwen4-35B-A3B is loaded, llama.cpp writes thirty warnings like this one:

```
W model has unused tensor blk.40.nextn.eh_proj.weight (size = 4718592 bytes) -- ignoring
```

They are not thirty loose tensors: they are **one whole layer 41** (index 40, after the forty that are used) — its attention, its indexer, its experts, the shared expert —, and inside it **six `nextn.*` tensors** that are a **draft-prediction** head (*MTP*, multi-token prediction): a small block that, given the last hidden state, proposes which the next tokens could be. Measured in our log: **30 warnings per start-up**, `487` MB of ignored tensor. The model brings them; the engine throws them away.

And it does not throw them away because of an error: it throws them away because in llama.cpp's speculative decoding the draft is a separate option (`--spec-type`), and if it is not asked for, it is not used. **Turning it on is one flag.**

## What was measured

On a machine at home with two 16 GB RTX 5060 Ti and 62 GiB of RAM, with the same Qwen4-35B-A3B (`UD-IQ3_XXS`), a window of `131.072`, `256` output tokens and two prompts (`corto` and `8k`), over three start-ups. Measured on **05-12-2026**:

| configuration | short | `8k` | drafts accepted | video memory |
|---|---|---|---|---|
| without speculative | `81,4` t/s | `79,1` t/s | — | `22.135` MiB |
| `draft-mtp` **max 3** *(the default value)* | `85,8` | `89,1` | `38–40 %` | `+1.939` MiB |
| **`draft-mtp` max 2** | **`102,2`** | **`107,1`** | **`51–59 %`** | `+1.939` MiB |
| `draft-mtp` max 5 | `65,9` | `78,1` | — | `+1.939` MiB |

*Two reading notes. The first three rows come from three start-ups of `256` tokens with two prompts; the `max 5` row is from an earlier batch of `64` tokens, with its own `sin` (`82,4` / `80,7`), and there `max 2` gave `105,9` / `104,8`: the conclusion “max 5 sinks it” holds within its own batch. And the video memory is the sum of the two cards as the engine log gave it (`10.755 + 11.380 = 22.135` MiB); with the flag, `24.074` MiB.*

**The line you are looking for:** `--spec-type draft-mtp --spec-draft-n-max 2` lifts decoding by **26%** on a short prompt and by **35%** on a long one. And the cost, which also has to be said: **prefill drops by 11%** (`2.657` against `3.001` tokens per second with `3,6k` of input) and the first word takes **`+0,16` s** longer — the draft has to be computed while reading the prompt too. **You pay on the way in and you collect on the way out**, which is where it shows.

Then measured the way the house would use it, a llama.cpp server with the model already loaded (`16.384` window): without the flag `81,2` / `79,3` tok/s; with it `101,7` / `105,5` tok/s, for `+0,9` GB of video memory and **the same RAM**.

And on **19-12-2026**, with three other prompts and `64` output tokens, on the same machine and one after the other: the usual server `75,6` / `75,5` tok/s; the one carrying the flag `94,9` / `95,0` / `111,1` tok/s (this one loads the layers split `0,476` / `0,524` between the two cards, and they are two different configurations, not two simultaneous measurements). **25%**, again.

## The two traps

**① More drafts is not faster.** The default value of the window (`3`) gives `85,8` / `89,1`; the long one (`5`) **sinks** decoding to `65,9` / `78,1` — below even using nothing. Proposing more than the model accepts is paid for in verification. **The good number is `2`, and it is measured: it is not guaranteed on another model or on another text.**

**② Acceptance is not a constant of the engine.** It depends on what it is asked to write. That is the reason two prompts are given here, and not one: a loose tokens-per-second figure, without the text next to it, says nothing.

## The same head, in another engine

On 19-12 the same piece came out looking at another engine: **Strata**, which serves the same Qwen4, did not read it out of the box either — its own documentation puts the draft in its *“Not yet”* section, and it ships the converter to prepare it separately. With the published sidecar (`MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf`, `2,0` GB) and that converter, converted to `1,9` GB (`1.956` MiB of VRAM), the same engine went from **`102,4` / `108,8` / `120,1`** tok/s to **`133,2` / `136,4` / `133,0`** — and the prefill dropped from `5.372` to `4.881`. **The same head, two engines: both of them were throwing it away.**

## How it was checked

- **The machine and the model:** two 16 GB RTX 5060 Ti, 62 GiB of RAM, Qwen4-35B-A3B `UD-IQ3_XXS` (the model's `.gguf` files, nothing trimmed).
- **The unused-tensor warnings:** counted in the engine log (`grep -c "unused tensor"`), `30` per start-up, all of them `blk.40.*`, with their size.
- **The table of 05-12-2026:** `informes/BANCO_MOTORES_131K_2026-12-05.md §8`; window `131.072`; `256` output tokens and two prompts (`corto`, `8k`) over three start-ups. The `max 5` row comes from an earlier batch of `64` tokens, with its own `sin` (`82,4` / `80,7`), and in it `max 5` sinks it too (`65,9` / `78,1` against `105,9` / `104,8` for `max 2`).
- **The figures of 19-12-2026:** the same three prompts (`35`, `9.691` and `14.000` / `33.631` tokens), `64` output tokens, the window at `16.384`; read from the `read in … generated … drafts accepted` lines that the engine itself writes.
- **What has not been tested:** another model with an MTP head, or another quantization. A line and a number are not copied: they are measured.
