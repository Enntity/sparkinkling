# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.4 (Atlas, Enntity/atlas inkling2/rc-0.5.4-20261130 @ ecae990e6)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.4` · suite `2b9ce8ce5ec1`

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.31 | 73.86 | 0.23 |
| 2 | 93.99 | 50.94 | 0.37 |
| 4 | 118.77 | 33.35 | 0.81 |
| 8 | 193.73 | 27.93 | 0.70 |
