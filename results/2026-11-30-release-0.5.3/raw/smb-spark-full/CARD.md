# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.3 (Atlas, Enntity/atlas inkling2/rc-0.5.3-20261129 @ acf12c081)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.3` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.20 | 1046 |
| go-transfer-ledger | False | True | 72.50 | 4041 |
| payment-recovery | True | True | 5.00 | 380 |
| evidence-revisions | True | True | 4.90 | 394 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 92.55 | 33.60 | 3189 | 5/5 |
| prose | 57.78 | 21.73 | 1235 | 5/5 |
| structured | 134.70 | 7.89 | 1034 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.79 | —, —, —, 23.62 | 0.11 | False |
| 1 | 28.92 | 27.05, —, —, — | 0.11 | False |
| 2 | 28.58 | —, —, —, — | — | False |
| 3 | 28.85 | —, —, —, 24.92 | 0.07 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.60 | 5,126.23 | 0.12 | 69,561.67 | zero cached tokens reported |
| 32768 | 6.63 | 4,944.12 | 0.14 | 237,347.80 | zero cached tokens reported |
| 65536 | 14.66 | 4,470.35 | 0.16 | 402,012.02 | zero cached tokens reported |
| 131072 | 35.22 | 3,721.64 | 0.23 | 576,348.40 | zero cached tokens reported |
| 262144 | 94.27 | 2,780.81 | 0.35 | 743,072.25 | zero cached tokens reported |
