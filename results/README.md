<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Results

Each directory is one measured configuration: `RESULT.md` says what was run
and what it showed, `raw/` holds the unedited receipts, and `SHA256SUMS`
covers every file.

```sh
cd results/<date>-<name> && sha256sum -c SHA256SUMS
```

To add a result, record the image tag (`./start.sh status`), the mode, the
profile, the opt-ins, and every repetition you ran, including slow ones.
Measure the baseline on the same Spark, and put its receipts in `raw/` too.

- [`2026-11-21-release-0.1.0`](2026-11-21-release-0.1.0/RESULT.md): the 0.1.0
  image, Strict and Spark with DSpark, against vLLM on the same Spark.
- [`2026-11-23-release-0.4.1`](2026-11-23-release-0.4.1/RESULT.md): the 0.4.1
  image (image input, budget forcing, streamed tool calls), both modes against
  0.4.0 and vLLM, with its functional check.
- [`2026-11-23-release-0.4.2`](2026-11-23-release-0.4.2/RESULT.md): the 0.4.2
  image (confidence-sized verifies, exact drafts, two-request drafting, tool
  calls streamed only on request), both modes against 0.4.1 and vLLM, with its
  functional check.
- [`2026-11-25-dflash2-tuning`](2026-11-25-dflash2-tuning/RESULT.md): the
  drafting settings for incoai's DFlash2 drafter, one lever at a time, and the
  RigMark check that chose the shipped depth.
- [`2026-11-25-release-0.5.0`](2026-11-25-release-0.5.0/RESULT.md): the 0.5.0
  image (DFlash2 drafter, 1M-token context), both modes against 0.4.2 and
  vLLM, with its pools, 1M-token recall and functional check.
- [`2026-11-25-loopcd`](2026-11-25-loopcd/RESULT.md): the opt-in LoopCD
  setting, its speed and pool cost in both modes and its quality in Strict.
- [`2026-11-27-rc-0.5.1`](2026-11-27-rc-0.5.1/RESULT.md): the 0.5.1
  candidate (prefill kernels, one prefill chunk a tick, Spark decode on the
  row-invariant tensor cores), both modes on SparkModelBench, with its pools
  and functional check.
- [`2026-11-27-smb-competitors`](2026-11-27-smb-competitors/RESULT.md): vLLM
  with its DSpark drafter and knapcio's SGLang recipe v2.9.7 on
  SparkModelBench, on the same Spark, beside 0.5.1.
- [`2026-11-29-release-0.5.2`](2026-11-29-release-0.5.2/RESULT.md): the 0.5.2
  image (high-concurrency batched DFlash2 up to 128 sequences, Cascade
  shared-prefix attention, Spark NVFP4 L20-23 MoE, ragged-verify fix, SWA-KV
  snapshot-pin fixes, `swarm128` profile), both modes on SparkModelBench, all
  five measured profile KV pools, functional smoke, and 128-agent swarm results.
- [`2026-11-30-release-0.5.3`](2026-11-30-release-0.5.3/RESULT.md): the 0.5.3
  image (multi-sequence prefill for C5+, slot-independent batched verify CUDA
  graphs with Cascade-in-graph, lossless W4A16 dense GEMM and 2-part fused
  `skinny_w4a16` projections), both modes on SparkModelBench, all five measured
  profile KV pools, functional/parity/SWA-resume/C128-accuracy checks, 1-to-128
  coding swarm, and uncached short-prompt C1-C128 sweep.
- [`2026-11-30-release-0.5.4`](2026-11-30-release-0.5.4/RESULT.md): the 0.5.4
  image (Blackwell `cuBLASLt` NVFP4 dense prefill + load-time bucket prewarm,
  zero-spill `BM=128 x BN=256` NVFP4 MoE prefill, fused direct-NVFP4 `wo`
  flash-prefill epilogue, SMEM-resident hybrid-grid message gates, in-pass
  Inkling 2 tail prefix-cache checkpointing, `mr5..mr8` streaming decode
  attention, and NVFP4 `skinny_w4a16` DFlash2 twins), both modes on
  SparkModelBench, real-world 16-agent 2-turn coding swarm + staggered C4,
  all five measured profile KV pools, functional/parity/SWA-resume/C128 checks,
  1-to-128 coding swarm, and uncached short-prompt C1-C128 sweep.
- [`2026-11-30-release-0.5.5`](2026-11-30-release-0.5.5/RESULT.md): the 0.5.5
  image (keeps batched DFlash2 `ctx_kv_project` active for generic DFlash when
  `ctx_q4` and `small_m_gemv` are enabled, cutting C128 `propose` from `64.2`
  to `40.0 ms/step`), crossing **1,204.0 tok/s** sustained (**1,324.6 tok/s**
  5s peak, **1,046.5 tok/s** wall-to-wall in `62.6 s`) at 128 simultaneous
  coding agents and **1,123.2 tok/s** uncached C128 alongside all 0.5.4 prefill
  and real-world swarm wins.
- [`2026-12-01-release-0.5.6`](2026-12-01-release-0.5.6/RESULT.md): the 0.5.6
  image (`ATLAS_KV_WINDOW_PINS` decoupling warm SWA snapshot pins from live
  decode slots, redesigned `swarm` 48-live/96-pin/262K and `swarm128`
  128-live/64-pin/131K profiles at `0.90` util, **>1.0M pure BF16 KV on every
  profile** from `1.02M` to `2.00M`), full SparkModelBench, all 10 KV pools,
  `swarm16` (`62.26 s`), `bursts-swarm48` (`43.0 s` / `704 tok/s` sust),
  `bursts-c128` (`64.3 s` / `1,186 tok/s` sust / `1,325` 5s peak), and uncached
  `short-c128` (`1,134.2 tok/s`).
- [`2026-12-01-competitors`](2026-12-01-competitors/RESULT.md): same-day
  head-to-head comparison of SparkInkling 0.5.6 against
  `Alexintosh/Frankengine` (`c56083ff`, TP=1 flagship FP8 preset + tuned
  `128×8K` fan-out probe) and `knapcio/Inkling-2-Mini-1x-DGX-Spark` (`v2.9.8`
  @ `426bc92`, SGLang + DFlash2) on SparkModelBench, `swarm_real_bench.py`,
  `burst_swarm128.py`, and uncached `short-c128`, all on one clean DGX Spark.
- [`2026-12-02-sparkmodelbench-v2`](2026-12-02-sparkmodelbench-v2/RESULT.md):
  SparkModelBench v2 backfill of 12-task RigMark Quality (`9/12` Spark/Strict,
  `10/12` knapcio/Frankengine), 24-query 16K–128K 2-hop needles (`23/24`
  Spark/Strict vs `22/24` Frankengine vs `21/24` knapcio), short + 32K
  prompt-logprob fidelity (`+0.0082 / +0.0032` nats on Spark vs Strict/knapcio
  reference), and SparkIndex v2 (`81.5 / 78.7 / 74.7 / 68.0`).
- [`2026-12-03-swarm-demos`](2026-12-03-swarm-demos/RESULT.md): three recorded
  demos of 48 agents on 0.5.6's `swarm` profile (48 pelicans drawn as SVG, 48
  canvas apps written and checked in 75 s, a five-round light-cycle league),
  with their traces and the earlier runs that day. Demos, not benchmarks.
