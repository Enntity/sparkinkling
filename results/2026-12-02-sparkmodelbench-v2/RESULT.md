<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkModelBench v2 · Inkling-2-Mini quality, recall, and distribution fidelity (2026-12-02)

Backfill of the three [SparkModelBench v2](https://enntity.github.io/sparkmodelbench/) default quality and fidelity lanes (`quality` expanded to 12 tasks, `needles` 24-query 2-hop retrieval across 16K–128K, and `fidelity` teacher-forced prompt-logprob NLL over 46 short chunks + a contiguous ~32K codebase document) on one idle NVIDIA DGX Spark, paired with the December 1 serving measurements from [`2026-12-01-competitors/RESULT.md`](../2026-12-01-competitors/RESULT.md).

## Summary

| Metric (`n=1` quality / 24 needles / 47 fidelity chunks) | **SparkInkling 0.5.6 (Spark)** | knapcio `v2.9.8` (SGLang) | SparkInkling 0.5.6 (Strict) | Frankengine FP8 |
|---|---:|---:|---:|---:|
| Weights / KV cache | Calibrated NVFP4 overlay · BF16 KV | Official weights · packed KV12S | Official weights · BF16 KV | FP8 dense/KV · NVFP4 head |
| **SparkIndex v2 (0–100)** | **81.5** | 78.7 | 74.7 | 68.0 |
| **RigMark Quality (12 tasks, 300 s)** | 9/12 (227.9 s) | **10/12** (427.7 s) | 9/12 (312.8 s) | **10/12** (**212.6 s**) |
| Failed quality tasks | `go-worker-pool`, `go-transfer-ledger`, `statement-redact` | `go-worker-pool`, `statement-redact` | `go-worker-pool`, `go-transfer-ledger`, `statement-redact` | `go-transfer-ledger`, `statement-redact` |
| **2-hop Needles (16K / 32K / 64K / 128K)** | **23/24** (6 · 6 · 6 · **5**) | 21/24 (6 · 6 · 6 · 3) | **23/24** (6 · 6 · 6 · **5**) | 22/24 (6 · 5 · 6 · **5**) |
| Needles wall time (s) | 206.8 | **155.5** | 246.3 | 205.5 |
| **Fidelity · short NLL (29,490 tok)** | **1.1035** (Δ `+0.0082`) | **1.0945** (Δ `-0.0008`) | **1.0960** (Δ `+0.0007`) | *unsupported (HTTP 404)* |
| **Fidelity · 32K NLL (42,107 tok)** | **0.4453** (Δ `+0.0032`) | **0.4421** (Δ `0.0000`)\* | **0.4421** (Δ `0.0000`) | *unsupported (HTTP 404)* |
| Prompt-logprob API mode | `echo` | `echo` | `echo` | — |

\*`knapcio v2.9.8`'s fidelity pass ran with `MEM_FRACTION=0.45` so SGLang's unchunked 32K prompt-logits allocation fit safely in unified memory without altering weights or numerics; its short NLL matched the default-memory run to 4 decimal places (`1.0945`).

## SparkIndex v2 pillar breakdown

| Contender | Total | Quality (25) | Recall & Fidelity (20) | C4 (20) | Prefill (15) | Decode (12) | Concurrency (8) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **SparkInkling 0.5.6 (Spark)** | **81.5** | 20.0 | **19.5** | 10.4 | **15.0** | 10.8 | 5.8 |
| knapcio `v2.9.8` (SGLang) | 78.7 | **21.7** | 18.5 | 11.4 | 8.1 | 11.5 | **7.5** |
| SparkInkling 0.5.6 (Strict) | 74.7 | 20.0 | **19.5** | 8.5 | 14.1 | 7.9 | 4.7 |
| Frankengine FP8 | 68.0 | 21.3 | 14.6 | **13.6** | 0.0 | **12.0** | 6.5 |

## Observations

- Across identical token counts (`29,490` short / `42,107` 32K, zero non-finite logprobs), SparkInkling Strict and `knapcio v2.9.8` match within `0.0015` nats short and `0.0000` nats at 32K. SparkInkling's calibrated NVFP4 Spark overlay stays within `+0.0082` nats short and `+0.0032` nats at 32K of the Strict reference (well inside SparkIndex v2's `±0.015`-nat deadband).
- On 2-hop long-context retrieval, both SparkInkling modes pass `23/24` (`5/6` at 128K), ahead of Frankengine FP8 (`22/24`, missing one at 32K and one at 128K) and `knapcio v2.9.8` (`21/24`, `3/6` at 128K).
- On the expanded 12-task RigMark Quality suite (`n=1`, 300 s budget), `knapcio v2.9.8` and Frankengine FP8 passed `10/12` (`knapcio` passed `go-transfer-ledger`, Frankengine passed `go-worker-pool`), while both SparkInkling modes passed `9/12` (failing `go-worker-pool`, `go-transfer-ledger`, and `statement-redact`).
- Frankengine does not expose `/v1/completions` (HTTP 404), leaving exact-depth prefill unmeasured (`0.0/15`) and prompt-logprob fidelity unverified (`1.8/4.0` per bucket).

## Receipts

Unedited `result.json`, `needles.json`, and `fidelity.json` files sit under `raw/` and are covered by `SHA256SUMS`. Interactive charts and per-task drilldowns live on the [SparkModelBench Public Leaderboard](https://enntity.github.io/sparkmodelbench/).
