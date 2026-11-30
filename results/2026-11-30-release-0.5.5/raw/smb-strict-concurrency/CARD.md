# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.5 (Atlas, Enntity/atlas inkling2/rc-0.5.5-20261130 @ d69f6adfb)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.5` · suite `2b9ce8ce5ec1`

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 49.11 | 51.63 | 0.25 |
| 2 | 67.84 | 36.24 | 0.42 |
| 4 | 90.76 | 24.99 | 0.91 |
| 8 | 150.52 | 20.91 | 0.83 |
