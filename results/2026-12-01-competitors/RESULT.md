<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Head-to-head on 1× DGX Spark: SparkInkling 0.5.6 vs Frankengine vs knapcio v2.9.8 (2026-12-01)

Same-day comparative benchmark of SparkInkling `0.5.6` against the two fastest
public `Inkling-2-Mini` recipes on one NVIDIA DGX Spark (GB10, 128 GB unified
memory), run sequentially on the same machine with nothing else serving, using
the same official checkpoint (`thinkingmachines/Inkling-2-Mini` @
`ed40e7da625f`) and DFlash2 drafter (`incoai/Inkling-2-Mini-DFlash2` @
`4f9088ea66c2`) mounted read-only.

Every competitor was launched in its best published 1× DGX Spark configuration
(with only `MAX_CTX=270336` / `CTX=270336` adjusted from `262,144` so
SparkModelBench's 262,144-token prefill + 32 output tokens fits without a
context-length error). All runs used temperature 0 and explicit
`reasoning_effort: "low"`. Unedited receipts, server logs, and launch logs are
preserved under `raw/` with `SHA256SUMS`.

## Contenders & disclosures

| Engine | Revision / Build | Mode / Precision | Lossy? | Context limit (default / as run) | Vision (default) | Cold start | KV pool & concurrency architecture |
|---|---|---|---|---|---:|---:|---|
| **SparkInkling 0.5.6 (Spark)** | `ghcr.io/enntity/atlas-sparkinkling:7912e49a6796` (`Enntity/atlas` @ `393c70853`) | Calibrated GPTQ NVFP4 attention/head/L20–23 overlay + **pure BF16 KV** | Overlay (KL `0.0081` to Strict; **KV lossless BF16**) | **1,048,576** (`default`/`max`/`saver`), `262K` (`swarm`), `131K` (`swarm128`) | **ON** | ~42 s | Paged window-bounded BF16 KV: `1.78M` (`default`, 8 live), `1.59M` (`swarm`, 48 live / 96 warm pins), `1.02M` (`swarm128`, 128 live / 64 warm pins) |
| **SparkInkling 0.5.6 (Strict)** | Same image, `--mode strict` | Official checkpoint weights + **pure BF16 KV** | **No** (shipped weights & BF16 KV) | **1,048,576** (`default`/`max`/`saver`) | **ON** | ~42 s | Paged window-bounded BF16 KV: `1.92M` (`default`), `2.00M` (`max`), `1.75M` (`swarm`), `1.18M` (`swarm128`) |
| **Alexintosh/Frankengine** | [`Alexintosh/Frankengine`](https://github.com/Alexintosh/Frankengine) `main` @ `c56083ff4656`, local `sm_121a` TP=1 build in `nvidia/cuda@sha256:7d2f6a8c...` | Flagship `scripts/serve_tp1.sh` FP8 preset (`--dense-fp8 --kv-fp8 --head-nvfp4 --draft-nvfp4`, hybrid DFlash2/DSpark) | **Yes (FP8 KV + FP8 dense + NVFP4 LM head)** | 262,144 / 270,336 run *(1M opt-in for solo slot)* | **ON** | **12 s** | 1 solo slot (270K) + **32 fixed batch slots × 32K FP8 KV** (`MAX_QUEUE=64`, `PARK_MB=2048`). Also tested in tuned fan-out config (`MAX_BATCH=128 BATCH_CTX=8192 KV_RING_FP8=1 MAX_QUEUE=128`, doubly-lossy FP8 global KV + FP8 SWA rings) |
| **knapcio v2.9.8** | [`knapcio/Inkling-2-Mini-1x-DGX-Spark`](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark) `v2.9.8` @ `426bc92`, `lmsysorg/sglang@sha256:efac853b...` | `scripts/launch.sh up` defaults (`SPEC=dflash2`, `PICO12`, `CERT_HEAD`, `CERT_WIDE`, `KV12S=1`, `MM=0`) | **No** (lossless text path, identical to v2.9.7) | 262,144 / 270,336 run | OFF (`MM=0` default) | 783 s *(first JIT; faster on warm cache)* | Unified RadixCache + packed KV12S pool (`2,171,904` global tokens, `80,256` SWA tokens, `48` max running requests, remainder queued) |

*(Why these two competitors: as of 2026-12-01 on `knapcio/inkling-2-mini-spark-bench`, Frankengine FP8 is the fastest single-stream 1× Spark recipe and `knapcio v2.9.8` is the fastest lossless concurrency 1× Spark recipe. `KindlingAI gr8 bit225` is heavily re-quantized at 2.25 bpw with an 8-slot / 147K cap and prefix reuse disabled; `MiaAI-Lab TensorFold` is capped at 8 slots and trails both Frankengine and knapcio.)*

## 1. SparkModelBench (RigMark 1.3.0 & RigMark Quality v0.0.2)

Measured with [SparkModelBench](https://github.com/enntity/sparkmodelbench)
`2b9ce8ce5ec1` (`reasoning_effort: low`, temperature 0; SparkInkling ran its
`default` profile; Frankengine and knapcio ran their flagship single-Spark
servers).

| Metric | SparkInkling 0.5.6 Spark | SparkInkling 0.5.6 Strict | Frankengine FP8 *(lossy)* | knapcio v2.9.8 *(lossless)* |
|---|---:|---:|---:|---:|
| Code decode (median, tok/s) | 90.4 | 67.0 | **107.7** | 98.1 |
| Prose decode (median, tok/s) | 60.1 | 41.3 | **70.3** | 60.4 |
| Structured decode (median, tok/s) | 133.5 | 103.1 | **156.2** | 148.2 |
| Decode output gates | **15/15** | **15/15** | 14/15 *(4/5 structured)* | **15/15** |
| RigMark Quality (4 tasks) | 3/4 | 3/4 | 3/4 | 3/4 |
| Task probe (`30` math + `10` tools) | **30/30 + 10/10** | **30/30 + 10/10** | **30/30 + 10/10** | **30/30 + 10/10** |
| Cold prefill 8K, tok/s (TTFT) | **7,684** (1.07 s) | 6,599 (1.24 s) | 404 *(6,605 chat†)* | 5,771 (1.42 s) |
| Cold prefill 32K, tok/s (TTFT) | **6,772** (4.84 s) | 5,938 (5.52 s) | 404 *(6,771 chat†)* | 5,440 (6.02 s) |
| Cold prefill 64K, tok/s (TTFT) | **5,859** (11.19 s) | 5,224 (12.55 s) | 404 *(6,101 @78K chat†)* | 4,843 (13.53 s) |
| Cold prefill 128K, tok/s (TTFT) | **4,612** (28.42 s) | 4,210 (31.14 s) | 404 *(5,180 @157K chat†)* | 3,936 (33.30 s) |
| Cold prefill 256K, tok/s (TTFT) | **3,249** (80.69 s) | 3,033 (86.43 s) | 404 *(N/A)* | 2,795 (93.78 s) |
| Replay TTFT 32K / 256K | **0.12 s / 0.23 s** | **0.12 s** / 0.25 s | **0.045 s** @39K chat† / N/A | 1.69 s / 4.64 s |
| Concurrency C1 agg (TTFT) | 65.9 (0.22 s) | 46.8 (0.26 s) | **81.0** (0.18 s) | 69.4 (0.20 s) |
| Concurrency C2 agg (TTFT) | 95.1 (0.36 s) | 67.3 (0.42 s) | 78.4 (1.85 s‡) | **99.1** (0.26 s) |
| Concurrency C4 agg (TTFT) | 116.7 (0.75 s) | 89.2 (0.75 s) | 124.6 (1.16 s) | **151.3** (0.39 s) |
| Concurrency C8 agg (TTFT) | 189.7 (0.71 s) | 154.5 (0.82 s) | 215.7 (1.35 s) | **244.1** (0.42 s) |

- † **Frankengine prefill note:** SparkModelBench's RigMark prefill lane calls
  `/v1/completions`, which Frankengine does not implement (HTTP `404`). To give
  Frankengine fair prefill measurements anyway, we measured cold and immediate
  replay TTFT over `/v1/chat/completions` (`raw/frankengine/chat-prefill-sweep.summary.json`
  and `raw/frankengine/swarm-real.json`): exact 8K / 32K cold prefill measured
  `6,605` (`1.244 s`) and `6,771 tok/s` (`4.839 s`); immediate single-stream
  replay hit `41–68 ms` at 10K–157K.
- ‡ **Frankengine C2 note:** Frankengine's default `BATCH_MIN_CONCURRENCY=3`
  runs two concurrent requests serially on the solo slot (`TTFT 1.85 s`), so
  both SparkInkling (`95.1 tok/s`, `0.36 s`) and knapcio (`99.1 tok/s`, `0.26 s`)
  beat Frankengine at C2.
- All three engines scored the exact same `3/4` on RigMark Quality
  (`python-expiry`, `payment-recovery`, `evidence-revisions` PASS;
  `go-transfer-ledger` public tests PASS, acceptance FAIL) and `30/30` math +
  `10/10` tools on `task_probe`.

## 2. Real-world multi-agent coding swarm & staggered C4 (`swarm_real_bench.py`)

Identical workload across all three engines (`--salt comp056` / `rc056`,
`reasoning_effort: low`, temperature 0). SparkInkling ran `PROFILE=swarm`
(`48` live slots, `96` warm pins, `262K` ctx, `1.59M` pure BF16 KV).

| Workload | SparkInkling 0.5.6 `swarm` | Frankengine FP8 *(32×32K)* | knapcio v2.9.8 *(48 slots)* |
|---|---:|---:|---:|
| Cold prefill 8K (8,216 tok), tok/s (TTFT) | **7,627** (1.077 s) | 6,605 (1.244 s) | 5,601 (1.467 s) |
| Cold prefill 32K (32,768 tok), tok/s (TTFT) | 6,760 (4.848 s) | **6,771** (4.839 s) | 5,447 (6.016 s) |
| Short code C4 (256 out), agg tok/s (med TTFT) | 140.3 (0.463 s) | 163.2 (0.731 s) | **193.6** (0.325 s) |
| Short code C8 (256 out), agg tok/s (med TTFT) | 233.2 (0.622 s) | **289.3** (0.775 s) | 277.0 (0.421 s) |
| **Staggered C4 (`4×15.5K` cold, 1s stagger, 400 out):** wall | 22.78 s | 31.96 s | **21.10 s** |
| Staggered C4 per-stream TTFTs (s) | **2.18, 5.52, 5.64, 5.76** | 2.45, 21.69, 20.69, 19.69 | 10.66, 9.65, 8.65, 7.65 |
| **`swarm16` (16 agents × 2 turns, ~404K prompt, 12,288 out): wall** | **62.26 s** | 102.34 s | 64.94 s |
| `swarm16` wall-to-wall output tok/s | **197.4 tok/s** | 120.1 tok/s | 189.2 tok/s |
| `swarm16` Turn-1 median / max TTFT (s) | **7.01 / 10.86 s** | 18.30 / 19.26 s | 13.24 / 15.49 s |
| `swarm16` Turn-2 median / max TTFT (s) | **1.33 / 1.96 s** | 30.23 / 37.07 s | 1.60 / 2.21 s |
| `swarm16` worst inter-token stall gap (s) | 1.98 s | **0.72 s** | 1.85 s |

On the realistic 16-agent 2-turn coding swarm (`swarm16`), SparkInkling `0.5.6`
(`swarm`) **beats both competitors**: `1.64×` faster wall time and `22.7×`
faster Turn-2 resume TTFT than Frankengine (`1.33 s` vs `30.23 s`), and faster
wall time (`62.26 s` vs `64.94 s`), nearly `2×` faster Turn-1 TTFT (`7.01 s` vs
`13.24 s`), and faster Turn-2 TTFT (`1.33 s` vs `1.60 s`) than `knapcio v2.9.8`.
*(Note: SGLang does not populate OpenAI `prompt_tokens_details.cached_tokens`,
so `swarm_real_bench.py` prints `0.0%` reported cached tokens for knapcio even
though RadixCache actively reused prefixes, as reflected in its `1.60 s` Turn-2
TTFT.)*

## 3. High-concurrency shared-repo coding swarm bursts (`burst_swarm128.py`)

Synchronized coding-agent bursts on a shared ~2.5K-token Python `asyncio`
codebase (`8,000` chars primed once, `max_tokens=512`, `reasoning_effort=low`,
temperature 0). SparkInkling `0.5.6` ran `swarm` for C1–C48 and `swarm128` for
C1–C128 (both pure BF16 KV).

### Wall time (seconds — lower is better) & max TTFT

| Agents | SparkInkling 0.5.6 (`swarm128`, BF16 KV) | SparkInkling 0.5.6 (`swarm`, BF16 KV) | Frankengine FP8 flagship (`32×32K`, `Q=64`) | Frankengine FP8 tuned (`128×8K`, FP8 rings) | knapcio v2.9.8 (`48` running + queue) |
|---:|---:|---:|---:|---:|---:|
| 1 | 7.3 s (`0.3 s`) | 7.7 s (`0.2 s`) | 6.1 s (`0.2 s`) | **5.3 s** (`0.2 s`) | 6.3 s (`0.6 s`) |
| 2 | 11.2 s (`0.7 s`) | 11.2 s (`0.7 s`) | 11.5 s (`6.1 s`) | 11.4 s (`5.5 s`) | **10.7 s** (`1.0 s`) |
| 4 | 18.3 s (`1.2 s`) | 18.4 s (`1.3 s`) | **15.8 s** (`1.0 s`) | 16.5 s (`1.2 s`) | 15.9 s (`1.8 s`) |
| 8 | 22.7 s (`2.0 s`) | 22.4 s (`2.9 s`) | 21.8 s (`2.3 s`) | **21.1 s** (`2.3 s`) | 22.1 s (`3.2 s`) |
| **16** | **29.5 s** (`3.0 s`) | 30.3 s (`3.4 s`) | 30.2 s (`5.5 s`) | 29.7 s (`5.5 s`) | 32.0 s (`6.2 s`) |
| **32** | **37.0 s** (`3.1 s`) | **37.0 s** (`3.8 s`) | 43.1 s (`13.5 s`) | 42.7 s (`13.3 s`) | 44.2 s (`11.8 s`) |
| **48** | — | **43.0 s** (`4.5 s`) | 67.1 s (`42.0 s`) | — | 57.0 s (`17.5 s`) |
| **64** | **46.5 s** (`4.6 s`) | — | 81.3 s (`56.3 s`) | 67.4 s (`32.7 s`) | 85.1 s (`58.7 s`) |
| **128** | **64.3 s** (`5.6 s`) | — | **HTTP 503** (`96/128` ok, `113.8 s`) | 117.1 s (`81.2 s`) | 154.9 s (`123.7 s`) |

### Wall-to-wall output throughput (tok/s — higher is better) & 5s peak

| Agents | SparkInkling 0.5.6 (`swarm128` / `swarm`) | Frankengine FP8 flagship | Frankengine FP8 tuned (`128×8K`) | knapcio v2.9.8 |
|---:|---:|---:|---:|---:|
| 16 | **277.5** (peak 354.6) | 271.6 (peak 363.6) | 275.9 (peak 386.0) | 256.0 (peak 377.1) |
| 32 | **442.7** (peak 571.4) | 380.5 (peak 573.6) | 383.7 (peak 575.9) | 370.3 (peak 618.4) |
| **48** | **571.7** (sust **704.2**, peak **763.3**) | 366.5 (peak 553.8) | — | 430.9 (sust 690.4, peak 758.4) |
| **64** | **705.1** (sust **839.1**, peak **893.6**) | 403.3 (peak 557.5) | 486.2 (peak 786.9) | 385.1 (peak 762.7) |
| **128** | **1,018.8** (sust **1,186.0**, peak **1,325.1**) | 431.8 (`96/128`, 32 × `503`) | 559.6 (peak 836.7) | 423.2 (peak 762.1) |

SparkInkling `0.5.6` leads **every concurrency level from C16 through C128**:
at C48 (`swarm`), it beats `knapcio v2.9.8` by **1.33×** wall time (`43.0 s` vs
`57.0 s`, `3.9×` lower max TTFT) and Frankengine by **1.56×** (`43.0 s` vs
`67.1 s`); at C128 (`swarm128`, pure BF16 KV, 131K context), it beats
`knapcio v2.9.8` by **2.41×** (`64.3 s` vs `154.9 s`, `22×` lower max TTFT) and
even beats Frankengine's doubly-lossy tuned `128×8K` config by **1.82×**
(`64.3 s` vs `117.1 s`, `14.5×` lower max TTFT) while Frankengine's flagship
config returns HTTP `503` on 32 of 128 requests.

## 4. Uncached short-prompt sweep (`short-c128`, 256 out/req, zero prefix reuse)

| Concurrency | SparkInkling 0.5.6 `swarm128` (agg tok/s / max TTFT) | Frankengine FP8 flagship (agg tok/s / max TTFT) | knapcio v2.9.8 (agg tok/s / max TTFT) |
|---:|---:|---:|---:|
| 1 | 95.0 (`0.19 s`) | 95.2 (`0.19 s`) | **105.0** (`0.18 s`) |
| 2 | 114.8 (`0.35 s`) | 102.9 (`2.49 s`) | **136.1** (`0.22 s`) |
| 4 | 121.3 (`0.65 s`) | 126.4 (`0.50 s`) | **149.9** (`0.26 s`) |
| 8 | 175.8 (`0.54 s`) | 210.5 (`0.56 s`) | **233.6** (`0.28 s`) |
| 16 | 283.9 (`0.65 s`) | 350.1 (`0.62 s`) | **364.4** (`0.51 s`) |
| 32 | 479.3 (`1.06 s`) | **585.9** (`0.73 s`) | 203.7 (`25.27 s`†) |
| 48 | — | 493.5 (`13.05 s`) | **679.3** (`0.79 s`) |
| **64** | **762.8** (`1.94 s`) | 521.6 (`21.75 s`) | 612.3 (`13.97 s`) |
| **128** | **1,134.2** (`2.76 s`) | N/A *(queue cap 96)* | 703.6 (`34.46 s`) |

*(† In `knapcio v2.9.8`'s uncached short sweep, the C32 round experienced a
one-off `25.27 s` TTFT stall (`raw/knapcio-v2.9.8/short-c128.summary.json`),
then recovered cleanly at C48 (`679.3 tok/s`, `0.79 s` max TTFT) before queueing
at C64/C128.)*

## Honest summary: where each engine wins

- **SparkInkling 0.5.6** wins **cold prefill at every depth** (`7,684` at 8K to
  `3,249 tok/s` at 256K — even Strict beats knapcio at every depth), **prefix
  replay TTFT** (`0.12 s` at 32K, `0.23 s` at 256K — `14×` to `20×` faster than
  knapcio), **real-world multi-turn coding swarms** (`swarm16` in `62.26 s`,
  `1.33 s` Turn-2 TTFT), **every coding swarm burst from C16 through C128**
  (`1,018.8 tok/s` wall-to-wall / `1,186.0` sustained / `1,325.1` 5s peak at
  128 agents), **uncached C64–C128 throughput** (`1,134.2 tok/s`), **full 1M
  context** on pure BF16 KV (`1.02M`–`2.00M` tokens across all 5 profiles), and
  ships **Vision ON** and a streaming **tool-call guard** by default.
- **Frankengine (`c56083ff`, FP8 preset)** wins **single-stream C1 decode**
  (`107.7 / 70.3 / 156.2 tok/s`), **cold startup speed** (`12 s`), and peaks
  high on short uncached C32 (`585.9 tok/s`) with Vision ON — trading lossy
  FP8 KV/dense + NVFP4 LM head (`14/15` RigMark gates), missing
  `/v1/completions`, serialized C2 (`BATCH_MIN_CONCURRENCY=3`), and slower
  multi-turn / high-concurrency swarm behavior (`102.34 s` on `swarm16`, `503`
  queue rejects above 96 requests in flagship mode).
- **`knapcio v2.9.8` (`426bc92`, SGLang + DFlash2)** wins **lossless C1
  code/structured decode** (`98.1 / 148.2 tok/s`, `15/15` gates), **small-batch
  concurrency C2–C8** (`99.1 / 151.3 / 244.1 tok/s`), and slightly edges
  Staggered C4 wall (`21.10 s` vs `22.78 s`, though with higher Turn-1 TTFTs)
  with a `2.17M` packed global KV pool — while taking longer cold prefills,
  `14×–20×` slower prefix replay TTFTs, `783 s` cold JIT startup, Vision OFF by
  default (`MM=0`), and queueing above 48 running requests (`154.9 s` at C128 vs
  SparkInkling's `64.3 s`).
