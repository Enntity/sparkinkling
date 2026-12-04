# SPDX-License-Identifier: AGPL-3.0-only
"""Print the numbers quoted in RESULT.md straight from the run traces.

usage: stats.py [TRACE_DIR]   default: the recorded run under results/
"""
import json
import sys

RAW = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else "../../results/2026-12-03-swarm-demos/raw/"
p = json.load(open(RAW + "pelicans.json"))
a = json.load(open(RAW + "arcade.json"))
c = json.load(open(RAW + "cycles.json"))


def peak(agents, window=5.0):
    ev = sorted(e[0] for ag in agents for t in ag["turns"] for e in t["events"])
    best, j = 0, 0
    for i, t in enumerate(ev):
        while ev[j] < t - window:
            j += 1
        best = max(best, (i - j + 1) / window)
    return round(best)


print("pelicans", p["started_utc"], p["stats"], "peak5s", peak(p["agents"]))
print("arcade", a["started_utc"], a["stats"], "peak5s", peak(a["agents"]))
for x in a["agents"]:
    if len(x["turns"]) > 1 or not x["ok"]:
        print("  arcade agent", x["id"] + 1, x["label"], "ok" if x["ok"] else "FAILED", [ch["error"] for ch in x["checks"]])
print("cycles", c["started_utc"], c["stats"], "peak5s", peak(c["agents"]))
for g in c["generations"]:
    w = g["write_stats"]
    print(f"  gen {g['gen']}: write {w['wall_s']} s, {w['completion_tokens']} tok, {w['tok_per_s']} tok/s, prompt {w['prompt_tokens']} (cached {w['cached_prompt_tokens']}), "
          f"ttft median {w['ttft_median_s']} max {w['ttft_max_s']}; battle {len(g['battle']['ticks'])} ticks, median {g['median_survived']}, mean {g['mean_survived']}, "
          f"careless {g['careless']}, filled {g['filled_pct']}%, causes {g['causes']}, winner bot {g['winner'] + 1}")
tot = p["stats"]["completion_tokens"] + a["stats"]["completion_tokens"] + c["stats"]["completion_tokens"]
print("total completion tokens", tot, "requests", p["stats"]["requests"] + a["stats"]["requests"] + c["stats"]["requests"],
      "errors", p["stats"]["errors"] + a["stats"]["errors"] + c["stats"]["errors"])
