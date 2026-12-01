<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Limitations

What to know before relying on SparkInkling, on one DGX Spark. This page
describes 0.5.6. Figures are from SparkModelBench and our swarm suites on one
Spark: the 0.5.6 run
([`results/2026-12-01-release-0.5.6`](../results/2026-12-01-release-0.5.6/RESULT.md))
and the same-day competitor comparison against Frankengine and knapcio v2.9.8
([`results/2026-12-01-competitors`](../results/2026-12-01-competitors/RESULT.md)),
plus the earlier vLLM + DSpark run
([`results/2026-11-27-smb-competitors`](../results/2026-11-27-smb-competitors/RESULT.md)),
unless they name an earlier release or development build.

## Speed

- **Frankengine FP8 and knapcio v2.9.8 still lead single-stream C1 decode and
  small-batch C2–C8 short-code.** On the same Spark on 2026-12-01:
  - [`Alexintosh/Frankengine`](https://github.com/Alexintosh/Frankengine)
    (`c56083ff`, flagship FP8 preset — **lossy** FP8 KV + FP8 dense + NVFP4 LM
    head) decodes C1 at `107.7 / 70.3 / 156.2` tok/s (`14/15` gates, `4/5`
    structured) and boots in `12 s`, against Spark 0.5.6's `90.4 / 60.1 / 133.5`
    (`15/15` gates, pure BF16 KV). It does not implement `/v1/completions`
    (HTTP `404`), serializes C2 (`78.4` vs Spark's `95.1`), runs `swarm16` in
    `102.34 s` (`30.23 s` Turn-2 TTFT vs Spark's `62.26 s` / `1.33 s`), and
    returns HTTP `503` above 96 concurrent requests in flagship mode (`117.1 s`
    in a doubly-lossy tuned `128×8K` FP8-ring config vs Spark `swarm128`'s
    `64.3 s`).
  - [`knapcio/Inkling-2-Mini-1x-DGX-Spark`](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
    (`v2.9.8` @ `426bc92`, SGLang + DFlash2, lossless text default `MM=0`)
    decodes C1 code/structured at `98.1 / 148.2` tok/s and reaches `99.1 /
    151.3 / 244.1` at C2/C4/C8 short-code (Spark 0.5.6: `95.1 / 116.7 / 189.7`).
    Spark 0.5.6 leads knapcio at **every cold prefill depth** (`7,684` vs
    `5,771` at 8K, `6,772` vs `5,440` at 32K, `4,612` vs `3,936` at 128K,
    `3,249` vs `2,795` at 256K — even Strict beats it at every depth), starts
    cached prompts **14x–20x sooner** (`0.12 s` at 32K, `0.23 s` at 256K),
    wins `swarm16` (`62.26 s` vs `64.94 s`), serves 1M context with Vision ON,
    and leads every coding swarm burst from C16 through C128 (`64.3 s` vs
    `154.9 s` at C128, `1,134.2` vs `703.6 tok/s` uncached C128).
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
  it against Strict's slower plain step), reaching 41.3 tok/s in 0.5.6; Spark
  turns drafts off on prose (`60.1 tok/s`), and its prose speed comes from its
  weights, not from drafts.
- **Strict trails vLLM's drafter slightly on long code/structured decode and
  C2–C8 short-code**: 67.0 against 70.8 tok/s on code, 103.1 against 104.3 on
  structured output, and 67.3 / 89.2 / 154.5 against 69.2 / 106.6 / 156.4 at
  2/4/8 requests. It leads vLLM on prose (41.3 against 31.1), at one request
  (46.8 against 43.6) and by ~2x in prefill across every depth.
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
  On 8 prompts of 256 tokens (reasoning low), greedy text on the 0.5.6 release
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
  the model's 1M-token context. Every 0.5.6 profile delivers over 1,000,000
  pure BF16 KV tokens: `default`, `max` and `saver` accept requests of up to
  1,048,576 tokens over measured pools of 1.09M (`saver`, Spark) to 2.00M
  tokens (`max`, Strict); `swarm` accepts up to 262,144 tokens (1.59M Spark /
  1.75M Strict, 96 warm SWA pins); and `swarm128` accepts up to 131,072 tokens
  (1.02M Spark / 1.18M Strict, 64 warm SWA pins). No profile holds two
  full-length 1M-token requests at once, and requests the pool cannot hold wait
  for blocks. The 1M-token recall check is one prompt (a code a third of the
  way into 1,032,929 tokens, Spark mode, 0.5.0 candidate), not a long-context
  benchmark.
- **A 1M-token prompt is slow**: attention over the 8 global visits grows with
  the square of the context (256K cold prefill takes ~81 s in Spark 0.5.6; the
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
- **Long cold prefills are still compute/attention-bound**: in Spark 0.5.6, a
  32K-token cold prompt takes ~4.8 s (`6,772 tok/s`), 128K takes ~28.4 s
  (`4,612 tok/s`), and 256K takes ~80.7 s (`3,249 tok/s`). A replayed or
  extended prompt resumes from the prefix cache (`0.12 s` at 32K, `0.23 s` at
  256K).

## Serving

- The API binds to `127.0.0.1` by default. Exposing it is the operator's
  decision and needs its own access control.
- Requests are limited to one hour (`--request-timeout=3600`), and a
  tool-calling request to 32,768 generated tokens.
