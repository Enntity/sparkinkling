# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.4 (Atlas, Enntity/atlas inkling2/rc-0.5.4-20261130 @ ecae990e6)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.4` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.70 | 1143 |
| go-transfer-ledger | False | True | 80.70 | 3794 |
| payment-recovery | True | True | 5.80 | 370 |
| evidence-revisions | True | True | 5.60 | 397 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 68.83 | 51.10 | 3262 | 5/5 |
| prose | 40.64 | 29.92 | 1158 | 5/5 |
| structured | 102.26 | 10.24 | 1024 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 30.68 | —, —, —, — | — | False |
| 1 | 31.05 | —, —, —, — | — | False |
| 2 | 32.15 | —, —, —, — | — | False |
| 3 | 31.73 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.25 | 6,556.18 | 0.12 | 69,754.77 | zero cached tokens reported |
| 32768 | 5.55 | 5,905.76 | 0.13 | 258,276.06 | zero cached tokens reported |
| 65536 | 12.62 | 5,193.79 | 0.14 | 479,832.48 | zero cached tokens reported |
| 131072 | 31.24 | 4,195.27 | 0.17 | 751,658.76 | zero cached tokens reported |
| 262144 | 86.33 | 3,036.53 | 0.24 | 1,111,420.14 | zero cached tokens reported |
