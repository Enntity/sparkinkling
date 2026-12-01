# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · knapcio/Inkling-2-Mini-1x-DGX-Spark v2.9.8 @ 426bc92 (SGLang + DFlash2 + import-time speed overlays, MM=0 text default)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `knapcio-v2.9.8-dflash2` · suite `2b9ce8ce5ec1`

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.37 | 73.16 | 0.20 |
| 2 | 99.12 | 52.80 | 0.26 |
| 4 | 151.31 | 42.61 | 0.39 |
| 8 | 244.05 | 34.60 | 0.42 |
