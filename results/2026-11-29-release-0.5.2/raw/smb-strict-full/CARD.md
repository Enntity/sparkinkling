# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.2 (Atlas, Enntity/atlas inkling2/rc-0.5.2-20261128 @ 2cf600544)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.2` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.80 | 999 |
| go-transfer-ledger | False | True | 86.60 | 3893 |
| payment-recovery | True | True | 6.10 | 369 |
| evidence-revisions | True | True | 6.10 | 394 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 66.52 | 44.50 | 3014 | 5/5 |
| prose | 40.21 | 30.16 | 1188 | 5/5 |
| structured | 103.34 | 10.05 | 1014 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.32 | —, —, —, — | — | False |
| 1 | 33.78 | —, —, —, — | — | False |
| 2 | 34.74 | —, —, 27.23, — | 0.15 | False |
| 3 | 34.58 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.63 | 5,013.85 | 0.12 | 67,360.67 | zero cached tokens reported |
| 32768 | 6.76 | 4,846.50 | 0.14 | 227,407.11 | zero cached tokens reported |
| 65536 | 14.90 | 4,397.65 | 0.17 | 382,727.73 | zero cached tokens reported |
| 131072 | 35.59 | 3,682.56 | 0.23 | 572,092.01 | zero cached tokens reported |
| 262144 | 94.89 | 2,762.71 | 0.35 | 743,169.15 | zero cached tokens reported |
