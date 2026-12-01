<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkInkling 0.5.6 release: decoupled SWA snapshot pins (`ATLAS_KV_WINDOW_PINS`), redesigned `swarm` / `swarm128` profiles, >1M pure BF16 KV on every profile (2026-12-01)

The release image `ghcr.io/enntity/atlas-sparkinkling:7912e49a6796` (also tagged
`:0.5.6`, manifest digest
`sha256:b04155731cbbefa89b8aae473b54618038b5fa2173f582e9dc35e61f32011a48`; Atlas
`Enntity/atlas` `inkling2/rc-0.5.6-20261201` at `393c70853`, tree `ebcb1f5a`,
the `inkling-2-mini` kernel target), built on one DGX Spark through
`install/build.sh` and measured with
[SparkModelBench](https://github.com/enntity/sparkmodelbench) `2b9ce8ce5ec1`
(RigMark protocol 1.3.0, RigMark Quality v0.0.2, `reasoning_effort: low`,
temperature 0) on one dedicated DGX Spark with nothing else serving
(`2026-12-01T14:21:47Z` to `2026-12-01T15:32:16Z`, `raw/window-a*.out`,
`raw/window-b.out`). Weights: `thinkingmachines/Inkling-2-Mini` @
`ed40e7da625f`; Spark adds `Enntity/Inkling-2-Mini-Spark-NVFP4` @ `e9df93dc`;
drafter `incoai/Inkling-2-Mini-DFlash2` @ `4f9088ea66c2`.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**
([RigMark](https://github.com/alexellis/rigmark),
[RigMark Quality](https://github.com/alexellis/rigmark-quality)); Enntity adds
the real-world 16-agent two-turn coding swarm benchmark
(`raw/swarm_real_bench.py`) and the 1-to-128 coding swarm burst harness
(`raw/burst_swarm128.py`).

The image build ran the engine's whole CPU workspace suite (**8,880 tests
passed, 0 failed**, including 3 new `kv_window` tests for
`ATLAS_KV_WINDOW_PINS`) and workspace Clippy with zero warnings
(`raw/build-summary.log`).

## What changed since 0.5.5

- **Decoupled SWA prefix-cache snapshot pins (`ATLAS_KV_WINDOW_PINS` in
  `kv_window.rs`):** Previously Atlas tied the sliding-window snapshot pin count
  to `max(budget / 8 / pin_bytes, --max-num-seqs)`, forcing `swarm128` to
  reserve 256 total SWA windows (128 live + 128 pinned = 43.8 GiB) while capping
  smaller-batch profiles at ~55 pins. `0.5.6` adds `ATLAS_KV_WINDOW_PINS` so
  profiles set live GPU decode slots (`--max-num-seqs`) and warm cached
  multi-turn conversation count (`pins`) independently. Unset behavior is
  unchanged (`saver`, `default`, and `max` are unchanged from 0.5.5).
- **Redesigned `swarm` profile for real multi-turn coding swarms:** `48` live
  GPU decode slots, **`96` warm pinned SWA snapshots** (`ATLAS_KV_WINDOW_PINS=96`),
  `262,144`-token max context (2× `0.5.5`), `0.90` GPU memory utilization, and
  `ATLAS_DFLASH_CTX_WINDOW=2048`. Because coding agents alternate between tool
  execution and generation, 48 active GPU slots serve ~96 multi-turn agents with
  every paused conversation kept prefix-cache-warm across tool calls, lifting
  the pure BF16 global KV pool to **1,594,000 tokens** in Spark (**1,746,016**
  in Strict, `+204K` over 0.5.5) with `MemAvailable ≥ 5.67 GiB` under load.
- **Upgraded `swarm128` profile past 1M pure BF16 KV tokens:** `128` live GPU
  decode slots, **`64` warm pinned SWA snapshots** (`ATLAS_KV_WINDOW_PINS=64`),
  `131,072`-token max context, `0.90` utilization, and
  `ATLAS_DFLASH_CTX_WINDOW=2048`. Reclaiming 64 redundant pin windows and
  aligning utilization to `0.90` expands the pure BF16 global KV pool by
  **+72.6%** (`592K → 1,021,808` Spark; `745K → 1,184,960` Strict) while keeping
  `MemAvailable ≥ 6.62 GiB` during steady-state 128-agent burst load.
- **Consistent 5-profile lineup:** All three dedicated-Spark profiles (`max`,
  `swarm`, `swarm128`) now run at `0.90` utilization, and **every profile across
  both Spark and Strict modes delivers >1,000,000 pure BF16 KV tokens**.

## Measured KV pools and host headroom (all 5 profiles × 2 modes)

Every figure below was read directly from the `0.5.6` server's startup logs
(`raw/pool-*-*.server.log`, `raw/smb-*.server.log`) on one 121.7 GB DGX Spark
with nothing else serving:

| Profile | Live slots | Warm SWA pins (Spark / Strict) | Max context | GPU util | Spark BF16 KV tokens | Strict BF16 KV tokens | Observed `MemAvailable` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `saver` | 8 | 31 / 34 | 1,048,576 | 0.60 | **1,092,464** (`1.09M`) | **1,222,192** (`1.22M`) | `44.72 / 43.41 GiB` |
| `default` | 8 | 49 / 53 | 1,048,576 | 0.80 | **1,780,704** (`1.78M`) | **1,917,952** (`1.92M`) | `~24 GiB` |
| `max` | 32 | 55 / 59 | 1,048,576 | 0.90 | **1,883,216** (`1.88M`) | **2,003,296** (`2.00M`) | `9.49 / 8.20 GiB` |
| `swarm` | 48 | **96 / 96** | 262,144 | 0.90 | **1,594,000** (`1.59M`) | **1,746,016** (`1.75M`) | **`5.67 GiB` min under load** (`7.79` Strict) |
| `swarm128` | 128 | **64 / 64** | 131,072 | 0.90 | **1,021,808** (`1.02M`) | **1,184,960** (`1.18M`) | **`6.62 GiB` min steady load** (`10.03` Strict) |

*(Note on `swarm128` memory sampling: a 2-second host sampler recorded 1,139
samples across `short-c128` and `bursts-c128`; every steady-state serving sample
stayed `≥ 6.62 GiB`, with a single transient `1.49 GiB` sample on line 202
during `docker rm` container teardown right before `115.94 GiB` returned 2 s
later.)*

## SparkModelBench results (`default` profile)

Medians of SparkModelBench's repetitions (five decode samples a workload, three
cold/replay pairs a prefill depth, three concurrency rounds); every repetition
is in `raw/smb-*`.

| Metric | Spark 0.5.6 | Strict 0.5.6 | Spark 0.5.5 | Strict 0.5.5 |
|---|---:|---:|---:|---:|
| Code decode, tok/s | **90.43** | 66.96 | 90.3 | 67.5 |
| Prose decode, tok/s | 60.09 | 41.28 | 60.4 | 41.6 |
| Structured decode, tok/s | **133.54** | **103.07** | 132.6 | 102.0 |
| Cold prefill 8K, tok/s (TTFT) | **7,684** (1.07 s) | **6,599** (1.24 s) | 7,652 (1.07 s) | 6,534 (1.25 s) |
| Cold prefill 32K, tok/s (TTFT) | **6,772** (4.84 s) | **5,938** (5.52 s) | 6,742 (4.86 s) | 5,901 (5.55 s) |
| Cold prefill 64K, tok/s (TTFT) | **5,859** (11.19 s) | **5,224** (12.55 s) | 5,847 (11.21 s) | 5,188 (12.63 s) |
| Cold prefill 128K, tok/s (TTFT) | **4,612** (28.42 s) | **4,210** (31.14 s) | 4,607 (28.45 s) | 4,194 (31.25 s) |
| Cold prefill 256K, tok/s (TTFT) | **3,249** (80.69 s) | 3,033 (86.43 s) | 3,244 (80.80 s) | 3,037 (86.32 s) |
| Replay TTFT 32K / 256K | **0.12 / 0.23 s** | **0.12** / 0.25 s | 0.12 / 0.23 s | 0.12 / 0.25 s |
| Code aggregate C1 / C2 / C4 / C8 | 65.9 / **95.1** / 116.7 / 189.7 | 46.8 / 67.3 / 89.2 / **154.5** | 70.9 / 93.5 / 116.8 / 190.8 | 49.1 / 67.8 / 90.8 / 150.5 |
| Output gates | 15/15 | 15/15 | 15/15 | 15/15 |
| RigMark Quality (4 tasks) | 3/4 | 3/4 | 3/4 | 3/4 |

## Real-world multi-agent coding swarm & staggered C4 (`swarm` profile, Spark)

Measured on the redesigned `swarm` profile (`48` live slots, `96` warm pins,
`262K` ctx, `0.90` util, `1.59M` pure BF16 KV; `raw/swarm-real-spark.json`,
`raw/bursts-swarm48.json`):

- **Cold prefill:** 8K **`7,627.0 tok/s`** (`1.077 s`); 32K **`6,759.6 tok/s`** (`4.848 s`).
- **Short code (256 out):** C4 **`140.3 tok/s`** (`med TTFT 0.463 s`), C8 **`233.2 tok/s`** (`med TTFT 0.622 s`).
- **Staggered C4 (`4×15.5K` cold, 1 s stagger, 400 out):** wall **`22.78 s`** (`ttfts=[2.18, 5.52, 5.64, 5.76] s`, worst inter-token stall gap **`2.18 s`**).
- **`swarm16` (16 staggered agents × 2 turns, 404,113 prompt tokens, 12,288 output tokens):** wall **`62.26 s`** (**`197.4 tok/s`** wall-to-wall, **`78.3%`** cache hit, Turn-1 median TTFT **`7.01 s`**, Turn-2 median TTFT **`1.33 s`**, worst stall gap **`1.98 s`** — faster than 0.5.5's `64.89 s`).
- **48-agent shared-repo coding burst (`raw/bursts-swarm48.json`, 8K shared repo, 512 out/agent):**

| Agents | OK | Wall (s) | Max TTFT (s) | Wall-to-wall tok/s | Sustained tok/s | 5s peak tok/s |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1/1 | 7.7 | 0.2 | 66.3 | 68.3 | 75.5 |
| 2 | 2/2 | 11.2 | 0.7 | 91.7 | 97.7 | 104.3 |
| 4 | 4/4 | 18.4 | 1.3 | 111.5 | 122.3 | 132.5 |
| 8 | 8/8 | 22.4 | 2.9 | 182.5 | 212.2 | 251.3 |
| 16 | 16/16 | 30.3 | 3.4 | 270.4 | 328.3 | 367.7 |
| 32 | 32/32 | 37.0 | 3.8 | 442.6 | 525.8 | 593.8 |
| **48** | **48/48** | **43.0** | **4.5** | **571.7** | **704.2** | **763.3** |

## High-concurrency coding swarm & uncached sweep (`swarm128` profile, Spark)

Measured on the upgraded `swarm128` profile (`128` live slots, `64` warm pins,
`131K` ctx, `0.90` util, **`1,021,808`** pure BF16 KV tokens; `n=1` per level):

### Shared-repo coding swarm bursts (`raw/bursts-c128.json`, 8K shared repo, 512 out/agent)

| Agents | OK | Wall (s) | Max TTFT (s) | Wall-to-wall tok/s | Sustained tok/s | 5s peak tok/s | Median `verify` / `propose` (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1/1 | 7.3 | 0.3 | 70.5 | 74.1 | 80.7 | — |
| 2 | 2/2 | 11.2 | 0.7 | 91.5 | 97.7 | 102.3 | 54.8 / 4.1 |
| 4 | 4/4 | 18.3 | 1.2 | 112.1 | 122.1 | 129.0 | 86.3 / 5.3 |
| 8 | 8/8 | 22.7 | 2.0 | 180.6 | 212.1 | 225.1 | 114.1 / 8.0 |
| 16 | 16/16 | 29.5 | 3.0 | 277.5 | 330.8 | 354.6 | 138.6 / 10.7 |
| 32 | 32/32 | 37.0 | 3.1 | 442.7 | 519.6 | 571.4 | 168.6 / 15.9 |
| 64 | 64/64 | 46.5 | 4.6 | 705.1 | 839.1 | 893.6 | 206.0 / 24.1 |
| **128** | **128/128** | **64.3** | **5.6** | **1,018.8** | **1,186.0** | **1,325.1** | **283.1 / 40.0** |

### Uncached short-prompt sweep (`raw/short-c128-spark.summary.json`, 256 out/req, zero prefix reuse)

| Concurrency | Tokens | Wall (s) | Aggregate tok/s | Per-stream tok/s | Median TTFT (ms) | Max TTFT (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 256 | 2.69 | 95.0 | 94.99 | 187.9 | 187.9 |
| 2 | 512 | 4.46 | 114.8 | 57.41 | 259.6 | 345.1 |
| 4 | 1,024 | 8.44 | 121.3 | 30.32 | 461.4 | 646.8 |
| 8 | 2,048 | 11.65 | 175.8 | 21.98 | 539.9 | 540.4 |
| 16 | 4,096 | 14.43 | 283.9 | 17.74 | 648.0 | 651.6 |
| 32 | 8,190 | 17.09 | 479.3 | 14.98 | 924.8 | 1,062.4 |
| 64 | 16,383 | 21.48 | 762.8 | 11.92 | 1,630.2 | 1,937.3 |
| **128** | **32,716** | **28.84** | **1,134.2** | **8.86** | **2,511.4** | **2,756.1** |

## Functional, accuracy, SWA resume, and parity checks

- **Task probe (`raw/smoke-probe-*.json`):** Spark **`30/30` math + `10/10` tools**; Strict **`30/30` math + `10/10` tools**.
- **C128 concurrent accuracy (`raw/smoke-c128-spark.json`):** **`64/64` math + `64/64` tools** in one 128-way burst on `swarm128`.
- **Multi-turn SWA-KV resume & branching (`raw/smoke-swa-spark.json`):** **`24/24` turns passed**, `max_cached_tokens = 3,456` (note: an initial run on `swarm128` returned `23/24` when conversation 7 hit the script's `max_tokens=512` cap right after 509 thinking tokens with `finish_reason=length`; re-running on the same server passed `24/24`).
- **Greedy parity (`dflash2` vs `none`, 8 prompts × 256 tokens):** Spark **`8/8`** exact at C1 and **`8/8`** exact at C2 (`1/8` at C4 due to batched split-K / 16-row tile rounding, unchanged from 0.5.5); Strict **`8/8`** exact at C1 and **`8/8`** exact at C2.
- **Tool guard, streamed arguments, forced tool calls, vision, and voice turns (`raw/smoke-*.out`):** all passed cleanly in both Spark and Strict modes (3 synthetic images transcribed accurately; blocked SSRF metadata URLs caught by tool guard; voice multi-turn cache hit verified).

See [`../2026-12-01-competitors/RESULT.md`](../2026-12-01-competitors/RESULT.md)
for the same-day head-to-head comparison of SparkInkling 0.5.6 against
`Alexintosh/Frankengine` and `knapcio/Inkling-2-Mini-1x-DGX-Spark` v2.9.8 on
this exact suite and hardware.
