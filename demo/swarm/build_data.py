# SPDX-License-Identifier: AGPL-3.0-only
"""Slim the three run traces into data.js for the video player.

usage: build_data.py [TRACE_DIR]   default: the recorded run under results/
"""
import json
import sys

RAW = (sys.argv[1].rstrip("/") + "/") if len(sys.argv) > 1 else "../../results/2026-12-03-swarm-demos/raw/"


def slim_turn(t, keep_reasoning):
    ev = [[e[0], e[1], e[2] if (e[1] == "c" or keep_reasoning) else ""] for e in t["events"]]
    u = t["usage"] or {}
    return {"t_start": t["t_start"], "t_end": t["t_end"], "finish": t["finish"], "tokens": u.get("completion_tokens", len(ev)), "events": ev}


def load(name):
    try:
        return json.load(open(RAW + name + ".json"))
    except FileNotFoundError:
        return None


out = {}
p = load("pelicans")
if p:
    out["pelicans"] = {"started_utc": p["started_utc"], "stats": p["stats"],
                       "agents": [{"id": a["id"], "label": a["label"], "turns": [slim_turn(t, True) for t in a["turns"]]} for a in p["agents"]]}
a = load("arcade")
if a:
    out["arcade"] = {"started_utc": a["started_utc"], "stats": a["stats"],
                     "agents": [{"id": x["id"], "label": x["label"], "ok": x["ok"], "code": x["code"], "checks": x["checks"],
                                 "turns": [slim_turn(t, False) for t in x["turns"]]} for x in a["agents"]]}
c = load("cycles")
if c:
    out["cycles"] = {"started_utc": c["started_utc"], "stats": c["stats"], "W": c["W"], "H": c["H"],
                     "agents": [{"id": x["id"], "label": x["label"], "turns": [slim_turn(t, False) for t in x["turns"]]} for x in c["agents"]],
                     "generations": c["generations"]}
with open("data.js", "w") as f:
    f.write("window.DATA=" + json.dumps(out, separators=(",", ":")) + ";")
print({k: len(json.dumps(v)) for k, v in out.items()}, file=sys.stderr)
