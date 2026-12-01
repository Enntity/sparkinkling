# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.6 (Atlas, Enntity/atlas inkling2/rc-0.5.6-20261201 @ 393c70853)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.6` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.10 | 981 |
| go-transfer-ledger | False | True | 66.20 | 3489 |
| payment-recovery | True | True | 5.30 | 408 |
| evidence-revisions | True | True | 5.10 | 423 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.43 | 36.51 | 3355 | 5/5 |
| prose | 60.09 | 19.54 | 1155 | 5/5 |
| structured | 133.54 | 7.93 | 1034 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 25.07 | —, —, —, — | — | False |
| 1 | 25.27 | —, —, —, — | — | False |
| 2 | 24.99 | —, —, —, — | — | False |
| 3 | 24.79 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.07 | 7,684.40 | 0.11 | 73,067.83 | zero cached tokens reported |
| 32768 | 4.84 | 6,771.91 | 0.12 | 275,296.57 | zero cached tokens reported |
| 65536 | 11.19 | 5,859.42 | 0.13 | 505,133.34 | zero cached tokens reported |
| 131072 | 28.42 | 4,612.29 | 0.16 | 800,938.60 | zero cached tokens reported |
| 262144 | 80.69 | 3,248.57 | 0.23 | 1,129,035.59 | zero cached tokens reported |
