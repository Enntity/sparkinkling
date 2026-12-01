# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · Alexintosh/Frankengine main @ c56083ff4656 (Apache-2.0, sm_121a TP=1, scripts/serve_tp1.sh flagship FP8 preset)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `frankengine-fp8-tp1` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.60 | 1153 |
| go-transfer-ledger | False | True | 58.70 | 3910 |
| payment-recovery | True | True | 3.80 | 369 |
| evidence-revisions | True | True | 3.90 | 398 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 107.66 | 32.30 | 3466 | 5/5 |
| prose | 70.29 | 17.05 | 1172 | 5/5 |
| structured | 156.19 | 6.72 | 1022 | 4/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 40.25 | 2.22, 24.96, 23.96, 20.73 | 0.52 | True |
| 1 | 39.50 | 2.22, 23.03, 23.37, 21.03 | 0.24 | True |
| 2 | 40.14 | 2.23, 25.15, 22.01, 23.15 | 0.62 | True |
| 3 | 39.38 | 2.23, 22.85, 21.85, 21.88 | 0.23 | True |

Median measured wall time **39.50 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
