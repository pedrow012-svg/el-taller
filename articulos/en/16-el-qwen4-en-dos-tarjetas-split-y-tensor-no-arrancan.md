---
titulo: Qwen4 on two cards: split and tensor refuse to load, and peer gives a 6 % that costs us the voice card
titulo_seo: Qwen4 on two RTX 5060 Ti: split and tensor refuse, peer gives +6 %
fecha: 2026-12-31
actualizado: 2026-12-31
resumen: The same Qwen4-35B-A3B STQ 3.000 bpw pack tested on one card (140.7 tok/s) and on two in three modes. Split and tensor are refused in five seconds by the format itself; peer loads and gives 149.2 tok/s (+6.0 %), but it does not free the RAM tier and it takes the card where our voice lives.
tema: measurements
---

**The question was simple: the house Qwen4 already fills one card, so what happens if we give it the second one?** On 28 December, with another pack of the same model (the NVFP4 one), two cards gave 209 to 250 tok/s against 154 to 156 in peer. On 31 December I repeated the test with the pack we actually run, the STQ at 3.000 bpw, and **the result is not the same: split and tensor refuse to load, and peer gives a 6 % that costs us the card the voice lives on**.

## What was tested

Machine: 2 × RTX 5060 Ti 16 GB (Pop!_OS), Ryzen 5 5600, 62 GB of RAM. Basalt engine v0.12.0, **a fresh process for each mode** on port 8199 (the live house config on `:8100` was not touched), same config in all four cases: context 32768, `kv=int8`, temperature 0, reasoning off, `vision=dynamic`, `ple-io=direct`.

Pack: `Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt`.

The five requests, always the same and in the same order: four short ones (33 to 57 tokens in, 4 to 350 out) and one long one of **9,115 tokens** (the transcript of a Spanish video). **One run per mode.**

The script and the logs are kept: `~/Orfeo_Core/medidas/qwen4_dos_tarjetas_31-12/` (`prueba.py`, `resultado.json`, the four configs and the four logs).

## One card, which is what we actually run

Loads in 19.1 s: `loaded 21.7GiB 11.2s cuda1=13.7GiB ram=8.0GiB`, `ram-experts=7.6GB`.

Decode: 110.8 · 151.5 · 143.9 · 143.8 · 153.7 tok/s → **mean 140.7 tok/s**.

Prefill **4,642 tok/s** on the 9,115-token prompt, ttft 2.0 s.

## Two cards: split and tensor refuse in five seconds

Both modes die at load, with the same error and after five seconds:

```text
[server] error: casa did not load: layer 0's experts are STQ_P1_N50/STQ_P1_N50: EXL3/STQ experts do not run in a layer split or tensor mode (use --gpu-mode peer instead)
```

**It is not a machine fault and not a VRAM limit: it is the format.** STQ/EXL3 experts cannot be spread across layers or sharded across cards. The engine itself says where it can go: `use --gpu-mode peer instead`.

## Two cards: peer

Loads in 19.6 s: `loaded 33.1GiB 10.1s cuda0=13.5GiB cuda1=11.4GiB ram=8.2GiB`, `peer-excl=off ram-experts=8.2GB`.

Decode: 116.6 · 161.3 · 153.1 · 151.4 · 163.5 tok/s → **mean 149.2 tok/s (+6.0 %)**.

Prefill 4,858 tok/s, ttft 1.9 s. On all five requests the log says `hit=100.0% pcie=0.0%`: no expert left the card over PCIe.

| mode | loads | decode (mean of 5) | prefill | ttft |
|---|---|---:|---:|---:|
| one card (gpu 1) | yes | **140.7 tok/s** | 4,642 | 2.0 s |
| split (gpu 0,1) | **no** | — | — | — |
| tensor (gpu 0,1) | **no** | — | — | — |
| peer (gpu 0,1) | yes | **149.2 tok/s** (+6.0 %) | 4,858 | 1.9 s |

## Three things we did not expect

- **The pack picks the modes, not the model.** On 28 December, with the NVFP4 pack of the same Qwen4 and these same two cards, tensor gave 209 to 250 tok/s and peer 154 to 156. Today, with the STQ, tensor does not even load. Anyone comparing two quants of "the same model" should compare which modes each one accepts too.
- **Peer does not free the RAM tier.** On one card the experts in RAM are 8.0 GiB; in peer, 8.2 GiB. What the second card adds is **copies** of experts (`cuda1 11.4 GiB`), not a replacement for the RAM. The gain is real and small: +6 %.
- **And the detail that settles it for us: in peer the main card is card 0**, which is where our XTTS voice lives (about 2.7 GiB). 13.5 + 2.7 = 16.2 GiB of a 16.3 GiB card. **I did not try it with the voice loaded**, so I do not know whether it fits. Two cards would buy us 6 % with the voice at risk: we stay on one.

## The verification, by another route

Another hand in the house repeated the test with its own copy of the script and its own logs:

- **Decode:** 140.3 tok/s on one card and 148.9 in peer, **+6.1 %** — same figure, same sign, same size as mine.
- **Prefill:** 4,636 against 4,712 tok/s, **+1.6 %**. With a single long request, the prefill gain I had written down (+4.7 %) **does not repeat**: it is noise.
- **And a mistake of mine, in arithmetic and not in measurement:** the five figures of each run were the ones in the log, but the mean did not come out. This chapter carries the good ones —**140.7 and 149.2, +6.0 %**; what was published first said 140.0 and 148.6 (+6.1 %). The headline does not change; the figure does.

## The data and the logs

Everything is also in a separate repository, so it can be repeated without depending on this page: [`qwen4-en-dos-tarjetas-de-16gb`](https://github.com/pedrow012-svg/qwen4-en-dos-tarjetas-de-16gb) — the commands, the four configs, the script's JSON and the four server logs.

And on **HuggingFace**, as a dataset with its table: [`PWHER/qwen4-35b-a3b-dos-tarjetas-logs`](https://huggingface.co/datasets/PWHER/qwen4-35b-a3b-dos-tarjetas-logs) — `data/medidas.csv`, one row per request with its source log.

## Still open

- Is there a flag that lets STQ experts run in split or in tensor, or is it a hard limit of the format?
- Do peer's expert copies (`cuda1 11.4 GiB`) help more once the context is long?

And one thing that was not measured and cannot be assumed: **how the system behaves with the voice loaded at the same time as the model in peer**. Until that is measured, this house's answer is one card.
