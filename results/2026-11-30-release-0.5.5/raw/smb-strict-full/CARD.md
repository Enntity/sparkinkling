# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.5 (Atlas, Enntity/atlas inkling2/rc-0.5.5-20261130 @ d69f6adfb)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.5` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 22.00 | 1143 |
| go-transfer-ledger | False | True | 81.30 | 3794 |
| payment-recovery | True | True | 5.80 | 370 |
| evidence-revisions | True | True | 5.70 | 397 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 67.49 | 50.34 | 3303 | 5/5 |
| prose | 41.60 | 28.23 | 1127 | 5/5 |
| structured | 102.02 | 10.27 | 1024 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.90 | —, —, —, — | — | False |
| 1 | 31.61 | —, —, —, — | — | False |
| 2 | 31.41 | 26.48, —, —, 20.06 | 0.14 | False |
| 3 | 31.79 | —, —, —, 16.78 | 0.14 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.25 | 6,533.99 | 0.12 | 69,582.35 | zero cached tokens reported |
| 32768 | 5.55 | 5,900.58 | 0.12 | 262,102.06 | zero cached tokens reported |
| 65536 | 12.63 | 5,187.93 | 0.14 | 475,577.46 | zero cached tokens reported |
| 131072 | 31.25 | 4,194.34 | 0.17 | 771,474.65 | zero cached tokens reported |
| 262144 | 86.32 | 3,036.87 | 0.25 | 1,063,542.17 | zero cached tokens reported |
