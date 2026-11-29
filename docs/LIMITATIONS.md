<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Limitations

What to know before relying on SparkInkling, on one DGX Spark. This page
describes 0.5.2. Figures are from SparkModelBench on one Spark: the 0.5.2 run
([`results/2026-11-29-release-0.5.2`](../results/2026-11-29-release-0.5.2/RESULT.md))
and vLLM and knapcio's recipe beside it
([`results/2026-11-27-smb-competitors`](../results/2026-11-27-smb-competitors/RESULT.md)),
unless they name an earlier release or development build.

## Speed

- **knapcio's SGLang recipe still leads single-stream and C8 RigMark.** On the
  same Spark,
  [knapcio/Inkling-2-Mini-1x-DGX-Spark](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
  v2.9.7 decodes code at 97.8 tok/s, prose at 59.7 and structured output at
  147.7 (Spark 0.5.2: 89.8, 58.3, 135.1), prefills 32K at 5,399 tok/s (Spark
  4,882) and reaches 68.9 / 99.2 / 152.0 / 243.4 tok/s at 1/2/4/8 requests
  (Spark 0.5.2: 64.2 / 85.1 / 113.2 / 176.0). Spark 0.5.2 now leads vLLM +
  DSpark across every decode workload, prefill depth, and concurrency level C1
  through C8, starts cached prompts 12x sooner than knapcio, serves 1M-token
  context, and scales batched drafting to 128 agents (`swarm128`: 1,130 tok/s
  sustained, pure BF16 KV).
- **Exactness boundary at high concurrency.** C1-C4 verify keeps the bit-exact
  decode path (`8/8` exact greedy parity in Spark and Strict); above four
  concurrent requests, batched verify takes grouped W4A4/W8A8 MoE and
  tensor-core `flash_decode` for throughput. At 128 concurrent agents on
  `swarm128`, Spark answered `64/64` math and `64/64` tool-calling prompts
  accurately, though greedy text above C4 is not bit-identical to serial C1
  decode.
- **Drafts help prose little.** The target accepts about one draft in two on
  prose. Strict keeps drafting there (a block that accepts one token is worth
  it against Strict's slower plain step), and in 0.5.0 its prose decode rose
  from 35.3 to 39.6 tok/s (RigMark 1.1.0); Spark turns drafts off on prose, and its prose lead over
  vLLM comes from its weights, not from drafts.
- **Strict is slightly behind vLLM's drafter on code and structured
  output**: 68.7 against 70.8 tok/s on code and 102.3 against 104.3 on
  structured output, and behind it at two, four and eight requests. It leads
  vLLM on prose (40.2 against 31.1), at one request and in prefill.
- **There is no thinking-off mode.** Inkling 2 Mini always reasons a little:
  `chat_template_kwargs.enable_thinking: false` is read as reasoning effort
  `none`, at which the model still reasons and SparkInkling streams none of
  it. On a short prompt that is about 200 tokens before the answer; on
  SparkModelBench's ~16K-token field guide it was 1,329, so a client
  that sends a long prompt with thinking off and a small `max_tokens` can get
  no visible text.
- **One Spark.** The image refuses multi-rank flags. The measurements were
  taken with nothing else serving on the Spark; other GPU work on the same
  machine slows it.

## Fidelity

- **Text with drafts matched text without them in our check, not by proof.**
  A verify run attends exactly as a decode row does, and on 8 prompts of 320
  tokens (4 code, 4 prose, reasoning low) greedy text on the release image
  with the drafter on, at one, two and four requests, was identical to one
  request with it off, in both modes. That is a small sample;
  `DRAFTER=none` remains the way to rule the drafter out.
- **Expert inputs in decode are BF16.** The checkpoint declares its experts'
  inputs quantized (NVFP4 rows for layers 0-19, MXFP8 rows for 20-23). Prefill
  follows that; decode and verify rows (fewer than 16 at once) give the
  experts BF16 inputs. This holds in both modes.
- **Spark is not the checkpoint.** Its NVFP4 overlay measured a KL of 0.0081
  to Strict's weights with 97.0% top-1 agreement on 224 held-out documents
  ([MODES](MODES.md)). That is a distribution measurement, not a task
  benchmark.
- **Quality evidence is small.** Each release answers a 30-question arithmetic
  and 10-call tool probe in both modes, and the reasoning-effort study ran
  150 MMLU-Pro, 150 GSM8K and 164 HumanEval items
  ([results](../results/2026-11-22-reasoning-loops/RESULT.md)). Nothing here
  is a broad quality qualification.

## Reasoning

- **A request that names no effort reasons at `low`**, not the template's own
  default (`high`), which often loops at temperature 0. A request's own
  `reasoning_effort` still wins.
- **The engine ends a reasoning block that runs past its budget or loops**
  (2K, 4K, 8K, 16K, 32K reasoning tokens from `minimal` to `xhigh`), and the
  model then answers. An answer written after a forced close has had less
  reasoning than the model wanted.

## Images and video

- **Still images only.** Video is refused.
- **Images arrive as base64 data URIs** in OpenAI `image_url` parts. One token
  per 40x40 pixel tile, no resize; an image of more than 1,600 tiles is scaled
  down to fit, which the checkpoint's own processor would not do.
- **The image check is a smoke test**: three synthetic images (an invoice, a
  labelled grid, shapes). It does not establish general image understanding.

## Tools

- **A client that asks for streamed tool calls must read the finish reason.**
  With `stream_tool_arguments: true` (and the default `TOOL_GUARD=stream`), a
  call the guard blocks has already streamed when the response finishes
  `content_filter`; it must not be run. Requests that do not ask get each call
  held until it passes ([TOOL-GUARD](TOOL-GUARD.md)). SparkInkling 0.4.1
  streamed every request's calls; since 0.4.2 they are held unless asked.
- **Streamed `return_token_ids` carry rewritten ids** for Inkling's message
  markers, not the model's raw tokens.

## Memory and context

- **KV is about 32 KiB a token** (the 8 global layer visits; the 40
  sliding-window visits keep only their last 1,024 tokens), so one Spark holds
  the model's 1M-token context. `default`, `max` and `saver` accept requests
  of up to 1,048,576 tokens over pools of about 1.09M (`saver`, Spark mode)
  to 2.05M tokens (`max`, Strict), and `swarm` up to 131,072: no profile holds
  two full-length requests at once, and requests the pool cannot hold wait
  for blocks. The `max`, `saver` and `swarm` pools are estimates from the
  engine's budget arithmetic, not read from a running server. The 1M-token
  recall check is one prompt (a code a third of the way into 1,032,929
  tokens, Spark mode), not a long-context benchmark.
- **A 1M-token prompt is slow**: about 21 minutes to answer (1,253 s) (attention over
  the 8 global visits grows with the square of the context), and decode at
  that length reads about 32 GiB of KV a token.
- **No disk tier for the prefix cache.** 0.4.x could keep evicted prefix-cache
  KV on disk (`PREFIX_CACHE_DIR`); the engine's disk tier needs full-length KV,
  which would cost 1M-token context, so 0.5.0 removed the setting. A
  conversation pushed out of the pool is prefilled again when it returns.
- **No display carveout.** SparkGLM, SparkLing and SparkQwen's large
  profiles lend the GB10's idle 2 GiB display heap to the KV cache; the
  engine's KV planner places only full-length pools there, so it skips
  Inkling's window-bounded pools.
- **A host that runs out of memory hangs** instead of killing a process (GB10
  memory is shared with the host). The container is capped at 114 GiB; keep
  builds and other models off the Spark while it serves, or use `saver`.
- **Cold prefill is about 3,280 tok/s**: a 32K-token prompt waits about 10 s
  before its first token. A replayed or extended prompt resumes from the
  prefix cache (about 0.15 s to the first token for an immediate 32K
  replay).

## Serving

- The API binds to `127.0.0.1` by default. Exposing it is the operator's
  decision and needs its own access control.
- Requests are limited to one hour (`--request-timeout=3600`), and a
  tool-calling request to 32,768 generated tokens.
