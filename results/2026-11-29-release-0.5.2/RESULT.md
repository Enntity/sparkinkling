<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# SparkInkling 0.5.2 release: SparkModelBench, 128-agent swarm and profile pools (2026-11-29)

The release image `ghcr.io/enntity/atlas-sparkinkling:2f45498d2661` (also tagged
`:0.5.2`, image `sha256:e7e191fa0829`; Atlas `Enntity/atlas`
`inkling2/rc-0.5.2-20261128` at `2cf600544`, tree `a665be9d`, the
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
(`18:17:35Z` to `19:03:00Z`, `raw/window.out`). Weights:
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

## What changed since 0.5.1

- **High-concurrency batched DFlash2 speculative decoding (1 to 128 requests):**
  lifted Inkling 2's model-scoped verify row cap to 1,024 (`VERIFY_ROW_BUDGET`
  1,024), added batched conv journaling/rollback, batched DFlash tap capture
  scatter, 2-pass 512-thread batched candidate selector, bit-exact multi-row
  decode attention (`mr2`/`mr3`/`mr4`), and double-buffered parallel-warp
  `inkling2_flash_decode` with Cascade shared-prefix FlashAttention
  (`inkling2_flash_prefix`).
- **Spark NVFP4 experts in batched decode/verify + grouped W4A4 MoE above 4
  sequences:** layers 20-23 use the Spark NVFP4 overlay experts during batched
  decode and verify (keeping checkpoint MXFP8 for prefill chunks), and verify
  batches wider than 4 sequences take grouped W4A4/W8A8 MoE + `flash_decode`,
  while C1-C4 keep bit-exact serial-decode parity. Wide target LM heads take
  `w4a16_gemm_t_m128_ldb`.
- **Vectorized Inkling ops + ragged-verify fix:** vectorized `uint4`/`float4`
  RMSNorm, logit softcap, and conv journals; 1-gate-per-CTA fused message gates;
  and contiguous uniform-`k` sub-batching for ragged Inkling 2 verify batches so
  cross-visit block-residual buffers are never clobbered across sequences
  (`ATLAS_NO_MTP_DCUT=1` avoids unnecessary D-Cut splitting).
- **Concurrent SWA-KV snapshot-pin fixes:** five commits on prefix-cache window
  pinning (`ATLAS_GLM_PC_EVICT=1`, at least one pin per sequence, near-pin
  merge, batched-prefill tail cut, whole-block superseding) plus a new
  `swarm128` profile (`--max-num-seqs=128`, `ATLAS_DFLASH_CTX_WINDOW=2048`).

## SparkModelBench results (`default` profile)

Medians of SparkModelBench's repetitions (five decode samples a workload, three
cold/replay pairs a prefill depth, three concurrency rounds); every repetition
is in `raw/smb-*`.

| | Spark 0.5.2 | Strict 0.5.2 | Spark 0.5.1 | Strict 0.5.1 |
|---|---:|---:|---:|---:|
| Code decode, tok/s | **89.8** | 66.5 | 88.2 | 68.7 |
| Prose decode | **58.3** | 40.2 | 57.0 | 40.2 |
| Structured decode | **135.1** | 103.3 | 129.9 | 102.3 |
| Decode gates | 15/15 | 15/15 | 15/15 | 15/15 |
| Cold prefill 8K, tok/s (TTFT) | 5,050 (1.62 s) | 5,014 (1.63 s) | 5,174 (1.58 s) | 5,137 (1.59 s) |
| 32K | 4,882 (6.71 s) | 4,847 (6.76 s) | 5,024 (6.52 s) | 4,918 (6.66 s) |
| 64K | 4,415 (14.84 s) | 4,398 (14.90 s) | 4,540 (14.44 s) | 4,481 (14.63 s) |
| 128K | 3,699 (35.44 s) | 3,683 (35.59 s) | 3,781 (34.67 s) | 3,779 (34.69 s) |
| 256K | 2,766 (94.76 s) | 2,763 (94.89 s) | 2,824 (92.81 s) | 2,827 (92.71 s) |
| Immediate replay TTFT, 8K / 32K / 256K | **0.12 / 0.14 / 0.35 s** | **0.12 / 0.14 / 0.35 s** | 0.13 / 0.15 / 0.36 s | 0.14 / 0.16 / 0.37 s |
| Code, aggregate tok/s at 1 / 2 / 4 / 8 requests | **64.2 / 85.1 / 113.2 / 176.0** | **48.0 / 65.7 / 84.3 / 143.6** | 63.2 / 81.9 / 104.7 / 144.1 | 48.1 / 65.6 / 85.6 / 126.4 |
| RigMark Quality, tasks passed | 3/4 | 3/4 | 3/4 | 3/4 |

- Spark leads 0.5.1 across every decode workload (**+1.8%** code, **+2.3%**
  prose, **+4.0%** structured) and every concurrency level (**+22.1%** at C8,
  now beating vLLM + DSpark's `43.6 / 69.2 / 106.6 / 156.4` at every
  concurrency 1 through 8). Strict C8 rises **+13.6%** (`126.4 → 143.6 tok/s`).
- Every cold prefill reported zero cached tokens. Immediate replay TTFT is
  `0.12 / 0.14 / 0.35 s` in both modes.
- In RigMark Quality both modes passed `python-expiry`, `payment-recovery` and
  `evidence-revisions`, and finished `go-transfer-ledger` with its acceptance
  check failing (Spark `13.5 / 73.2 / 5.0 / 5.0 s`, Strict
  `15.8 / 86.6 / 6.1 / 6.1 s`).
