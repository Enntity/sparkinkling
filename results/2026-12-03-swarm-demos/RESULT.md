<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Swarm demos: 48 agents on one Spark, three live runs (2026-12-03)

Three recorded demos of SparkInkling 0.5.6 in the `swarm` profile, run with
the code in [`demo/swarm`](../../demo/swarm/README.md). They are demos, not
benchmarks: one run each, creative sampling, no baseline on another engine.
For measured swarm speed against other engines see
[`2026-12-01-release-0.5.6`](../2026-12-01-release-0.5.6/RESULT.md) and
[`2026-12-01-competitors`](../2026-12-01-competitors/RESULT.md).

## Setup

- Image `ghcr.io/enntity/atlas-sparkinkling:7912e49a6796` (`:0.5.6`, manifest
  digest `sha256:b04155731cbbefa89b8aae473b54618038b5fa2173f582e9dc35e61f32011a48`),
  Spark mode, the `swarm` profile: 48 live requests, 96 window pins,
  262,144-token context, GPU memory fraction 0.90.
- One DGX Spark. The engine was the only model on its GPU. It was started by
  [LLooM](https://github.com/Enntity/lloom)'s SparkInkling recipe (version 6),
  not by `./start.sh`; the recipe runs the same image with the same profile
  settings.
- Client: `demo/swarm/swarm.py` on another machine on the same network,
  through an SSH tunnel to the engine's port. All 48 requests are sent at
  once and streamed; every delta is timestamped on arrival at the client, so
  the times include the tunnel.
- Requests: `reasoning_effort: "low"`, `thinking_token_budget` 96 (pelicans),
  128 (canvas apps) or 192 (league); temperature 1.0, 0.8 and 1.0;
  `max_tokens` 3,000, 3,000 and 1,600.
- Model-written JavaScript was run in an offline headless Chromium
  (`demo/swarm/sandbox.py`).

## Results

| Demo | Started (UTC) | Requests | Errors | Tokens out | Wall time | Average | Peak, 5 s window |
|---|---|---:|---:|---:|---:|---:|---:|
| 48 pelicans (`raw/pelicans.json`) | 22:58:26 | 48 | 0 | 82,434 | 122.57 s | 672.6 tok/s | 1,022 tok/s |
| Instant canvas apps (`raw/arcade.json`) | 23:13:14 | 48 | 0 | 44,673 | 74.63 s | 598.6 tok/s | 962 tok/s |
| Light-cycle league (`raw/cycles.json`) | 23:16:06 | 240 | 0 | 251,281 | 488.74 s | 514.1 tok/s | 1,078 tok/s |
| All three | | 336 | 0 | 378,388 | | | |

Average is completion tokens over the run's wall time, including each
request's time to first token and, for the league, the battles between
rounds. Peak counts stream events, which arrive about one per token.
`python3 demo/swarm/stats.py` (from `demo/swarm`) reprints every number here
from the traces.

**48 pelicans.** Each agent draws a pelican riding a bicycle as SVG in its own
art direction. 41 of the 48 drawings were complete; the other 7 reached the
3,000-token cap before `</svg>`. Median time to first token 2.11 s.

**Instant canvas apps.** Each agent writes a canvas animation. An answer
passes if it loads, runs 120 frames in under 4 s, draws something and moves;
an agent whose answer fails gets the error back and may repair it twice.
48 of 48 passed on the first try, with no repairs. The last one was written
and checked 75.27 s after the start. Median time to first token 2.73 s.

**Light-cycle league.** Each agent writes a light-cycle bot from its own
doctrine. All 48 bots fight in one 112×63 arena; then every agent is told its
rank, how it died, the league table and the round winner's code, and rewrites
its bot in the same conversation. Five rounds, one point per bot outlasted.

| Round | Write time | Tokens out | Write speed | Prompt tokens (cached) | Median first token | Median survival | Winner's doctrine |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 60.05 s | 39,152 | 652.0 tok/s | 16,969 (14,592) | 3.62 s | 80.5 ticks | clockwise sweeper |
| 2 | 72.36 s | 39,726 | 549.0 tok/s | 70,959 (16,656) | 10.95 s | 58 ticks | anticlockwise sweeper |
| 3 | 97.63 s | 52,628 | 539.0 tok/s | 148,693 (70,544) | 21.18 s | 79.5 ticks | left-wall hugger |
| 4 | 116.07 s | 55,699 | 479.9 tok/s | 242,972 (148,336) | 34.48 s | 76.5 ticks | outward spiral |
| 5 | 141.04 s | 64,076 | 454.3 tok/s | 353,374 (242,640) | 49.98 s | 63 ticks | duelist |

Final table: duelist 190, deep searcher 186, room judge 185, sprinter 175,
flood filler 165. The agents wrote 48, 47, 48, 48 and 47 distinct programs in
the five rounds.

## What these runs do not show

- **The bots did not get better.** Median survival did not rise over the five
  rounds. The league is a league, not evolution.
- **Time to first token grew with the conversation**, from 3.6 s in round 1
  to 50 s in round 5. Each round, every conversation grows by 1,100 to 2,300
  tokens that are not cached yet, and all 48 prefill at once; 59% of the
  run's 832,967 prompt tokens came from the prefix cache. Write speed fell from 652
  to 454 tok/s over the same rounds.
- **Seven pelicans are unfinished**, because of the client's token cap.
- There is one run of each demo and no other engine was run, so nothing here
  is a comparison.

## Earlier runs

Every run made that day, in order. The settings changed between them were the
client's, not the engine's.

- `raw/pelicans-smoke.json` (22:55:21): 4 agents with a 1,800-token cap and
  no shape limit. None finished its drawing. The cap was raised to 3,000 and
  "at most 45 shapes" was added to the prompt.
- `raw/arcade-smoke.json` (23:02:00): 6 agents, 6 of 6 worked first try.
- `raw/cycles-smoke.json` (23:05:46): 8 agents, 2 rounds.
- `raw/cycles-first-attempt-no-doctrines.json` (23:07:09): 48 agents, 5
  rounds, every agent given the same prompt. 46 of the 48 first-round bots
  were the same program, and median survival was 77, 71.5, 76, 78.5 and 66
  ticks. The doctrines were added after this run.
- A first 48-agent run of the canvas apps with an 1,800-token cap: 47 of 48
  worked; the cap cut off the maze agent in all three of its tries. The cap
  was raised to 3,000 for the run above. Its trace was overwritten by that
  run and is not here.
