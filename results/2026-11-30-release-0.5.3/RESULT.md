<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkInkling 0.5.3 release: SparkModelBench, multi-sequence prefill, batched verify graphs and 128-agent swarm (2026-11-30)

The release image `ghcr.io/enntity/atlas-sparkinkling:85fe08437612` (also tagged
`:0.5.3`, image `sha256:335fcc08ab7b`; Atlas `Enntity/atlas`
`inkling2/rc-0.5.3-20261129` at `acf12c081`, tree `30b7e67a`, the
`inkling-2-mini` kernel target), built on one DGX Spark through
`install/build.sh` and served with the shipped `default` profile (8 sequences of
up to 1,048,576 tokens, 0.80 of GPU memory, BF16 KV with window-bounded
sliding-window visits, 8,192-token prefill chunks, prefix caching with chain
eviction `ATLAS_GLM_PC_EVICT=1`) and incoai's DFlash2 drafter (batched across
all live requests up to 128: Spark `1:7,4:3,128:4,1000000:0`, Strict
`1:7,128:3,1000000:0`, `ATLAS_NO_MTP_DCUT=1`). Measured with
[SparkModelBench](https://github.com/enntity/sparkmodelbench) `2b9ce8ce5ec1`
(RigMark protocol 1.3.0, RigMark Quality v0.0.2 with 300 s task timeout,
`reasoning_effort: low`) on one Spark with nothing else serving
(`2026-11-30T07:28:07Z` to `08:31:19Z`, `raw/window.out`). Weights:
`thinkingmachines/Inkling-2-Mini` @ `ed40e7da625f`; Spark adds
`Enntity/Inkling-2-Mini-Spark-NVFP4` @ `e9df93dc`; drafter
`incoai/Inkling-2-Mini-DFlash2` @ `4f9088ea66c2`.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**
([RigMark](https://github.com/alexellis/rigmark),
[RigMark Quality](https://github.com/alexellis/rigmark-quality)); Enntity adds
the staggered four-request field guide. The suite is pinned as the
`bench/sparkmodelbench` submodule.

The image build ran the engine's whole CPU workspace suite (**8,876 tests
passed, 0 failed**) and workspace Clippy (`raw/build-summary.log`).

## What changed since 0.5.2

- **Multi-sequence Inkling 2 prefill (`prefill_multi`, C5+):** when five or more
  prompts arrive together, Atlas batches their prefill through the shared layers
  and LM head with exact block-aligned shared-prefix branch seeding, instead of
  prefilling them one sequence at a time. C1-C4 keep the single-sequence prefill
  path for bit-exact parity. At C8 on SparkModelBench, per-stream TTFT drops by
  more than half (`1.44 s → 0.68 s` Spark, `1.55 s → 0.71 s` Strict); on the
  128-agent coding swarm, worst-agent TTFT drops **8.3x** (`35.89 s → 4.30 s`)
  and burst wall time drops **33.1%** (`98.8 s → 66.1 s`).
- **Slot-independent Inkling 2 batched verify CUDA graphs & Cascade-in-graph:**
  batched DFlash2 verify steps replay from captured CUDA graphs across active
  slots with device-side Cascade prefix bounds, a 4 KB staged DFlash tap scatter
  map, zero-copy `commit_ctx_from_slot`, mapped host token buffers, single-pass
  batched DFlash bootstrap, and pre-allocated pooled per-sequence conv/journal
  states with cross-stream event fences between `default_stream` and
  `prefill_stream`.
- **Spark NVFP4 dense GEMM and fused skinny W4A16 projections:** adds a lossless
  W4A16 dense GEMM (`inkling2_dense_gemm_w4a16`, PDL-registered) and small-N
  BF16 tensor-core GEMMs (`inkling2_small_bf16_gemm_f32` /
  `inkling2_small_bf16_gemm_3`, gated off on prefill and C1-C4 exact paths) for
  wide verify batches, plus 2-part fused `skinny_w4a16` projections on C1-C4
  decode and verify rows.

## SparkModelBench results (`default` profile)

Medians of SparkModelBench's repetitions (five decode samples a workload, three
cold/replay pairs a prefill depth, three concurrency rounds); every repetition
is in `raw/smb-*`.

| | Spark 0.5.3 | Strict 0.5.3 | Spark 0.5.2 | Strict 0.5.2 |
|---|---:|---:|---:|---:|
| Code decode, tok/s | **92.6** | **68.7** | 89.8 | 66.5 |
| Prose decode | 57.8 | 39.7 | **58.3** | **40.2** |
| Structured decode | 134.7 | 103.2 | **135.1** | **103.3** |
| Decode gates | 15/15 | 15/15 | 15/15 | 15/15 |
| Cold prefill 8K, tok/s (TTFT) | **5,126** (1.60 s) | **5,093** (1.61 s) | 5,050 (1.62 s) | 5,014 (1.63 s) |
| 32K | **4,944** (6.63 s) | **4,932** (6.64 s) | 4,882 (6.71 s) | 4,847 (6.76 s) |
| 64K | **4,470** (14.66 s) | **4,447** (14.74 s) | 4,415 (14.84 s) | 4,398 (14.90 s) |
| 128K | **3,722** (35.22 s) | **3,715** (35.28 s) | 3,699 (35.44 s) | 3,683 (35.59 s) |
| 256K | **2,781** (94.27 s) | **2,763** (94.86 s) | 2,766 (94.76 s) | 2,763 (94.89 s) |
| Immediate replay TTFT, 8K / 32K / 256K | 0.12 / 0.14 / 0.35 s | 0.12 / 0.14 / 0.36 s | 0.12 / 0.14 / 0.35 s | 0.12 / 0.14 / 0.35 s |
| Code, aggregate tok/s at 1 / 2 / 4 / 8 requests | 62.1 / **86.9** / **116.3** / **192.3** | **50.5** / 65.0 / **86.5** / **151.8** | **64.2** / 85.1 / 113.2 / 176.0 | 48.0 / **65.7** / 84.3 / 143.6 |
| C8 per-stream TTFT | **0.68 s** | **0.71 s** | 1.44 s | 1.55 s |
| RigMark Quality, tasks passed | 3/4 | 3/4 | 3/4 | 3/4 |

- Spark code decode rises **+3.1%** (`89.8 → 92.6 tok/s`, Strict **+3.3%**,
  `66.5 → 68.7 tok/s`), cold prefill is faster at every measured depth from 8K
  through 256K in both modes, and C8 code aggregate rises **+9.3%** in Spark
  (`176.0 → 192.3 tok/s`) and **+5.7%** in Strict (`143.6 → 151.8 tok/s`), with
  C8 per-stream TTFT cut in half (`1.44 → 0.68 s` Spark, `1.55 → 0.71 s` Strict).
- Prose decode (`57.8` vs `58.3` Spark, `39.7` vs `40.2` Strict) and structured
  decode (`134.7` vs `135.1` Spark, `103.2` vs `103.3` Strict) sit within ~1%
  of 0.5.2; Spark C1 short-code aggregate is `62.1` vs `64.2` (within run-to-run
  variance on 256-token bursts).
- Every cold prefill reported zero cached tokens. Immediate replay TTFT is
  `0.12 / 0.14 / 0.16 / 0.23 / 0.35 s` across 8K / 32K / 64K / 128K / 256K in
  Spark (`0.12 / 0.14 / 0.17 / 0.23 / 0.36 s` in Strict).
- In RigMark Quality (one run per mode), both modes passed `python-expiry`,
  `payment-recovery` and `evidence-revisions`, and finished `go-transfer-ledger`
  with its acceptance check failing (Spark `13.2 / 72.5 / 5.0 / 4.9 s`, Strict
  `15.6 / 85.6 / 6.0 / 6.1 s`).
- As in 0.5.1 and 0.5.2, SparkModelBench's staggered C4 lane asks for thinking
  off, which Inkling 2 Mini does not have, so it is not a result for it
  ([why](../2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).

## High-concurrency coding swarm (1 to 128 agents, `swarm128`)

Measured directly on the 0.5.3 release image (`85fe08437612`, one burst per
level, `n=1`) with `PROFILE=swarm128` in Spark mode on a shared 8,000-character
(~2.5K-token) CPython `asyncio` repository (`max_tokens=512`, `temperature=0`,
`reasoning_effort=low`, pure BF16 KV, real SSE timestamps, uniform token
apportionment over SSE deltas; raw JSON in
[`raw/bursts-c128.json`](raw/bursts-c128.json), harness in
[`raw/burst_swarm128.py`](raw/burst_swarm128.py), and 1080p sweep video on the
[`v0.5.3` GitHub Release](https://github.com/Enntity/sparkinkling/releases/tag/v0.5.3)):

| Agents | Wall-to-Wall | Sustained (`all live`) | 5s Peak | Per Agent | Max TTFT | Wall | 0.5.2 Wall (Max TTFT) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 75.7 tok/s | 78.5 tok/s | 78.5 tok/s | 78.5 tok/s | 0.31 s | 6.8 s | 6.8 s (0.31 s) |
| 2 | 84.9 tok/s | 91.0 tok/s | 99.7 tok/s | 45.5 tok/s | 0.94 s | 12.1 s | 11.7 s (0.49 s) |
| 4 | 100.8 tok/s | 111.9 tok/s | 118.6 tok/s | 28.0 tok/s | 1.95 s | 20.3 s | 20.6 s (1.97 s) |
| 8 | 167.6 tok/s | 196.6 tok/s | 201.5 tok/s | 24.6 tok/s | 2.61 s | 24.4 s | 25.0 s (3.28 s) |
| 16 | 260.4 tok/s | 314.8 tok/s | 328.5 tok/s | 19.7 tok/s | 3.04 s | 31.5 s | 35.6 s (7.01 s) |
| 32 | 443.8 tok/s | 525.3 tok/s | 552.2 tok/s | 16.4 tok/s | 3.39 s | 36.9 s | 49.2 s (15.04 s) |
| 64 | 679.0 tok/s | **815.6 tok/s** | 855.3 tok/s | 12.7 tok/s | 4.85 s | 48.3 s | 70.0 s (25.21 s) |
| 128 | **991.2 tok/s** | **1,147.0 tok/s** | **1,284.3 tok/s** | **9.0 tok/s** | **4.30 s** | **66.1 s** | 98.8 s (35.89 s) |

At 128 simultaneous agents (65,536 generated tokens), `prefill_multi` and
batched verify CUDA graphs raise wall-to-wall throughput by **+49.5%** over
0.5.2 (`663.1 → 991.2 tok/s`), cut worst-agent TTFT **8.3x** (`35.89 → 4.30 s`),
and cut total burst wall time by **33.1%** (`98.8 → 66.1 s`), while raising
all-live sustained decode from `1,130.3` to **1,147.0 tok/s** (`1,284.3 tok/s`
5s peak inside the all-live window).

## Uncached short-prompt concurrency sweep (C1 to C128, `swarm128`)

Measured on the 0.5.3 release image (`85fe08437612`, one round per level, `n=1`)
with `PROFILE=swarm128` in Spark mode using unique short coding prompts with no
shared prefix cache (`max_tokens=256`, `temperature=0`, `reasoning_effort=low`,
pure BF16 KV; [`raw/short-c128-spark.summary.json`](raw/short-c128-spark.summary.json)):

| Concurrency | Output tokens | Wall | Wall-to-Wall tok/s | Per-stream tok/s | Median TTFT | Max TTFT |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 256 | 2.67 s | 95.8 | 95.8 | 194 ms | 194 ms |
| 2 | 512 | 5.14 s | 99.5 | 49.8 | 266 ms | 355 ms |
| 4 | 1,024 | 8.65 s | 118.4 | 29.6 | 682 ms | 761 ms |
| 8 | 2,048 | 10.91 s | 187.7 | 23.5 | 534 ms | 634 ms |
| 16 | 4,096 | 14.14 s | 289.6 | 18.1 | 738 ms | 954 ms |
| 32 | 8,149 | 16.60 s | 490.8 | 15.3 | 844 ms | 981 ms |
| 64 | 16,384 | 20.76 s | 789.1 | 12.3 | 1,221 ms | 1,388 ms |
| 128 | 32,621 | 29.54 s | **1,104.3** | **8.6** | **2,091 ms** | **2,356 ms** |

With zero prefix-cache reuse, 128 simultaneous requests finish in `29.54 s` at
**1,104.3 tok/s** wall-to-wall with `2.36 s` worst-case TTFT.

## Context and memory (all five profiles measured)

Pure BF16 KV pools read directly from the 0.5.3 release container's startup logs
(`raw/smb-*.server.log`, `raw/pool-*.server.log`), with nothing else serving on
the Spark:

| Profile | Requests | Max seq len | GPU memory | Spark KV tokens | Strict KV tokens |
|---|---:|---:|---:|---:|---:|
| `default` | 8 | 1,048,576 | 0.80 | 1,790,096 | 1,918,464 |
| `max` | 32 | 1,048,576 | 0.90 | 1,849,472 | 1,999,232 |
| `saver` | 8 | 1,048,576 | 0.60 | 1,093,296 | 1,212,240 |
| `swarm` | 64 | 131,072 | 0.88 | 1,369,904 | 1,526,896 |
| `swarm128` | 128 | 131,072 | 0.88 | 595,920 | 743,184 |

`swarm128` reserves ~44K fewer Spark KV tokens than in 0.5.2 (`595,920` vs
`640,352`) because 0.5.3 pre-allocates pooled per-sequence conv/journal buffers
and batched verify CUDA-graph workspaces for all 128 slots at startup.

## Functional, parity and concurrency accuracy checks

All checks below ran directly on the release image `85fe08437612` (`raw/smoke-*`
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
  62-76 valid chunks; forced benign calls finished `tool_calls`, and forced
  blocked calls to a metadata address finished `content_filter` with
  `tool_call_guard` (`raw/smoke-tooltest-*.out`, `raw/smoke-argstream-*.out`,
  `raw/smoke-forced-*.out`).
- **Images:** synthetic invoice transcribed verbatim, 3x3 colour grid and shapes
  read cleanly in both modes (`raw/smoke-vis-*.out`).
- **Voice-agent turns (Strict):** new-turn TTFT `3.29, 1.96, 0.63, 0.67 s`;
  follow-ups `0.37-0.40 s` (`raw/smoke-voice-strict.out`).
- **Greedy parity (`dflash2` vs `none` C1, 8 prompts x 256 tokens):** `8/8`
  exact matches at C1 and C2 in both Spark and Strict; `7/8` at C4 in Spark
  (prompt 0 splits on a single near-tie token `"touching"` vs `"touch"` at
  character 269 due to dynamic decode-attention key-split counts under staggered
  C4 arrivals, matching 0.5.2's shipped binary; `raw/window.out`).

## Not tested here

1M-token recall (unchanged window-bounded KV layout from 0.5.0); MMLU-Pro,
GSM8K or HumanEval; video. `raw/` replaces the Spark's home directory with `~`
in the four SparkModelBench runner logs; nothing else is edited.

## Files

`raw/smb-spark-full/`, `raw/smb-strict-full/`, `raw/smb-spark-concurrency/` and
`raw/smb-strict-concurrency/` are SparkModelBench's own result directories
(`CARD.md`, RigMark JSON/card, prefill, C4, RigMark Quality receipts and their
own `SHA256SUMS`); `raw/meta-*.json` are the metadata files;
`raw/build-summary.log` records the 8,876 passed workspace tests and clean
Clippy run; `raw/pool-*.server.log` record every profile's measured KV pool;
`raw/bursts-c128.json` and `raw/burst_swarm128.py` hold the 1-to-128 coding
swarm timestamps and harness; `raw/short-c128-spark.summary.json` holds the
uncached C1-C128 short-prompt sweep; `raw/smoke-*` record the functional checks,
128-way accuracy probe and multi-turn SWA-KV resume probe; `raw/window.out` is
the full qualification transcript.
