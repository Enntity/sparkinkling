#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Synchronized 1 -> 64 coding-agent swarm bursts on a shared Python codebase.
100% real SSE streams, server-reported completion_tokens, temperature=0, reasoning_effort=low.
Compatible with render_doubling.py schema."""
import glob, http.client, json, os, sys, threading, time

MAXN, BASE_CHARS, MAXTOK = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
LEVELS = [int(x) for x in sys.argv[4].split(',')]
OUT = sys.argv[5]

ROOT = '/usr/lib/python3.12'
REPO_FILES = [
    'asyncio/base_events.py',
    'asyncio/tasks.py',
    'asyncio/locks.py',
    'asyncio/queues.py',
    'asyncio/streams.py',
    'asyncio/timeouts.py',
]
pieces, total_chars = [], 0
for rel in REPO_FILES:
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        continue
    body = open(path, encoding='utf-8', errors='ignore').read()
    chunk = f'# ===== {rel} =====\n{body}\n'
    chunk = chunk[:max(0, BASE_CHARS - total_chars)]
    pieces.append(chunk)
    total_chars += len(chunk)
    if total_chars >= BASE_CHARS:
        break
REPO = ''.join(pieces)

MODULES = [
    ('rate_limiter', 'Implement an async token-bucket RateLimiter with burst control, wait/try_acquire, and pytest tests.'),
    ('circuit_breaker', 'Implement an async CircuitBreaker decorator with closed/open/half-open transitions, failure window, and pytest tests.'),
    ('task_pool', 'Implement a bounded structured-concurrency TaskPool with backpressure, cancellation, and pytest tests.'),
    ('lru_ttl_cache', 'Implement an async LRU+TTL cache with singleflight stampede deduplication and pytest tests.'),
    ('retry_policy', 'Implement an async RetryPolicy with exponential backoff, jitter, retryable exceptions, and pytest tests.'),
    ('conn_pool', 'Implement an async ConnectionPool with idle eviction, health check, max-wait timeout, and pytest tests.'),
    ('pubsub_bus', 'Implement a typed async PubSubBus with wildcard topic subscriptions, bounded queues, and pytest tests.'),
    ('bulkhead', 'Implement an async Bulkhead semaphore isolator with queue-depth caps, rejection metrics, and pytest tests.'),
    ('watchdog', 'Implement an async HeartbeatWatchdog that detects stalled coroutines and invokes recovery hooks, with pytest tests.'),
    ('batch_loader', 'Implement an async DataLoader-style BatchLoader that coalesces concurrent lookups within a micro-window, with pytest tests.'),
    ('priority_queue', 'Implement a fair async PriorityQueue with aging to prevent starvation and pytest tests.'),
    ('stream_mux', 'Implement an async StreamMux that multiplexes framed messages over a single StreamReader/StreamWriter, with pytest tests.'),
    ('deadline_ctx', 'Implement nested DeadlineContext propagation using contextvars and asyncio.timeout, with pytest tests.'),
    ('rw_lock', 'Implement a writer-preferring async RWLock with upgrade safety and pytest tests.'),
    ('barrier_group', 'Implement a reusable async BarrierGroup with timeout and broken-state recovery, with pytest tests.'),
    ('graceful_stop', 'Implement a GracefulShutdown coordinator with ordered drain phases and forced-cancel timeout, with pytest tests.'),
    ('debouncer', 'Implement async Debounce and Throttle decorators with leading/trailing edge control and pytest tests.'),
    ('event_store', 'Implement an in-memory async EventStore with optimistic concurrency versions and subscriber streams, with pytest tests.'),
    ('work_stealer', 'Implement a multi-worker async WorkQueue with per-worker deques and task stealing, with pytest tests.'),
    ('hedge_caller', 'Implement a HedgedRequest runner that fires backup calls after p95 delay and cancels losers, with pytest tests.'),
    ('window_counter', 'Implement a sliding-window async MetricsCounter with 1s buckets and percentile summary, with pytest tests.'),
    ('lease_mgr', 'Implement an async LeaseManager with TTL renewal, fencing tokens, and expiry callbacks, with pytest tests.'),
    ('dag_runner', 'Implement an async DAGExecutor that resolves dependencies with bounded parallelism and fail-fast cancel, with pytest tests.'),
    ('backpressure', 'Implement a credit-based async FlowChannel between producers and slow consumers with pytest tests.'),
    ('ring_buffer', 'Implement a lock-free-style async RingBuffer supporting drop-oldest and block-on-full modes, with pytest tests.'),
    ('shard_router', 'Implement a consistent-hash async ShardRouter with virtual nodes and live rebalancing, with pytest tests.'),
    ('saga_runner', 'Implement an async SagaOrchestrator with forward steps and reverse compensating transactions, with pytest tests.'),
    ('cron_sched', 'Implement a lightweight async CronScheduler supporting interval/fixed-delay jobs and overlap guard, with pytest tests.'),
    ('health_check', 'Implement an async HealthRegistry aggregating liveness/readiness probes with caching and timeouts, with pytest tests.'),
    ('trace_span', 'Implement a lightweight async SpanTracer using contextvars for parent-child timing trees and pytest tests.'),
    ('json_rpc', 'Implement a bidirectional async JSON-RPC 2.0 dispatcher with request correlation and pytest tests.'),
    ('sse_parser', 'Implement an incremental async SSEParser handling multiline data, event ids, and reconnect retry, with pytest tests.'),
]
assert len(MODULES) == 32

SYSTEM = (
    'You are a senior Python engineer working as part of a coding swarm on the asyncio repository below. '
    'Write clean, typed, self-contained production Python code followed by concise pytest unit tests.\n\n'
    + REPO
)

VARIANTS = [
    ('', ''),
    ('_v2', ' Include async context manager support and structured debug stats.'),
    ('_v3', ' Add lightweight instrumentation callbacks and clean shutdown draining.'),
    ('_v4', ' Support bounded timeouts, cancellation safety, and edge-case pytest fixtures.'),
]
def agent_spec(i):
    mod, desc = MODULES[i % len(MODULES)]
    suffix, extra = VARIANTS[(i // len(MODULES)) % len(VARIANTS)]
    name = f'{mod}{suffix}'
    return name, f'Ticket #{i + 101} (`{name}.py`): {desc}{extra}'

def call(messages, max_tokens):
    body = json.dumps({
        'model': 'inkling-2-mini-atlas',
        'messages': messages,
        'max_tokens': max_tokens,
        'temperature': 0,
        'reasoning_effort': 'low',
        'stream': True,
        'stream_options': {'include_usage': True},
    })
    c = http.client.HTTPConnection('127.0.0.1', 8895, timeout=3600)
    t0 = time.time()
    c.request('POST', '/v1/chat/completions', body, {'Content-Type': 'application/json'})
    r = c.getresponse()
    if r.status != 200:
        return {'err': f'{r.status} {r.read()[:200]!r}', 't0': t0, 'end': time.time()}
    events, usage, finish = [], None, None
    for raw in r:
        line = raw.decode().strip()
        if not line.startswith('data:') or line == 'data: [DONE]':
            continue
        d = json.loads(line[5:])
        now = time.time()
        if d.get('usage'):
            usage = d['usage']
        for ch in d.get('choices', []):
            dl = ch.get('delta') or {}
            finish = ch.get('finish_reason') or finish
            for kind, key in (('think', 'reasoning_content'), ('think', 'reasoning'), ('text', 'content')):
                if dl.get(key):
                    events.append([round(now, 4), kind, dl[key]])
    return {'err': None, 't0': t0, 'end': time.time(), 'events': events, 'usage': usage, 'finish': finish}

# Prime the shared repo prefix once so the swarm starts with a warm repo cache (realistic team workflow).
pt = time.time()
prime_r = call([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': 'Reply OK.'}], 16)
print(f'primed shared repo in {time.time() - pt:.1f}s err={prime_r["err"]}', flush=True)

bursts = []
for lvl_idx, n in enumerate(LEVELS):
    res = {}
    go = threading.Barrier(n + 1)
    def run(i):
        name, prompt = agent_spec(i)
        msgs = [
            {'role': 'system', 'content': SYSTEM},
            {'role': 'user', 'content': f'{prompt} (Sprint {lvl_idx + 1})'},
        ]
        go.wait()
        res[i] = (name, call(msgs, MAXTOK))
    ts = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    for t in ts:
        t.start()
    time.sleep(0.4)
    start = time.time()
    go.wait()
    for t in ts:
        t.join()
    reqs = []
    for i in range(n):
        name, r = res[i]
        u = r.get('usage') or {}
        reqs.append({
            'agent': i,
            'source': f'{name}.py',
            'turn': lvl_idx + 1,
            'err': r['err'],
            'sent': round(r['t0'] - start, 4),
            'ended': round(r['end'] - start, 4),
            'finish': r.get('finish'),
            'prompt_tokens': u.get('prompt_tokens'),
            'cached_tokens': (u.get('prompt_tokens_details') or {}).get('cached_tokens'),
            'completion_tokens': u.get('completion_tokens'),
            'events': [[round(t - start, 4), k, s] for t, k, s in r.get('events', [])],
        })
    ok = [x for x in reqs if not x['err']]
    total = sum(x['completion_tokens'] or 0 for x in ok)
    wall = max((x['ended'] for x in ok), default=0)
    fmax = max((x['events'][0][0] for x in ok if x['events']), default=0)
    emin = min((x['ended'] for x in ok), default=0)
    print(json.dumps({
        'n': n, 'ok': len(ok), 'errors': [x['err'] for x in reqs if x['err']][:2],
        'tokens': total, 'wall_s': round(wall, 1),
        'first_token_max_s': round(fmax, 1), 'end_min_s': round(emin, 1),
    }), flush=True)
    bursts.append({'n': n, 'requests': reqs})
    json.dump({'schema': 1, 'workload': 'asyncio-swarm', 'base_chars': BASE_CHARS, 'max_tokens': MAXTOK, 'bursts': bursts}, open(OUT, 'w'))
print('BURST-SWARM-DONE')
