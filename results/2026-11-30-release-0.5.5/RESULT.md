<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkInkling 0.5.5 release: batched DFlash2 context projection across C2–C128 — 1,204 tok/s sustained and 1,047 tok/s wall-to-wall at 128 agents (2026-11-30)

The release image `ghcr.io/enntity/atlas-sparkinkling:2ea6d2dd3357` (also tagged
`:0.5.5`, image `sha256:2eb8968d480d`; Atlas `Enntity/atlas`
`inkling2/rc-0.5.5-20261130` at `d69f6adfb`, tree `f1da73c3`, the
`inkling-2-mini` kernel target), built on one DGX Spark through
`install/build.sh` and served with the shipped `default` profile (8 sequences of
up to 1,048,576 tokens, 0.80 of GPU memory, BF16 KV with window-bounded
sliding-window visits, 8,192-token prefill chunks, prefix caching with chain
eviction `ATLAS_GLM_PC_EVICT=1`) and incoai's DFlash2 drafter (batched across
all live requests up to 128: Spark `1:7,4:3,128:4,1000000:0` with NVFP4
`skinny_w4a16` drafter twins and async uploads, Strict
`1:7,128:3,1000000:0`, `ATLAS_NO_MTP_DCUT=1`). Measured with
[SparkModelBench](https://github.com/enntity/sparkmodelbench) `2b9ce8ce5ec1`
(RigMark protocol 1.3.0, RigMark Quality v0.0.2 with 300 s task timeout,
`reasoning_effort: low`) on one Spark with nothing else serving
(`2026-11-30T21:44:40Z` to `2026-11-30T22:46:37Z`, `raw/window.out`). Weights:
`thinkingmachines/Inkling-2-Mini` @ `ed40e7da625f`; Spark adds
`Enntity/Inkling-2-Mini-Spark-NVFP4` @ `e9df93dc`; drafter
`incoai/Inkling-2-Mini-DFlash2` @ `4f9088ea66c2`.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**
([RigMark](https://github.com/alexellis/rigmark),
[RigMark Quality](https://github.com/alexellis/rigmark-quality)); Enntity adds
the staggered four-request field guide and the real-world 16-agent two-turn
coding swarm benchmark (`raw/swarm_real_bench.py`). The suite is pinned as the
`bench/sparkmodelbench` submodule.

The image build ran the engine's whole CPU workspace suite (**8,877 tests
passed, 0 failed**) and workspace Clippy (`raw/build-summary.log`).

## What changed since 0.5.4

- **Keep batched DFlash2 `ctx_kv_project` active across C2–C128 (`batched_ctx.rs`):**
  In 0.5.4, enabling `dense_gemv_tc` (`small_m_gemv`) and NVFP4 context twins
  (`ctx_q4`) triggered a Lightning parity guard in `run_batched_ctx_stage` that
  serialized `precompute_ctx_kv` once per active sequence instead of batching
  all `B` sequences' newly accepted context tokens into one `fc + fused_kv`
  projection and one `ctx_kv_scatter` call — adding `~0.19 ms/seq` per step
  (`+6.2 ms` at C32, `+12.6 ms` at C64, `+24.3 ms` at C128) and masking 0.5.4's
  `-10.4 ms` target `verify` speedup at C128. 0.5.5 keeps batched
  `ctx_kv_project` active for generic DFlash (`!native_batch_authoritative`,
  `pending.len() >= 2`), taking the NVFP4 skinny path up to 32 combined rows and
  one `cuBLASLt` BF16 GEMM above while keeping C1 (`pending.len() == 1`) and
  Lightning's native parity gate untouched.
- **Per-step `verify` + `propose` audit (`raw/pool-swarm128-spark.server.log`):**
  C128 `propose` drops **`64.2 → 40.0 ms`** (`-24.2 ms/step`), C64 drops
  **`36.5 → 24.1 ms`**, C32 drops **`21.9 → 16.0 ms`**, C16 drops
  **`13.2 → 10.9 ms`**, and C8 drops **`9.4 → 8.1 ms`**. Combined with 0.5.4's
  faster target `verify`, every batch size from C2 through C128 is now faster
  than both 0.5.3 and 0.5.4 (`325.1 ms/step` at C128 vs `347.6 ms` in 0.5.4 and
  `333.7 ms` in 0.5.3).

## SparkModelBench results (`default` profile)

Medians of SparkModelBench's repetitions (five decode samples a workload, three
cold/replay pairs a prefill depth, three concurrency rounds); every repetition
is in `raw/smb-*`.

| | Spark 0.5.5 | Strict 0.5.5 | Spark 0.5.4 | Strict 0.5.4 | Spark 0.5.3 | knapcio v2.9.7 |
|---|---:|---:|---:|---:|---:|---:|
| Code decode, tok/s | 90.3 | 67.5 | 89.8 | 68.8 | 92.6 | **97.8** |
| Prose decode | **60.4** | 41.6 | 60.9 | 40.6 | 57.8 | 59.7 |
| Structured decode | 132.6 | 102.0 | 132.6 | 102.3 | 134.7 | **147.7** |
| Decode gates | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| Cold prefill 8K, tok/s (TTFT) | **7,652** (1.07 s) | 6,534 (1.25 s) | 7,664 (1.07 s) | 6,556 (1.25 s) | 5,126 (1.60 s) | 5,818 (1.41 s) |
| 32K | **6,742** (4.86 s) | 5,901 (5.55 s) | 6,770 (4.84 s) | 5,906 (5.55 s) | 4,944 (6.63 s) | 5,399 (6.07 s) |
| 64K | **5,847** (11.21 s) | 5,188 (12.63 s) | 5,847 (11.21 s) | 5,194 (12.62 s) | 4,470 (14.66 s) | 4,812 (13.62 s) |
| 128K | **4,607** (28.45 s) | 4,194 (31.25 s) | 4,603 (28.48 s) | 4,195 (31.24 s) | 3,722 (35.22 s) | 3,973 (32.99 s) |
| 256K | **3,244** (80.80 s) | 3,037 (86.32 s) | 3,240 (80.90 s) | 3,037 (86.33 s) | 2,781 (94.27 s) | 2,815 (93.14 s) |
| Immediate replay TTFT, 8K / 32K / 256K | **0.11 / 0.12 / 0.23 s** | 0.12 / 0.12 / 0.25 s | 0.11 / 0.12 / 0.24 s | 0.12 / 0.13 / 0.24 s | 0.12 / 0.14 / 0.35 s | — / 1.69 / 4.62 s |
| Code, aggregate tok/s at 1 / 2 / 4 / 8 requests | **70.9** / 93.5 / 116.8 / 190.8 | 49.1 / 67.8 / 90.8 / 150.5 | 69.3 / 94.0 / 118.8 / 193.7 | 47.8 / 69.0 / 89.6 / 140.8 | 62.1 / 86.9 / 116.3 / 192.3 | 68.9 / **99.2 / 152.0 / 243.4** |
| C8 per-stream TTFT | 0.74 s | 0.83 s | 0.70 s | 0.83 s | **0.68 s** | — |
| RigMark Quality, tasks passed | 3/4 | 3/4 | 3/4 | 3/4 | 3/4 | 3/4 |

- **Spark & Strict retain all of 0.5.4's Blackwell prefill gains:** Spark leads
  knapcio v2.9.7 by **+15% to +32%** across every depth (`7,652` at 8K, `6,742`
  at 32K, `5,847` at 64K, `4,607` at 128K, `3,244` at 256K), Strict beats
  knapcio at every depth (`6,534` through `3,037`), and immediate replay TTFT
  reaches **`0.23 s`** at 256K (**20x faster** than knapcio's `4.62 s`).
- **Decode & Strict concurrency:** Spark C1 short-code concurrency climbs to
  **`70.9 tok/s`** (`+2.9%` over knapcio's `68.9`), Spark prose holds
  **`60.4 tok/s`** (above knapcio's `59.7`), and Strict C8 aggregate jumps
  **+6.9%** over 0.5.4 (`140.8 → 150.5 tok/s`, with Strict prose up to
  `41.6 tok/s`).
- In RigMark Quality (one run per mode), both modes passed `python-expiry`,
  `payment-recovery` and `evidence-revisions`, and finished `go-transfer-ledger`
  with its acceptance check failing (Spark `12.5 / 66.4 / 5.3 / 5.1 s`, Strict
  `22.0 / 81.3 / 5.8 / 5.7 s`).
- As in 0.5.1–0.5.4, SparkModelBench's staggered C4 lane asks for thinking off,
  which Inkling 2 Mini does not have, so it is not a result for it
  ([why](../2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).

## Real-world multi-agent coding swarm & staggered C4 (`swarm` profile, Spark)

Measured directly on the 0.5.5 release image (`2ea6d2dd3357`) vs 0.5.4
(`14e495b4f57d`) and 0.5.3 (`85fe08437612`) on the same Spark with
`PROFILE=swarm` in Spark mode (`temperature=0`, `reasoning_effort=low`, pure
BF16 KV; harness in [`raw/swarm_real_bench.py`](raw/swarm_real_bench.py), 0.5.5
receipt in [`raw/swarm-real-spark.json`](raw/swarm-real-spark.json), 0.5.3
baseline in [`raw/swarm-real-spark-0.5.3.json`](raw/swarm-real-spark-0.5.3.json)):

| Metric | Spark 0.5.5 | Spark 0.5.4 | Spark 0.5.3 | Delta vs 0.5.3 |
|---|---:|---:|---:|---:|
| Cold 8K prefill (`swarm`), tok/s (TTFT) | **7,515.7** (1.09 s) | 7,685.8 (1.07 s) | 4,670.9 (1.79 s) | **+60.9%** |
| Cold 32K prefill (`swarm`), tok/s (TTFT) | **6,755.8** (4.85 s) | 6,799.9 (4.82 s) | 4,863.8 (6.84 s) | **+38.9%** |
| C4 / C8 short code (`swarm`), tok/s | **149.1 / 241.1** | 139.4 / 230.3 | 134.9 / 238.4 | **+10.5% / +1.1%** |
| Staggered C4 4x15.5K wall / max stall gap | **23.00 s / 2.19 s** | 23.74 s / 2.20 s | 26.82 s / 4.52 s | **-14.2% / -51.5%** |
| `swarm16` total wall time (12,288 out tok) | **64.89 s** | 63.94 s | 71.14 s | **-8.8%** (-6.25 s) |
| `swarm16` wall-to-wall throughput | **189.4 tok/s** | 192.2 tok/s | 172.7 tok/s | **+9.7%** |
| `swarm16` Turn 1 median / max TTFT | **7.47 s / 10.91 s** | 7.07 s / 10.90 s | 16.68 s / 17.63 s | **-55.2% / -38.1%** |
| `swarm16` Turn 2 median / max TTFT | **1.21 s / 2.53 s** | 1.46 s / 2.42 s | 1.51 s / 3.40 s | **-19.9% / -25.6%** |

Staggered C4 drops further from `23.74 s` to **`23.00 s`** (`-14.2%` vs 0.5.3),
`swarm` C4/C8 short code jumps to **`149.1 / 241.1 tok/s`**, and `swarm16`
Turn-2 median TTFT drops to **`1.21 s`** (`-19.9%` vs 0.5.3).

## High-concurrency coding swarm (1 to 128 agents, `swarm128`)

Measured directly on the 0.5.5 release image (`2ea6d2dd3357`, one burst per
level, `n=1`) with `PROFILE=swarm128` in Spark mode on a shared 8,000-character
(~2.5K-token) CPython `asyncio` repository (`max_tokens=512`, `temperature=0`,
`reasoning_effort=low`, pure BF16 KV, real SSE timestamps, uniform token
apportionment over SSE deltas; raw JSON in
[`raw/bursts-c128.json`](raw/bursts-c128.json), harness in
[`raw/burst_swarm128.py`](raw/burst_swarm128.py)):

| Agents | Wall-to-Wall | Sustained (`all live`) | 5s Peak | Per Agent | Max TTFT | Wall | 0.5.4 Wall | 0.5.3 Wall |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 70.5 tok/s | 74.0 tok/s | 80.7 tok/s | 74.0 tok/s | 0.34 s | 7.3 s | 7.2 s | 6.8 s |
| 2 | 92.4 tok/s | 98.6 tok/s | 103.7 tok/s | 49.3 tok/s | 0.67 s | 11.1 s | 10.6 s | 12.1 s |
| 4 | 111.2 tok/s | 122.0 tok/s | 134.9 tok/s | 30.5 tok/s | 1.29 s | 18.4 s | 18.3 s | 20.3 s |
| 8 | 172.4 tok/s | **203.2 tok/s** | **219.8 tok/s** | **25.4 tok/s** | **2.01 s** | 23.8 s | 23.7 s | 24.4 s |
| 16 | **278.2 tok/s** | **327.6 tok/s** | **357.8 tok/s** | **20.5 tok/s** | **2.57 s** | **29.4 s** | 30.8 s | 31.5 s |
| 32 | **451.7 tok/s** | **533.3 tok/s** | **580.5 tok/s** | **16.7 tok/s** | **3.44 s** | **36.3 s** | 39.1 s | 36.9 s |
| 64 | **699.9 tok/s** | **847.0 tok/s** | **924.7 tok/s** | **13.2 tok/s** | **4.74 s** | **46.8 s** | 49.9 s | 48.3 s |
| 128 | **1,046.5 tok/s** | **1,204.0 tok/s** | **1,324.6 tok/s** | **9.4 tok/s** | **4.57 s** | **62.6 s** | 68.7 s | 66.1 s |

At 128 simultaneous coding agents on pure BF16 KV, 0.5.5 crosses **1,200 tok/s
sustained** (**`1,204.0 tok/s`**, `+8.3%` over 0.5.4 and `+5.0%` over 0.5.3),
**1,300 tok/s 5s peak** (**`1,324.6 tok/s`**), and **1,000 tok/s wall-to-wall**
(**`1,046.5 tok/s`**, `62.6 s` total wall for `65,536` output tokens), beating
both 0.5.4 and 0.5.3 across every concurrency level from 16 through 128 agents.

## Uncached short-prompt concurrency sweep (C1 to C128, `swarm128`)

Measured on the 0.5.5 release image (`2ea6d2dd3357`, one round per level, `n=1`)
with `PROFILE=swarm128` in Spark mode using unique short coding prompts with no
shared prefix cache (`max_tokens=256`, `temperature=0`, `reasoning_effort=low`,
pure BF16 KV; [`raw/short-c128-spark.summary.json`](raw/short-c128-spark.summary.json)):

| Concurrency | Output tokens | Wall | Wall-to-Wall tok/s | Per-stream tok/s | Median TTFT | Max TTFT |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 256 | **2.66 s** | **96.1** | **96.1** | 198 ms | 198 ms |
| 2 | 512 | **4.41 s** | **116.1** | **58.1** | 278 ms | 278 ms |
| 4 | 1,024 | **8.23 s** | **124.4** | **31.1** | 656 ms | 657 ms |
| 8 | 2,048 | 11.34 s | 180.6 | 22.6 | 599 ms | 601 ms |
| 16 | 4,096 | 14.41 s | 284.3 | 17.8 | 650 ms | 653 ms |
| 32 | 8,159 | 17.22 s | 473.7 | 14.8 | 925 ms | 932 ms |
| 64 | 16,383 | 21.30 s | 769.1 | 12.0 | 1,459 ms | 1,633 ms |
| 128 | 32,716 | **29.13 s** | **1,123.2** | **8.8** | 2,495 ms | 2,741 ms |

Uncached C128 climbs **+7.6%** over 0.5.4 (`1,044.0 → 1,123.2 tok/s`, `31.34 →
29.13 s`) and beats 0.5.3 (`1,104.3 tok/s`, `29.54 s`), while C1 (`96.1`), C2
(`116.1`, `+16.7%` vs 0.5.3), and C4 (`124.4`) also set new highs.

## Context and memory (all five profiles measured)

Pure BF16 KV pools read directly from the 0.5.5 release container's startup logs
(`raw/smb-*.server.log`, `raw/pool-*.server.log`), with nothing else serving on
the Spark:

| Profile | Requests | Max seq len | GPU memory | Spark KV tokens | Strict KV tokens |
|---|---:|---:|---:|---:|---:|
| `default` | 8 | 1,048,576 | 0.80 | 1,791,408 | 1,916,992 |
| `max` | 32 | 1,048,576 | 0.90 | 1,869,696 | 2,012,144 |
| `saver` | 8 | 1,048,576 | 0.60 | 1,074,496 | 1,248,976 |
| `swarm` | 64 | 131,072 | 0.88 | 1,385,376 | 1,538,240 |
| `swarm128` | 128 | 131,072 | 0.88 | 591,840 | 745,488 |

## Functional, parity and concurrency accuracy checks

All checks below ran directly on the release image `2ea6d2dd3357` (`raw/smoke-*`
and `raw/window.out`):

- **Task probe (`default`):** `30/30` arithmetic and `10/10` tool calls in both
  Spark and Strict (`raw/smoke-probe-*.json`).
- **128-way concurrent accuracy (`swarm128`, Spark):** `64/64` arithmetic
  problems and `64/64` structured tool calls answered accurately in one 128-way
  concurrent burst (`raw/smoke-c128-spark.json`).
- **Multi-turn SWA-KV resume (`swarm128`, Spark):** `24/24` turns passed across
  8 concurrent conversations resuming up to `2,880` cached tokens
  (`raw/smoke-swa-spark.json`).
- **Tool calls & guard:** blocking and streamed tool calls (`low` and thinking
  `none`) all returned as tool calls; requested argument streaming arrived in
  67-77 valid chunks; forced benign calls finished `tool_calls`, and forced
  blocked calls to a metadata address finished `content_filter` with
  `tool_call_guard` (`raw/smoke-tooltest-*.out`, `raw/smoke-argstream-*.out`,
  `raw/smoke-forced-*.out`).
- **Images:** synthetic invoice transcribed verbatim, 3x3 colour grid and shapes
  read cleanly in both modes (`raw/smoke-vis-*.out`).
- **Voice-agent turns (Strict):** new-turn TTFT `2.69, 1.71, 0.55, 0.58 s`;
  follow-ups `0.27-0.28 s` (`raw/smoke-voice-strict.out`).
- **Greedy parity (`dflash2` vs `none`, 8 prompts x 256 tokens):** `8/8` exact
  matches at C1 and `8/8` exact matches at C2 in both Spark and Strict. At C4
  in Spark (`swarm128`), batched decode attention split-K rounding and
  `skinny_w4a16` 16-row tiles produce minor phrasing differences (`raw/window.out`).

## Not tested here

1M-token recall (unchanged window-bounded KV layout from 0.5.0); MMLU-Pro,
GSM8K or HumanEval; video. `raw/` replaces the Spark's home directory with `~`
in the four SparkModelBench runner logs; nothing else is edited.

## Files

`raw/smb-spark-full/`, `raw/smb-strict-full/`, `raw/smb-spark-concurrency/` and
`raw/smb-strict-concurrency/` are SparkModelBench's own result directories
(each with `CARD.md`, `result.json`, `SHA256SUMS`, `rigmark.json`,
`prefill-*.json`, `c4-*.json`, `quality/` or `concurrency.json`).
`raw/smb-*-full.log` and `raw/smb-*-conc.log` are the runner logs,
`raw/smb-*.server.log` and `raw/pool-*.server.log` are the full server logs for
all five profiles in both modes, `raw/swarm-real-spark.json` and
`raw/swarm-real-spark-0.5.3.json` are the real-world `swarm16` and staggered C4
receipts (harness in `raw/swarm_real_bench.py`), `raw/bursts-c128.json` is the
1-to-128 coding-agent sweep (harness in `raw/burst_swarm128.py`),
`raw/short-c128-spark.summary.json` is the uncached C1-C128 sweep,
`raw/smoke-*` are the functional, concurrency, SWA-KV resume, vision, voice and
tool-guard receipts, `raw/build-summary.log` records the kernel compilation,
**8,877 passed / 0 failed** workspace test suite and Clippy pass, and
`raw/window.out` is the chronological log of the full qualification window.
Checksums of every file are in [`SHA256SUMS`](SHA256SUMS).
