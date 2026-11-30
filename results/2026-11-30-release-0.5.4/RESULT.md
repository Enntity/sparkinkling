<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkInkling 0.5.4 release: Blackwell NVFP4 prefill, BM128xBN256 MoE, in-pass tail checkpointing, and real-world multi-agent swarm concurrency (2026-11-30)

The release image `ghcr.io/enntity/atlas-sparkinkling:14e495b4f57d` (also tagged
`:0.5.4`, image `sha256:d4646afcc1f5`; Atlas `Enntity/atlas`
`inkling2/rc-0.5.4-20261130` at `ecae990e6`, tree `3091b9ac`, the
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
(`2026-11-30T19:53:58Z` to `20:56:37Z`, `raw/window.out`). Weights:
`thinkingmachines/Inkling-2-Mini` @ `ed40e7da625f`; Spark adds
`Enntity/Inkling-2-Mini-Spark-NVFP4` @ `e9df93dc`; drafter
`incoai/Inkling-2-Mini-DFlash2` @ `4f9088ea66c2`.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**
([RigMark](https://github.com/alexellis/rigmark),
[RigMark Quality](https://github.com/alexellis/rigmark-quality)); Enntity adds
the staggered four-request field guide and the real-world 16-agent two-turn
coding swarm benchmark (`raw/swarm_real_bench.py`). The suite is pinned as the
`bench/sparkmodelbench` submodule.

The image build ran the engine's whole CPU workspace suite (**8,876 tests
passed, 0 failed**) and workspace Clippy (`raw/build-summary.log`).

## What changed since 0.5.3

- **Native Blackwell `cuBLASLt` NVFP4 dense prefill + load-time bucket prewarm:**
  moves Spark prefill dense projections (`wq/wk/wv/wr/gate` and `wo`) onto
  Blackwell `cuBLASLt` NVFP4 Tensor Core GEMMs (`cublaslt/nvfp4.rs`, `128x4`
  swizzled UE4M3 block scales, tightened per-tensor scales `1/32` on inputs and
  `1/128` on `wo` so `sigmoid(gate) * attn_out` never underflows or saturates),
  with load-time algorithm prewarming across `M` buckets (`512/2048/8192`) so
  Request 1 pays zero cold autotune latency.
- **Zero-spill `BM=128 x BN=256` NVFP4 MoE prefill, fused `flash_prefill` `wo` epilogue, SMEM `msg_gate_norm`, and `block_res_row_q1`:**
  upgrades NVFP4 MoE prefill (`inkling2_moe_bm256.cu`) to zero-spill
  `BM=128 x BN=256 STAGES=2` kernels (fused `gate_up` and contiguous-A `down`),
  fuses direct NVFP4 activation + swizzled-scale output into
  `inkling2_flash_prefill` for any `rows >= 128` (eliminating BF16 `s.gated`
  round-trips and 48 quantize launches), adds SMEM-resident hybrid-grid
  `inkling2_msg_gate_norm_r16_smem`, single-pass fused `kv_conv_norm_cache` and
  `moe_reduce_sconv`, and `MAX_Q=1` `inkling2_block_res_row_q1`.
- **In-pass Inkling 2 tail prefix-cache checkpointing:** replaces the ~100 ms
  16-31 token tail-split forward pass on cold prompts >= 512 tokens with an
  in-pass capture of each visit's 4 FIR short-conv states into a 3.66 MiB device
  staging buffer (`tail_ckpt.rs`, `inkling2_ckpt.rs`) and pre-trim sliding-window
  KV block pinning (`kv_window::queue_pin_at`).
- **Decode attention `mr5..mr8` & DFlash2 NVFP4 twins:** extends multi-row
  decode attention with `mr5..mr8`, `L1::no_allocate` streaming KV loads, and
  shift-mask unpacking; adds balanced `skinny_w4a16_t1_k2304/k3072` warps; and
  dispatches Spark DFlash2 layers, context `fc`/`fused_kv`, and dynamic conv
  projections onto NVFP4 `skinny_w4a16` twins (capped at `m <= 64` so C16..C128
  stay on `cuBLASLt` BF16 GEMMs) alongside `dense_gemv_tc` and async
  host-to-device draft uploads (`ATLAS_DFLASH_NVFP4_TC=1`,
  `ATLAS_DFLASH_CTX_NVFP4=1`, `ATLAS_DFLASH_CONV_TWIN=nvfp4`,
  `ATLAS_DFLASH_CTX_ASYNC_POS=1`, `ATLAS_DFLASH_ASYNC_UPLOADS=1`).

## SparkModelBench results (`default` profile)

Medians of SparkModelBench's repetitions (five decode samples a workload, three
cold/replay pairs a prefill depth, three concurrency rounds); every repetition
is in `raw/smb-*`.

| | Spark 0.5.4 | Strict 0.5.4 | Spark 0.5.3 | Strict 0.5.3 | knapcio v2.9.7 |
|---|---:|---:|---:|---:|---:|
| Code decode, tok/s | 89.8 | 68.8 | 92.6 | 68.7 | **97.8** |
| Prose decode | **60.9** | 40.6 | 57.8 | 39.7 | 59.7 |
| Structured decode | 132.6 | 102.3 | 134.7 | 103.2 | **147.7** |
| Decode gates | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| Cold prefill 8K, tok/s (TTFT) | **7,664** (1.07 s) | 6,556 (1.25 s) | 5,126 (1.60 s) | 5,093 (1.61 s) | 5,818 (1.41 s) |
| 32K | **6,770** (4.84 s) | 5,906 (5.55 s) | 4,944 (6.63 s) | 4,932 (6.64 s) | 5,399 (6.07 s) |
| 64K | **5,847** (11.21 s) | 5,194 (12.62 s) | 4,470 (14.66 s) | 4,447 (14.74 s) | 4,812 (13.62 s) |
| 128K | **4,603** (28.48 s) | 4,195 (31.24 s) | 3,722 (35.22 s) | 3,715 (35.28 s) | 3,973 (32.99 s) |
| 256K | **3,240** (80.90 s) | 3,037 (86.33 s) | 2,781 (94.27 s) | 2,763 (94.86 s) | 2,815 (93.14 s) |
| Immediate replay TTFT, 8K / 32K / 256K | **0.11 / 0.12 / 0.24 s** | 0.12 / 0.13 / 0.24 s | 0.12 / 0.14 / 0.35 s | 0.12 / 0.14 / 0.36 s | — / 1.69 / 4.62 s |
| Code, aggregate tok/s at 1 / 2 / 4 / 8 requests | **69.3** / 94.0 / 118.8 / 193.7 | 47.8 / 69.0 / 89.6 / 140.8 | 62.1 / 86.9 / 116.3 / 192.3 | 50.5 / 65.0 / 86.5 / 151.8 | 68.9 / **99.2 / 152.0 / 243.4** |
| C8 per-stream TTFT | 0.70 s | 0.83 s | **0.68 s** | 0.71 s | — |
| RigMark Quality, tasks passed | 3/4 | 3/4 | 3/4 | 3/4 | 3/4 |

- **Cold prefill leaps across every depth in both modes:** Spark jumps
  **+49.5%** at 8K (`5,126 → 7,664 tok/s`, `1.60 → 1.07 s`), **+36.9%** at 32K
  (`4,944 → 6,770 tok/s`, `6.63 → 4.84 s`), **+30.8%** at 64K
  (`4,470 → 5,847 tok/s`), **+23.7%** at 128K (`3,722 → 4,603 tok/s`), and
  **+16.5%** at 256K (`2,781 → 3,240 tok/s`), leading knapcio v2.9.7 by **+15%
  to +32%** at every measured depth. Even **Strict** (unmodified BF16 attention
  projections) now beats knapcio v2.9.7 at every prefill depth (`6,556 / 5,906 /
  5,194 / 4,195 / 3,037 tok/s`).
- **Immediate replay TTFT drops up to 31%** (`0.35 → 0.24 s` at 256K in Spark,
  `0.12 s` at 32K — **14x faster** than knapcio's `1.69 s` at 32K and **19x
  faster** than its `4.62 s` at 256K) thanks to in-pass tail checkpointing and
  the faster suffix prefill kernels.
- **Decode & concurrency:** Spark prose decode rises **+5.3%** (`57.8 → 60.9
  tok/s`, passing knapcio's `59.7`), and SparkModelBench short-code concurrency
  improves at every level C1 through C8 (`62.1 → 69.3` at C1, passing knapcio's
  `68.9`; `86.9 → 94.0` at C2, **+8.2%**; `116.3 → 118.8` at C4; `192.3 → 193.7`
  at C8). Strict prose (`39.7 → 40.6`), C2 (`65.0 → 69.0`), and C4 (`86.5 → 89.6`)
  also rise. Long-form code (`89.8` vs `92.6`) and structured (`132.6` vs
  `134.7`) sit within ~2-3% of 0.5.3.
- Every cold prefill reported zero cached tokens. Immediate replay TTFT is
  `0.11 / 0.12 / 0.13 / 0.16 / 0.24 s` across 8K / 32K / 64K / 128K / 256K in
  Spark (`0.12 / 0.13 / 0.14 / 0.17 / 0.24 s` in Strict).
- In RigMark Quality (one run per mode), both modes passed `python-expiry`,
  `payment-recovery` and `evidence-revisions`, and finished `go-transfer-ledger`
  with its acceptance check failing (Spark `12.8 / 66.4 / 5.3 / 5.1 s`, Strict
  `19.7 / 80.7 / 5.8 / 5.6 s`).
- As in 0.5.1-0.5.3, SparkModelBench's staggered C4 lane asks for thinking off,
  which Inkling 2 Mini does not have, so it is not a result for it
  ([why](../2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).

## Real-world multi-agent coding swarm & staggered C4 (`swarm` profile, Spark)

Measured directly on the 0.5.4 release image (`14e495b4f57d`) vs the 0.5.3
release image (`85fe08437612`) on the same Spark with `PROFILE=swarm` in Spark
mode (`temperature=0`, `reasoning_effort=low`, pure BF16 KV; harness in
[`raw/swarm_real_bench.py`](raw/swarm_real_bench.py), 0.5.4 receipt in
[`raw/swarm-real-spark.json`](raw/swarm-real-spark.json), 0.5.3 baseline in
[`raw/swarm-real-spark-0.5.3.json`](raw/swarm-real-spark-0.5.3.json)):

- **Staggered C4 (4 x ~15.5K cold codebase prompts arriving 1 s apart, 400 out tokens each):**
  total wall time drops **-11.5%** (`26.82 → 23.74 s`), Request 1 TTFT drops
  from `3.10 s` to **`2.19 s`**, and worst inter-token stall gap across active
  streams is cut in half (**`4.52 s → 2.20 s`**).
- **16-agent 2-turn coding swarm (`swarm16`):** 16 agents arrive staggered over a
  shared ~12K-token codebase plus unique task diffs, generate 384 tokens on
  Turn 1, then send a Turn 2 follow-up with tool output (`404K` total prompt
  tokens, `78.2%` prefix-cache hit via in-pass tail checkpoints, `12,288` total
  output tokens):

| Metric | Spark 0.5.4 | Spark 0.5.3 | Delta |
|---|---:|---:|---:|
| Cold 8K prefill (`swarm`), tok/s (TTFT) | **7,685.8** (1.07 s) | 4,670.9 (1.79 s) | **+64.5%** |
| Cold 32K prefill (`swarm`), tok/s (TTFT) | **6,799.9** (4.82 s) | 4,863.8 (6.84 s) | **+39.8%** |
| Staggered C4 4x15.5K wall / max stall gap | **23.74 s / 2.20 s** | 26.82 s / 4.52 s | **-11.5% / -51.4%** |
| `swarm16` total wall time (12,288 out tok) | **63.94 s** | 71.14 s | **-10.1%** (-7.20 s) |
| `swarm16` wall-to-wall throughput | **192.2 tok/s** | 172.7 tok/s | **+11.3%** |
| `swarm16` Turn 1 median / max TTFT | **7.07 s / 10.90 s** | 16.68 s / 17.63 s | **-57.6% / -38.2%** |
| `swarm16` Turn 2 median / max TTFT | **1.46 s / 2.42 s** | 1.51 s / 3.40 s | **-3.3% / -28.8%** |

## High-concurrency coding swarm (1 to 128 agents, `swarm128`)

Measured directly on the 0.5.4 release image (`14e495b4f57d`, one burst per
level, `n=1`) with `PROFILE=swarm128` in Spark mode on a shared 8,000-character
(~2.5K-token) CPython `asyncio` repository (`max_tokens=512`, `temperature=0`,
`reasoning_effort=low`, pure BF16 KV, real SSE timestamps, uniform token
apportionment over SSE deltas; raw JSON in
[`raw/bursts-c128.json`](raw/bursts-c128.json), harness in
[`raw/burst_swarm128.py`](raw/burst_swarm128.py)):

| Agents | Wall-to-Wall | Sustained (`all live`) | 5s Peak | Per Agent | Max TTFT | Wall | 0.5.3 Wall (Max TTFT) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 70.7 tok/s | 74.2 tok/s | 80.7 tok/s | 74.2 tok/s | 0.34 s | 7.2 s | 6.8 s (0.31 s) |
| 2 | **96.3 tok/s** | **101.7 tok/s** | **111.2 tok/s** | **50.8 tok/s** | **0.31 s** | **10.6 s** | 12.1 s (0.93 s) |
| 4 | **111.8 tok/s** | **122.0 tok/s** | **142.2 tok/s** | **30.5 tok/s** | **1.25 s** | **18.3 s** | 20.3 s (1.95 s) |
| 8 | **172.6 tok/s** | **200.4 tok/s** | **218.8 tok/s** | **25.1 tok/s** | **2.16 s** | **23.7 s** | 24.4 s (2.61 s) |
| 16 | **265.7 tok/s** | **317.2 tok/s** | **343.6 tok/s** | **19.8 tok/s** | **2.79 s** | **30.8 s** | 31.5 s (3.04 s) |
| 32 | 419.5 tok/s | 505.5 tok/s | 554.9 tok/s | 15.8 tok/s | 4.45 s | 39.1 s | 36.9 s (3.39 s) |
| 64 | 656.7 tok/s | 806.3 tok/s | **872.3 tok/s** | 12.6 tok/s | 5.91 s | 49.9 s | 48.3 s (4.85 s) |
| 128 | 953.7 tok/s | **1,111.4 tok/s** | **1,250.7 tok/s** | 8.7 tok/s | 4.98 s | 68.7 s | 66.1 s (4.29 s) |

0.5.4 improves wall time and max TTFT across the interactive coding-team band
from **2 to 16 simultaneous agents** (C2 `12.1 → 10.6 s`, `+13.4%` wall-to-wall;
C4 `20.3 → 18.3 s`, `+10.9%`; C8 `24.4 → 23.7 s`; C16 `31.5 → 30.8 s`) while
sustaining **1,111.4 tok/s** (**1,250.7 tok/s** 5s peak) across 128 simultaneous
agents on pure BF16 KV (`n=1`).

## Uncached short-prompt concurrency sweep (C1 to C128, `swarm128`)

Measured on the 0.5.4 release image (`14e495b4f57d`, one round per level, `n=1`)
with `PROFILE=swarm128` in Spark mode using unique short coding prompts with no
shared prefix cache (`max_tokens=256`, `temperature=0`, `reasoning_effort=low`,
pure BF16 KV; [`raw/short-c128-spark.summary.json`](raw/short-c128-spark.summary.json)):

| Concurrency | Output tokens | Wall | Wall-to-Wall tok/s | Per-stream tok/s | Median TTFT | Max TTFT |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 256 | 2.77 s | 92.3 | 92.3 | 198 ms | 198 ms |
| 2 | 512 | **4.57 s** | **111.9** | **56.0** | **256 ms** | **341 ms** |
| 4 | 1,024 | **8.59 s** | **119.3** | **29.8** | **677 ms** | **678 ms** |
| 8 | 2,048 | 11.88 s | 172.4 | 21.5 | 547 ms | 549 ms |
| 16 | 4,096 | 14.53 s | 282.0 | 17.6 | 659 ms | 775 ms |
| 32 | 8,190 | 17.71 s | 462.5 | 14.5 | 934 ms | 1,075 ms |
| 64 | 16,383 | 22.46 s | 729.5 | 11.4 | 1,672 ms | 1,995 ms |
| 128 | 32,716 | 31.34 s | **1,044.0** | 8.2 | 2,643 ms | 2,915 ms |

At C2 and C4 with zero prefix cache, wall-to-wall throughput rises from `99.5`
to **`111.9 tok/s`** (**+12.5%**) and `118.4` to **`119.3 tok/s`**, scaling to
**1,044.0 tok/s** at 128 simultaneous uncached requests.

## Context and memory (all five profiles measured)

Pure BF16 KV pools read directly from the 0.5.4 release container's startup logs
(`raw/smb-*.server.log`, `raw/pool-*.server.log`), with nothing else serving on
the Spark:

| Profile | Requests | Max seq len | GPU memory | Spark KV tokens | Strict KV tokens |
|---|---:|---:|---:|---:|---:|
| `default` | 8 | 1,048,576 | 0.80 | 1,792,704 | 1,920,320 |
| `max` | 32 | 1,048,576 | 0.90 | 1,876,000 | 2,011,040 |
| `saver` | 8 | 1,048,576 | 0.60 | 1,090,944 | 1,221,024 |
| `swarm` | 64 | 131,072 | 0.88 | 1,373,376 | 1,530,960 |
| `swarm128` | 128 | 131,072 | 0.88 | 597,568 | 720,464 |

All five profiles match or slightly exceed 0.5.3's Spark KV pool capacity.

## Functional, parity and concurrency accuracy checks

All checks below ran directly on the release image `14e495b4f57d` (`raw/smoke-*`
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
- **Voice-agent turns (Strict):** new-turn TTFT dropped to `2.71, 1.72, 0.55,
  0.58 s` (down from `3.29, 1.96, 0.63, 0.67 s` in 0.5.3); follow-ups dropped to
  `0.28 s` (down from `0.37-0.40 s`, `raw/smoke-voice-strict.out`).
- **Greedy parity (`dflash2` vs `none`, 8 prompts x 256 tokens):** `8/8` exact
  matches at C1 and `8/8` exact matches at C2 in both Spark and Strict. At C4
  in Spark (`swarm128`), `1/8` matched identically to C1 `none` while the other
  7 diverged on minor phrasing differences (expected under batched C4 decode
  attention split-K rounding and `skinny_w4a16` 16-row tiles; `raw/window.out`).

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
`raw/swarm-real-spark.json`, `raw/swarm-real-spark-0.5.3.json`, and
`raw/swarm_real_bench.py` hold the real-world `swarm16` and staggered C4
measurements and harness; `raw/bursts-c128.json` and `raw/burst_swarm128.py`
hold the 1-to-128 coding swarm timestamps and harness;
`raw/short-c128-spark.summary.json` holds the uncached C1-C128 short-prompt
sweep; `raw/smoke-*` record the functional checks, 128-way accuracy probe and
multi-turn SWA-KV resume probe; `raw/window.out` is the full qualification
transcript.
