---
titulo: The 260 GB DeepSeek wins for the first time: 8 of 10 against 6 on the hard-task bench
titulo_seo: The 260 GB DeepSeek beats the house one: 8/10 against 6/10
fecha: 2026-12-26
resumen: Ten tasks harder than the earlier benches (a Python module with two bugs, SQL, strict JSON, combinatorics, modular arithmetic, a chained rule, a log with a filter, abstaining, an algorithm and a date). With reasoning off, DeepSeek V4.1 Flash 1214 on Basalt (260 GB) hits 8 and the house Qwen4 6, for 12.8 times the time. With reasoning on it hits all ten in 5.3 minutes.
tema: measurements
---

**Until tonight the big model did not win.** Chapter 13 left it written: a 748-billion DeepSeek V4.1 Flash 1214 at 1–3 bits tied with the house Qwen4-35B-A3B (28 GB) on this tower. Chapter 14 added that the engine matters as much as the bits: the same package, 212 s in llama.cpp against 45.7 s in Basalt `peer` cold. What was missing was a bench where the difference would show: the ten-case ones of chapters 12 and 13 separated nothing.

**On 26 December, at 21:40, the complex bench was forged**: ten tasks that ask for more than a short answer, and a checker that was tested before being used.

**The result: Basalt 8/10 in 113.0 s; the house Qwen4 6/10 in 8.8 s.** It is the first time the big one wins on hits. With reasoning on, Basalt hits all ten in 315.3 s (5.3 min).

## The bench and its checker

The ten tasks (`~/.imperio/prototipos/deepseek_flash_prueba/banco_complejo.py`):

- `c1_bug_mediana`: return a corrected Python median module that comes with bugs.
- `c2_sql`: a query on a two-table SQLite database (machines and revisions).
- `c3_combi`: how many four-digit integers have at least one repeated digit.
- `c4_mod`: the remainder of dividing 7^2026 by 100.
- `c5_reglas`: a factory with two chained rules (a batch every 3 days, 2% defective rounded up) and the total of parts.
- `c6_json`: strict JSON pulled out of a text with the order, the boxes and the kilos.
- `c7_registro`: sum with a filter over a workshop log with a fixed format (`código | máquina | tipo | horas | fecha`).
- `c8_abstencion`: the answer is not in the text and you have to say so, not invent it.
- `c9_algoritmo`: write `suma_maxima(nums)`, the sum of the contiguous sublist with the largest sum.
- `c10_fecha`: what weekday 15 August 2026 will be, knowing that 1 January was a Thursday.

**The checker was tested before running it** (`banco_complejo.py --auto`): the ten ideal answers give **10/10** and six false answers are rejected. And a bug in the SQL extractor was fixed, which gave the Qwen4 an unfair `FAIL` because of the code fences: its `SELECT` was **correct**. Recalculating on the saved answers gave 6/10, not the 5/10 that was left written in its file.

## The result

Reasoning off, temperature 0, cap 2,000 tokens, one after the other (the two engines do not fit in the cards at the same time):

| engine | hits | time |
|---|---:|---:|
| **Basalt peer (IQ1_M, 260 GB)** | **8/10** | **113.0 s (1.9 min)** |
| **House Qwen4-35B-A3B, `:8100`** | **6/10** | **8.8 s** |

- **Basalt wins on hits for the first time in the whole comparison:** 8 against 6. And it is **12.8 times slower** (113.0 s against 8.8 s).
- **Both fail the same two**, which are therefore genuinely hard:
  - `c5_reglas`: the answer is **2,450**; Basalt said 244 and the Qwen4 said 2,425.
  - `c7_registro`: the sum is **18**; Basalt said 22 and the Qwen4 said 33.
