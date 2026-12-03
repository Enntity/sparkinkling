<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkModelBench v2 · Inkling-2-Mini quality, recall, and distribution fidelity (2026-12-02)

Full [SparkModelBench v2](https://enntity.github.io/sparkmodelbench/) comparison on one idle NVIDIA DGX Spark covering all five `Inkling-2-Mini` entries: December 2 backfill of the three default quality and fidelity lanes (`quality` 12 tasks, `needles` 24-query 2-hop retrieval across 16K–128K, `fidelity` 46 short chunks + ~32K codebase doc) paired with December 1 serving receipts from [`2026-12-01-competitors/RESULT.md`](../2026-12-01-competitors/RESULT.md), plus a full end-to-end SparkModelBench v2 + concurrency run of **BARE v0.4.0** ([`thefullctx/bare-engine`](https://github.com/thefullctx/bare-engine), Mode B: `--drafter dflash2 --draft-steps auto --fp8-dense --batch-lanes 8 --max-seq-len 262144 --ssd-cache-gb 32`).

## Summary

| Metric (`n=1` quality / 24 needles / 47 fidelity chunks) | **SparkInkling 0.5.6 (Spark)** | knapcio `v2.9.8` (SGLang) | SparkInkling 0.5.6 (Strict) | Frankengine FP8 | BARE v0.4.0 (DFlash2 + FP8) |
|---|---:|---:|---:|---:|---:|
| Weights / KV cache | Calibrated NVFP4 overlay · BF16 KV | Official weights · packed KV12S | Official weights · BF16 KV | FP8 dense/KV · NVFP4 head | Official NVFP4/MXFP8 · FP8 dense · BF16 KV |
| **SparkIndex (0–100)** | **89.4** | 88.6 | 81.5 | 69.9 | 63.6 |
| **RigMark Quality (12 tasks, 300 s)** | 9/12 (227.9 s) | **10/12** (427.7 s) | 9/12 (312.8 s) | **10/12** (**212.6 s**) | **10/12** (317.7 s) |
| Failed quality tasks | `go-worker-pool`, `go-transfer-ledger`, `statement-redact` | `go-worker-pool`, `statement-redact` | `go-worker-pool`, `go-transfer-ledger`, `statement-redact` | `go-transfer-ledger`, `statement-redact` | `go-worker-pool` (`gofmt`), `statement-redact` |
| **2-hop Needles (16K / 32K / 64K / 128K)** | 23/24 (6 · 6 · 6 · 5) | 21/24 (6 · 6 · 6 · 3) | 23/24 (6 · 6 · 6 · 5) | 22/24 (6 · 5 · 6 · 5) | **24/24** (**6 · 6 · 6 · 6**) |
| Needles wall time (s) | 206.8 | **155.5** | 246.3 | 205.5 | 364.6 |
| **Fidelity · short NLL (29,490 tok)** | **1.1035** (Δ `+0.0082`) | **1.0945** (Δ `-0.0008`) | **1.0960** (Δ `+0.0007`) | *unsupported (HTTP 404)* | *omitted* |
| **Fidelity · 32K NLL (42,107 tok)** | **0.4453** (Δ `+0.0032`) | **0.4421** (Δ `0.0000`)\* | **0.4421** (Δ `0.0000`) | *unsupported (HTTP 404)* | *omitted* |
| **Decode · code / prose / struct (tok/s)** | 90.4 / 60.1 / 133.5 | 98.1 / 60.4 / 148.2 | 67.0 / 41.3 / 103.1 | **107.7 / 70.3 / 156.2** | 71.7 / 39.4 / 116.6 |
| Decode completion gates | **15/15** | **15/15** | **15/15** | 14/15 | **15/15** |
| **Staggered C4 · median wall (s)** | 24.99 | **22.76** | 30.69 | 39.50 | 43.70 |
| **Concurrency · C1 / C2 / C4 / C8 (agg tok/s)** | 65.9 / 95.1 / 116.7 / 189.7 | 69.4 / **99.1 / 151.3 / 244.1** | 46.8 / 67.3 / 89.2 / 154.5 | **81.0** / 78.4 / 124.6 / 215.7 | 50.6 / 62.8 / 92.3 / 127.5 |
| Prompt-logprob API mode | `echo` | `echo` | `echo` | — | — |

\*`knapcio v2.9.8`'s fidelity pass ran with `MEM_FRACTION=0.45` so SGLang's unchunked 32K prompt-logits allocation fit safely in unified memory without altering weights or numerics; its short NLL matched the default-memory run to 4 decimal places (`1.0945`).

## SparkIndex pillar breakdown

| Contender | Total | Quality (25) | Recall & Fidelity (20) | C4 (20) | Prefill (15) | Decode (12) | Concurrency (8) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **SparkInkling 0.5.6 (Spark)** | **89.4** | 20.0 | **19.5** | 18.5 | **15.0** | 10.2 | 6.2 |
| knapcio `v2.9.8` (SGLang) | 88.6 | **21.7** | 18.5 | **20.0** | 9.5 | 10.9 | **8.0** |
| SparkInkling 0.5.6 (Strict) | 81.5 | 20.0 | **19.5** | 15.6 | 14.0 | 7.5 | 5.0 |
| Frankengine FP8 | 69.9 | 21.3 | 14.6 | 12.8 | 2.2 | **12.0** | 6.9 |
| BARE v0.4.0 (DFlash2 + FP8) | 63.6 | **21.7** | 15.6 | 11.9 | 2.2 | 7.8 | 4.4 |

## Observations

- **Distribution fidelity:** Across identical token counts (`29,490` short / `42,107` 32K, zero non-finite logprobs), SparkInkling Strict and `knapcio v2.9.8` match within `0.0015` nats short and `0.0000` nats at 32K. SparkInkling's calibrated NVFP4 Spark overlay stays within `+0.0082` nats short and `+0.0032` nats at 32K of the Strict reference (well inside SparkIndex's `±0.015`-nat deadband).
- **2-hop long-context retrieval:** BARE v0.4.0 (`--fp8-dense`, BF16 paged KV pool) is the only engine to pass all **24/24** queries through 128K (`6/6` at every depth, in `364.6 s`). Both SparkInkling modes pass `23/24` (`5/6` at 128K), ahead of Frankengine FP8 (`22/24`, missing one at 32K and one at 128K) and `knapcio v2.9.8` (`21/24`, `3/6` at 128K).
- **12-task RigMark Quality (`n=1`, 300 s):** `knapcio v2.9.8`, Frankengine FP8, and BARE v0.4.0 all pass `10/12` (BARE passed `go-transfer-ledger` and failed `go-worker-pool` only on `gofmt`), while both SparkInkling modes passed `9/12` (failing `go-worker-pool`, `go-transfer-ledger`, and `statement-redact`).
- **BARE v0.4.0 serving profile:** Cold-loaded in `3.1 s` from a single 11 MB Rust/CUDA binary with `262K` BF16 paged KV and `32 GiB` NVMe SSD cache, beating SparkInkling Strict on single-stream decode (`71.7 / 39.4 / 116.6` vs `67.0 / 41.3 / 103.1` tok/s, `15/15` gates) while trailing SparkInkling Spark, `knapcio`, and Frankengine on decode, Staggered C4 (`43.70 s` median wall across `4×15.5K` prompts), and C4–C8 concurrency (`92.3 / 127.5` tok/s). BARE omits `/tokenize` (HTTP 404 on RigMark exact-depth prefill; auxiliary `/v1/completions` probes measured `3,694 tok/s` at 8K and `3,293 tok/s` at 32K) and omits prompt logprobs on `/v1/completions`, so both unverified cold prefill (`2.2/9`) and unverified fidelity (`1.8/4` per bucket) receive SparkIndex's conservative partial credit (matching Frankengine).

## Receipts

Unedited `result.json`, `concurrency.json` (BARE), `needles.json`, and `fidelity.json` files sit under `raw/` and are covered by `SHA256SUMS`. Interactive charts and per-task drilldowns live on the [SparkModelBench Public Leaderboard](https://enntity.github.io/sparkmodelbench/).
