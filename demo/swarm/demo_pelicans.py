# SPDX-License-Identifier: AGPL-3.0-only
"""Demo 1: 48 agents each draw a pelican riding a bicycle as SVG, all at once."""
import asyncio
import sys

from swarm import Run, save, summarize

N = int(sys.argv[1]) if len(sys.argv) > 1 else 48
OUT = sys.argv[2] if len(sys.argv) > 2 else "out/pelicans.json"
PROMPT = (
    "Generate an SVG of a pelican riding a bicycle. Art direction: {style}. "
    "Use viewBox=\"0 0 400 300\", fill the whole frame, and use at most 45 shapes so it stays compact. "
    "Reply with only the SVG code, starting with <svg and ending with </svg>."
)
STYLES = [
    "neon synthwave night with a grid horizon", "8-bit pixel art made of small squares", "engineering blueprint, white lines on blue",
    "watercolor sunset on the beach", "Bauhaus poster with bold primary shapes", "Japanese woodblock print with a great wave",
    "pop-art comic panel with halftone dots", "minimal single-weight line art on cream", "stained-glass window with thick black leading",
    "arcade cabinet attract screen, magenta and cyan", "a child's crayon drawing", "art deco travel poster in gold and navy",
    "low-poly triangles", "film noir, black and white with one red accent", "vaporwave with pastel pink and teal",
    "chalk on a green chalkboard", "layered paper cut-outs with soft shadows", "old-school tattoo flash",
    "ancient Egyptian wall painting", "cubist portrait with overlapping planes", "Mondrian grid of red, yellow and blue",
    "riding across the Moon with Earth in the sky", "underwater among coral and bubbles", "desert highway with cactus and a huge sun",
    "snowstorm in the mountains with a scarf", "rainy city night with reflections and street lamps", "leading a cycling race with a yellow jersey",
    "isometric city block", "retro 1950s diner advertisement", "glowing circuit-board traces on black",
    "medieval illuminated manuscript", "tropical jungle with giant leaves", "Halloween night with pumpkins and a full moon",
    "candy land with lollipop trees", "steampunk with brass gears and goggles", "space, orbiting Saturn",
    "cherry blossom park in spring", "northern lights over a frozen lake", "sunflower field at noon",
    "street graffiti on a brick wall", "flat corporate vector illustration, but silly", "mid-century modern with atomic starbursts",
    "golden hour silhouette on a hill", "disco dance floor with a mirror ball", "storm at sea on a pier with lightning",
    "origami folded paper", "thermal camera false colors", "a national park postcard with pine trees",
]


async def main():
    run = Run("pelicans", concurrency=N)

    async def agent(i):
        style = STYLES[i % len(STYLES)]
        t = await run.turn([{"role": "user", "content": PROMPT.format(style=style)}], max_tokens=3000, thinking=96, temperature=1.0)
        return {"id": i, "label": style, "turns": [t]}

    agents = await asyncio.gather(*(agent(i) for i in range(N)))
    await run.close()
    turns = [a["turns"][0] for a in agents]
    stats = summarize(turns)
    done = sum(1 for t in turns if "</svg>" in t["content"])
    stats["complete_svgs"] = done
    save(OUT, {"demo": "pelicans", "started_utc": run.started_utc, "n": N, "prompt": PROMPT, "stats": stats, "agents": agents})
    print(stats)


asyncio.run(main())
