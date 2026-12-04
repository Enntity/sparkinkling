# SPDX-License-Identifier: AGPL-3.0-only
"""Demo 3: 48 agents each write a light-cycle bot from a different doctrine, all 48
bots fight in one arena, and after every round each agent is told how it died,
where it stands in the league and what the winner's code was, then rewrites its
bot. Five rounds, each agent keeping its whole conversation. Points for a round
are the number of bots outlasted."""
import asyncio
import statistics
import sys

from sandbox import Sandbox
from swarm import Run, save, strip_fences, summarize

N = int(sys.argv[1]) if len(sys.argv) > 1 else 48
GENS = int(sys.argv[2]) if len(sys.argv) > 2 else 5
OUT = sys.argv[3] if len(sys.argv) > 3 else "out/cycles.json"
W, H = 112, 63

RULES = """Light cycles: {n} bots ride on a {W}x{H} grid, all moving one cell per tick at the same time. Every cell a bot has visited becomes a wall forever, so reversing into your own trail kills you. Moving into a wall, the border, or a cell another bot moves into on the same tick kills you. You are ranked by how many ticks you survive; the last one alive wins.

Write your bot as one JavaScript function:

function move(s) {{ ... return 'U' or 'D' or 'L' or 'R'; }}

s.x, s.y: your position (0,0 is top-left; 'U' is y-1, 'D' is y+1, 'L' is x-1, 'R' is x+1). s.dir: the direction you are travelling. s.W, s.H: grid size. s.blocked(x, y): true if that cell is a wall, a trail, or outside the grid. s.heads: array of {{x, y}} for the other living bots. s.tick: tick number. You may keep state in top-level variables. No DOM, no network. move() must return within 100 ms or you are disqualified; an exception also kills you.

Your doctrine: {doctrine}. Play in that spirit, but survive.

Reply with only the JavaScript, no markdown fences, no commentary. Under 70 lines."""

DOCTRINES = [
    ("left-wall hugger", "keep a wall or trail on your left side and follow it"),
    ("right-wall hugger", "keep a wall or trail on your right side and follow it"),
    ("inward spiral", "ride a big spiral that winds inward"),
    ("outward spiral", "ride an expanding square spiral from where you start"),
    ("flood filler", "each tick flood-fill from every safe neighbour and take the one with the most reachable cells"),
    ("longest ray", "cast a ray in each direction and take the longest free run"),
    ("coward", "always move to maximise your distance from the nearest other head"),
    ("hunter", "steer toward the nearest other head to cut it off, but never into a blocked cell"),
    ("centre seeker", "head for the middle of the arena and hold it"),
    ("corner camper", "run to the nearest corner and then fill space compactly"),
    ("row mower", "mow back and forth in horizontal rows like a lawnmower"),
    ("column mower", "mow up and down in vertical columns like a lawnmower"),
    ("random walker", "pick at random among the safe moves every tick"),
    ("straight, turn left", "go straight and turn only when blocked, preferring left"),
    ("straight, turn right", "go straight and turn only when blocked, preferring right"),
    ("drunkard", "go straight but take a random safe turn about one tick in ten"),
    ("perimeter runner", "get to the border and circle the arena along it"),
    ("territory voter", "breadth-first search from all heads and take the move that leaves you the most cells you reach first"),
    ("two-step thinker", "never take a move that leaves you with no safe move two ticks later"),
    ("deep searcher", "search six moves ahead and take the branch that survives longest"),
    ("quadrant seeker", "steer toward the quarter of the arena with the fewest walls"),
    ("loner", "move away from the average position of all other heads"),
    ("crowd surfer", "move toward the average position of all other heads"),
    ("trail tracer", "ride right alongside other bots' trails, as close as you can"),
    ("stair stepper", "alternate between two directions to travel diagonally"),
    ("tight coiler", "roam while there is space, then coil tightly to use every cell"),
    ("land grabber", "draw a large rectangle to fence off territory, then fill it from inside"),
    ("room judge", "when a move would split the free space, count both rooms and enter the bigger one"),
    ("head dodger", "never enter a cell next to another bot's head if you have an alternative"),
    ("timid hugger", "follow walls but keep away from other heads"),
    ("wide corridors", "prefer moves that keep two free cells on both sides of you"),
    ("open-cell greedy", "take the move whose target cell has the most free neighbours"),
    ("tight packer", "take the move whose target cell has the fewest free neighbours, but at least one"),
    ("clockwise sweeper", "whenever you can, turn clockwise"),
    ("anticlockwise sweeper", "whenever you can, turn anticlockwise"),
    ("momentum", "keep your direction while five cells ahead are free, otherwise turn toward more space"),
    ("mimic", "copy the direction the nearest other bot is travelling, when it is safe"),
    ("escape artist", "sample the arena for the largest empty area and run to it"),
    ("border avoider", "stay at least three cells from the border while you can"),
    ("chaos monkey", "choose a random safe direction and hold it for three to nine ticks, then choose again"),
    ("duelist", "pick the nearest other bot and take the move that leaves you more reachable cells than it"),
    ("divider", "drive to the midline to cut the arena in half, then live in the bigger half"),
    ("sprinter", "for the first thirty ticks run far from everyone, then switch to flood-fill"),
    ("homebody", "fill the area around your start in a tight pattern and never roam"),
    ("scout", "take the longest free ray; break ties by distance from other heads"),
    ("cautious filler", "flood-fill for reachable space, minus a penalty for cells near other heads"),
    ("lazy", "only think when the cell ahead is blocked, then turn toward the side with more free cells in a 7x7 window"),
    ("paranoid", "assume every other head may move into any cell next to it and avoid all of those cells when you can"),
]


