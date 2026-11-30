# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.3 (Atlas, Enntity/atlas inkling2/rc-0.5.3-20261129 @ acf12c081)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.3` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.60 | 999 |
| go-transfer-ledger | False | True | 85.60 | 3894 |
| payment-recovery | True | True | 6.00 | 369 |
| evidence-revisions | True | True | 6.10 | 394 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 68.71 | 48.93 | 3416 | 5/5 |
| prose | 39.69 | 31.28 | 1293 | 5/5 |
| structured | 103.16 | 10.09 | 1017 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.90 | 28.17, —, —, 21.55 | 0.14 | False |
| 1 | 33.53 | —, —, —, — | — | False |
| 2 | 33.74 | —, —, —, — | — | False |
| 3 | 34.36 | —, —, —, 21.08 | 0.15 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.61 | 5,093.30 | 0.12 | 67,991.87 | zero cached tokens reported |
| 32768 | 6.64 | 4,932.34 | 0.14 | 232,007.19 | zero cached tokens reported |
| 65536 | 14.74 | 4,447.36 | 0.17 | 388,209.65 | zero cached tokens reported |
| 131072 | 35.28 | 3,714.69 | 0.23 | 576,508.10 | zero cached tokens reported |
| 262144 | 94.86 | 2,763.47 | 0.36 | 735,937.83 | zero cached tokens reported |
