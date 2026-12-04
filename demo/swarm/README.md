<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Swarm demos

Three live runs of 48 agents against one SparkInkling server in the `swarm`
profile, and the code that turns their traces into a video. The numbers below
are from the recorded run on December 3, 2026 (SparkInkling 0.5.6, one DGX
Spark); its traces and method are in
[`results/2026-12-03-swarm-demos`](../../results/2026-12-03-swarm-demos/RESULT.md).

| Demo | What the 48 agents do | Recorded run |
| --- | --- | --- |
| 48 pelicans | Each draws a pelican riding a bicycle as SVG, in its own art direction | 82,434 tokens in 122.6 s (673 tok/s); 41 of 48 drawings finished inside the 3,000-token cap |
| Instant canvas apps | Each writes a canvas animation (boids, fireworks, maze solver, …) that must load, draw and move in a sandbox | 48 of 48 worked on the first try; all written and checked in 75.3 s (599 tok/s) |
| Light-cycle league | Each writes a light-cycle bot from its own doctrine; all 48 fight in one arena, then each reads how it died and rewrites its bot, for five rounds | 240 rewrites, 0 request errors, 251,281 tokens in 488.7 s (514 tok/s) |

These are recorded demos, not benchmarks: one run each, no baseline, creative
sampling (temperature 0.8 to 1.0). The league is a league and not evolution:
the bots did not survive longer in later rounds (median 80.5, 58, 79.5, 76.5
and 63 ticks).

## Run them

Start SparkInkling in the swarm profile (`PROFILE=swarm ./start.sh`, or
`PROFILE=swarm` in `.env`), then, from this directory:

```sh
pip install httpx playwright && playwright install chromium
python3 demo_pelicans.py          # writes out/pelicans.json
python3 demo_arcade.py            # writes out/arcade.json
python3 demo_cycles.py            # writes out/cycles.json (about 8 minutes)
python3 stats.py out              # every number, from the traces
```

The scripts call `http://127.0.0.1:8895/v1/chat/completions`. Set `SWARM_URL`
(and `SWARM_MODEL`) to run them from another machine. Each takes the number of
agents as its first argument, so `python3 demo_pelicans.py 4` is a quick check.

`swarm.py` is the client: it sends every request at once, streams the answers
and timestamps each delta, so a run can be replayed exactly. Requests use
`reasoning_effort: "low"` with a small `thinking_token_budget` (96 to 192).

`sandbox.py` runs the model-written JavaScript in a headless Chromium that
serves one blank page and aborts every other request, so the code has no
network and no files. Each light-cycle bot gets its own Web Worker, which is
terminated if it throws or takes more than 120 ms to move.

## Make the video

`player.html` replays the traces: every token appears at its recorded time,
scaled by the playback speed shown top right, and the canvas apps are the
model's own code running in the page. `render.py` steps the page frame by
frame in headless Chromium and pipes the frames to ffmpeg. Nothing is
generated after the run.

```sh
python3 build_data.py                       # recorded traces -> data.js (or: build_data.py out)
mkdir -p out
python3 render.py out/swarm-demos.mp4       # all three demos, 2:39, silent
```

`?cut=duo` is the shorter cut with the first two demos, timed to 2-second bars
so that `soundtrack.py` can score it:

```sh
python3 render.py out/timeline-duo.json --timeline --query cut=duo
python3 render.py out/duo.mp4 --query cut=duo
python3 soundtrack.py out/timeline-duo.json out/soundtrack.wav
ffmpeg -i out/duo.mp4 -i out/soundtrack.wav -c:v copy -c:a aac -b:a 256k out/duo-with-sound.mp4
```

`soundtrack.py` synthesizes the music in code (numpy and scipy; no samples and
no model). Two of its layers come from the run: a bell each time a pelican
drawing finishes, and a coin blip each time a canvas app passes its check,
both snapped to the nearest 16th note.

Our own cut ends on an Enntity Labs closing card that is not in this
repository. `render.py --outro CLIP.mp4` appends a closing clip, and
`soundtrack.py` takes that clip's sound as a third argument.

Rendering needs ffmpeg, and the page asks for Futura and Menlo, which macOS
has; elsewhere the browser substitutes other fonts and the layout may shift.

`player.html` runs the recorded model-written code in the page. Its content
security policy blocks that code's network requests, and `render.py` aborts
every request as well. If you replay your own runs, the page runs whatever
your model wrote under the same limits.
