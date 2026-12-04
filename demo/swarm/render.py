# SPDX-License-Identifier: AGPL-3.0-only
"""Capture player.html frame by frame in headless Chromium and encode with ffmpeg.

usage: render.py OUT.mp4 [--only 1] [--query cut=duo] [--from F] [--to F] [--outro CLIP.mp4]
       render.py PREFIX --still f1,f2,...      render.py OUT.json --timeline
The page is offline (every non-file request is aborted).
"""
import asyncio
import json
import pathlib
import subprocess
import sys

from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]


def opt(name, default=None):
    if name in args:
        return args[args.index(name) + 1]
    return default


async def main():
    out = args[0]
    only = opt("--only")
    query = "&".join(q for q in [f"only={only}" if only else "", opt("--query", "")] if q)
    url = (HERE / "player.html").as_uri() + (f"?{query}" if query else "")
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=["--force-color-profile=srgb"])
        ctx = await browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)

        async def route(r):
            await (r.continue_() if r.request.url.startswith("file:") else r.abort())

        await ctx.route("**/*", route)
        page = await ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(url)
        total = await page.evaluate("window.TOTAL_FRAMES")
        if "--timeline" in args:
            pathlib.Path(out).write_text(json.dumps(await page.evaluate("window.TIMELINE")))
            print("timeline", out, "frames", total, "errors", errors[:3])
            await browser.close()
            return
        f0 = int(opt("--from", 0))
        f1 = min(total, int(opt("--to", total)))
        if "--still" in args:
            i = args.index("--still")
            frames = [int(x) for x in args[i + 1].split(",")]
            last = -1
            for fr in frames:
                # frames must be played in order: sketches and cursors are stateful
                step = max(1, (fr - last) // 400)
                for f in range(last + 1, fr + 1, step):
                    await page.evaluate(f"window.renderFrame({f})")
                await page.evaluate(f"window.renderFrame({fr})")
                await page.screenshot(path=f"{out}-{fr:05d}.png")
                last = fr
            print("total frames", total, "errors", errors[:3])
            await browser.close()
            return
        outro = opt("--outro")
        body = "[0:v]scale=in_range=full:out_range=tv,format=yuv420p"
        graph = f"{body}[a];[1:v]fps=30,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]" if outro else f"{body}[v]"
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", *(["-i", outro] if outro else []),
             "-filter_complex", graph, "-map", "[v]", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-movflags", "+faststart", out],
            stdin=subprocess.PIPE,
        )
        for f in range(f0, f1):
            await page.evaluate(f"window.renderFrame({f})")
            ff.stdin.write(await page.screenshot(type="jpeg", quality=96))
            if f % 300 == 0:
                print(f"frame {f}/{f1}", flush=True)
        ff.stdin.close()
        ff.wait()
        print("done", out, "frames", f1 - f0, "errors", errors[:3])
        await browser.close()


asyncio.run(main())
