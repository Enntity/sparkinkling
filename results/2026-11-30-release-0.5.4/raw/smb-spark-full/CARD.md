# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.4 (Atlas, Enntity/atlas inkling2/rc-0.5.4-20261130 @ ecae990e6)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.4` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.80 | 981 |
| go-transfer-ledger | False | True | 66.40 | 3488 |
| payment-recovery | True | True | 5.30 | 408 |
| evidence-revisions | True | True | 5.10 | 423 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 89.83 | 34.35 | 3222 | 5/5 |
| prose | 60.85 | 19.22 | 1181 | 5/5 |
| structured | 132.55 | 7.99 | 1032 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.73 | —, —, —, — | — | False |
| 1 | 25.87 | —, —, —, — | — | False |
| 2 | 26.14 | —, —, —, — | — | False |
| 3 | 24.89 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.07 | 7,664.19 | 0.11 | 74,260.07 | zero cached tokens reported |
| 32768 | 4.84 | 6,770.25 | 0.12 | 274,431.97 | zero cached tokens reported |
| 65536 | 11.21 | 5,847.02 | 0.13 | 498,983.55 | zero cached tokens reported |
| 131072 | 28.48 | 4,602.87 | 0.16 | 800,517.91 | zero cached tokens reported |
| 262144 | 80.90 | 3,240.37 | 0.24 | 1,105,425.84 | zero cached tokens reported |
