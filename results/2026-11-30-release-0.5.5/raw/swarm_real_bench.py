#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Fast 0.5.4 iteration microbenchmark + realistic staggered multi-agent coding swarm.

Modes:
  quick   (~30-45s): 8K & 32K cold prefill, C1 code decode, C4 & C8 concurrent short code,
                     and staggered 4x15.5K coding (effort=low, 1s stagger, 400 out).
  swarm   (~45-60s): Realistic staggered 16-agent multi-turn coding swarm (4 teams x 4 agents,
                     ~12K Turn 1 -> ~14K Turn 2 with prefix-cache resume, 1.5s wave stagger,
                     384 out/turn, effort=low, measuring TTFT, max decode stall gap, wall, tok/s).
  both    : runs quick then swarm.
"""
import argparse
import concurrent.futures
import json
import statistics
import sys
import time
import urllib.request
import uuid

URL = "http://127.0.0.1:8895/v1/chat/completions"
MODEL = "inkling-2-mini-atlas"


def stream_req(messages, max_tokens=256, effort="low", timeout=300):
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "reasoning_effort": effort,
        "stream": True,
        "stream_options": {"include_usage": True},
    }).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    first_any = None
    first_vis = None
    prev_t = None
    max_gap = 0.0
    usage = {}
    deltas = 0
    content_parts = []
    reason_parts = []
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            if not raw.startswith(b"data: "):
                continue
            payload = raw[6:].strip()
            if payload == b"[DONE]":
                break
            chunk = json.loads(payload)
            if chunk.get("usage"):
                usage = chunk["usage"]
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
            ct = delta.get("content") or ""
            if rc or ct:
                now = time.perf_counter()
                if first_any is None:
                    first_any = now - t0
                else:
                    gap = now - prev_t
                    if gap > max_gap:
                        max_gap = gap
                prev_t = now
                deltas += 1
                if rc:
                    reason_parts.append(rc)
                if ct:
                    if first_vis is None:
                        first_vis = now - t0
                    content_parts.append(ct)
    t_end = time.perf_counter()
    wall = t_end - t0
    ptok = usage.get("prompt_tokens", 0)
    ctok = usage.get("completion_tokens", deltas)
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
    acc = (usage.get("completion_tokens_details") or {}).get("accepted_prediction_tokens", 0)
    dec_s = max(1e-3, wall - (first_any or 0.0))
    return {
        "wall": wall,
        "ttft": first_any or wall,
        "ttft_vis": first_vis,
        "max_gap": max_gap,
        "ptok": ptok,
        "ctok": ctok,
        "cached": cached,
        "acc": acc,
        "dec_tps": ctok / dec_s if ctok else 0.0,
        "content": "".join(content_parts),
        "t0": t0,
        "t_end": t_end,
    }


def make_code_doc(target_tokens, salt):
    # Measured ~66 Inkling tokens per line of this realistic handler template
    n_lines = max(1, int(target_tokens / 66))
    lines = [f"# File bundle {salt}\n"]
    for i in range(n_lines):
        lines.append(
            f"def handle_event_{i:04d}(ctx, payload, retry={i % 5}): "
            f"return ctx.dispatch(key='evt_{salt}_{i:04d}', val=(payload.get('n', {i}) * 31 + retry) & 0xFFFF)\n"
        )
    return "".join(lines)


def run_quick(salt):
    out = {}
    # Warmup
    stream_req([{"role": "user", "content": "Say ok"}], max_tokens=8)

    # 1. Cold prefill 8K and 32K
    for depth in (8192, 32768):
        doc = make_code_doc(depth, f"{salt}_pf{depth}")
        r = stream_req([{"role": "user", "content": doc + "\nReply with the single word OK."}], max_tokens=1)
        pf_tps = r["ptok"] / r["ttft"]
        out[f"pf_{depth//1024}k"] = {"ptok": r["ptok"], "cached": r["cached"], "ttft_s": round(r["ttft"], 3), "tok_s": round(pf_tps, 1)}
        print(f"[quick] cold prefill {depth//1024:2d}K: ptok={r['ptok']} cached={r['cached']} ttft={r['ttft']:.3f}s -> {pf_tps:,.1f} tok/s", flush=True)

    # 2. C1 code decode (2 runs median)
    c1_prompts = [
        "Implement a complete Python asyncio bounded task scheduler with priority queues, cancellation propagation, rate limiting, and pytest unit tests.",
        "Implement a complete Rust-style B+Tree in Python with split, merge, range scan, iterator support, and thorough unit tests.",
    ]
    c1_rates = []
    for idx, pr in enumerate(c1_prompts):
        r = stream_req([{"role": "user", "content": f"Run {salt}_{idx}. {pr}"}], max_tokens=512)
        c1_rates.append(r["dec_tps"])
    out["c1_code_tps"] = round(statistics.mean(c1_rates), 1)
    print(f"[quick] C1 code decode: {[round(x,1) for x in c1_rates]} mean={out['c1_code_tps']} tok/s", flush=True)

    # 3. C4 and C8 concurrent short code (256 out, unique prompts)
    for c in (4, 8):
        prompts = [
            [{"role": "user", "content": f"Task {salt}_c{c}_{i}: Write a clean Python class implementing data structure #{i} (ring buffer / trie / bloom filter / LRU / skip list / heap / union-find / segment tree)[{i%8}] with docstrings and tests."}]
            for i in range(c)
        ]
        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=c) as ex:
            res = list(ex.map(lambda m: stream_req(m, max_tokens=256), prompts))
        wall = time.perf_counter() - t0
        tot = sum(r["ctok"] for r in res)
        med_ttft = statistics.median(r["ttft"] for r in res)
        agg = tot / wall
        out[f"c{c}_short"] = {"agg_tps": round(agg, 1), "wall_s": round(wall, 2), "med_ttft_s": round(med_ttft, 3), "toks": tot}
        print(f"[quick] C{c} short code (256 out): agg={agg:.1f} tok/s wall={wall:.2f}s med_ttft={med_ttft:.3f}s toks={tot}", flush=True)

    # 4. Staggered 4 x 15.5K cold prompts arriving 1.0s apart, 400 out, effort=low
    stagger_prompts = [
        [{"role": "user", "content": make_code_doc(15300, f"{salt}_stag_{i}") + f"\nSummarize the architecture of bundle {i} and write a Python validator class with 3 tests."}]
        for i in range(4)
    ]
    def launch_stagger(i):
        if i > 0:
            time.sleep(i * 1.0)
        return stream_req(stagger_prompts[i], max_tokens=400, effort="low")

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(launch_stagger, i) for i in range(4)]
        sres = [f.result() for f in futs]
    wall = time.perf_counter() - t0
    tot_c = sum(r["ctok"] for r in sres)
    tot_p = sum(r["ptok"] for r in sres)
    max_gap = max(r["max_gap"] for r in sres)
    ttfts = [round(r["ttft"], 2) for r in sres]
    vis_ok = sum(1 for r in sres if r["ttft_vis"] is not None)
    out["staggered_c4_15k"] = {
        "wall_s": round(wall, 2),
        "ttfts_s": ttfts,
        "max_stall_gap_s": round(max_gap, 3),
        "ptoks": tot_p,
        "ctoks": tot_c,
        "vis_ok": f"{vis_ok}/4",
        "dec_tps_each": [round(r["dec_tps"], 1) for r in sres],
    }
    print(
        f"[quick] Staggered C4 (4x15.5K cold, 1s stagger, 400 out): wall={wall:.2f}s "
        f"ttfts={ttfts} max_gap={max_gap:.2f}s vis={vis_ok}/4 dec_each={out['staggered_c4_15k']['dec_tps_each']}",
        flush=True,
    )
    return out


def run_swarm16(salt):
    """Realistic 16-agent staggered multi-turn coding swarm:
    4 teams x 4 agents = 16 agents.
    - Shared base repo (~6K tokens) + per-team module (~4K tokens) + per-agent task (~2K tokens) = ~12K Turn 1.
    - Arrives in 4 staggered waves of 4 agents spaced 1.5s apart.
    - Turn 2 appends a 1.5K test failure + follow-up edit prompt (reusing ~12K prefix cache) for each agent!
    """
    base_repo = make_code_doc(6000, f"{salt}_repo_base")
    team_mods = [make_code_doc(4000, f"{salt}_team_{t}") for t in range(4)]
    agent_tasks = [make_code_doc(2000, f"{salt}_agent_{a}") for a in range(16)]

    # Prime the shared base repo once (like an active team repo)
    stream_req([{"role": "user", "content": base_repo + "\nSay OK."}], max_tokens=4)

    def run_agent(a):
        team = a // 4
        wave = a % 4
        time.sleep(wave * 1.5)
        m1 = [
            {"role": "system", "content": "You are a senior systems engineer reviewing and refactoring a codebase."},
            {"role": "user", "content": base_repo + "\n" + team_mods[team] + "\n" + agent_tasks[a] + f"\nAgent {a}: Refactor handler group {a} to be async-safe and add error handling."},
        ]
        r1 = stream_req(m1, max_tokens=384, effort="low")
        # Turn 2: multi-turn follow-up reusing prefix cache
        followup = make_code_doc(1200, f"{salt}_t2_{a}") + f"\nCI failed on edge case {a}. Patch your code and add a regression test."
        m2 = m1 + [
            {"role": "assistant", "content": r1["content"][:1200] or "Implemented async handler refactor."},
            {"role": "user", "content": followup},
        ]
        r2 = stream_req(m2, max_tokens=384, effort="low")
        return r1, r2

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        pairs = list(ex.map(run_agent, range(16)))
    wall = time.perf_counter() - t0
    r1s = [p[0] for p in pairs]
    r2s = [p[1] for p in pairs]
    all_r = r1s + r2s
    tot_c = sum(r["ctok"] for r in all_r)
    tot_p = sum(r["ptok"] for r in all_r)
    tot_cached = sum(r["cached"] for r in all_r)
    res = {
        "wall_s": round(wall, 2),
        "total_out_tokens": tot_c,
        "wall_to_wall_tok_s": round(tot_c / wall, 1),
        "total_prompt_tokens": tot_p,
        "total_cached_tokens": tot_cached,
        "cache_hit_pct": round(100.0 * tot_cached / max(1, tot_p), 1),
        "t1_med_ttft_s": round(statistics.median(r["ttft"] for r in r1s), 2),
        "t1_max_ttft_s": round(max(r["ttft"] for r in r1s), 2),
        "t2_med_ttft_s": round(statistics.median(r["ttft"] for r in r2s), 2),
        "t2_max_ttft_s": round(max(r["ttft"] for r in r2s), 2),
        "max_stall_gap_s": round(max(r["max_gap"] for r in all_r), 2),
        "med_dec_tps": round(statistics.median(r["dec_tps"] for r in all_r), 1),
    }
    print(f"[swarm16] {json.dumps(res)}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["quick", "swarm", "both"], default="quick", nargs="?")
    ap.add_argument("--salt", default=uuid.uuid4().hex[:8])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    data = {"salt": args.salt, "mode": args.mode}
    if args.mode in ("quick", "both"):
        data["quick"] = run_quick(args.salt)
    if args.mode in ("swarm", "both"):
        data["swarm16"] = run_swarm16(args.salt)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(data, f, indent=2)
    print("SUMMARY_JSON:", json.dumps(data))


if __name__ == "__main__":
    main()
