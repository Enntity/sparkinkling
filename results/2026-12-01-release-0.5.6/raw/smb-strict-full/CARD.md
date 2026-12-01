# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · SparkInkling 0.5.6 (Atlas, Enntity/atlas inkling2/rc-0.5.6-20261201 @ 393c70853)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `sparkinkling-0.5.6` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.10 | 1143 |
| go-transfer-ledger | False | True | 81.20 | 3794 |
| payment-recovery | True | True | 5.70 | 370 |
| evidence-revisions | True | True | 5.70 | 397 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 66.96 | 45.70 | 3082 | 5/5 |
| prose | 41.28 | 27.70 | 1195 | 5/5 |
| structured | 103.07 | 10.07 | 1022 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.57 | —, —, —, — | — | False |
| 1 | 30.69 | —, —, —, — | — | False |
| 2 | 31.27 | —, —, —, — | — | False |
| 3 | 30.00 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.24 | 6,598.98 | 0.12 | 70,884.67 | zero cached tokens reported |
| 32768 | 5.52 | 5,937.96 | 0.12 | 262,968.67 | zero cached tokens reported |
| 65536 | 12.55 | 5,223.83 | 0.14 | 481,719.42 | zero cached tokens reported |
| 131072 | 31.14 | 4,209.61 | 0.17 | 768,295.61 | zero cached tokens reported |
| 262144 | 86.43 | 3,032.90 | 0.25 | 1,058,509.05 | zero cached tokens reported |
