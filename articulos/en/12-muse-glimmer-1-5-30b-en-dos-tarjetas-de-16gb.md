titulo: Muse Glimmer 1.5 30B on two 16 GB cards: the million-token context does fit, under three conditions
titulo_seo: Muse Glimmer 1.5 30B on two RTX 5060 Ti: 46 tok/s and the million-token context
fecha: 2026-12-22
resumen: We ran Meta's open model (30B, Q4_K) on two 16 GB RTX 5060 Ti with llama.cpp. With the DFlash-2 draft it gives 46.6 tokens per second at short context and 39.3 at 512K; the million tokens load only with the global cache in 4 bits (a PR that is not in master yet), vision on the CPU and no draft: 30,381 MiB of VRAM, and at 940,843 prompt tokens it finds the needle at 5.9 tokens per second.
tema: measurements

Muse Glimmer 1.5 30B is an open model from Meta, with vision and a speculative-decoding draft (DFlash-2) in the same package, and the promise is the usual one: run a big model on a machine at home. **The promise holds on two 16 GB cards**, but the million-token context that the model card advertises does not come out of the box: it comes out under three conditions, and all three were measured.

## What is in the drawer

- **The model:** `Muse-Glimmer-1.5-30B-GGUF`, the INT4 package that Meta recommends for llama.cpp — `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (14.60 GiB), the vision `mmproj` (1.55 GiB) and the `dflash` draft (1.75 GiB). All three with their sha256 checked against the repository.
- **The machine:** two 16 GB RTX 5060 Ti (Blackwell, `sm_120`); `nvidia-smi` declares 16,311 MiB per card (32,622 MiB, 31.9 GiB) and llama.cpp sees 31,691 MiB in total; 62 GB of RAM, CUDA 13.0.
- **The engine:** llama.cpp `master` of 22-12-2026 (`127699c`), compiled with `sm_120`, plus the three commits of the open PR **#35154** (KV cache types for the SWA layers) applied on top of master; there was a five-line conflict in `src/llama-context.cpp`. Without that PR there is no way to ask for the 4-bit cache.

## The speed

| test | tokens/s |
|---|---:|
| `llama-bench`, 512-token prompt | 1,205 |
| `llama-bench`, generation without draft | 23.84 |
| chat with the DFlash-2 draft, short context | 46.6 |
| chat with the draft, 512K context | 39.3 |
| vision: scanned page (3,450 prompt tokens) | 423 prompt · 66.4 generating |

The draft accepted 57 tokens out of 480 proposed in the short-context test. **The draft is not decoration: it doubles decoding** (`23,84` → `46,6`). In the vision test, the model read the printed code and the date on a scanned page: the image is processed by the CPU when there is no room on the card.

## The million-token context, with its three conditions

With the KV cache in `f16` and vision on the GPU, **512K does not load**: the `mmproj` finds no room on the first card. What does work, measured:

1. **The global cache in 4 bits** — `-ctk q4_1 -ctv q4_1`, with the SWA layers in `f16` (`--cache-type-k-swa f16 --cache-type-v-swa f16`). That is PR **#35154**, **which is not in master**.
2. **Vision on the CPU** — `--no-mmproj-offload`.
3. **No draft** — with it, at 1M, the server asks for a compute buffer of `5.320` MiB per card and fails on load.

With all three: `-c 1048576` loads, **`n_ctx_slot = 1048576`**, and it takes **`30.381` MiB** of video memory (`15.015 + 15.366`, 29.7 GiB), **95.9%** of the `31.691` MiB that llama.cpp declares.

### The needle, at two sizes

Repeated text with a key hidden in the middle and the question at the end:

| prompt tokens | hit | prompt (tok/s) | generation (tok/s) |
|---:|---|---:|---:|
| 313,788 | yes | 1,308 (241 s) | 11.6 |
| 940,843 | yes | 704 (1,340 s) | 5.9 |

The longest that was tested is **940,843 tokens**, not the exact million. And at that depth generation is slow (5.9 tokens/s) because there it runs without the draft: **a big window is paid for in output speed.**

## The traps

**① The draft and the million do not fit together** in 31.7 GiB: at 1M each card needs `5.320` MiB of compute buffers alone with the draft on. At 512K both of them did fit, and there it gives `39,3` tok/s.

**② The model reasons before answering.** With a short token budget, the answer arrives in `reasoning_content` and `content` comes back empty: it looks like it failed and it did not fail. With `max_tokens` of 600 it answered. It is the same trap as article 05, with another model.

**③ Two tallies of the same total.** `nvidia-smi` gives 16,311 MiB per card (32,622 MiB, 31.9 GiB); llama.cpp declares 31,691 MiB (30.95 GiB). Both are true and they are not the same figure: it is worth saying which one was used, or the tally does not add up.

## How it was checked

- **Two independent measurement sessions on the same machine**, one per body: `pp512` 1,205 and 1,222 tok/s, `tg128` 23.84 and 24.14; a different needle of `317.510` tokens hit at `1.324` tok/s of prompt and `11,8` generating.
- **The files:** `sha256sum` of the three GGUF files the same as the download log (`ded20b3b…`, `7b7ccaf0…`, `f60ab6de…`).
- **The engine:** the branch is `127699c` plus the three commits of the PR (`a0c02d421`, `4f6244586`, `882f32fcf`), and in `CMakeCache.txt` there are `CMAKE_CUDA_ARCHITECTURES=120` and `nvcc /usr/local/cuda/bin/nvcc`.
- **The needle:** `prompt_n` and `predicted_per_second` read from the server response; the hit, from the text of the response.
- **The commands, to redo it:**

```bash
# llama.cpp con CUDA para Blackwell, y el PR #35154 encima de master
git clone --depth 1 https://github.com/ggml-org/llama.cpp
cd llama.cpp
git fetch origin pull/35154/head:pr35154
git checkout -b master_mas_35154 origin/master
git cherry-pick a0c02d421 4f6244586 882f32fcf
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_COMPILER=/usr/local/cuda/bin/nvcc \
  -DCMAKE_CUDA_ARCHITECTURES=120 -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release \
  '-DGGML_CUDA_FA_QUANTS=f16-f16;bf16-bf16;q4_0-q4_0;q8_0-q8_0;q4_1-q4_1'
