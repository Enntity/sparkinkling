# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.6 (Atlas, Enntity/atlas inkling2/rc-0.5.6-20261201 @ 393c70853)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.6` · suite `2b9ce8ce5ec1`

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 46.79 | 48.99 | 0.26 |
| 2 | 67.28 | 36.60 | 0.42 |
| 4 | 89.24 | 24.44 | 0.75 |
| 8 | 154.54 | 21.47 | 0.82 |
