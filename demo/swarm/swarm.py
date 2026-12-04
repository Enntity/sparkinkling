# SPDX-License-Identifier: AGPL-3.0-only
"""Shared swarm client: N streaming chat requests at once against one SparkInkling
server, with every delta timestamped so a run can be replayed exactly.

Trace times are seconds since the run's t0 (time.monotonic).
"""
import asyncio
import json
import os
import time
from datetime import datetime, timezone

import httpx

# SparkInkling's default port and model id; point SWARM_URL elsewhere to run from another machine.
URL = os.environ.get("SWARM_URL", "http://127.0.0.1:8895/v1/chat/completions")
MODEL = os.environ.get("SWARM_MODEL", "inkling-2-mini-atlas")


class Run:
    def __init__(self, name, concurrency=48):
        self.name = name
        self.t0 = time.monotonic()
        self.started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(600, connect=30),
            limits=httpx.Limits(max_connections=256, max_keepalive_connections=256),
        )
        self.sem = asyncio.Semaphore(concurrency)

    def now(self):
        return round(time.monotonic() - self.t0, 4)

    async def turn(self, messages, max_tokens=1500, thinking=96, temperature=1.0, **extra):
        """One streamed completion. Returns a turn record (events are [t, kind, text],
        kind 'r' reasoning or 'c' content)."""
        body = {
            "model": MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
            "stream_options": {"include_usage": True},
            "reasoning_effort": "low",
            "thinking_token_budget": thinking,
            **extra,
        }
        rec = {"t_queue": self.now(), "events": [], "usage": None, "finish": None, "error": None}
        async with self.sem:
            rec["t_start"] = self.now()
            try:
                async with self.client.stream("POST", URL, json=body) as r:
                    if r.status_code != 200:
                        rec["error"] = f"HTTP {r.status_code}: {(await r.aread())[:300]!r}"
                    else:
                        async for line in r.aiter_lines():
                            if not line.startswith("data: "):
                                continue
                            data = line[6:]
                            if data == "[DONE]":
                                break
                            j = json.loads(data)
                            if j.get("usage"):
                                rec["usage"] = j["usage"]
                            for c in j.get("choices", []):
                                d = c.get("delta", {})
                                if d.get("reasoning_content"):
                                    rec["events"].append([self.now(), "r", d["reasoning_content"]])
                                if d.get("content"):
                                    rec["events"].append([self.now(), "c", d["content"]])
                                if c.get("finish_reason"):
                                    rec["finish"] = c["finish_reason"]
            except Exception as e:  # noqa: BLE001 - a demo run records every failure
                rec["error"] = f"{type(e).__name__}: {e}"
        rec["t_end"] = self.now()
        rec["content"] = "".join(e[2] for e in rec["events"] if e[1] == "c")
        return rec

    async def close(self):
        await self.client.aclose()


def strip_fences(text):
    """Drop a markdown code fence if the model wrapped its answer in one."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    return t.strip()


def summarize(turns):
    toks = sum((t["usage"] or {}).get("completion_tokens", 0) for t in turns)
    ptoks = sum((t["usage"] or {}).get("prompt_tokens", 0) for t in turns)
    cached = sum(((t["usage"] or {}).get("prompt_tokens_details") or {}).get("cached_tokens", 0) for t in turns)
    t_a = min(t["t_start"] for t in turns)
    t_b = max(t["t_end"] for t in turns)
    firsts = [t["events"][0][0] - t["t_start"] for t in turns if t["events"]]
    return {
        "requests": len(turns),
        "errors": sum(1 for t in turns if t["error"]),
        "completion_tokens": toks,
        "prompt_tokens": ptoks,
        "cached_prompt_tokens": cached,
        "wall_s": round(t_b - t_a, 2),
        "tok_per_s": round(toks / max(t_b - t_a, 1e-6), 1),
        "ttft_max_s": round(max(firsts), 2) if firsts else None,
        "ttft_median_s": round(sorted(firsts)[len(firsts) // 2], 2) if firsts else None,
    }


def save(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, separators=(",", ":"))