cmake --build build -j10 --target llama-server llama-cli llama-bench

# el servidor: 1M de contexto, KV global en 4 bits, visión en la CPU, sin borrador
llama-server -m Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
  --mmproj mmproj-Muse-Glimmer-1.5-30B-INT4.gguf --no-mmproj-offload \
  --image-max-tokens 4096 -ngl 999 -fa on -c 1048576 \
  -ctk q4_1 -ctv q4_1 --cache-type-k-swa f16 --cache-type-v-swa f16 \
  --host 127.0.0.1 --port 8080
```

## The data and the logs

Everything is also in a separate repository, so that it can be repeated without depending on this page: [`glimmer-1-5-30b-en-dos-tarjetas-de-16gb`](https://github.com/pedrow012-svg/glimmer-1-5-30b-en-dos-tarjetas-de-16gb) — the commands, the `llama-bench` output, the JSON of the short chat, the keys of the needles and the server logs.

And on **HuggingFace**, as a dataset with its table: [`PWHER/muse-glimmer-1-5-30b-2x16gb-logs`](https://huggingface.co/datasets/PWHER/muse-glimmer-1-5-30b-2x16gb-logs) — `data/medidas.csv`, one row per request with its file and its source line.

## What has not been tested

- The longest is **940,843 tokens**, not the exact million.
- The needle is a retrieval test; it does not measure reasoning or quality.
- This model has not been compared with any other in these same tests.
- The **native NVFP4** path (vLLM / SGLang) has not been tested, nor the `muse-inference` engine.
- PR **#35154 is not in master** and may change; the above is what it gave on **22-12-2026**.
- Muse Glimmer 1.5 is a Meta model, with its Apache 2.0 licence and its usage policy. This write-up only measures how it runs; it has no relationship with Meta.
