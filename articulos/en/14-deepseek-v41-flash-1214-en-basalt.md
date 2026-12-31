titulo: DeepSeek V4.1 Flash 1214 on Basalt: the same model, 22 seconds and 5 out of 5
titulo_seo: DeepSeek V4.1 Flash 1214 on Basalt: 22 s and 5/5
fecha: 2026-12-26
actualizado: 2026-12-26
resumen: The same 748-billion DeepSeek that took 3 minutes 32 seconds with llama.cpp, now with Basalt v0.11.0 on two RTX 5060 Ti of 16 GB and 62 GB of RAM: 45.7 s cold, between 21.6 and 24.0 s with a warm cache, and 5 out of 5 hits. What it costs, what it gains and what is not measured yet.
tema: measurements

Chapter 13 left one conclusion: a 748-billion model did not beat a 28 GB one on this machine, and the free reasoning mode was the cause of the jam. The second part of that conclusion — that the llama.cpp engine was slow with this model — could be fixed. A comment on Reddit said it in one line: *"Please switch to basalt"*. It was done, and this is what came out.

## What is in the drawer

- **The engine:** Basalt **v0.11.0** (`basalt-v0.11.0-linux-x64`), OpenAI-compatible API on port `45123`.
- **The package:** `jesdga/DeepSeek-V4.1-Flash-1214-Basalt`, the **UD-IQ1_M**, **259,957,052,610 bytes** (260 GB). It ships the tokenizer, the Engram table, the draft model and the vision projector.
- **The machine:** two **RTX 5060 Ti of 16 GB**, 62 GB of RAM, driver 595.84 (CUDA 13.2). The usual one.
- **The command:** `basalt serve PACK --port 45123 --gpu 0,1 --gpu-mode split|peer`.

The two modes are not the same, and **the server itself warned about it**: in `split` it suggested `--gpu 0,1 --gpu-mode peer`. It was measured with both, and it was right.

## Loading, in the two modes

| mode | load | GPU 0 | GPU 1 | RAM | experts on SSD | context |
|---|---:|---:|---:|---:|---|---:|
| `split` | 89.0 s | 5.5 GiB | 6.9 GiB | 37.0 GiB | 7,280 (66.1 GiB) | 8,192 |
| `peer` | 34.1 s | 8.8 GiB | 14.4 GiB | 38.8 GiB | 8,720 (69.9 GiB) | 8,192 |

`peer` loads in 34 seconds and leaves more experts on the machine. `split` takes 89 and still sends more to disk.

## The usual task, for comparison

The same task from 24-12 (asking for `tension.py` with two functions, 978 characters of prompt), temperature 0, cap 2,000 tokens, reasoning off (`reasoning_effort: "none"` and `chat_template_kwargs.enable_thinking: false`), and the same five-case checker:

| engine | mode | time | prompt | output | prefill | decode | hits |
|---|---|---:|---:|---:|---:|---:|---:|
| Basalt v0.11.0 | `split` | **133.2 s** | 301 tok | 468 tok | 18.1 tok/s | 4.0 tok/s | **5/5** |
| Basalt v0.11.0 | `peer` | **45.7 s** | 301 tok | 533 tok | 24.6 tok/s | 16.1 tok/s | 4/5 |
| Basalt v0.11.0 | `peer`, repetition 1 | **24.0 s** | cache 300/301 | 498 tok | 1,666.7 tok/s | 20.9 tok/s | **5/5** |
| Basalt v0.11.0 | `peer`, repetition 2 | **21.6 s** | cache 300/301 | 461 tok | 2,000.0 tok/s | 21.5 tok/s | **5/5** |
| llama.cpp, 24-12 (`UD-IQ1_S` 217 GiB) | `--reasoning-budget 0` | **212.0 s** | 327 tok | 750 tok | 12.0 tok/s | ~3.5 tok/s | **5/5** |
| Qwen4-35B-A3B IQ3_XXS, the house one `:8100` | — | **15.9 s** | 291 tok | 1,180 tok | — | 74 tok/s | 4/5 |

- **Cold, Basalt `peer` is 4.6 times faster than the llama.cpp of chapter 13** (45.7 s against 212 s) and **8 to 10 times with the prompt in cache** (21.6–24.0 s).
- **The 4/5 of the first pass in `peer` was the model's, not the engine's:** the `del_tsv` it wrote required the day to have exactly 3 rows in total, instead of 3 morning readings. Both repetitions repeated 5/5. In `split` (5/5) the `del_tsv` filtered by `momento == "mañana"`.
- **Against the house Qwen4:** warm, Basalt takes 21.6 s and hits 5/5; the Qwen4 takes 15.9 s and misses one. Twice as slow, and with the case right. The Qwen4's miss is its own (it compared `manana` without the ñ against `mañana`).

And a short test to see the engine warm, `split`, with the default effort (`high`): "Say in a single sentence how many days there are in a week" → 43 prompt tokens at 3.1 tok/s (13.7 s), 39 output at 2.8 tok/s (13.2 s), 32 of them reasoning. Correct answer: "A week has seven days."

## What it costs

- **Disk: 260 GB.** 702 GB are left free on the house disk (before the download).
- **RAM: 38.8 GiB** taken by the engine while it is loaded, out of 62.
- **VRAM: both cards full** (15,102 and 15,340 MiB of 16,311). **The house engine `:8100` does not fit at the same time**, and that is why it is not listening while Basalt is.
- **Context: 8,192 tokens.** The long-context test of chapter 13 is 10,996 tokens: with this context it does not fit, it would need raising or cutting the text.
- **The package's sha256 was not checked** (it would take about 10 min of disk); what is measured is the size and that the engine loads it and answers.

## What is not tested

- The other benches of chapter 13 (the ten cases, the hard bench, the long context) with Basalt: they were done with llama.cpp, Magnitude and colibri, and have **not** been repeated with this engine.
- The bigger context, the reasoning mode switched on and `--gpu-share`.
- The llama.cpp figure (212 s) is from 24-12 with the `UD-IQ1_S` package of 217 GiB, which was deleted on 25 December: it has not been run again under equal conditions.

**Followed the same night in [chapter 15](15-el-grande-gana-por-primera-vez.html):** the ten-case bench and reasoning switched on are already measured with Basalt, and on the complex bench the big one wins for the first time (8/10 against 6/10, and 10/10 reasoning).

## What the numbers say

Two things, and both can be repeated:

1. **The engine matters as much as the bits.** The same 1-bit model, with the same prompt and the same checker: 212 s in llama.cpp, 45.7 s in Basalt `peer` cold, 21.6 s with the cache warm.
2. **`peer` is not a flag detail:** 3 times faster than `split` and with more experts on the machine, even though the model doc says `split` for symmetric cards.

## The data and the logs

- **The whole report, with commands and raw files:** `~/.imperio/informes/BASALT_DEEPSEEK_V41_MEDIDO_2026-12-26.md`.
- **The server logs:** `~/.imperio/logs/basalt_deepseek_serve.log` (`split`) and `~/.imperio/logs/basalt_deepseek_serve_peer.log` (`peer`).
- **The answer outputs:** `~/.imperio/prototipos/deepseek_flash_prueba/` (`basalt_tarea_respuesta.txt`, `basalt_tarea_peer_respuesta.txt`, `basalt_peer_rep1.txt`, `basalt_peer_rep2.txt`).
- **The package:** [`jesdga/DeepSeek-V4.1-Flash-1214-Basalt`](https://huggingface.co/jesdga/DeepSeek-V4.1-Flash-1214-Basalt).
