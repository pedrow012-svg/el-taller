titulo: DeepSeek V4.1 Flash 1214 on two RTX 5060 Ti: 368 GiB that do not beat a 28 GB model
titulo_seo: DeepSeek V4.1 Flash 1214 on two RTX 5060 Ti: 368 GiB with no prize
fecha: 2026-12-25
resumen: A 748-billion-parameter MoE (16,000 active) in extreme quantization: 217, 280 and 368 GiB. Tested against the house model on four benches. It ties on the big ones, takes between 50 and 364 times longer, and its free reasoning runs off for 25 minutes without writing a line. The lever was a flag.
tema: measurements

**DeepSeek V4.1 Flash 1214** is a 748-billion-parameter MoE with 16,000 active per token (its own GGUF declares it: `general.size_label = 748B-A16B`), 40 layers, 384 experts and a declared context of 1,048,576 tokens. In extreme quantization — the `UD-IQ1_S`, `UD-IQ2_XXS` and `UD-IQ3_XXS` packages from unsloth — it weighs between 217 and 368 GiB.

We ran it on a tower with **two RTX 5060 Ti of 16 GB and 62 GB of RAM**, next to the model that already works here (a Qwen4-35B-A3B of 28 GB). The question was whether a model like that is worth it on a home machine.

**The answer is no.** This is the road that led to it.

## What is in the drawer

- **The machine:** two RTX 5060 Ti of 16 GB (Blackwell, `sm_120`), 62 GB of RAM, a Ryzen 5 5600, NVMe. `nvidia-smi` reports 16,311 MiB per card.
- **The weights:** `unsloth/DeepSeek-V4.1-Flash-1214-GGUF`. `UD-IQ1_S` (217 GiB), `UD-IQ2_XXS` (280 GiB) and `UD-IQ3_XXS` (368 GiB, seven parts). The reference one: `Qwen4-35B-A3B-UD-IQ3_XXS`, 28 GB.
- **The engines:** `llama.cpp` (`-ngl 99 --cpu-moe`: the dense part on the cards, the experts in RAM and SSD) and **Magnitude**, a CLI that splits the model into three tiers (GPU, RAM, disk) and keeps raising experts as it guesses them. And one more, `colibri`, which was left half done.

## The first task: 16 seconds against 18 minutes

The task is a house one: five cases from a real job (normalise a TSV, round, compare dates, format). Same prompt for both.

| engine and model | time | output | tok/s | code | hits |
|---|---:|---:|---:|---:|---:|
| House Qwen4, reasoning off | **15.9 s** | 1,180 tok | 74 | 4,127 chars | **4/5** |
| DeepSeek IQ1_S with Magnitude, free reasoning | **18 min 2 s** | 4,000 tok (cap) | 3.80 | **0** | did not deliver (`finish=length`) |

The only miss by the Qwen4 was its own and it is real: it compared against `manana` without the ñ against a field that says `mañana`. **The DeepSeek one did not write a line: the 4,000 tokens are all reasoning.**

It was given a bigger budget: **12,000 tokens, 31 min 31 s, 0 lines.** The whole reasoning (45,333 characters) ends in a literal loop that repeats the same sentence 76 times. At temperature 0.6 it no longer loops, but it spends the cap all the same.

**And then the flag was tried.** With `--reasoning-budget 0` in llama.cpp, the same 1-bit model writes and **hits 5/5 in 3 min 32 s**. With `--reasoning-budget 1000`, **5/5 in 6 min 15 s** (1,443 tokens, 4.65 tok/s).

**The smartest one here was DeepSeek: 5/5 against 4/5. The fastest, the Qwen4: 15.9 s against 3 min 32 s.** And the culprit was not the engine: with free reasoning, Magnitude and llama.cpp do exactly the same.

## The loop was not in the weights

The suspicion was that at 1 bit the model was damaged. It was tested with three quantizations (same task, `llama.cpp -ngl 99 --cpu-moe -c 8192`, temp 0.6):

| quantization | on disk | free reasoning | reasoning 0 | reasoning 1,000 |
|---|---:|---|---|---|
| UD-IQ1_S | 217 GiB | 2,000 tok · 7 min 42 s · 0 code | **5/5** · 3 min 32 s | **5/5** · 6 min 15 s |
| UD-IQ2_XXS | 280 GiB | 3,000 tok · 16 min 42 s · 0 code | — | — |
| UD-IQ3_XXS | 368 GiB | 3,000 tok · **25 min 45 s** · 0 code (153/153 distinct sentences) | **5/5** · 5 min 46 s | **5/5** · 14 min 15 s |

**Quantization is not the cause.** With all three, free reasoning spends the whole cap and writes nothing. It is the model's reasoning mode without a brake. **And more bits do not buy quality on this task:** the 1-bit one hits the same and is the fastest.

## The ten-case bench

A ten-case bench, the same for all, with reasoning off:

| model | hits | time | tok/s |
|---|---:|---:|---:|
| Qwen4-35B-A3B | **10/10** | **13.5 s** | — |
| DeepSeek IQ2_XXS | 10/10 | 648.4 s | — |
| DeepSeek IQ3_XXS | 10/10 | 1,140.2 s | 1.4 |

Same hits, **eighty-five times longer**.

## The hard bench: where they had to win

Three tasks that are genuinely hard to get right, with reasoning off in both (the IQ3 gets `--reasoning-budget 0`; the Qwen4 has it by design), temperature 0, cap 1,500 tokens:

