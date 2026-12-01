<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# Install by hand

These are the steps [`./start.sh`](../start.sh) runs, one command at a time,
on the one Spark that serves.

| Component | Pin |
|---|---|
| Engine | [`Enntity/atlas`](https://github.com/Enntity/atlas) `inkling2/rc-0.5.6-20261201` at `393c70853` ([`install/atlas-source.json`](../install/atlas-source.json), [ENGINE](ENGINE.md)) |
| Model | [`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini) @ `ed40e7da625f594fc9c4990f5f66be24873c22d7` ([`install/checkpoint.json`](../install/checkpoint.json)) |
| Spark overlay | [`Enntity/Inkling-2-Mini-Spark-NVFP4`](https://huggingface.co/Enntity/Inkling-2-Mini-Spark-NVFP4) @ `e9df93dceea2fbf0927caf178104e868452a6292` |
| Build dependencies | CUTLASS `cf064d2e`, NCCL 2.31.2, Rust 1.93.1, CUDA 13.0 |
| Profile | [`install/profiles/default.json`](../install/profiles/default.json) |

## 1. Get the recipe

```sh
git clone https://github.com/Enntity/sparkinkling.git
cd sparkinkling
```

## 2. Build the image

```sh
IMAGE=$(install/build.sh)
```

`install/build.sh --tag` prints the tag without building: the git tree hash of
`install/`. The build needs a clean `install/` directory. It fetches the
pinned engine commit, refuses any other tree, builds the `inkling-2-mini`
kernel target and runs the engine's CPU tests and Clippy. The 0.5.0 image
built in 287 s on a Spark with Docker's build cache warm (20 jobs; the
kernels compile on every core); a first build also downloads the CUDA base
images. `ATLAS_BUILD_JOBS` (default: one per core, at most one per 3 GB of
available memory) trades speed for memory.

## 3. Download the pinned checkpoint

```sh
export MODEL_ROOT=$HOME/models/sparkinkling
hf download thinkingmachines/Inkling-2-Mini --revision ed40e7da625f594fc9c4990f5f66be24873c22d7 \
  --local-dir "$MODEL_ROOT/thinkingmachines--Inkling-2-Mini"
python3 install/check_files.py install/checkpoint.json "$MODEL_ROOT/thinkingmachines--Inkling-2-Mini"
```

About 20 GB, including the bundled DSpark draft model (`mtp.safetensors`),
which SparkInkling checks as part of the checkpoint but does not run.
`check_files.py` compares the weight and tokenizer files with the sha256
values in the pin. Then the drafter (skip with `DRAFTER=none`): incoai's
DFlash2 drafter, the default, about 1 GB at the revision pinned under
`dflash2` in `install/checkpoint.json`:

```sh
hf download incoai/Inkling-2-Mini-DFlash2 config.json model.safetensors \
  --revision 4f9088ea66c21f2b99ed657d1941c306b03e84d2 \
  --local-dir "$MODEL_ROOT/incoai--Inkling-2-Mini-DFlash2"
python3 install/check_files.py install/checkpoint.json "$MODEL_ROOT/incoai--Inkling-2-Mini-DFlash2" dflash2
```

## 4. The Spark overlay

Spark is the default mode. Skip this only for Strict.

```sh
hf download Enntity/Inkling-2-Mini-Spark-NVFP4 spark-nvfp4.safetensors --revision e9df93dceea2fbf0927caf178104e868452a6292 \
  --local-dir "$MODEL_ROOT/Enntity--Inkling-2-Mini-Spark-NVFP4"
python3 install/check_files.py install/checkpoint.json "$MODEL_ROOT/Enntity--Inkling-2-Mini-Spark-NVFP4" overlay
python3 install/spark_overlay.py install/checkpoint.json \
  "$MODEL_ROOT/thinkingmachines--Inkling-2-Mini" "$MODEL_ROOT/Enntity--Inkling-2-Mini-Spark-NVFP4" \
  "$MODEL_ROOT/thinkingmachines--Inkling-2-Mini+spark-nvfp4"
```

`spark_overlay.py` checks the overlay against the pin (sha256, 459 tensors,
names under `model.language_model.` and `lm_head.`), then builds
`thinkingmachines--Inkling-2-Mini+spark-nvfp4`: relative links to the
checkpoint's files and the overlay file, and an index mapping both. Rerunning
it is a no-op until a revision changes. See [MODES](MODES.md).

## 5. Serve

Spark:

```sh
ck=$MODEL_ROOT/thinkingmachines--Inkling-2-Mini
ov=$MODEL_ROOT/Enntity--Inkling-2-Mini-Spark-NVFP4
sp=$ck+spark-nvfp4
dr=$MODEL_ROOT/incoai--Inkling-2-Mini-DFlash2
mkdir -p ~/.cache/atlas-cuda
docker run -d --name atlas-sparkinkling --network host --ipc host --shm-size 16g --memory 114g \
  --gpus all --security-opt no-new-privileges=true \
  --mount "type=bind,src=$ck,dst=$ck,readonly" --mount "type=bind,src=$ov,dst=$ov,readonly" \
  --mount "type=bind,src=$sp,dst=$sp,readonly" --mount "type=bind,src=$dr,dst=$dr,readonly" \
  --mount "type=bind,src=$HOME/.cache/atlas-cuda,dst=/atlas-cuda-cache" \
  -e MODEL_PATH="$sp" -e SPARKINKLING_MODE=spark -e DRAFTER_PATH="$dr" -e HF_HUB_OFFLINE=1 \
  -e CUDA_CACHE_PATH=/atlas-cuda-cache "$IMAGE"
until curl -sf http://127.0.0.1:8895/health; do sleep 10; done
```

For Strict, mount only the checkpoint and the drafter, and pass `MODEL_PATH`
= the checkpoint and `SPARKINKLING_MODE=strict`. The image refuses a
directory that does not match its mode.

The image's entry point turns those settings into one engine command:

```sh
spark serve --model-from-path=<model dir> --gpu-memory-utilization=0.80 \
  --kernel-target=inkling-2-mini --kv-cache-dtype=bf16 --max-prefill-tokens=8192 \
  --enable-prefix-caching --ssm-cache-slots=264 --oom-guard-mb=4096 --request-timeout=3600 \
  --tool-max-tokens=32768 --max-num-seqs=8 --max-batch-size=8 --max-seq-len=1048576 --no-tui \
  --dflash --dflash-gamma=8 --num-drafts=7 --draft-model=<drafter dir> \
  --bind=127.0.0.1 --port=8895 --model-name=inkling-2-mini-atlas --tool-guard=stream ...
```

with the drafter's settings in its environment: in both modes
`ATLAS_DFLASH_CONF_WIDTH=1`, `ATLAS_DFLASH_ADAPTIVE=1`, `ATLAS_MTP_GATE_FORCE=1`
and `ATLAS_NO_MTP_DCUT=1`; Spark adds
`ATLAS_DFLASH_BATCH_DEPTH=1:7,4:3,128:4,1000000:0`,
`ATLAS_DFLASH_NVFP4_TC=1`, `ATLAS_DFLASH_CTX_NVFP4=1`,
`ATLAS_DFLASH_CONV_TWIN=nvfp4`, `ATLAS_DFLASH_CTX_ASYNC_POS=1` and
`ATLAS_DFLASH_ASYNC_UPLOADS=1`; Strict adds
`ATLAS_DFLASH_BATCH_DEPTH=1:7,128:3,1000000:0` and
`ATLAS_DFLASH_ADAPTIVE_MIN=1.0`, and `ATLAS_MTP_MAX_SEQS` matches the profile's
`--max-num-seqs` ([ENGINE](ENGINE.md) says what each does).
`-e SPARKINKLING_DRAFTER=none` drops the four drafter flags.
`-e SPARKINKLING_LOOPCD=on` (or `skip-thinking`) adds `--loopcd`
([LOOPCD](LOOPCD.md)); unset or `off` leaves it out.

**Memory share.** `-e SPARKINKLING_GPU_MEMORY_UTILIZATION=0.70` (two decimals,
0.50-0.90) overrides the profile's 0.80. GB10 memory is shared with the host;
the container is capped at 114 GiB because a host that runs out of memory
hangs instead of killing a process.

**Profile.** `-e SPARKINKLING_PROFILE=<name>` picks a file in the image's
`/opt/atlas/profiles/` (`default`, `max`, `saver`, `swarm`, `swarm128`); to run your own, mount a JSON file at
`/opt/atlas/profiles/custom.json` and name `custom`. A profile must keep one
`--kernel-target=inkling-2-mini`, BF16 KV and one rank, and may not configure
speculation (that is `SPARKINKLING_DRAFTER`).

**Stopping.** `docker rm -f atlas-sparkinkling`.

## Troubleshooting

- **The container exits during loading:** `docker logs atlas-sparkinkling`.
  The entry point refuses a directory without `config.json` and
  `model.safetensors.index.json`, or one whose index does not match the mode.
- **The host stops responding under load:** keep builds, other models and
  large processes off the Spark while it serves, or lower the memory share.