- As in 0.5.1, SparkModelBench's staggered C4 lane asks for thinking off, which
  Inkling 2 Mini does not have, so it is not a result for it
  ([why](../2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).

## High-concurrency coding swarm (1 to 128 agents, `swarm128`)

Measured on the 0.5.2 engine (`85be50cd4`, differing from `2cf600544` only in
the unused non-confidence batched selector wrapper ABI) with `swarm128` in Spark
mode on a shared 8,000-character (~2.5K-token) CPython `asyncio` repository
(`max_tokens=512`, `temperature=0`, `reasoning_effort=low`, pure BF16 KV, real
SSE timestamps, uniform token apportionment over SSE deltas; raw JSON in
[`raw/bursts-c128.json`](raw/bursts-c128.json), harness in
[`raw/burst_swarm128.py`](raw/burst_swarm128.py), and 1080p sweep video on the
[`v0.5.2` GitHub Release](https://github.com/Enntity/sparkinkling/releases/tag/v0.5.2)):

| Agents | Sustained (`all live`) | 5s Peak | Per Agent | Wall |
|---:|---:|---:|---:|---:|
| 1 | 77.7 tok/s | 77.7 tok/s | 77.7 tok/s | 6.8 s |
| 2 | 90.6 tok/s | 104.4 tok/s | 45.3 tok/s | 11.7 s |
| 4 | 112.1 tok/s | 122.0 tok/s | 28.0 tok/s | 20.6 s |
| 8 | 193.6 tok/s | 210.4 tok/s | 24.2 tok/s | 25.0 s |
| 16 | 317.1 tok/s | 325.8 tok/s | 19.8 tok/s | 35.6 s |
| 32 | 518.5 tok/s | 537.1 tok/s | 16.2 tok/s | 49.2 s |
| 64 | 770.9 tok/s | 858.6 tok/s | 12.0 tok/s | 70.0 s |
| 128 | **1,130.3 tok/s** | **1,318.9 tok/s** | **8.8 tok/s** | 98.8 s |

## Context and memory (all five profiles measured)

Pure BF16 KV pools read directly from the 0.5.2 release container's startup logs
(`raw/smb-*.server.log`, `raw/pool-*.server.log`), with nothing else serving on
the Spark:

| Profile | Requests | Max seq len | GPU memory | Spark KV tokens | Strict KV tokens |
|---|---:|---:|---:|---:|---:|
| `default` | 8 | 1,048,576 | 0.80 | 1,783,040 | 1,906,512 |
| `max` | 32 | 1,048,576 | 0.90 | 1,850,848 | 2,008,704 |
| `saver` | 8 | 1,048,576 | 0.60 | 1,094,944 | 1,227,024 |
| `swarm` | 64 | 131,072 | 0.88 | 1,388,944 | 1,590,704 |
| `swarm128` | 128 | 131,072 | 0.88 | 640,352 | 823,632 |

## Functional, parity and concurrency accuracy checks

On the release image `2f45498d2661` (`raw/smoke-*`):

- **Task probe (`default`):** `30/30` arithmetic and `10/10` tool calls in both
  Spark and Strict (`raw/smoke-probe-*.json`).
- **128-way concurrent accuracy (`swarm128`, Spark):** `64/64` arithmetic
  problems and `64/64` structured tool calls answered accurately in one 128-way
  concurrent burst (`raw/smoke-c128-spark.json`).
- **Tool calls & guard:** blocking and streamed tool calls (`low` and thinking
  `none`) all returned as tool calls; requested argument streaming arrived in
  62-76 valid chunks; forced benign calls finished `tool_calls`, and forced
  blocked calls to a metadata address finished `content_filter` with
  `tool_call_guard` (`raw/smoke-tooltest-*.out`, `raw/smoke-argstream-*.out`,
  `raw/smoke-forced-*.out`).
- **Images:** synthetic invoice transcribed verbatim, 3x3 colour grid and shapes
  read cleanly in both modes (`raw/smoke-vis-*.out`).
- **Voice-agent turns (Strict):** new-turn TTFT `3.36, 2.00, 0.65, 0.71 s`;
  follow-ups `0.38-0.40 s` (`raw/smoke-voice-strict.out`).

On the pre-ABI-wrapper engine build of the same runtime code (`85be50cd4`):

- **Bit-exact greedy parity (`dflash2` vs `none`):** `8/8` exact matches over 8
  prompts x 320 tokens at C1, C2 and C4 in Spark, and `8/8` at C1, C2 and
  staggered-prefill C4 in Strict (after fixing ragged verify cross-visit buffer
  clobbering).
- **Multi-turn SWA-KV resume:** `24/24` turns passed across 8 concurrent
  conversations resuming up to `2,880` cached tokens.

## Not tested here

1M-token recall (unchanged window-bounded KV layout from 0.5.0); MMLU-Pro,
GSM8K or HumanEval; video. `raw/` replaces the Spark's home directory with `~`
in the four SparkModelBench runner logs; nothing else is edited.

## Files

`raw/smb-spark-full/`, `raw/smb-strict-full/`, `raw/smb-spark-concurrency/` and
`raw/smb-strict-concurrency/` are SparkModelBench's own result directories
(`CARD.md`, RigMark JSON/card, prefill, C4, RigMark Quality receipts and their
own `SHA256SUMS`); `raw/meta-*.json` are the metadata files;
`raw/build-summary.log` records the 8,876 passed workspace tests;
`raw/pool-*.server.log` record every profile's measured KV pool; `raw/smoke-*`
record the functional checks and 128-way accuracy probe; `raw/window.out` is
the full qualification transcript.