| task | exact answer | House Qwen4-35B | IQ3_XXS of 368 GiB |
|---|---|---:|---:|
| A · `es_primo(n)` exact for 0 ≤ n ≤ 2^64−1 (16 cases) | 16 cases | **16/16 · 3.7 s** | **16/16 · 199.4 s** |
| B · integers 1000–9999 divisible by 3 with two equal digits | 1452 | **1800 ✗** (0.3 s) | **3024 ✗** (42.0 s) |
| C · logic puzzle of 5 houses and 15 clues, unique solution | Caro | **Eli ✗** (0.4 s) | **Eli ✗** (112.1 s) |

**A tie.** The 368 GiB one does not win a single case: it hits the same and fails the same (down to the same wrong answer on the puzzle). And where it ties, it takes some 50 times longer.

## The long context

The only ground where a big model could have an advantage is a long input. A text of 350 workshop entries was generated (16,849 characters) and three exact questions: a sum (170), a trap (no line meets what is asked: "NO EXISTE") and a maximum (EC210).

| model | prompt tokens | time | prefill tok/s | generation tok/s | answers | hits |
|---|---:|---:|---:|---:|---|---|
| Qwen4 `:8100`, ctx 16,384 | 10,996 | **4.1 s** | 2,918.8 | 72.6 | 178 · NO EXISTE · EC210 | **2/3** |
| IQ3_XXS `:8101`, ctx 16,384 | 8,382 | **24 min 54 s** | 5.66 | 1.44 | 118 · NO EXISTE · EC210 | **2/3** |

Both fail the sum (178 and 118 against 170) and both get the trap and the maximum right. **A tie again**, and **364 times slower**. Note: the same text is 10,996 tokens with the Qwen4 tokenizer and 8,382 with DeepSeek's.

## The hard bench with reasoning capped at 1,000

The same hard bench as above, now with `--reasoning-budget 1000` in both (the house engine runs it at 0 by design; for this test the Qwen4 was started by hand with the same flag), temperature 0, cap 3,000:

| task | exact answer | Qwen4 with cap 1,000 | IQ3_XXS with cap 1,000 |
|---|---|---:|---:|
| A · `es_primo` (16 cases) | 16 | **16/16 · 6.3 s** | **16/16 · 322.2 s** |
| B · counting | 1452 | **3000 ✗** · 13.0 s | **1728 ✗** · 495.4 s |
| C · puzzle | Caro | **Pepe ✗** · 13.3 s | **Eli ✗** · 440.4 s |

**Nothing changes either:** A the same (16/16), B and C still wrong in both, with different answers this time. And it costs more: the IQ3 goes from 199.4 s to 322.2 s on A and from 42 s to 495.4 s on B (twelve times more).

## The engine that was going to change it: colibri

`colibri` (JustVugg/colibri v2.1.0) is an engine in C that does not load the experts: it streams them from disk. It was built with CUDA and Vulkan, imported the IQ3 without complaint (`deepseek41, 40 layers, mode link`), and answered a short prompt.

On the hard bench **it falls over**: HTTP 500, `colibri engine exited unexpectedly`, with the failure in `tier deepseek_v41 stream: a step of 100 rows`. It was not fixed. It was uninstalled.

## What it costs

- **Disk:** 368 GiB for the IQ3_XXS, 280 for the IQ2_XXS (deleted on 24-12), 217 for the IQ1_S (on a NAS, not on the work disk).
- **Memory:** with the model loaded in Magnitude, 35 of 62 GB of RAM and GPU 0 at 15.2 of 16.3 GB.
- **Speed:** 1.4–6 tok/s generating depending on the engine and the load; prefill 2.7–5.7 tok/s in llama.cpp, 12 tok/s in Magnitude.
- **Time per answer:** reading a prompt of 11,000 tokens costs **25 minutes** in the IQ3 and 4 seconds in the Qwen4.

## What the numbers say

Five tests, and the result is the same: on the original task DeepSeek hits one more case (5/5 against 4/5) in exchange for thirteen times the time; on the 10-case bench it ties; on the hard bench it ties; on the long context it ties; and with reasoning capped at 1,000 it ties again. **On none of the long benches does the 368 GiB model do anything the 28 GB one does not do.**

What it does have is a lesson that can be repeated: **this model's free reasoning is not "thinking more", it is not finishing**. And the lever exists and it is a flag (`--reasoning-budget N`).

## What is not tested

- Very long generation tasks (> 4,000 output tokens) — none was measured.
- The 1,048,576-token context the model declares: the longest that was tested is 11,000 tokens.
- Other engines (vLLM, SGLang) and Magnitude's DSpark draft in these tests.

## The data and the logs

Everything is on **HuggingFace**, as a dataset with its table: [`PWHER/deepseek-v41-flash-1214-2x16gb-logs`](https://huggingface.co/datasets/PWHER/deepseek-v41-flash-1214-2x16gb-logs).

- **The table:** `data/medidas.csv`, 27 rows — one per test, with the tokens, the tok/s, the time, the ending and the hits; each row says its source file and the exact fields it comes from.
- **The raw files:** one JSON per test, with the model's whole output (the `duro/` and `largo/` folders of the bench), the prompts and the two checkers.
- **The logs:** one per server started, Magnitude's and those of the deletions with the size of each part.
- **The metadata of the GGUF:** the header of the three packages, read from the repository without downloading the weights.
- **The commands:** in `comandos.md`, with the measured configuration of each server.
