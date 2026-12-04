# SPDX-License-Identifier: AGPL-3.0-only
"""Runs model-written JavaScript inside an offline headless Chromium.

The browser context serves one blank page from a fake origin and aborts every
other request, so the code under test has no network and no files. Each sketch
check runs in its own page; each light-cycle bot runs in its own Web Worker,
which is terminated when it throws or takes too long.
"""
import asyncio

from playwright.async_api import async_playwright

ORIGIN = "http://sandbox.invalid/"
BLANK = "<!doctype html><html><body style='margin:0;background:#000'></body></html>"

CHECK_SKETCH_JS = r"""
async (code) => {
  const W = 480, H = 300;
  const c = document.createElement('canvas'); c.width = W; c.height = H; document.body.appendChild(c);
  const ctx = c.getContext('2d', { willReadFrequently: true });
  let frame;
  try { frame = new Function(code + '\n;return (typeof frame === "function") ? frame : null;')(); }
  catch (e) { return { ok: false, error: 'load: ' + e.name + ': ' + e.message }; }
  if (!frame) return { ok: false, error: 'no function named frame was defined' };
  const snap = () => ctx.getImageData(0, 0, W, H).data;
  let a = null;
  const t0 = performance.now();
  for (let i = 0; i < 120; i++) {
    try { frame(ctx, W, H, i / 30, 1 / 30); }
    catch (e) { return { ok: false, error: 'frame ' + i + ': ' + e.name + ': ' + e.message }; }
    if (i === 40) a = snap();
    if (performance.now() - t0 > 4000) return { ok: false, error: 'too slow: ' + (i + 1) + ' frames took over 4 seconds' };
  }
  const b = snap();
  let lit = 0, moved = 0; const n = W * H;
  for (let p = 0; p < n * 4; p += 16) {
    if (b[p] + b[p + 1] + b[p + 2] > 40) lit++;
    if (Math.abs(a[p] - b[p]) + Math.abs(a[p + 1] - b[p + 1]) + Math.abs(a[p + 2] - b[p + 2]) > 24) moved++;
  }
  const samples = n / 4;
  if (lit / samples < 0.004) return { ok: false, error: 'nothing visible: the canvas is almost entirely black after 4 seconds' };
  if (moved / samples < 0.001) return { ok: false, error: 'nothing moves: the picture is the same at 1.3 s and at 4 s' };
  return { ok: true, error: null, lit: lit / samples, moved: moved / samples, ms: performance.now() - t0 };
}
"""

