# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · Alexintosh/Frankengine main @ c56083ff4656 (Apache-2.0, sm_121a TP=1, scripts/serve_tp1.sh flagship FP8 preset)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `frankengine-fp8-tp1` · suite `2b9ce8ce5ec1`

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 80.96 | 85.61 | 0.18 |
| 2 | 78.39 | 82.73 | 1.85 |
| 4 | 124.59 | 36.02 | 1.16 |
| 8 | 215.71 | 33.37 | 1.35 |
