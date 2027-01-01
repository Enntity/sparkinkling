<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<p align="center">
  <img src="docs/assets/banner.png" alt="SparkInkling: Inkling 2 Mini on one NVIDIA DGX Spark with the Atlas engine. High scores in tokens per second, Spark (./start.sh, the default) and Strict (--mode strict): code 90.4 and 67.0, structured output 133.5 and 103.1, eight requests 189.7 and 154.5. 128 agents 1,186 tok/s, pure BF16 KV (>1M on every profile), 1M-token context, 32K prefill 6,772 tokens per second, 15 of 15 output gates. SparkInkling 0.5.6, SparkModelBench, low effort." width="100%">
</p>

# SparkInkling

**SparkInkling 0.5.6.** Run `./start.sh --version` for this checkout, or
`./start.sh status` for the version and image of a running server.

Thinking Machines' [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini)
on one NVIDIA DGX Spark, served by the [Atlas](https://github.com/Atlas-Inf/atlas)
engine with an OpenAI-compatible API, image input, reasoning and tool calls.

0.5.6 decouples sliding-window prefix-cache snapshot pins from live GPU decode
slots (`ATLAS_KV_WINDOW_PINS`), redesigns the `swarm` and `swarm128` profiles
for real multi-turn coding swarms and massive parallel fan-out, aligns all
dedicated-Spark profiles (`max`, `swarm`, `swarm128`) at `0.90` utilization,
and puts **over 1,000,000 pure BF16 KV tokens on every single profile**
(`1.02M`–`2.00M` across both modes). On our same-day head-to-head benchmark
against the two top single-Spark competitors —
[`Alexintosh/Frankengine`](https://github.com/Alexintosh/Frankengine) (FP8) and
[`knapcio/Inkling-2-Mini-1x-DGX-Spark`](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
(v2.9.8, SGLang + DFlash2) — SparkInkling 0.5.6 leads **every cold prefill
depth** (`7,684 tok/s` at 8K to `3,249 tok/s` at 256K), resumes cached prefixes
**14x–20x sooner** than knapcio (`0.12 s` at 32K, `0.23 s` at 256K), wins our
real-world **16-agent 2-turn coding swarm** (`62.26 s` vs `64.94 s` knapcio and
`102.34 s` Frankengine, with `1.33 s` Turn-2 TTFT), and sweeps **every coding
swarm burst from 16 to 128 agents** (`1,018.8 tok/s` wall-to-wall / `1,186.0`
sustained / `1,325.1` 5s peak at 128 agents in `64.3 s` vs `154.9 s` knapcio
and `503` flagship / `117.1 s` doubly-lossy tuned Frankengine; `1,134.2 tok/s`
uncached C128). Spark mode, SparkInkling's calibrated NVFP4 overlay, is the
default. The headline figures are
[SparkModelBench](https://github.com/enntity/sparkmodelbench)'s, which runs
Alex Ellis's RigMark and RigMark Quality. See [Performance](#performance);
every result has its receipts under [`results/`](results/).

## The model

Inkling 2 Mini (Apache-2.0) is a looped mixture-of-experts transformer: 26.4B
parameters, 3.4B active, 24 decoder layers whose middle 12 run three times per
token (48 layer visits), 128 experts with top-8 routing, hybrid sliding-window
and full attention without RoPE, text and image input, and up to 1M tokens of
context. Thinking Machines ships it as one ~20 GB checkpoint with NVFP4 and
MXFP8 experts and BF16 everything else, plus a bundled DSpark draft model.

SparkInkling serves text and images. Video is not supported.

## Spark and Strict modes

| | Spark (default) | Strict |
|---|---|---|
| Weights | The checkpoint plus a calibrated NVFP4 overlay for the attention projections, the vocabulary head and the experts of layers 20-23 | The checkpoint as shipped: NVFP4 experts in layers 0-19, MXFP8 experts in 20-23, BF16 attention, router and vocabulary head |
| Start | `./start.sh` (or `--mode spark`) | `./start.sh --mode strict` |
| Extra download | [`Enntity/Inkling-2-Mini-Spark-NVFP4`](https://huggingface.co/Enntity/Inkling-2-Mini-Spark-NVFP4), 2.9 GB | none |
| Fidelity | KL 0.0081 to Strict's weights (97.0% top-1 agreement, 224 held-out documents) | the checkpoint's own numerics |

Spark reads about half the bytes a token reads in Strict and decodes faster
in every measured cell. Strict is there when you want the checkpoint's own
numerics. [The modes in detail](docs/MODES.md).

Strict uses 128-row tiles for routed NVFP4 expert prefill. The faster
256-row path can change greedy answers on long prompts. This applies with
or without DFlash2. The checkpoint, BF16 attention and KV cache, context
limits and draft settings stay the same. Spark keeps the 256-row path.
The 0.5.6 measurements below predate this change.

## Performance

Measured on the 0.5.6 release image (`7912e49a6796`) with
[SparkModelBench v2](https://enntity.github.io/sparkmodelbench/) (serving lanes
at `2b9ce8c`, RigMark protocol 1.3.0; 12-task RigMark Quality, 2-hop needles,
and short + 32K prompt-logprob fidelity backfilled at `0272c09` / pinned at
`9dc93e7`, reasoning low, temperature 0, medians of every repetition) plus our
real-world multi-agent coding swarm and high-concurrency burst suites, on one
dedicated DGX Spark with nothing else serving:
[0.5.6 release receipts](results/2026-12-01-release-0.5.6/RESULT.md) ·
[v2 quality, needles & fidelity report](results/2026-12-02-sparkmodelbench-v2/RESULT.md).

Beside it, measured **on the same Spark and suite** in each
engine's best published 1× DGX Spark config (with `CTX=270336` so RigMark's
256K prefill fits): [`Alexintosh/Frankengine`](https://github.com/Alexintosh/Frankengine)
(`main` @ `c56083ff`, TP=1 flagship FP8 preset — **lossy** FP8 KV + FP8 dense +
NVFP4 LM head, Vision ON),
[`knapcio/Inkling-2-Mini-1x-DGX-Spark`](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
(`v2.9.8` @ `426bc92`, SGLang + DFlash2 + overlays — text default `MM=0`), and
[`thefullctx/bare-engine`](https://github.com/thefullctx/bare-engine) (`v0.4.0`
prebuilt GB10 Rust/`sm_121a` CUDA binary, Mode B `--drafter dflash2 --fp8-dense --batch-lanes 8 --max-seq-len 262144 --ssd-cache-gb 32`): [v2 quality & fidelity receipts](results/2026-12-02-sparkmodelbench-v2/RESULT.md) · [serving head-to-head receipts](results/2026-12-01-competitors/RESULT.md) ·
[Public Leaderboard](https://enntity.github.io/sparkmodelbench/).

### SparkModelBench v2 (quality, fidelity, single-stream, prefill & C1–C8)

| | Spark 0.5.6 | knapcio v2.9.8 | Strict 0.5.6 | Frankengine FP8 *(lossy)* | BARE v0.4.0 *(FP8 dense)* |
|---|---:|---:|---:|---:|---:|
| KV precision | **Pure BF16** | Packed KV12S | **Pure BF16** | Lossy FP8 E4M3 | **Pure BF16** |
| Vision (default) | **ON** | OFF (`MM=0`) | **ON** | **ON** | ON |
| **SparkIndex (0–100)** | **89.4** | 88.6 | 81.5 | 69.9 | 63.6 |
| RigMark Quality (12 tasks, `n=1`) | 9/12 (227.9 s) | **10/12** (427.7 s) | 9/12 (312.8 s) | **10/12** (**212.6 s**) | **10/12** (317.7 s) |
| 2-hop Needles (16K–128K, 24 queries) | 23/24 | 21/24 *(3/6 @128K)* | 23/24 | 22/24 | **24/24** |
| Fidelity · short / 32K NLL (Δ vs ref) | **1.1035 / 0.4453** (`+0.008` / `+0.003`) | **1.0945 / 0.4421** (`-0.001` / `0.000`) | **1.0960 / 0.4421** (`+0.001` / `0.000`) | 404 *(unverified)* | omitted *(unverified)* |
| Code decode, tok/s | 90.4 | 98.1 | 67.0 | **107.7** | 71.7 |
| Prose decode | 60.1 | 60.4 | 41.3 | **70.3** | 39.4 |
| Structured decode | 133.5 | 148.2 | 103.1 | **156.2** | 116.6 |
| Cold prefill 8K, tok/s (TTFT) | **7,684** (1.07 s) | 5,771 (1.42 s) | 6,599 (1.24 s) | 404 *(6,605 chat†)* | 404 *(3,694 cmpl†)* |
| 32K | **6,772** (4.84 s) | 5,440 (6.02 s) | 5,938 (5.52 s) | 404 *(6,771 chat†)* | 404 *(3,293 cmpl†)* |
| 128K | **4,612** (28.42 s) | 3,936 (33.30 s) | 4,210 (31.14 s) | 404 *(5,180 @157K chat†)* | 404 |
| 256K | **3,249** (80.69 s) | 2,795 (93.78 s) | 3,033 (86.43 s) | 404 | 404 |
| Same prompt sent again, 32K / 256K, TTFT | **0.12 / 0.23 s** | 1.69 / 4.64 s | **0.12** / 0.25 s | **0.045 s** @39K chat† / N/A | 11.4 s cmpl† / N/A |
| Staggered C4 (`4×15.5K`, 1s stagger), wall | 24.99 s | **22.76 s** | 30.69 s | 39.50 s | 43.70 s |
| Code, aggregate at 1 / 2 / 4 / 8 requests | 65.9 / 95.1 / 116.7 / 189.7 | 69.4 / **99.1 / 151.3 / 244.1** | 46.8 / 67.3 / 89.2 / 154.5 | **81.0** / 78.4 / 124.6 / 215.7 | 50.6 / 62.8 / 92.3 / 127.5 |
| Decode gates / Task probe (`30` math + `10` tools) | **15/15** · **40/40** | **15/15** · **40/40** | **15/15** · **40/40** | 14/15 · **40/40** | **15/15** · — |
| Longest request | **1,048,576** | 270,336 as run | **1,048,576** | 270,336 as run *(1M opt-in)* | 262,144 as run |

### Multi-agent coding swarms & high concurrency (same Spark, `reasoning_effort=low`)

| Workload | SparkInkling 0.5.6 (`swarm` / `swarm128`, pure BF16 KV) | Frankengine FP8 (`32×32K`, `Q=64`) | knapcio v2.9.8 (`48` running + queue) |
|---|---:|---:|---:|
| Staggered C4 (`4×15.5K` cold, 1s stagger), wall (TTFTs) | 22.78 s (**2.2–5.8 s**) | 31.96 s (2.5–21.7 s) | **21.10 s** (7.7–10.7 s) |
| **`swarm16`** (16 agents × 2 turns, 404K prompt), wall (T2 TTFT) | **62.26 s** (**1.33 s**, 197.4 tok/s) | 102.34 s (30.23 s, 120.1 tok/s) | 64.94 s (1.60 s, 189.2 tok/s) |
| Coding burst **C32** (8K shared repo, 512 out), wall (max TTFT) | **37.0 s** (**3.1 s**) | 43.1 s (13.5 s) | 44.2 s (11.8 s) |
| Coding burst **C48**, wall (max TTFT · w2w tok/s) | **43.0 s** (**4.5 s** · **571.7**, sust **704**) | 67.1 s (42.0 s · 366.5) | 57.0 s (17.5 s · 430.9) |
| Coding burst **C64**, wall (max TTFT · w2w tok/s) | **46.5 s** (**4.6 s** · **705.1**, sust **839**) | 81.3 s (56.3 s · 403.3) | 85.1 s (58.7 s · 385.1) |
| Coding burst **C128**, wall (max TTFT · w2w tok/s) | **64.3 s** (**5.6 s** · **1,018.8**, sust **1,186**, peak **1,325**) | **HTTP 503** (`96/128`) *(tuned `128×8K` FP8 rings: 117.1 s, 81.2 s TTFT)* | 154.9 s (123.7 s · 423.2) |
| Uncached short sweep **C64 / C128** (agg tok/s) | **762.8 / 1,134.2** | 521.6 / N/A | 612.3 / 703.6 |

- † Frankengine does not implement `/v1/completions` (HTTP `404` on RigMark
  prefill); `/v1/chat/completions` cold and immediate replay measurements are
  included in [`results/2026-12-01-competitors/RESULT.md`](results/2026-12-01-competitors/RESULT.md).
- **Where SparkInkling 0.5.6 leads:** cold prefill at every RigMark depth
  (**+33%** over knapcio at 8K, **+16%** at 256K; even Strict beats knapcio at
  every depth), prefix replay TTFT (**14x–20x** faster than knapcio), real-world
  16-agent 2-turn coding swarms (**62.26 s** vs `64.94 s` knapcio and
  `102.34 s` Frankengine, with `1.33 s` Turn-2 TTFT), every coding swarm burst
  from C16 through C128 (**1.33x–2.41x** faster than knapcio, **1.56x–1.82x**
  faster than Frankengine), uncached C64–C128 throughput (**1,134.2 tok/s**),
  full 1M-token context on pure BF16 KV (**>1.0M KV on every profile**), and
  Vision ON + streaming tool-call guard by default.
- **Where competitors lead:** Frankengine FP8 leads single-stream C1 decode
  (`107.7 / 70.3 / 156.2`) and cold boot (`12 s`) using lossy FP8 KV/dense +
  NVFP4 LM head (`14/15` gates, serialized C2, queue rejects above 96);
  `knapcio v2.9.8` leads lossless C1 code/structured decode (`98.1 / 148.2`) and
  small-batch C2–C8 short-code (`99.1 / 151.3 / 244.1`) with a `2.17M` packed
  KV pool, trading slower prefill/replay, Vision OFF by default, and queueing
  above 48 running requests.
- **SparkModelBench's staggered four-request lane does not apply**: it asks
  for thinking off, which Inkling 2 Mini does not have
  ([why](results/2026-11-27-rc-0.5.1/RESULT.md#the-staggered-c4-lane-does-not-apply-to-inkling)).

Earlier release benchmarks (`0.5.0`–`0.5.5` and vLLM + DSpark) are archived in
[docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Quick start

```sh
git clone https://github.com/Enntity/sparkinkling.git
cd sparkinkling
cp .env.example .env      # optional: every setting has a default
./start.sh
```

## Requirements

- One DGX Spark (GB10, 128 GB unified memory) with Docker and the NVIDIA
  runtime.
- About 25 GB free for the checkpoint and the DFlash2 drafter (1 GB), plus 2.9 GB for Spark mode's overlay.
- The default profile takes 0.80 of GPU memory; leave the rest for the host
  and anything else it runs.

## What `./start.sh` does

Each step is skipped when already done, so rerunning it just restarts the
engine.

1. **Image.** Pulls `ghcr.io/enntity/atlas-sparkinkling:<tag>`, where the tag
   is the git tree of [`install/`](install/), so the image always matches your
   checkout. If that tag is not published, it builds the image
   from source ([`install/build.sh`](install/build.sh): Atlas at the commit
   and tree pinned in [`install/atlas-source.json`](install/atlas-source.json),
   for the `inkling-2-mini` kernel target; the 0.5.0 image built in under
   5 minutes on a Spark with Docker's build cache warm, and a first build also
   downloads the CUDA base images).
2. **Weights.** Downloads
   [`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini)
   at revision `ed40e7da625f` (pinned in
   [`install/checkpoint.json`](install/checkpoint.json)) and checks its weight
   and tokenizer files' sha256, then downloads and checks the drafter,
   [`incoai/Inkling-2-Mini-DFlash2`](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2)
   at revision `4f9088ea66c2` (about 1 GB). In
   Spark mode it also downloads and checks the overlay, then assembles the
   Spark model directory ([`install/spark_overlay.py`](install/spark_overlay.py)).
   It uses `hf` when installed and a throwaway container otherwise.
3. **Serve.** Starts the container, waits for health, then answers one
   smoke-test question.

Other commands: `./start.sh stop | status | logs | build | download`.

## Use it

The API listens on `http://127.0.0.1:8895/v1`, model `inkling-2-mini-atlas`,
with no authentication. Put your own authenticated proxy in front of it
before exposing it.

```sh
curl -s http://127.0.0.1:8895/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model": "inkling-2-mini-atlas", "max_tokens": 1024, "reasoning_effort": "low",
  "messages": [{"role": "user", "content": "Write a haiku about one small computer."}]}'
```

**Images** go in as OpenAI `image_url` parts with a base64 `data:` URI (PNG,
JPEG, WebP, GIF, BMP, TIFF):

```sh
curl -s http://127.0.0.1:8895/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model": "inkling-2-mini-atlas", "max_tokens": 1024,
  "messages": [{"role": "user", "content": [
    {"type": "image_url", "image_url": {"url": "data:image/png;base64,'"$(base64 -w0 photo.png)"'"}},
    {"type": "text", "text": "What is in this picture?"}]}]}'
```

Inkling does not resize an image: each 40x40 pixel tile is one token, so a
1280x960 image is 768 tokens. An image of more than 1,600 tiles (about
1600x1600 pixels) is scaled down to fit, which the checkpoint's own processor
does not do. `http(s)` image URLs are refused unless the engine is started
with remote fetching allowed.

Reasoning comes back separately from the answer. `reasoning_effort` (`none`,
`minimal`, `low`, `medium`, `high`, `xhigh`) is passed to the model's own
template; a request that names none reasons at `low`. The template's own
default, `high`, often reasons in loops at temperature 0 (the model card warns
of it): on 150 MMLU-Pro questions with an 8,192-token cap, `high` scored 107
with 30 answers cut off, `medium` 120 with 8 and `low` 125 with 2. The model
always thinks a little, even at `none`, so leave room in `max_tokens`. Tool calls (OpenAI `tools`, streaming
included) are returned as OpenAI tool calls. The tool-call guard SparkQwen and
SparkGLM ship is on by default (`TOOL_GUARD` in `.env`), and holds each call
until its complete arguments pass. A request that sends
`stream_tool_arguments: true` gets its calls' arguments as they are written
instead; the guard then checks each call when it ends, and a call it blocks
finishes `content_filter`, not `tool_calls`, which such a client must not run
([docs/TOOL-GUARD.md](docs/TOOL-GUARD.md)).

**Settings** (`.env`, see [`.env.example`](.env.example)): `MODE`, `PROFILE`
(below), `DRAFTER`, `GPU_MEMORY_UTILIZATION` (0.50-0.90),
`MODEL_ROOT`, `PULL=0`, and `LOOPCD`, an opt-in that trades decode speed for
fewer reasoning loops at high effort ([docs/LOOPCD.md](docs/LOOPCD.md)), off
by default.

### Profiles

| `PROFILE` | Best for | Live slots | Warm cached threads | Max context | GPU util | BF16 KV pool, Spark (Strict) |
|---|---|---:|---:|---:|---:|---:|
| `saver` | Shared Spark (alongside voice, vision, embeddings) | 8 | 31 (34) | 1,048,576 | 0.60 | 1.09M (1.22M) |
| `default` | Daily coding & interactive use (leaves ~24 GB for host) | 8 | 49 (53) | 1,048,576 | 0.80 | 1.78M (1.92M) |
| `max` | Deepest 1M contexts & small intensive teams | 32 | 55 (59) | 1,048,576 | 0.90 | 1.88M (2.00M) |
| `swarm` | Real multi-turn coding agent swarms (fast tool loops) | 48 | **96** | 262,144 | 0.90 | 1.59M (1.75M) |
| `swarm128` | Massive parallel fan-out (128 simultaneous bursts, >1,180 tok/s) | 128 | **64** | 131,072 | 0.90 | 1.02M (1.18M) |

Every pool above was read directly from the 0.5.6 release server's startup logs
([receipts](results/2026-12-01-release-0.5.6/RESULT.md#measured-kv-pools-and-host-headroom-all-5-profiles--2-modes)).
All five profiles deliver **over 1,000,000 pure BF16 KV tokens** on one Spark.
`saver`, `default` and `max` serve the model's full 1,048,576-token window.
`swarm` and `swarm128` use `ATLAS_KV_WINDOW_PINS` and
`ATLAS_DFLASH_CTX_WINDOW=2048` at `0.90` utilization to decouple live GPU
decode slots from how many paused multi-turn conversations stay
prefix-cache-warm: `swarm` pairs 48 fast live slots with 96 pinned
sliding-window snapshots and 262K max context so multi-turn coding agents stay
cache-warm across tool calls, while `swarm128` pairs 128 simultaneous live
slots with 64 pinned snapshots to push pure BF16 KV past 1M tokens (+73% over
0.5.5). All five keep BF16 KV, 8,192-token prefill chunks, prefix caching with
chain eviction (`ATLAS_GLM_PC_EVICT=1`), hour-long requests and up to 32,768
generated tokens a tool-calling request (the model reasons before it calls).
Requests the pool cannot hold yet wait for blocks rather than fail. KV costs
about 32 KiB a token: the 40 sliding-window layer visits keep only their last
1,024 tokens ([ENGINE](docs/ENGINE.md)). On the 0.5.0 candidate in Spark mode,
a code hidden a third of the way into a 1,032,929-token prompt was recalled
(1,253 s for the request). A JSON file of your own works too
(`PROFILE=/path/to/profile.json`, same schema as
[`install/profiles/`](install/profiles/)).

### Prefix caching

A request that repeats an earlier prompt's beginning (a chat's next turn, a
shared system prompt) skips prefilling what the cache still holds. Inkling's
short convolutions carry state from token to token, so the cache saves each
visit's state (about 4.8 MB a sequence, in host memory) every 4,096 tokens and
at the end of each prompt, and a hit resumes from the deepest one it matches.
On a 7.5K-token prompt the time to first token went from about 2.4 s cold to
0.12 s warm, with byte-identical answers.

Some clients rebuild their last few messages every turn (a voice agent's
context blocks after the history). Each such turn forks from the previous
prompt before its end, so the cache also saves a state where a prompt forks
from a cached one by 512 tokens or more, and the next turn resumes there. On a
replay of a voice call (16-17K-token prompts, three rebuilt trailing messages)
the time to first token of a new turn went from 1.3-1.7 s to 0.6-0.8 s (one
run on a development build).

## Speculative decoding

Both modes run incoai's DFlash2 drafter for Inkling 2 Mini by default
(`DRAFTER=dflash2`,
[`incoai/Inkling-2-Mini-DFlash2`](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2),
Apache-2.0): it proposes up to seven tokens a step and the mode's own weights
verify them, so it changes speed, not the model. It replaces the checkpoint's
bundled DSpark drafter, which 0.4.2 ran. Greedy text with the drafter on
matched text with it off at one and two requests (`8/8` in both modes;
[LIMITATIONS](docs/LIMITATIONS.md#fidelity)).

- **A verify stops where the drafter is unsure.** The drafter reports how
  confident it is in each draft, the engine learns while serving how often
  drafts at each confidence are accepted, and a step verifies only as far as
  the block is still likely right.
- **Drafts go off where they do not pay.** A request whose drafts stop being
  accepted decodes plainly for a short stretch (32 tokens at first, longer
  while re-probes keep failing), so code and structured output draft and
  prose mostly does not.
- **Concurrent requests.** Batched DFlash2 propose (including batched
  `ctx_kv_project` across C2–C128) and slot-independent graphed verify run
  across every live request up to 128 (`ATLAS_MTP_MAX_SEQS` tracks the
  profile's `--max-num-seqs`, `ATLAS_NO_MTP_DCUT=1`): Spark drafts seven alone,
  three each for 2–4 requests, and four each for 5–128 requests
  (`1:7,4:3,128:4,1000000:0`); Strict drafts seven alone and three each up to
  128 requests (`1:7,128:3,1000000:0`), while `prefill_multi` batches C5+
  prefills.

`DRAFTER=none` turns the drafter off.

## Swarm demos

[`demo/swarm`](demo/swarm/README.md) has three demos that send 48 agents at
one Spark at once: 48 pelicans on bicycles drawn as SVG, 48 canvas apps
written and checked in a sandbox, and a light-cycle league whose bots are
rewritten after every round. It also has the player that turns a run's trace
into a video. The recorded runs are in
[`results/2026-12-03-swarm-demos`](results/2026-12-03-swarm-demos/RESULT.md).

## Reproduce our numbers

Every figure above has its commands, unedited receipts and checksums under
[`results/`](results/README.md). [docs/REPRODUCE.md](docs/REPRODUCE.md) is how
to run the same SparkModelBench suite (pinned here as
[`bench/sparkmodelbench`](bench/sparkmodelbench)) and the functional check on
your own Spark.
What SparkInkling does not do, and what its evidence does not cover, is in
[docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Other ways to run it

**By hand:** every step of `./start.sh` as a separate command, in
[docs/INSTALL-MANUAL.md](docs/INSTALL-MANUAL.md).

**Versions:** how releases are numbered and identified, in
[docs/VERSIONING.md](docs/VERSIONING.md).

## The engine

SparkInkling builds Atlas from
[`Enntity/atlas`](https://github.com/Enntity/atlas)
`inkling2/rc-0.5.6-20261201` (`393c70853`, tree `ebcb1f5a`), building on
`inkling2/rc-0.5.5-20261130` (`d69f6adfb`) with `ATLAS_KV_WINDOW_PINS` to
decouple pinned sliding-window prefix-cache snapshots from live decode slots
(`--max-num-seqs`), alongside 0.5.5's batched DFlash2 `ctx_kv_project` across
C2–C128 and 0.5.4's native Blackwell `cuBLASLt` NVFP4 dense prefill GEMMs and
load-time bucket prewarming, zero-spill `BM=128 x BN=256` NVFP4 MoE prefill
kernels, fused direct-NVFP4 `wo` flash-prefill epilogue, SMEM-resident
hybrid-grid message gates, in-pass Inkling 2 tail prefix-cache checkpointing,
`mr5..mr8` streaming decode attention, and NVFP4 `skinny_w4a16` DFlash2 drafter
twins, pinned by commit and tree in
[`install/atlas-source.json`](install/atlas-source.json). The first two parts
are in Atlas upstream
([Atlas-Inf/atlas 401](https://github.com/Atlas-Inf/atlas/pull/401) and
[404](https://github.com/Atlas-Inf/atlas/pull/404), merged 2026-11-23); the
next are proposed as [414](https://github.com/Atlas-Inf/atlas/pull/414) to
[418](https://github.com/Atlas-Inf/atlas/pull/418) and
[408](https://github.com/Atlas-Inf/atlas/pull/408) (a draft), and the two
closure-attestation fixes as [419](https://github.com/Atlas-Inf/atlas/pull/419)
and [420](https://github.com/Atlas-Inf/atlas/pull/420). Window-bounded KV and
the DFlash2 drafter and LoopCD are not proposed upstream yet.
What the branch adds and what it does not do yet:
[docs/ENGINE.md](docs/ENGINE.md).

## Credits

Inkling 2 Mini and its DSpark draft model are by Thinking Machines Lab
(Apache-2.0). The DFlash2 draft model is by Inco AI (Apache-2.0). Measurement uses
[SparkModelBench](https://github.com/enntity/sparkmodelbench), which runs
[RigMark](https://github.com/alexellis/rigmark) and
[RigMark Quality](https://github.com/alexellis/rigmark-quality) by Alex Ellis,
OpenFaaS Ltd (MIT). The launcher and install directory are adapted from
[SparkQwen](https://github.com/Enntity/sparkqwen) and
[SparkGLM](https://github.com/Enntity/sparkglm).

## License

AGPL-3.0-only ([LICENSE](LICENSE)); third-party components keep their own
licenses ([NOTICE](NOTICE), [docs/LICENSING.md](docs/LICENSING.md)). The model weights are not distributed here; check
the checkpoint's model card before downloading.