CYCLES_JS = r"""
async ({ codes, W, H, seed, maxTicks, moveMs }) => {
  let s = seed >>> 0;
  const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const N = codes.length, D = { U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0] }, DN = ['U', 'D', 'L', 'R'];
  const workerSrc = (code) => `
    let move = null, loadError = null;
    try { move = (function(){ ${code}\n; return (typeof move === 'function') ? move : null; })(); if (!move) loadError = 'no function named move was defined'; }
    catch (e) { loadError = 'load: ' + e.name + ': ' + e.message; }
    onmessage = (ev) => {
      const m = ev.data;
      if (loadError) { postMessage({ id: m.id, error: loadError }); return; }
      const g = m.grid, W = m.W, H = m.H;
      const st = { x: m.x, y: m.y, dir: m.dir, W, H, tick: m.tick, heads: m.heads,
        blocked: (x, y) => !(Number.isInteger(x) && Number.isInteger(y)) || x < 0 || y < 0 || x >= W || y >= H || g[y * W + x] === 1 };
      try { postMessage({ id: m.id, move: move(st) }); }
      catch (e) { postMessage({ id: m.id, error: e.name + ': ' + e.message }); }
    };`;
  // start slots: an 8 x 6 lattice, bots shuffled over it
  const slots = [];
  for (let r = 0; r < 6; r++) for (let c = 0; c < 8; c++) slots.push([Math.round((c + 0.5) * W / 8), Math.round((r + 0.5) * H / 6)]);
  for (let i = slots.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [slots[i], slots[j]] = [slots[j], slots[i]]; }
  const grid = new Uint8Array(W * H);
  const bots = codes.map((code, i) => {
    const [x, y] = slots[i % slots.length];
    grid[y * W + x] = 1;
    const url = URL.createObjectURL(new Blob([workerSrc(code)], { type: 'text/javascript' }));
    return { i, x, y, dir: DN[Math.floor(rnd() * 4)], alive: true, death: null, w: new Worker(url), pending: null, slowest: 0 };
  });
  const starts = bots.map(b => ({ x: b.x, y: b.y, dir: b.dir }));
  for (const b of bots) b.w.onmessage = (ev) => { if (b.pending && ev.data.id === b.pending.id) { b.pending.resolve(ev.data); b.pending = null; } };
  const ask = (b, msg, limit) => new Promise((resolve) => {
    const t0 = performance.now();
    const timer = setTimeout(() => { b.pending = null; resolve({ timeout: true }); }, limit);
    b.pending = { id: msg.id, resolve: (d) => { clearTimeout(timer); b.slowest = Math.max(b.slowest, performance.now() - t0); resolve(d); } };
    b.w.postMessage(msg);
  });
  const freeNeighbors = (x, y) => DN.filter(d => { const nx = x + D[d][0], ny = y + D[d][1]; return nx >= 0 && ny >= 0 && nx < W && ny < H && grid[ny * W + nx] === 0; }).length;
  const ticks = [];
  let tick = 0, lap = 0;
  while (tick < maxTicks) {
    const alive = bots.filter(b => b.alive);
    if (alive.length === 0) break;
    if (alive.length === 1 && ++lap > 60) break;
    const heads = alive.map(b => ({ x: b.x, y: b.y }));
    const snapshot = grid.slice();
    const replies = await Promise.all(alive.map(b => ask(b, { id: tick, x: b.x, y: b.y, dir: b.dir, W, H, tick, grid: snapshot, heads: heads.filter(h => !(h.x === b.x && h.y === b.y)) }, tick === 0 ? 1500 : moveMs)));
    const row = new Array(N).fill('.');
    const targets = new Map();
    alive.forEach((b, k) => {
      const r = replies[k];
      b.free = freeNeighbors(b.x, b.y);
      if (r.timeout) { b.alive = false; b.death = { tick, cause: 'timeout', detail: 'move() did not return within ' + (tick === 0 ? 1500 : moveMs) + ' ms' }; b.w.terminate(); row[b.i] = 'x'; return; }
      if (r.error) { b.alive = false; b.death = { tick, cause: 'exception', detail: r.error }; b.w.terminate(); row[b.i] = 'x'; return; }
      const d = (typeof r.move === 'string' && D[r.move]) ? r.move : b.dir;
      b.next = { d, x: b.x + D[d][0], y: b.y + D[d][1] };
      const key = b.next.x + ',' + b.next.y;
      targets.set(key, (targets.get(key) || 0) + 1);
    });
    for (const b of alive) {
      if (!b.alive) continue;
      const { d, x, y } = b.next;
      const out = x < 0 || y < 0 || x >= W || y >= H;
      const wall = !out && grid[y * W + x] === 1;
      const clash = targets.get(x + ',' + y) > 1;
      if (out || wall || clash) {
        b.alive = false;
        b.death = { tick, cause: out ? 'border' : wall ? 'wall' : 'head-on', x, y, dir: d, free: b.free };
        b.w.terminate(); row[b.i] = d.toLowerCase();
      } else { b.dir = d; row[b.i] = d; }
    }
    for (const b of alive) {
      const { x, y } = b.next || {};
      if (b.next && b.death && b.death.cause === 'head-on') grid[y * W + x] = 1;
      if (b.alive) { b.x = b.next.x; b.y = b.next.y; grid[b.y * W + b.x] = 1; }
      b.next = null;
    }
    ticks.push(row.join(''));
    tick++;
  }
  for (const b of bots) { if (b.alive) b.w.terminate(); }
  return { W, H, seed, starts, ticks, results: bots.map(b => ({ i: b.i, survived: b.death ? b.death.tick : tick, winner: !b.death, death: b.death, slowestMs: Math.round(b.slowest * 10) / 10 })) };
}
"""


class Sandbox:
    async def start(self):
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(headless=True)
        self.ctx = await self.browser.new_context(viewport={"width": 640, "height": 400})

        async def route(r):
            if r.request.url == ORIGIN:
                await r.fulfill(status=200, content_type="text/html", body=BLANK)
            elif r.request.url.startswith("blob:"):
                await r.continue_()
            else:
                await r.abort()

        await self.ctx.route("**/*", route)
        self.sem = asyncio.Semaphore(6)
        return self

    async def _eval(self, js, arg, timeout):
        async with self.sem:
            page = await self.ctx.new_page()
            try:
                await page.goto(ORIGIN)
                return await asyncio.wait_for(page.evaluate(js, arg), timeout)
            finally:
                await page.close()

    async def check_sketch(self, code):
        try:
            return await self._eval(CHECK_SKETCH_JS, code, 12)
        except asyncio.TimeoutError:
            return {"ok": False, "error": "hang: the code did not finish 120 frames within 12 seconds (infinite loop?)"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"crash: {type(e).__name__}: {str(e)[:200]}"}

    async def run_cycles(self, codes, seed, W=96, H=54, max_ticks=3000, move_ms=120):
        return await self._eval(CYCLES_JS, {"codes": codes, "W": W, "H": H, "seed": seed, "maxTicks": max_ticks, "moveMs": move_ms}, 600)

    async def close(self):
        await self.browser.close()
        await self.pw.stop()
