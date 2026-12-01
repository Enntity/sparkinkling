# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · knapcio/Inkling-2-Mini-1x-DGX-Spark v2.9.8 @ 426bc92 (SGLang + DFlash2 + import-time speed overlays, MM=0 text default)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds the staggered four-request field guide.

Comparison `knapcio-v2.9.8-dflash2` · suite `2b9ce8ce5ec1`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.60 | 1031 |
| go-transfer-ledger | False | True | 67.80 | 4193 |
| payment-recovery | True | True | 4.40 | 392 |
| evidence-revisions | True | True | 4.90 | 421 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 98.13 | 36.43 | 3613 | 5/5 |
| prose | 60.35 | 22.10 | 1290 | 5/5 |
| structured | 148.15 | 7.10 | 1022 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.20 | 11.00, 10.00, 9.00, 8.00 | 0.12 | False |
| 1 | 22.76 | 10.87, 9.87, 8.87, 7.87 | — | False |
| 2 | 21.93 | 10.88, 9.88, 8.88, 7.88 | — | False |
| 3 | 23.02 | 10.78, 9.78, 8.78, 7.78 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.42 | 5,771.20 | 1.42 | 5,770.90 | unverified |
| 32768 | 6.02 | 5,439.51 | 1.69 | 19,445.88 | unverified |
| 65536 | 13.53 | 4,842.64 | 2.05 | 32,037.43 | unverified |
| 131072 | 33.30 | 3,936.42 | 2.88 | 45,562.21 | unverified |
| 262144 | 93.78 | 2,795.27 | 4.64 | 56,494.75 | unverified |
