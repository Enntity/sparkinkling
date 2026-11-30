# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.5 (Atlas, Enntity/atlas inkling2/rc-0.5.5-20261130 @ d69f6adfb)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.5` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.50 | 981 |
| go-transfer-ledger | False | True | 66.40 | 3489 |
| payment-recovery | True | True | 5.30 | 408 |
| evidence-revisions | True | True | 5.10 | 423 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.26 | 31.85 | 2763 | 5/5 |
| prose | 60.37 | 20.77 | 1250 | 5/5 |
| structured | 132.58 | 8.01 | 1031 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.77 | —, —, —, 18.91 | 0.11 | False |
| 1 | 25.46 | 21.71, —, —, — | 0.12 | False |
| 2 | 25.83 | —, —, —, — | — | False |
| 3 | 25.02 | —, —, —, 20.31 | 0.11 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.07 | 7,651.56 | 0.11 | 73,661.12 | zero cached tokens reported |
| 32768 | 4.86 | 6,742.18 | 0.12 | 279,116.52 | zero cached tokens reported |
| 65536 | 11.21 | 5,846.56 | 0.13 | 497,540.24 | zero cached tokens reported |
| 131072 | 28.45 | 4,607.23 | 0.16 | 828,264.32 | zero cached tokens reported |
| 262144 | 80.80 | 3,244.36 | 0.23 | 1,131,174.35 | zero cached tokens reported |
