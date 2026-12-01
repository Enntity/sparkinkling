<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Benchmark method

From 0.5.1, SparkInkling is measured with
[SparkModelBench](https://github.com/enntity/sparkmodelbench), currently pinned
here as [`bench/sparkmodelbench`](../bench/sparkmodelbench) at `144d125`
(0.5.1–0.5.6 and 2026-12-01 competitor results below were measured at `2b9ce8c`). It runs
[RigMark](https://github.com/alexellis/rigmark) (protocol 1.3.0) and
[RigMark Quality](https://github.com/alexellis/rigmark-quality) (temporarily
pinned to `Enntity/rigmark-quality@452be9d` for
[alexellis/rigmark-quality#8](https://github.com/alexellis/rigmark-quality/pull/8))
by Alex Ellis, OpenFaaS Ltd (MIT), with fixed settings, and adds Enntity's
staggered four-request field guide. Its README describes every lane.

## Results (0.5.6 & 2026-12-01 competitors, SparkModelBench + swarm suites)

From [`results/2026-12-01-release-0.5.6`](../results/2026-12-01-release-0.5.6/RESULT.md)
(the 0.5.6 release image `7912e49a6796`, default profile and DFlash2 drafter)
and the same-day head-to-head run against the top two 1× DGX Spark competitors
([`results/2026-12-01-competitors`](../results/2026-12-01-competitors/RESULT.md)):
`Alexintosh/Frankengine` (`c56083ff`, flagship FP8 preset — **lossy** FP8
KV/dense + NVFP4 LM head) and `knapcio/Inkling-2-Mini-1x-DGX-Spark` (`v2.9.8` @
`426bc92`, SGLang + DFlash2 + overlays — lossless text default `MM=0`), all on
the same Spark with nothing else serving.

| Engine / Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark 0.5.6 | 90.4 | 60.1 | 133.5 | **7,684 / 6,772 / 5,859 / 4,612 / 3,249** | 65.9 / 95.1 / 116.7 / 189.7 | 15/15 | 3/4 |
| Strict 0.5.6 | 67.0 | 41.3 | 103.1 | 6,599 / 5,938 / 5,224 / 4,210 / 3,033 | 46.8 / 67.3 / 89.2 / 154.5 | 15/15 | 3/4 |
| Frankengine FP8 *(lossy)* | **107.7** | **70.3** | **156.2** | 404 *(chat: 6,605 / 6,771 @8K/32K)* | **81.0** / 78.4 / 124.6 / 215.7 | 14/15 | 3/4 |
| knapcio v2.9.8 *(lossless)* | 98.1 | 60.4 | 148.2 | 5,771 / 5,440 / 4,843 / 3,936 / 2,795 | 69.4 / **99.1 / 151.3 / 244.1** | 15/15 | 3/4 |

On the real-world multi-agent coding swarm (`swarm16`, 16 agents × 2 turns,
404K prompt tokens) and shared-repo coding bursts (`burst_swarm128.py`, C16–C128),
SparkInkling `0.5.6` (`swarm`: 48 live / 96 warm pins / `1.59M` BF16 KV;
`swarm128`: 128 live / 64 warm pins / `1.02M` BF16 KV) leads both competitors
across the board: `swarm16` in **62.26 s** (`1.33 s` Turn-2 TTFT) vs `64.94 s`
(`1.60 s`) for knapcio and `102.34 s` (`30.23 s`) for Frankengine; C48 burst in
**43.0 s** (`704.2 tok/s` sustained) vs `57.0 s` knapcio and `67.1 s`
Frankengine; C128 burst in **64.3 s** (**1,018.8 tok/s** wall-to-wall /
**1,186.0** sustained / **1,325.1** 5s peak, `5.6 s` max TTFT) vs `154.9 s`
knapcio (`123.7 s` TTFT) and HTTP `503` on Frankengine flagship (`117.1 s`
tuned `128×8K` FP8 rings); and **1,134.2 tok/s** uncached short C128 vs
`703.6 tok/s` for knapcio.

## Results (0.5.5, SparkModelBench)

From [`results/2026-11-30-release-0.5.5`](../results/2026-11-30-release-0.5.5/RESULT.md),
the 0.5.5 release image (`2ea6d2dd3357`), default profile and drafter (DFlash2);
medians over all repetitions.

| Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark 0.5.5 | 90.3 | **60.4** | 132.6 | **7,652 / 6,742 / 5,847 / 4,607 / 3,244** | **70.9** / 93.5 / 116.8 / 190.8 | 15/15 | 3/4 |
| Strict 0.5.5 | 67.5 | 41.6 | 102.0 | 6,534 / 5,901 / 5,188 / 4,194 / 3,037 | 49.1 / 67.8 / 90.8 / 150.5 | 15/15 | 3/4 |
| Spark 0.5.4 | 89.8 | 60.9 | 132.6 | 7,664 / 6,770 / 5,847 / 4,603 / 3,240 | 69.3 / 94.0 / 118.8 / 193.7 | 15/15 | 3/4 |
| Strict 0.5.4 | 68.8 | 40.6 | 102.3 | 6,556 / 5,906 / 5,194 / 4,195 / 3,037 | 47.8 / 69.0 / 89.6 / 140.8 | 15/15 | 3/4 |
| vLLM + DSpark | 70.8 | 31.1 | 104.3 | 2,862 / 2,735 / 2,480 / 2,083 / 1,586 | 43.6 / 69.2 / 106.6 / 156.4 | 15/15 | 4/4 |
| knapcio v2.9.7 | **97.8** | 59.7 | **147.7** | 5,818 / 5,399 / 4,812 / 3,973 / 2,815 | 68.9 / **99.2 / 152.0 / 243.4** | 15/15 | 3/4 |

In `PROFILE=swarm` (Spark, pure BF16 KV), staggered 4x15.5K cold arrivals finish
in **23.00 s** (worst stall gap **2.19 s** vs `4.52 s` in 0.5.3), `swarm` C4/C8
short code rises to **149.1 / 241.1 tok/s**, and the 16-agent 2-turn coding
swarm (`404K` prompt tokens, `78.3%` cache hit) finishes in **64.89 s**
(Turn-1 median TTFT **7.47 s** vs `16.68 s` in 0.5.3; Turn-2 median TTFT
**1.21 s**). In `PROFILE=swarm128` (`n=1` per level), 0.5.5 crosses **1,204.0
tok/s** sustained (**1,324.6 tok/s** 5s peak, **1,046.5 tok/s** wall-to-wall in
`62.6 s`) at 128 simultaneous coding agents — beating both 0.5.4 and 0.5.3 at
every level from 16 through 128 — and **1,123.2 tok/s** wall-to-wall (`29.13 s`)
across 128 uncached short coding prompts
([`results/2026-11-30-release-0.5.5`](../results/2026-11-30-release-0.5.5/RESULT.md)).

## Results (0.5.4, SparkModelBench)

From [`results/2026-11-30-release-0.5.4`](../results/2026-11-30-release-0.5.4/RESULT.md),
the 0.5.4 release image (`14e495b4f57d`), default profile and drafter (DFlash2);
medians over all repetitions.

| Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark 0.5.4 | 89.8 | **60.9** | 132.6 | **7,664 / 6,770 / 5,847 / 4,603 / 3,240** | **69.3** / 94.0 / 118.8 / 193.7 | 15/15 | 3/4 |
| Strict 0.5.4 | 68.8 | 40.6 | 102.3 | 6,556 / 5,906 / 5,194 / 4,195 / 3,037 | 47.8 / 69.0 / 89.6 / 140.8 | 15/15 | 3/4 |
| Spark 0.5.3 | 92.6 | 57.8 | 134.7 | 5,126 / 4,944 / 4,470 / 3,722 / 2,781 | 62.1 / 86.9 / 116.3 / 192.3 | 15/15 | 3/4 |
| Strict 0.5.3 | 68.7 | 39.7 | 103.2 | 5,093 / 4,932 / 4,447 / 3,715 / 2,763 | 50.5 / 65.0 / 86.5 / 151.8 | 15/15 | 3/4 |
| vLLM + DSpark | 70.8 | 31.1 | 104.3 | 2,862 / 2,735 / 2,480 / 2,083 / 1,586 | 43.6 / 69.2 / 106.6 / 156.4 | 15/15 | 4/4 |
| knapcio v2.9.7 | **97.8** | 59.7 | **147.7** | 5,818 / 5,399 / 4,812 / 3,973 / 2,815 | 68.9 / **99.2 / 152.0 / 243.4** | 15/15 | 3/4 |

In `PROFILE=swarm` (Spark, pure BF16 KV), a real-world 16-agent 2-turn coding
swarm (`404K` prompt tokens, `78.2%` cache hit, `12,288` output tokens) finishes
in **63.94 s** (**192.2 tok/s** wall-to-wall, median Turn-1 TTFT **7.07 s** vs
`16.68 s` in 0.5.3), and staggered 4x15.5K cold arrivals halve worst
inter-token stall gap (`4.52 → 2.20 s`, wall `26.82 → 23.74 s`). In
`PROFILE=swarm128` (`n=1` per level), 0.5.4 improves wall time across C2–C16
and sustains **1,111.4 tok/s** (**1,250.7 tok/s** 5s peak) at 128 simultaneous
agents, and **1,044.0 tok/s** wall-to-wall across 128 uncached short coding
prompts ([`results/2026-11-30-release-0.5.4`](../results/2026-11-30-release-0.5.4/RESULT.md)).

## Results (0.5.3, SparkModelBench)

From [`results/2026-11-30-release-0.5.3`](../results/2026-11-30-release-0.5.3/RESULT.md),
the 0.5.3 release image (`85fe08437612`), default profile and drafter (DFlash2);
medians over all repetitions.

| Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark 0.5.3 | **92.6** | 57.8 | 134.7 | **5,126 / 4,944 / 4,470 / 3,722 / 2,781** | 62.1 / **86.9 / 116.3 / 192.3** | 15/15 | 3/4 |
| Strict 0.5.3 | 68.7 | 39.7 | 103.2 | 5,093 / 4,932 / 4,447 / 3,715 / 2,763 | 50.5 / 65.0 / 86.5 / 151.8 | 15/15 | 3/4 |
| Spark 0.5.2 | 89.8 | **58.3** | **135.1** | 5,050 / 4,882 / 4,415 / 3,699 / 2,766 | **64.2** / 85.1 / 113.2 / 176.0 | 15/15 | 3/4 |
| Strict 0.5.2 | 66.5 | 40.2 | 103.3 | 5,014 / 4,847 / 4,398 / 3,683 / 2,763 | 48.0 / 65.7 / 84.3 / 143.6 | 15/15 | 3/4 |
| vLLM + DSpark | 70.8 | 31.1 | 104.3 | 2,862 / 2,735 / 2,480 / 2,083 / 1,586 | 43.6 / 69.2 / 106.6 / 156.4 | 15/15 | 4/4 |
| knapcio v2.9.7 | 97.8 | 59.7 | 147.7 | 5,818 / 5,399 / 4,812 / 3,973 / 2,815 | 68.9 / 99.2 / 152.0 / 243.4 | 15/15 | 3/4 |

In `PROFILE=swarm128` (Spark, pure BF16 KV, `n=1` per level), one Spark sustains
**1,147.0 tok/s** (**1,284.3 tok/s** 5s peak, **991.2 tok/s** wall-to-wall,
`4.30 s` max TTFT, `66.1 s` total wall — down from `35.89 s` max TTFT and
`98.8 s` wall in 0.5.2) across 128 simultaneous coding agents on a shared
~2.5K-token Python `asyncio` repo (`815.6 tok/s` sustained at 64 agents), and
**1,104.3 tok/s** wall-to-wall (`2.36 s` max TTFT, `29.54 s` wall) across 128
uncached short coding prompts with zero prefix-cache reuse
([`results/2026-11-30-release-0.5.3`](../results/2026-11-30-release-0.5.3/RESULT.md#high-concurrency-coding-swarm-1-to-128-agents-swarm128)).

## Results (0.5.2, SparkModelBench)

From [`results/2026-11-29-release-0.5.2`](../results/2026-11-29-release-0.5.2/RESULT.md),
the 0.5.2 release image (`2f45498d2661`), default profile and drafter (DFlash2);
medians over all repetitions.

| Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark 0.5.2 | **89.8** | **58.3** | **135.1** | 5,050 / 4,882 / 4,415 / 3,699 / 2,766 | **64.2 / 85.1 / 113.2 / 176.0** | 15/15 | 3/4 |
| Strict 0.5.2 | 66.5 | 40.2 | 103.3 | 5,014 / 4,847 / 4,398 / 3,683 / 2,763 | 48.0 / 65.7 / 84.3 / 143.6 | 15/15 | 3/4 |
| Spark 0.5.1 | 88.2 | 57.0 | 129.9 | 5,174 / 5,024 / 4,540 / 3,781 / 2,824 | 63.2 / 81.9 / 104.7 / 144.1 | 15/15 | 3/4 |
| Strict 0.5.1 | 68.7 | 40.2 | 102.3 | 5,137 / 4,918 / 4,481 / 3,779 / 2,827 | 48.1 / 65.6 / 85.6 / 126.4 | 15/15 | 3/4 |
| vLLM + DSpark | 70.8 | 31.1 | 104.3 | 2,862 / 2,735 / 2,480 / 2,083 / 1,586 | 43.6 / 69.2 / 106.6 / 156.4 | 15/15 | 4/4 |
| knapcio v2.9.7 | 97.8 | 59.7 | 147.7 | 5,818 / 5,399 / 4,812 / 3,973 / 2,815 | 68.9 / 99.2 / 152.0 / 243.4 | 15/15 | 3/4 |

In addition, `PROFILE=swarm128` (Spark, pure BF16 KV) sustains **1,130.3 tok/s**
(**1,318.9 tok/s** 5s peak) across 128 simultaneous coding agents on a shared
~2.5K-token Python `asyncio` repo (`770.9 tok/s` at 64 agents;
[`results/2026-11-29-release-0.5.2`](../results/2026-11-29-release-0.5.2/RESULT.md#high-concurrency-coding-swarm-1-to-128-agents-swarm128)).

## Results (0.5.1, SparkModelBench)

From [`results/2026-11-27-rc-0.5.1`](../results/2026-11-27-rc-0.5.1/RESULT.md),
the 0.5.1 release candidate (`717bd225a5d6`; the release tag `a96a89ab0b29`
differs only in the profiles' notes), default profile and drafter (DFlash2);
medians over all repetitions.

| Mode | Code decode | Prose decode | Structured | Cold prefill 8K / 32K / 64K / 128K / 256K | Code aggregate C1 / C2 / C4 / C8 | Gates | Quality |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spark | 88.2 | 57.0 | 129.9 | 5,174 / 5,024 / 4,540 / 3,781 / 2,824 | 63.2 / 81.9 / 104.7 / 144.1 | 15/15 | 3/4 |
| Strict | 68.7 | 40.2 | 102.3 | 5,137 / 4,918 / 4,481 / 3,779 / 2,827 | 48.1 / 65.6 / 85.6 / 126.4 | 15/15 | 3/4 |
| vLLM + DSpark | 70.8 | 31.1 | 104.3 | 2,862 / 2,735 / 2,480 / 2,083 / 1,586 | 43.6 / 69.2 / 106.6 / 156.4 | 15/15 | 4/4 |
| knapcio v2.9.7 | 97.8 | 59.7 | 147.7 | 5,818 / 5,399 / 4,812 / 3,973 / 2,815 | 68.9 / 99.2 / 152.0 / 243.4 | 15/15 | 3/4 |

vLLM (its Inkling 2 Mini image with the checkpoint's DSpark drafter) and
knapcio's SGLang recipe were measured on the same Spark and SparkModelBench
commit with their own settings and a 270,336-token context:
[`results/2026-11-27-smb-competitors`](../results/2026-11-27-smb-competitors/RESULT.md).

## Protocol (0.5.1)

- SparkModelBench's default lanes (RigMark decode and prefill, RigMark
  Quality, the staggered C4) in one invocation, then its optional RigMark
  concurrency lane in a second, per mode, with `--effort low`.
- Five code, prose and structured-output decode samples, each with an
  8,192-token cap; cold prefill at 8K, 32K, 64K, 128K and 256K on RigMark's
  exact token-ID workload, three cold/immediate-replay pairs a depth; four
  RigMark Quality tasks with a 180-second agent budget each; three rounds of
  1, 2, 4 and 8 code requests released together, 256 tokens each.
- The staggered C4 lane asks for thinking off. Inkling 2 Mini has none, so the
  lane is not a result for it
  ([why](../results/2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).
- One Spark, nothing else serving, building or copying images during timed
  measurement.

## Results (0.5.0, RigMark 1.1.0)

SparkInkling 0.5.0 and the vLLM comparison used RigMark alone, at commit
`40fabcaf6e963ac27ab347f61d54a225dbd07419`, protocol 1.1.0, with the settings
the vLLM baseline on the same Spark was measured with.

From [`results/2026-11-25-release-0.5.0`](../results/2026-11-25-release-0.5.0/RESULT.md),
the 0.5.0 image (`13920bc38fd6`), default profile and drafter (DFlash2);
medians over all repetitions; vLLM on the same Spark on 2026-11-20. Earlier
releases' results are in [`results/`](../results/).

| Mode | C1 code decode | C1 prose decode | C1 structured | C2 aggregate | C4 aggregate | C8 aggregate | 32K prefill | 8K prefill | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strict | 70.0 | 39.6 | 103.2 | 62.6 | 85.7 | 122.7 | 3,268 | 3,334 | 6/6 |
| Spark | 81.4 | 56.1 | 117.4 | 77.8 | 103.5 | 135.2 | 3,282 | 3,361 | 6/6 |
| Strict 0.4.2 | 65.2 | 35.3 | 92.6 | 63.1 | 85.0 | 120.7 | 3,274 | 3,345 | 6/6 |
| Spark 0.4.2 | 77.5 | 55.7 | 103.6 | 77.7 | 105.8 | 135.4 | 3,277 | 3,352 | 6/6 |
| vLLM | 35.1 | 35.6 | 35.6 | 54.0 | 86.6 | 122.4 | 2,722 | | 6/6 |
| vLLM + DSpark | 69.8 | 31.2 | 104.3 | 60.9 | 94.7 | 144.0 | 2,723 | | 6/6 |

The aggregates are the short-code workload. The drafting settings behind
these numbers were chosen in
[`results/2026-11-25-dflash2-tuning`](../results/2026-11-25-dflash2-tuning/RESULT.md),
where the tuning suite and RigMark disagreed about drafting under load.

## Protocol (0.5.0)

- Two invocations per configuration: a code suite (decode, prefill, short-code
  concurrency) and a prose suite (decode, short-prose concurrency), with every
  repetition retained. The cards in the results are RigMark's own.
- Each suite has two code, prose and structured-output decode repetitions,
  each with a 4,096-token allowance; the code suite adds two cold prefill
  requests at 8,192 and at 32,768 tokens, each immediately replayed, and two
  short-code rounds at concurrency 1, 2, 4 and 8 with a 256-token allowance
  per request; the prose suite two short-prose rounds at 1, 4 and 8.
- Temperature 0, top-p 1, seed 20260905, explicit `reasoning_effort=low` on
  every chat request. Inkling always reasons a little, so decode includes
  reasoning tokens.
- One Spark, nothing else serving, building or copying images during timed
  measurement. Telemetry records clocks, host memory, swap and pressure.

Decode estimates use RigMark's streamed timing and tokenizer evidence, with
medians and ranges over all repetitions. Cold prefill is prompt tokens divided
by time to first token; immediate replay is a cache measurement, not prefill.
Structured output is a predictable-output ceiling, not an estimate of agent
speed. A 256-token capped stream is not necessarily a completed answer. Basic
output gates check properties of these prompts, not broad model quality.

## Reproduction

0.5.1: [REPRODUCE](REPRODUCE.md#the-release-run). 0.5.0, RigMark alone:

```sh
EB='{"chat_template_kwargs":{"reasoning_effort":"low"}}'
./rigmark run --base-url http://127.0.0.1:8895 --model inkling-2-mini-atlas --metadata metadata.json \
  --comparison-id inkling2-atlas --runs 2 --prefill-runs 2 --concurrency 1,2,4,8 --concurrency-runs 2 \
  --extra-body "$EB" --label sparkinkling-strict-code --prefill-depths 8192,32768 --output strict-code.json
./rigmark run --base-url http://127.0.0.1:8895 --model inkling-2-mini-atlas --metadata metadata.json \
  --comparison-id inkling2-atlas --runs 2 --concurrency 1,4,8 --concurrency-runs 2 \
  --extra-body "$EB" --label sparkinkling-strict-prose --concurrency-workload prose --skip-prefill \
  --output strict-prose.json
```

The default profile caches prefixes, so the immediate replay measures a prefix-cache hit (from 0.4.0; earlier releases replayed cold).
Preserve every response, receipt and command under `results/<date>-<name>/raw/`
with a `SHA256SUMS`.