def describe(res, n):
    d = res["death"]
    if res["winner"]:
        return "You WON: you were the last bot alive."
    if d["cause"] == "exception":
        return f"Your code threw an exception at tick {d['tick']}: {d['detail']}"
    if d["cause"] == "timeout":
        return f"You were disqualified at tick {d['tick']}: {d['detail']}"
    what = {"border": "drove off the grid", "wall": "drove into a wall or trail", "head-on": "moved into the same cell as another bot"}[d["cause"]]
    free = d.get("free", 0)
    hint = (
        f"{free} of the 4 neighbouring cells were free when you chose that move, so this death was avoidable."
        if free
        else "No neighbouring cell was free: you had already boxed yourself in."
    )
    return f"At tick {d['tick']} you {what} at ({d['x']},{d['y']}) moving {d['dir']}. {hint}"


async def main():
    run = Run("cycles", concurrency=N)
    box = await Sandbox().start()
    doc = [DOCTRINES[i % len(DOCTRINES)] for i in range(N)]
    convo = [[{"role": "user", "content": RULES.format(n=N, W=W, H=H, doctrine=doc[i][1])}] for i in range(N)]
    agents = [{"id": i, "label": doc[i][0], "doctrine": doc[i][1], "turns": [], "codes": []} for i in range(N)]
    points = [0] * N
    generations = []

    for g in range(1, GENS + 1):
        t_write = run.now()

        async def write(i):
            t = await run.turn(convo[i], max_tokens=1600, thinking=192, temperature=1.0)
            agents[i]["turns"].append(t)
            code = strip_fences(t["content"])
            agents[i]["codes"].append(code)
            convo[i].append({"role": "assistant", "content": t["content"]})

        await asyncio.gather(*(write(i) for i in range(N)))
        t_battle = run.now()
        battle = await box.run_cycles([a["codes"][-1] for a in agents], seed=1000 + g, W=W, H=H)
        t_done = run.now()
        res = battle["results"]
        order = sorted(range(N), key=lambda i: (-res[i]["survived"], i))
        rank = {i: r + 1 for r, i in enumerate(order)}
        survived = [r["survived"] for r in res]
        median = statistics.median(survived)
        for i in range(N):
            points[i] += sum(1 for j in range(N) if res[j]["survived"] < res[i]["survived"])
        table = sorted(range(N), key=lambda i: (-points[i], i))
        place = {i: r + 1 for r, i in enumerate(table)}
        winner = order[0]
        causes = {}
        for r in res:
            c = "winner" if r["winner"] else r["death"]["cause"]
            causes[c] = causes.get(c, 0) + 1
        careless = sum(1 for r in res if not r["winner"] and (r["death"]["cause"] in ("exception", "timeout") or r["death"].get("free", 0) > 0))
        filled = round(100 * (sum(survived) + N) / (W * H), 1)
        turns_g = [a["turns"][-1] for a in agents]
        gen = {
            "gen": g, "t_write": t_write, "t_battle": t_battle, "t_done": t_done, "battle": battle,
            "rank": [rank[i] for i in range(N)], "median_survived": median, "max_survived": max(survived),
            "mean_survived": round(statistics.mean(survived), 1), "winner": winner, "causes": causes, "points": list(points), "table": table, "careless": careless, "filled_pct": filled,
            "write_stats": summarize(turns_g),
        }
        generations.append(gen)
        print(f"gen {g}: careless {careless} filled {filled}% median {median} mean {gen['mean_survived']} max {gen['max_survived']} ticks {len(battle['ticks'])} causes {causes} "
              f"write {gen['write_stats']['wall_s']}s {gen['write_stats']['tok_per_s']} tok/s cached {gen['write_stats']['cached_prompt_tokens']}/{gen['write_stats']['prompt_tokens']}", flush=True)
        if g == GENS:
            break
        win_code = agents[winner]["codes"][-1]
        for i in range(N):
            msg = (
                f"Round {g} result: you survived {res[i]['survived']} ticks and placed {rank[i]} of {N}. {describe(res[i], N)}\n"
                f"The field: median survival {median:g} ticks, best {max(survived)} ticks. League after round {g}: you are {place[i]} of {N} with {points[i]} points "
                f"(a point for every bot you outlast); the leader has {points[table[0]]}.\n"
            )
            if i != winner:
                msg += f"This round's winner ({agents[winner]['label']}) was:\n\n{win_code}\n\n"
            msg += "Write an improved bot for the next round. Same rules, only the code."
            convo[i].append({"role": "user", "content": msg})

    await run.close()
    await box.close()
    all_turns = [t for a in agents for t in a["turns"]]
    stats = summarize(all_turns)
    stats["median_by_gen"] = [g["median_survived"] for g in generations]
    stats["mean_by_gen"] = [g["mean_survived"] for g in generations]
    stats["max_by_gen"] = [g["max_survived"] for g in generations]
    stats["careless_by_gen"] = [g["careless"] for g in generations]
    stats["filled_by_gen"] = [g["filled_pct"] for g in generations]
    stats["distinct_codes_by_gen"] = [len({a["codes"][k] for a in agents}) for k in range(len(generations))]
    final = generations[-1]["table"]
    stats["league_top5"] = [[agents[i]["label"], generations[-1]["points"][i]] for i in final[:5]]
    save(OUT, {"demo": "cycles", "started_utc": run.started_utc, "n": N, "W": W, "H": H, "stats": stats, "agents": agents, "generations": generations})
    print(stats)


asyncio.run(main())