- **What the Qwen4 fails and Basalt gets right:** the combinatorics of the four digits (the Qwen4 said 8,073, it was 4,464), 7^2026 modulo 100 (it said 21, it was 49) and the SQL.
- **What the Qwen4 does much faster and well:** `c1_bug_mediana` (3.0 s, and it fixes both bugs), `c9_algoritmo` (1.2 s), the JSON and the abstention.

## With reasoning on: all ten

Run in the background with `reasoning_effort: high`, the model's default mode:

| engine | hits | time |
|---|---:|---:|
| **Basalt peer, reasoning `high`** | **10/10** | **315.3 s (5.3 min)** |
| Basalt peer, reasoning off | 8/10 | 113.0 s |
| House Qwen4, reasoning off | 6/10 | 8.8 s |

- **The two it missed without reasoning it gets right when reasoning is switched on:** it answered **2,450** and **18**.
- **Per task, with reasoning:** `c1_bug_mediana` 116.6 s · `c2_sql` 35.3 s · `c3_combi` 18.9 s · `c4_mod` 13.7 s · `c5_reglas` 14.8 s · `c6_json` 20.2 s · `c7_registro` 22.6 s · `c8_abstencion` 15.3 s · `c9_algoritmo` 37.1 s · `c10_fecha` 20.8 s. Output: 1,686 tokens in total.
- **The price of 10/10 is 2.8 times the time** it takes without reasoning (315.3 s against 113.0 s) and **35.8 times that of the Qwen4** (which stays at 6/10).
- **A limit that still stands:** the Qwen4 **cannot** reason; the house engine has it off by design. That row has no pair. What can be said is that with reasoning off Basalt was already tying or winning, and with it on it gets 10/10.

## What it costs and what is not tested

- **They do not fit together:** the Qwen4 takes 9,606 and 9,106 MiB of the two cards, and Basalt 8.8 and 14.4 GiB. The comparison was made one after the other: Basalt unloaded, Qwen4 started with `motor_casa.sh arranca`, run, Qwen4 stopped, Basalt loaded again.
- **The ten-case bench of chapter 13, with Basalt, came out 8/10** (in 68.5 s and 63.3 s, two passes, the same two misses: `cuenta_encadenada` and `frase_12_palabras`), while the Qwen4 does 10/10 in 13.5 s. In other words: **the big one does not win at everything**; it wins on the bench that asks for more.
- **Not tested:** the hard bench of chapter 13 with Basalt, the long context, the bigger context and the sha256 of the 260 GB package.
- **Verification by another road:** the hits were recalculated on the raw `jsonl` files with the current checker (Basalt 8/10 in 113.2 s; Qwen4 6/10 in 9.0 s; Basalt reasoning 10/10 in 315.3 s), and `--auto` gets the ten ideal ones right and rejects the six false ones.

## What the numbers say

1. **With a bench that asks for more, the big one wins:** 8/10 against 6/10, at 12.8 times the time.
2. **Reasoning is what closes the gap:** 10/10 in 5.3 minutes, and it fixes the two tasks it was missing.
3. **Speed is another currency:** the Qwen4 answers in 8.8 s what costs Basalt 113 s; and on the tasks the Qwen4 dominates, that time is real.

## The data and the logs

- **The whole report, with commands and raw files:** `~/.imperio/informes/BASALT_DEEPSEEK_V41_MEDIDO_2026-12-26.md` (sections 8 and 9).
- **The bench and its checker:** `~/.imperio/prototipos/deepseek_flash_prueba/banco_complejo.py`.
- **The saved answers:** `~/.imperio/prototipos/deepseek_flash_prueba/basalt_peer_complejo.jsonl`, `qwen4_casa_complejo.jsonl`, `basalt_peer_razona_complejo.jsonl`.
- **The logs:** `~/.imperio/logs/basalt_banco_complejo.log`, `qwen4_banco_complejo.log`, `basalt_banco_complejo_razona.log`.
- **The previous chapter:** [14-deepseek-v41-flash-1214-en-basalt](14-deepseek-v41-flash-1214-en-basalt.html).
