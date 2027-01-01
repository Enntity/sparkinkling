# SPDX-License-Identifier: AGPL-3.0-only
"""CPU checks for the single-Spark launch contract (install/serve.py and the
docker run that start.sh makes)."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
spec = importlib.util.spec_from_file_location('atlas_serve', HERE/'serve.py')
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)
CHECKPOINT = '/models/thinkingmachines--Inkling-2-Mini'


def profile():
    return json.loads((HERE/'profiles'/'default.json').read_text())


def flag(argv, name):
    hits = [a.split('=', 1)[1] for a in argv if a.startswith(name + '=')]
    return hits[0] if len(hits) == 1 else None


DRAFTER = '/models/incoai--Inkling-2-Mini-DFlash2'


def launch(**env):
    return serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER, **env}, profile())


class Launch(unittest.TestCase):
    def test_one_engine_on_the_inkling_kernel_target(self):
        argv, env = launch()
        self.assertEqual(argv[:2], ['/usr/local/bin/spark', 'serve'])
        self.assertEqual(flag(argv, '--kernel-target'), 'inkling-2-mini')
        self.assertEqual(flag(argv, '--model-from-path'), CHECKPOINT)
        for multi in serve.MULTI_RANK_FLAGS:
            self.assertIsNone(flag(argv, multi), multi)
        self.assertFalse(any(k.startswith('NCCL_') for k in env))

    def test_the_development_serving_flags(self):
        argv, _ = launch()
        self.assertEqual(flag(argv, '--kv-cache-dtype'), 'bf16')
        self.assertEqual(flag(argv, '--max-prefill-tokens'), '8192')
        self.assertEqual(flag(argv, '--gpu-memory-utilization'), '0.80')
        self.assertEqual(flag(argv, '--max-num-seqs'), flag(argv, '--max-batch-size'))
        self.assertIn('--no-tui', argv)

    def test_every_shipped_profile_has_the_standard_flags(self):
        names = sorted(p.stem for p in (HERE/'profiles').glob('*.json'))
        self.assertEqual(names, ['default', 'max', 'saver', 'swarm', 'swarm128'])
        for name in names:
            p = json.loads((HERE/'profiles'/f'{name}.json').read_text())
            argv, env = serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER}, p)
            for want in ('--kv-cache-dtype=bf16', '--max-prefill-tokens=8192', '--enable-prefix-caching',
                         '--oom-guard-mb=4096', '--request-timeout=3600', '--tool-max-tokens=32768', '--no-tui'):
                self.assertEqual(argv.count(want), 1, (name, want))
            self.assertEqual(flag(argv, '--max-num-seqs'), flag(argv, '--max-batch-size'), name)
            self.assertGreater(int(flag(argv, '--ssm-cache-slots')), 16, name)
            self.assertEqual(env['ATLAS_QWEN4EXP_AUX_PINNED'], '1', name)
            self.assertEqual(env['ATLAS_GLM_PC_EVICT'], '1', name)
            # prefill's large BF16 projections on Atlas's CUTLASS tiles, in both modes
            self.assertEqual(env['ATLAS_BF16_GEMM_CUTLASS'], '1', name)
            # one chunk size: the engine runs a busy prompt one chunk a tick, no separate cap
            self.assertNotIn('ATLAS_PREFILL_BUSY_TOKENS', env, name)
            # a checkpoint where a cached prompt forks: clients that rebuild their last messages each turn
            self.assertEqual((env['ATLAS_GLM_PC_BRANCH'], env['ATLAS_GLM_PC_BRANCH_MIN']), ('1', '512'), name)
            # a request that names no effort reasons at low, not the template's high
            self.assertEqual(json.loads(flag(argv, '--default-chat-template-kwargs')), {'reasoning_effort': 'low'}, name)

    def test_serves_loopback_8895_under_its_own_name_with_the_guard(self):
        argv, _ = launch()
        self.assertEqual(flag(argv, '--bind'), '127.0.0.1')
        self.assertEqual(flag(argv, '--port'), '8895')  # SparkQwen and SparkGLM use 8893 (and 8894)
        self.assertEqual(flag(argv, '--model-name'), 'inkling-2-mini-atlas')
        self.assertIn('--tool-guard=stream', argv)
        argv, _ = launch(SPARKINKLING_TOOL_GUARD='on')
        self.assertIn('--tool-guard=on', argv)
        argv, _ = launch(SPARKINKLING_TOOL_GUARD='off', SPARKINKLING_TOOL_GUARD_DENY_HOSTS='a.example,b.example')
        self.assertIn('--tool-guard=off', argv)
        self.assertIn('--tool-guard-deny-host=b.example', argv)
        for bad in ({'SPARKINKLING_TOOL_GUARD': 'maybe'}, {'SPARKINKLING_TOOL_GUARD_ALLOW_HOSTS': 'https://x'},
                    {'SPARKINKLING_TOOL_GUARD_MAX_BYTES': '0'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                launch(**bad)

    def test_modes(self):
        self.assertEqual(launch()[1]['SPARKINKLING_MODE'], 'spark')  # the default
        self.assertEqual(launch(SPARKINKLING_MODE='strict')[1]['SPARKINKLING_MODE'], 'strict')
        with self.assertRaises(ValueError):
            launch(SPARKINKLING_MODE='fast')

    def test_loopcd_is_opt_in(self):
        argv, env = launch()
        self.assertFalse([a for a in argv if a.startswith('--loopcd')])
        self.assertEqual(env['SPARKINKLING_LOOPCD'], 'off')
        for value in ('on', 'skip-thinking'):
            argv, env = launch(SPARKINKLING_LOOPCD=value)
            self.assertEqual(flag(argv, '--loopcd'), value)
            self.assertEqual(env['SPARKINKLING_LOOPCD'], value)
        for bad in ('yes', 'ON', ''):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                launch(SPARKINKLING_LOOPCD=bad)
        with self.assertRaises(ValueError):  # set with SPARKINKLING_LOOPCD, not the profile
            serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER},
                         {**profile(), 'server_argv': [*profile()['server_argv'], '--loopcd=on']})

    def test_dflash2_by_default(self):
        argv, env = launch()
        self.assertEqual(env['SPARKINKLING_DRAFTER'], 'dflash2')
        self.assertEqual(flag(argv, '--draft-model'), DRAFTER)
        self.assertEqual(env['ATLAS_DFLASH_CONF_WIDTH'], '1')
        self.assertEqual(serve.DRAFTERS, ('dflash2', 'none'))
        with self.assertRaises(ValueError):
            launch(SPARKINKLING_DRAFTER='dspark')  # removed in 0.5.0

    def test_strict_prefill_uses_bm128_independently_of_drafting(self):
        key = 'ATLAS_NO_INKLING2_MOE_BM256'
        for path in sorted((HERE / 'profiles').glob('*.json')):
            for drafter in serve.DRAFTERS:
                with self.subTest(profile=path.stem, drafter=drafter):
                    settings = json.loads(path.read_text())
                    base = {'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER,
                            'SPARKINKLING_DRAFTER': drafter}
                    _, strict = serve.launch({**base, 'SPARKINKLING_MODE': 'strict',
                                              key: '0'}, settings)
                    _, spark = serve.launch({**base, 'SPARKINKLING_MODE': 'spark',
                                             key: '1'}, settings)
                    self.assertEqual(strict[key], '1')
                    self.assertNotIn(key, spark)
                    self.assertNotIn('ATLAS_NO_INKLING2_SMALL_BF16', strict)

    def test_strict_drafts_for_up_to_two_requests(self):
        argv, env = launch(SPARKINKLING_MODE='strict')
        self.assertIn('--dflash', argv)
        self.assertEqual(flag(argv, '--draft-model'), DRAFTER)
        self.assertEqual(flag(argv, '--dflash-gamma'), '8')
        self.assertEqual(flag(argv, '--num-drafts'), '7')
        # Strict: seven drafts alone, three each up to 128 requests; verifies sized by the drafter's
        # confidence; drafts off per sequence below one accepted a block, not by the gate; D-Cut off
        self.assertEqual(env['ATLAS_DFLASH_BATCH_DEPTH'], '1:7,128:3,1000000:0')
        self.assertEqual(env['ATLAS_MTP_MAX_SEQS'], '8')
        self.assertEqual(env['ATLAS_DFLASH_ADAPTIVE'], '1')
        self.assertEqual(env['ATLAS_DFLASH_ADAPTIVE_MIN'], '1.0')
        self.assertEqual(env['ATLAS_DFLASH_CONF_WIDTH'], '1')
        self.assertEqual(env['ATLAS_MTP_GATE_FORCE'], '1')
        self.assertEqual(env['ATLAS_NO_MTP_DCUT'], '1')
        self.assertNotIn('ATLAS_DFLASH_NVFP4_TC', env)
        with self.assertRaises(ValueError):
            launch(DRAFTER_PATH='relative/dir')

    def test_spark_drafts_for_up_to_two_requests(self):
        _, env = launch()  # Spark is the default
        # Spark: seven drafts alone, three up to 4 (C1..C4 bit-exact), four up to 128
        self.assertEqual(env['ATLAS_DFLASH_BATCH_DEPTH'], '1:7,4:3,128:4,1000000:0')
        self.assertEqual(env['ATLAS_MTP_MAX_SEQS'], '8')
        self.assertEqual(env['ATLAS_DFLASH_ADAPTIVE'], '1')
        self.assertNotIn('ATLAS_DFLASH_ADAPTIVE_MIN', env)  # the engine's 2.0
        self.assertEqual(env['ATLAS_DFLASH_CONF_WIDTH'], '1')
        self.assertEqual(env['ATLAS_MTP_GATE_FORCE'], '1')
        self.assertEqual(env['ATLAS_NO_MTP_DCUT'], '1')
        self.assertEqual(env['ATLAS_DFLASH_NVFP4_TC'], '1')
        self.assertEqual(env['ATLAS_DFLASH_CTX_NVFP4'], '1')
        self.assertEqual(env['ATLAS_DFLASH_CONV_TWIN'], 'nvfp4')
        self.assertEqual(env['ATLAS_DFLASH_CTX_ASYNC_POS'], '1')
        self.assertEqual(env['ATLAS_DFLASH_ASYNC_UPLOADS'], '1')
        swarm = json.loads((HERE/'profiles'/'swarm.json').read_text())
        _, swarm_env = serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER}, swarm)
        self.assertEqual(swarm_env['ATLAS_MTP_MAX_SEQS'], '48')
        self.assertEqual(swarm_env['ATLAS_DFLASH_CTX_WINDOW'], '2048')
        self.assertEqual(swarm_env['ATLAS_KV_WINDOW_PINS'], '96')
        swarm128 = json.loads((HERE/'profiles'/'swarm128.json').read_text())
        _, swarm128_env = serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER}, swarm128)
        self.assertEqual(swarm128_env['ATLAS_MTP_MAX_SEQS'], '128')
        self.assertEqual(swarm128_env['ATLAS_DFLASH_CTX_WINDOW'], '2048')
        self.assertEqual(swarm128_env['ATLAS_KV_WINDOW_PINS'], '64')

    def test_prefix_caching_with_pinned_snapshots(self):
        for mode in ('strict', 'spark'):
            argv, env = launch(SPARKINKLING_MODE=mode)
            self.assertIn('--enable-prefix-caching', argv, mode)
            self.assertEqual(env['ATLAS_QWEN4EXP_AUX_PINNED'], '1', mode)

    def test_spark_projections_on_the_row_invariant_tensor_cores(self):
        # Spark's NVFP4 projections and head: one kernel for decode and verify rows, with or
        # without the drafter; Strict's are BF16 and keep the engine's kernels
        for drafter in ('dflash2', 'none'):
            _, env = launch(SPARKINKLING_DRAFTER=drafter)
            self.assertEqual(env['ATLAS_SKINNY_MMA'], '1', drafter)
            _, env = launch(SPARKINKLING_MODE='strict', SPARKINKLING_DRAFTER=drafter)
            self.assertNotIn('ATLAS_SKINNY_MMA', env, drafter)

    def test_no_drafter(self):
        argv, env = launch(SPARKINKLING_DRAFTER='none')
        self.assertEqual(env['SPARKINKLING_DRAFTER'], 'none')
        for spec_flag in serve.SPECULATION_FLAGS:
            self.assertIsNone(flag(argv, spec_flag), spec_flag)
        self.assertNotIn('ATLAS_DFLASH_BATCH_DEPTH', env)
        self.assertNotIn('ATLAS_DFLASH_ADAPTIVE', env)
        self.assertNotIn('ATLAS_DFLASH_ADAPTIVE_MIN', env)
        self.assertNotIn('ATLAS_DFLASH_CONF_WIDTH', env)
        self.assertNotIn('ATLAS_MTP_GATE_FORCE', env)
        with self.assertRaises(ValueError):
            launch(SPARKINKLING_DRAFTER='eagle')

    def test_profiles_serve_the_window_bounded_limits(self):
        # (requests, request limit, GPU memory share): every profile but swarm/swarm128 serves the
        # model's whole 1,048,576-token window; swarm profiles trade length for requests.
        shapes = {'default': ('8', '1048576', '0.80'), 'max': ('32', '1048576', '0.90'),
                  'saver': ('8', '1048576', '0.60'), 'swarm': ('48', '262144', '0.90'),
                  'swarm128': ('128', '131072', '0.90')}
        for name, (seqs, window, util) in shapes.items():
            p = json.loads((HERE/'profiles'/f'{name}.json').read_text())
            argv = serve.launch({'MODEL_PATH': CHECKPOINT, 'DRAFTER_PATH': DRAFTER}, p)[0]
            self.assertEqual(flag(argv, '--max-num-seqs'), seqs, name)
            self.assertEqual(flag(argv, '--max-seq-len'), window, name)
            self.assertEqual(flag(argv, '--gpu-memory-utilization'), util, name)
            self.assertNotIn('max_seq_len_with_disk_tier', p, name)

    def test_max_is_the_largest_share_and_saver_the_smallest(self):
        share = {p.stem: float(flag(json.loads(p.read_text())['server_argv'], '--gpu-memory-utilization'))
                 for p in (HERE/'profiles').glob('*.json')}
        top = max(share.values())
        self.assertEqual(share['max'], top)
        self.assertEqual(share['swarm'], top)
        self.assertEqual(share['swarm128'], top)
        self.assertEqual(min(share, key=share.get), 'saver')

    def test_ambient_engine_settings_do_not_reach_the_engine(self):
        # the disk tier was removed in 0.5.0: an ambient ATLAS_KV_NVME_* must not turn it back on
        env = launch(ATLAS_KV_NVME_DIR='/prefix-cache/strict/kv', ATLAS_KV_NVME_GB='48')[1]
        self.assertFalse([k for k in env if k.startswith('ATLAS_KV_NVME')])

    def test_a_profile_cannot_speculate_go_multi_rank_or_change_target(self):
        for extra in (['--dflash'], ['--draft-model=/m/mtp.safetensors'], ['--world-size=2'], ['--tp-size=2'],
                      ['--kernel-target=laguna-s-2.1'], ['--kv-cache-dtype=fp8']):
            bad = profile()
            bad['server_argv'] += extra
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                serve.launch({'MODEL_PATH': CHECKPOINT}, bad)

    def test_memory_share_override(self):
        argv, _ = launch(SPARKINKLING_GPU_MEMORY_UTILIZATION='0.55')
        self.assertEqual(flag(argv, '--gpu-memory-utilization'), '0.55')
        argv, _ = launch(SPARKINKLING_GPU_MEMORY_UTILIZATION='0.90')
        self.assertEqual(flag(argv, '--gpu-memory-utilization'), '0.90')
        for bad in ('0.49', '0.91', '0.95', '1', '0.8'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                launch(SPARKINKLING_GPU_MEMORY_UTILIZATION=bad)

    def test_ambient_engine_switches_cannot_change_the_profile(self):
        _, env = launch(ATLAS_INKLING2_DUMP='/tmp/x', ATLAS_LOG_LEVEL='debug')
        self.assertNotIn('ATLAS_INKLING2_DUMP', env)
        self.assertEqual(env['ATLAS_LOG_LEVEL'], 'debug')

    def test_model_path_and_name_are_checked(self):
        for bad in ({'MODEL_PATH': ''}, {'MODEL_PATH': 'models/x'}, {'MODEL_PATH': '/m\n--x'},
                    {'SERVED_MODEL_NAME': '-x'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                launch(**bad)


class ModelDir(unittest.TestCase):
    def make(self, files):
        d = Path(tempfile.mkdtemp())
        (d/'config.json').write_text('{}')
        (d/'model.safetensors.index.json').write_text(json.dumps({'weight_map': {
            f'w{i}': name for i, name in enumerate(files)}}))
        for name in files:
            (d/name).write_bytes(b'')
        return d

    def test_strict_is_the_checkpoint_as_shipped(self):
        serve.check_model_dir(self.make(['model-00001-of-00001.safetensors']), 'strict')
        with self.assertRaises(ValueError):
            serve.check_model_dir(self.make(['model-00001-of-00001.safetensors', serve.OVERLAY_FILE]), 'strict')

    def test_spark_needs_the_overlay_mapped_and_present(self):
        serve.check_model_dir(self.make(['model-00001-of-00001.safetensors', serve.OVERLAY_FILE]), 'spark')
        with self.assertRaises(ValueError):
            serve.check_model_dir(self.make(['model-00001-of-00001.safetensors']), 'spark')
        d = self.make(['model-00001-of-00001.safetensors', serve.OVERLAY_FILE])
        (d/serve.OVERLAY_FILE).unlink()
        with self.assertRaises(ValueError):
            serve.check_model_dir(d, 'spark')

    def test_an_incomplete_checkpoint_is_refused(self):
        d = self.make(['m.safetensors'])
        (d/'config.json').unlink()
        with self.assertRaises(ValueError):
            serve.check_model_dir(d, 'strict')


class StartScript(unittest.TestCase):
    """./start.sh up with docker, curl and python's smoke input stubbed."""

    def run_up(self, **extra):
        root = Path(tempfile.mkdtemp())
        shutil.copy(ROOT/'start.sh', root/'start.sh')
        shutil.copytree(HERE, root/'install', ignore=shutil.ignore_patterns('__pycache__'))
        bindir = root/'bin'
        bindir.mkdir()
        (bindir/'docker').write_text('#!/bin/sh\necho "docker $*" >> "' + str(root/'calls') + '"\n'
                                     'case "$1" in inspect) echo running;; esac\n')
        (bindir/'curl').write_text('#!/bin/sh\necho \'{"choices":[{"message":{"content":"391"},"finish_reason":"stop"}]}\'\n')
        for name in ('docker', 'curl'):
            (bindir/name).chmod(0o755)
        pin = json.loads((HERE/'checkpoint.json').read_text())
        models = root/'models'
        checkpoint = models/'thinkingmachines--Inkling-2-Mini'
        checkpoint.mkdir(parents=True)
        (checkpoint/'.sparkinkling-revision').write_text(pin['revision'] + '\n')
        env = dict(os.environ, PATH=f'{bindir}:{os.environ["PATH"]}', HOME=str(root/'home'),
                   MODEL_ROOT=str(models), IMAGE='test-image', **extra)
        result = subprocess.run(['bash', str(root/'start.sh')], env=env, capture_output=True, text=True)
        return result, (root/'calls').read_text() if (root/'calls').exists() else '', checkpoint.resolve()

    def test_strict_serves_the_checkpoint_read_only_with_a_memory_cap(self):
        result, calls, checkpoint = self.run_up(MODE='strict', DRAFTER='none')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('smoke: 17*23 = 391', result.stdout)
        run = next(line for line in calls.splitlines() if line.startswith('docker run '))
        self.assertIn(f'--mount type=bind,src={checkpoint},dst={checkpoint},readonly', run)
        self.assertIn(f'-e MODEL_PATH={checkpoint} ', run)
        for part in ('--name atlas-sparkinkling', '--memory 114g', '-e SPARKINKLING_MODE=strict',
                     '-e SPARKINKLING_DRAFTER=none', '-e SERVED_MODEL_NAME=inkling-2-mini-atlas',
                     '-e SPARKINKLING_TOOL_GUARD=stream', '-e HF_HUB_OFFLINE=1', 'test-image'):
            self.assertIn(part, run)
        self.assertNotIn('spark-nvfp4', run)
        self.assertNotIn('SPARKINKLING_GPU_MEMORY_UTILIZATION', run)

    def test_the_utilization_override_reaches_the_container(self):
        result, calls, _ = self.run_up(MODE='strict', GPU_MEMORY_UTILIZATION='0.60', DRAFTER='none')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('-e SPARKINKLING_GPU_MEMORY_UTILIZATION=0.60', calls)

    def test_loopcd_reaches_the_container(self):
        result, calls, _ = self.run_up(MODE='strict', DRAFTER='none')
        self.assertIn('-e SPARKINKLING_LOOPCD=off ', calls)
        result, calls, _ = self.run_up(MODE='strict', DRAFTER='none', LOOPCD='skip-thinking')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('-e SPARKINKLING_LOOPCD=skip-thinking ', calls)

    def test_start_mounts_the_assembled_drafter(self):
        start = (ROOT/'start.sh').read_text()
        self.assertIn('DRAFTER=${DRAFTER:-dflash2}', start)
        self.assertIn('drafter=$MODEL_ROOT/${DFLASH2_REPO/\\//--}', start)
        self.assertIn('python3 install/check_files.py install/checkpoint.json "$drafter" dflash2', start)
        self.assertNotIn('dspark', start)
        self.assertNotIn('/prefix-cache', start)
        self.assertIn('--mount "type=bind,src=$drafter,dst=$drafter,readonly"', start)
        self.assertIn('-e DRAFTER_PATH="$drafter"', start)

    def test_start_serves_the_assembled_overlay_in_spark_mode(self):
        start = (ROOT/'start.sh').read_text()
        self.assertIn('spark_model=$checkpoint+spark-nvfp4', start)
        self.assertIn('python3 install/spark_overlay.py install/checkpoint.json "$checkpoint" "$weights" "$spark_model"', start)
        self.assertIn('python3 install/check_files.py install/checkpoint.json "$weights" overlay', start)
        for path in ('$weights', '$spark_model'):
            self.assertIn(f'--mount "type=bind,src={path},dst={path},readonly"', start)


class Smoke(unittest.TestCase):
    def smoke(self, content, finish='stop'):
        body = json.dumps({'choices': [{'message': {'content': content}, 'finish_reason': finish}]})
        return subprocess.run(['python3', str(HERE/'smoke.py')], input=body, capture_output=True, text=True).returncode

    def test_the_answer_must_be_391_with_a_normal_stop(self):
        for good in ('391', ' 391\n', '**391**', '17*23 = 391.', 'The answer is 391.'):
            with self.subTest(good=good):
                self.assertEqual(self.smoke(good), 0)
        for bad in ('3910', '1391', '391.5', '3,391', '', 'x' * 300 + ' 391'):
            with self.subTest(bad=bad):
                self.assertNotEqual(self.smoke(bad), 0)
        self.assertNotEqual(self.smoke('391', 'length'), 0)


if __name__ == '__main__':
    unittest.main()
