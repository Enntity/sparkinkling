# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.2 (Atlas, Enntity/atlas inkling2/rc-0.5.2-20261128 @ 2cf600544)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.2` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.50 | 1046 |
| go-transfer-ledger | False | True | 73.20 | 4044 |
| payment-recovery | True | True | 5.00 | 380 |
| evidence-revisions | True | True | 5.00 | 394 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 89.81 | 34.79 | 3049 | 5/5 |
| prose | 58.25 | 20.39 | 1176 | 5/5 |
| structured | 135.07 | 7.75 | 1022 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.88 | —, —, —, — | — | False |
| 1 | 29.76 | —, —, —, 22.92 | 0.12 | False |
| 2 | 28.99 | 26.74, —, —, — | 0.12 | False |
| 3 | 29.26 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.62 | 5,049.85 | 0.12 | 68,862.90 | zero cached tokens reported |
| 32768 | 6.71 | 4,882.00 | 0.14 | 233,788.29 | zero cached tokens reported |
| 65536 | 14.84 | 4,415.25 | 0.17 | 397,829.23 | zero cached tokens reported |
| 131072 | 35.44 | 3,698.73 | 0.23 | 583,652.46 | zero cached tokens reported |
| 262144 | 94.76 | 2,766.38 | 0.35 | 748,335.01 | zero cached tokens reported |
