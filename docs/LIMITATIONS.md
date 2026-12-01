<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Limitations

What to know before relying on SparkInkling, on one DGX Spark. This page
describes 0.5.5. Figures are from SparkModelBench on one Spark: the 0.5.5 run
([`results/2026-11-30-release-0.5.5`](../results/2026-11-30-release-0.5.5/RESULT.md))
and vLLM and knapcio's recipe beside it
([`results/2026-11-27-smb-competitors`](../results/2026-11-27-smb-competitors/RESULT.md)),
unless they name an earlier release or development build.

## Speed

- **knapcio's SGLang recipe still leads long-form code/structured decode and
  C2–C8 short-code RigMark.** On the same Spark,
  [knapcio/Inkling-2-Mini-1x-DGX-Spark](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
  v2.9.7 decodes code at 97.8 tok/s and structured output at 147.7 (Spark
  0.5.5: 90.3, 132.6) and reaches 99.2 / 152.0 / 243.4 tok/s at 2/4/8 short-code
  requests (Spark 0.5.5: 93.5 / 116.8 / 190.8). Spark 0.5.5 leads knapcio at
  **every cold prefill depth** (`7,652` vs `5,818` at 8K, `6,742` vs `5,399` at
  32K, `4,607` vs `3,973` at 128K, `3,244` vs `2,815` at 256K — even Strict
  leads knapcio at every depth), leads prose decode (`60.4` vs `59.7`) and C1
  short-code (`70.9` vs `68.9`), starts cached prompts 14x–20x sooner (`0.12 s`
  at 32K, `0.23 s` at 256K), serves 1M-token context, leads vLLM + DSpark
  everywhere, and scales batched drafting to 128 agents (`swarm128`: `1,204`
  tok/s sustained / `1,325` tok/s 5s peak, pure BF16 KV).
- **Exactness boundary at high concurrency.** Greedy `dflash2` vs `none` text
  matches `8/8` identically at C1 and C2 in both Spark and Strict. At C4 in
  Spark (`swarm128`), batched decode attention split-K rounding and
  `skinny_w4a16` 16-row tiles produce minor wording differences vs serial C1
  decode, and above four concurrent requests batched verify switches to grouped
  W4A4/W8A8 MoE and tensor-core `flash_decode` for throughput. Functional
  accuracy remains `64/64` math and `64/64` tool calls in one 128-way burst and
  `24/24` multi-turn SWA-KV resume turns.
- **Drafts help prose little.** The target accepts about one draft in two on
  prose. Strict keeps drafting there (a block that accepts one token is worth
  it against Strict's slower plain step), reaching 41.6 tok/s in 0.5.5; Spark
  turns drafts off on prose, and its prose lead over vLLM and knapcio comes
  from its weights, not from drafts.
- **Strict trails vLLM's drafter slightly on long code/structured decode and
  C2–C8 short-code**: 67.5 against 70.8 tok/s on code, 102.0 against 104.3 on
  structured output, and 67.8 / 90.8 / 150.5 against 69.2 / 106.6 / 156.4 at
  2/4/8 requests. It leads vLLM on prose (41.6 against 31.1), at one request
  (49.1 against 43.6) and by ~2x in prefill across every depth.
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
  On 8 prompts of 256 tokens (reasoning low), greedy text on the 0.5.5 release
  image with the drafter on matched one request with it off `8/8` at one and
  two requests in both modes (at C4+, batched split-K attention and tile
  reductions can differ in wording). That is a small sample; `DRAFTER=none`
  remains the way to rule the drafter out.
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
  of up to 1,048,576 tokens over measured pools of 1.07M (`saver`, Spark) to
  2.01M tokens (`max`, Strict), and `swarm`/`swarm128` up to 131,072 tokens
  (592K–1.54M tokens across modes): no profile holds two full-length 1M-token
  requests at once, and requests the pool cannot hold wait for blocks. The
  1M-token recall check is one prompt (a code a third of the way into 1,032,929
  tokens, Spark mode, 0.5.0 candidate), not a long-context benchmark.
- **A 1M-token prompt is slow**: attention over the 8 global visits grows with
  the square of the context (256K cold prefill takes ~81 s in Spark 0.5.5; the
  0.5.0 1M-token recall check took 1,253 s), and decode at 1M reads about
  32 GiB of KV a token.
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
- **Long cold prefills are still compute/attention-bound**: in Spark 0.5.5, a
  32K-token cold prompt takes ~4.9 s (`6,742 tok/s`), 128K takes ~28.5 s
  (`4,607 tok/s`), and 256K takes ~80.8 s (`3,244 tok/s`). A replayed or
  extended prompt resumes from the prefix cache (`0.12 s` at 32K, `0.23 s` at
  256K).

## Serving

- The API binds to `127.0.0.1` by default. Exposing it is the operator's
  decision and needs its own access control.
- Requests are limited to one hour (`--request-timeout=3600`), and a
  tool-calling request to 32,768 generated tokens.
