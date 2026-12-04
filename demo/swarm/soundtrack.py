# SPDX-License-Identifier: AGPL-3.0-only
"""Soundtrack for the two-demo cut, synthesized from scratch and synced to the run.

usage: soundtrack.py timeline-duo.json OUT.wav [OUTRO.wav]

120 BPM, so one bar is 2 s and the cut's scene changes land on bar lines
(player.html ?cut=duo). The music is written here in code, in D minor. OUTRO.wav,
if given, is the sound of a closing card that follows the player's frames: the
music fades under its start and it is laid in after. Without one the music
fades out with the last frame. Two layers come from the run itself, read from
the player's timeline:
  - a bell note each time a pelican drawing finishes (a dull knock if it was cut off)
  - an arcade "coin" blip each time a canvas app passes its sandbox check
Both are snapped to the nearest 16th note (at most 63 ms) and panned by tile column.
"""
import json
import sys

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR, BPM = 48000, 120
BEAT = 60 / BPM
BAR, S16 = 4 * BEAT, BEAT / 4
tl = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
BODY = tl["frames"] / tl["fps"]  # the player's part; the outro card follows it
OUTRO = wavfile.read(sys.argv[3])[1].astype(float) / 32768 if len(sys.argv) > 3 else np.zeros((0, 2))
L = int(round(BODY * SR)) + len(OUTRO)
rng = np.random.default_rng(48)

scene = {s["name"]: s["start"] for s in tl["scenes"]}
banner = {e["kind"]: e["t"] for e in tl["events"] if e["kind"].endswith("banner")}
B_PEL, B_PELHOLD, B_ARC, B_ARCHOLD, B_END, B_TOTAL = 2, 18, 22, 34, 40, 43
for name, t, bar in [("pelicans", scene["pelicans"], B_PEL), ("pel_banner", banner["pel_banner"], B_PELHOLD), ("arcade", scene["arcade"], B_ARC),
                     ("arc_banner", banner["arc_banner"], B_ARCHOLD), ("end", scene["end"], B_END), ("total", BODY, B_TOTAL)]:
    assert abs(t - bar * BAR) < 1e-3, f"{name} at {t} s is not on bar {bar}"

CHORDS = {"Dm": (38, [62, 65, 69]), "Bb": (34, [58, 62, 65]), "F": (41, [57, 60, 65]), "C": (36, [55, 60, 64])}
HI = -7  # lead lines below were written in A minor; down a fifth puts them in D minor


def chord(bar):
    if bar < B_PEL:
        return "Dm"
    if bar >= B_END:
        return "F"
    if bar >= 38:
        return ["Bb", "C"][bar - 38]
    return ["Dm", "Bb", "F", "C"][(bar - B_PEL) % 4]


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def bus():
    return np.zeros((L, 2))


def put(b, t, sig, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= L or i < 0:
        return
    sig = sig[: L - i]
    b[i:i + len(sig), 0] += sig * gain * np.cos((pan + 1) * np.pi / 4)
    b[i:i + len(sig), 1] += sig * gain * np.sin((pan + 1) * np.pi / 4)


def saw(freq, n, phase=0.0):
    """Band-limited (polyBLEP) saw. freq may be a scalar or a per-sample array."""
    dt = np.broadcast_to(np.asarray(freq, dtype=float) / SR, (n,))
    ph = (phase + np.concatenate(([0.0], np.cumsum(dt)[:-1]))) % 1.0
    y = 2 * ph - 1
    m = ph < dt
    x = ph[m] / dt[m]
    y[m] -= x + x - x * x - 1
    m = ph > 1 - dt
    x = (ph[m] - 1) / dt[m]
    y[m] -= x * x + x + x + 1
    return y


def pulse(freq, n, duty=0.5):
    return 0.5 * (saw(freq, n) - saw(freq, n, duty))


def sine(freq, n, phase=0.0):
    return np.sin(2 * np.pi * (phase + np.cumsum(np.broadcast_to(np.asarray(freq, dtype=float), (n,))) / SR))


def adsr(dur, a=0.005, d=0.08, s=0.6, r=0.08):
    n, na, nd, nr = int((dur + r) * SR), max(1, int(a * SR)), max(1, int(d * SR)), max(1, int(r * SR))
    e = np.full(n, s)
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, s, nd)[: max(0, n - na)][: len(e[na:na + nd])]
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def decay(n, tau, attack=0.002):
    e = np.exp(-np.arange(n) / (tau * SR))
    na = max(1, int(attack * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def filt(x, kind, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, kind, fs=SR, output="sos"), x, axis=0)


def noise(n):
    return rng.standard_normal(n)


def echo(b, time, feedback, taps=6):
    out, d = b.copy(), int(time * SR)
    for k in range(1, taps + 1):
        src = b[:, ::-1] if k % 2 else b  # ping-pong
        if k * d < L:
            out[k * d:] += src[: L - k * d] * feedback ** k
    return out


# ---- drum and effect one-shots ----------------------------------------------
def make_kick():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(45 + 115 * np.exp(-t / 0.032)) / SR) * np.exp(-t / 0.15)
    click = filt(noise(n), "highpass", 3000) * np.exp(-t / 0.003) * 0.25
    return np.tanh(1.6 * (body + click))


def make_clap():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    e = sum(np.where(t >= o, np.exp(-(t - o) / 0.006), 0) for o in (0, 0.011, 0.023)) * 0.6 + np.where(t >= 0.03, np.exp(-(t - 0.03) / 0.07), 0)
    return filt(noise(n), "bandpass", [900, 5200]) * e


def make_hat(tau):
    n = int(tau * 7 * SR)
    return filt(noise(n), "highpass", 7500, 4) * decay(n, tau, 0.0005)


def make_snare():
    n = int(0.2 * SR)
    return filt(noise(n), "bandpass", [250, 7000]) * decay(n, 0.06) + 0.5 * sine(190, n) * decay(n, 0.04)


def make_crash():
    n = int(3.2 * SR)
    return filt(noise(n), "highpass", 3800, 2) * decay(n, 0.75, 0.001)


def make_boom():
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    return np.tanh(1.5 * np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-t / 0.12)) / SR) * decay(n, 0.6))


def make_riser(dur):
    """Noise through a band-pass whose centre sweeps up, getting louder: a build into a hit."""
    n = int(dur * SR)
    x = noise(n).tolist()
    out = [0.0] * n
    fc = 300 * (9000 / 300) ** (np.arange(n) / n)
    f = (2 * np.sin(np.pi * fc / SR)).tolist()
    low = band = 0.0
    q = 0.35
    for i in range(n):  # Chamberlin state-variable filter
        low += f[i] * band
        high = x[i] - low - q * band
        band += f[i] * high
        out[i] = band
    ramp = (np.arange(n) / n) ** 2
    tone = sine(180 * (1400 / 180) ** (np.arange(n) / n), n) * 0.12
    return (np.array(out) * 0.5 + tone) * ramp


KICK, CLAP, HAT_C, HAT_O, SNARE, CRASH, BOOM = make_kick(), make_clap(), make_hat(0.02), make_hat(0.11), make_snare(), make_crash(), make_boom()

drums, hats, bass, pad, arp_dark, arp_bright, lead, bells, coins, fx = (bus() for _ in range(10))
kick_times = []

# ---- drums --------------------------------------------------------------------
for bar in range(B_PEL, B_END):
    t0 = bar * BAR
    breakdown = bar in (18, 19)
    if not breakdown:
        for beat in range(4):
            kick_times.append(t0 + beat * BEAT)
    full = (10 <= bar < 18) or (20 <= bar < B_END)
    if full:
        for beat in (1, 3):
            put(drums, t0 + beat * BEAT, CLAP, 0.45)
    if (6 <= bar < 18) or (B_ARC <= bar < B_END):
        for k in range(16):
            if k % 4 == 2:
                opened = k == 14 and ((14 <= bar < 18) or bar >= 30)
                put(hats, t0 + k * S16, HAT_O if opened else HAT_C, 0.2 if opened else 0.24, 0.25)
            elif (10 <= bar < 18) or bar >= 26:
                put(hats, t0 + k * S16, HAT_C, 0.09 if k % 2 else 0.13, -0.25)
    if bar in (17, 21, 33, 39):  # snare roll into the next hit
        hits = [8, 10, 12, 13, 14, 14.5, 15, 15.5] if bar == 39 else [0, 2, 4, 6, 8, 9, 10, 11, 12, 12.5, 13, 13.5, 14, 14.5, 15, 15.5]
        for j, k in enumerate(hits):
            put(drums, t0 + k * S16, SNARE, 0.12 + 0.3 * (j + 1) / len(hits))
kick_times.append(B_END * BAR)
for t in kick_times:
    put(drums, t, KICK, 0.95)

for bar in (B_PEL, B_PELHOLD, B_ARC, B_ARCHOLD, B_END):  # the big hits, on the cuts and the banners
    put(fx, bar * BAR, BOOM, 0.7)
    put(fx, bar * BAR, CRASH, 0.3, -0.15)
for bar in (10, 14, 26, 30, 38):
    put(fx, bar * BAR, CRASH, 0.14, 0.2)
for bar, dur in ((B_PEL, 3.0), (B_PELHOLD, 2.0), (B_ARC, 2.0), (B_ARCHOLD, 2.0), (B_END, 2.0)):
    put(fx, bar * BAR - dur, make_riser(dur), 0.3)

# sidechain: bass and pad duck under each kick
duck = np.ones(L)
kern = 1 - 0.6 * np.exp(-np.arange(int(0.4 * SR)) / (0.11 * SR))
for t in kick_times:
    i = int(t * SR)
    seg = duck[i:i + len(kern)]
    np.minimum(seg, kern[: len(seg)], out=seg)

# ---- bass ---------------------------------------------------------------------
def bass_note(m, dur):
    n = int((dur + 0.05) * SR)
    f = mtof(m)
    return (0.7 * saw(f, n) + 0.9 * sine(f, n) + 0.25 * pulse(f * 2, n, 0.3)) * adsr(dur, 0.004, 0.09, 0.75, 0.05)[:n]


for bar in range(B_PEL, B_TOTAL):
    root, t0 = CHORDS[chord(bar)][0], bar * BAR
    if bar >= B_END:
        if bar == B_END:
            n = int(5.5 * SR)
            put(bass, t0, (0.7 * saw(mtof(root), n) + sine(mtof(root), n)) * decay(n, 1.6, 0.01), 0.5)
        continue
    if bar in (18, 19):
        put(bass, t0, bass_note(root, BAR - 0.1), 0.38)
        continue
    for k in range(8):
        up = bar >= B_ARC and k % 2 == 1
        put(bass, t0 + k * BEAT / 2, bass_note(root + (12 if up else 0), 0.17), 0.5)
bass = filt(bass, "lowpass", 900) * duck[:, None]

# ---- pad ----------------------------------------------------------------------
for bar in range(0, B_END + 1):
    _, triad = CHORDS[chord(bar)]
    dur = (B_TOTAL - B_END) * BAR + 1.6 if bar == B_END else BAR  # the last chord rings on under the outro's effects
    n = int((dur + 0.6) * SR)
    env = adsr(dur, 1.6 if bar == 0 else 0.25, 0.3, 0.85, 0.6)[:n]
    if bar == B_END:
        env = env * decay(n, 3.0, 0.01)
    for m in triad + [triad[0] + 12] + ([triad[1] + 12, triad[2] + 12] if bar >= B_ARCHOLD else []):
        for cents, pan in ((-8, -0.7), (0, 0.0), (8, 0.7)):
            put(pad, bar * BAR, saw(mtof(m + cents / 100), n, rng.random()) * env[:n], 0.11, pan)
pad = filt(pad, "lowpass", 2200) * (0.45 + 0.55 * duck[:, None])

# ---- arpeggio -----------------------------------------------------------------
ARP = [0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 2, 1, 0, 1, 2, 3]
for bar in range(B_PEL, B_END):
    _, triad = CHORDS[chord(bar)]
    tones = triad + [triad[0] + 12]
    octave = 12 if bar >= B_ARC and bar % 2 else 0
    for k in range(16):
        n = int(0.16 * SR)
        note = pulse(mtof(tones[ARP[k]] + octave), n, 0.25) * decay(n, 0.055)
        acc = 1.0 if k % 4 == 0 else 0.7
        put(arp_dark, bar * BAR + k * S16, note, 0.3 * acc, 0.35 if k % 2 else -0.35)
arp_bright = echo(filt(arp_dark, "lowpass", 6500), 0.375, 0.38)
arp_dark = filt(arp_dark, "lowpass", 1000)
# brightness automation: closed at the start, opens as the screen fills
bright = np.interp(np.arange(L) / SR / BAR, [0, 2, 6, 10, 16, 18, 20, 22, 44], [0.1, 0.1, 0.45, 0.8, 1.0, 0.55, 0.7, 1.0, 1.0])[:, None]
arp = arp_dark * (1 - bright) * 1.6 + arp_bright * bright
# closing figure on the end card: C major pentatonic falling away
for j, m in enumerate([96, 91, 88, 84, 81, 79, 76, 72, 79, 84, 88, 91]):
    n = int(0.5 * SR)
    put(arp, B_END * BAR + BEAT + j * BEAT / 2, pulse(mtof(m + HI), n, 0.25) * decay(n, 0.12), 0.22 * 0.9 ** j, 0.5 if j % 2 else -0.5)

# ---- lead ---------------------------------------------------------------------
def lead_note(m, dur):
    n = int((dur + 0.12) * SR)
    t = np.arange(n) / SR
    f = mtof(m) * 2 ** (0.12 / 12 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) / 0.2, 0, 1))
    return (0.6 * saw(f, n) + 0.5 * pulse(f, n, 0.5)) * adsr(dur, 0.012, 0.1, 0.72, 0.12)[:n]


def steps8(seq):
    """Eight 8th-note slots: a MIDI note starts one, '-' holds the previous, None rests."""
    out = []
    for k, s in enumerate(seq):
        if s == "-" and out:
            out[-1][2] += 0.5
        elif s is not None and s != "-":
            out.append([s, k * 0.5, 0.5])
    return out


MEL_A = {"Dm": [(76, 0, 2), (81, 2, 1), (79, 3, 1)], "Bb": [(81, 0, 1.5), (79, 1.5, 0.5), (77, 2, 1), (72, 3, 1)],
         "F": [(76, 0, 2), (79, 2, 1), (84, 3, 1)], "C": [(83, 0, 1.5), (81, 1.5, 0.5), (79, 2, 1), (74, 3, 1)]}
MEL_B = {"Dm": steps8([81, 84, 88, "-", 86, 84, 81, "-"]), "Bb": steps8([84, 81, 77, "-", 81, 84, 89, "-"]),
         "F": steps8([88, "-", 91, 88, 84, "-", 88, "-"]), "C": steps8([86, "-", 83, 86, 91, "-", 86, "-"])}
RUN = {38: [(77, 0, 1), (81, 1, 1), (84, 2, 1), (89, 3, 1)], 39: [(79, 0, 1), (83, 1, 1), (86, 2, 1), (91, 3, 1)]}
for bar in range(14, B_END):
    if 22 <= bar < 26:
        continue
    notes = RUN[bar] if bar in RUN else (MEL_A if bar < B_ARC else MEL_B)[chord(bar)]
    gain = 0.24
    for m, beat, dur in notes:
        put(lead, bar * BAR + beat * BEAT, lead_note(m + HI, dur * BEAT * 0.92), gain, 0.08)
for m, pan in ((84, -0.4), (88, 0.0), (91, 0.4)):  # final chord
    x = lead_note(m + HI, 3.0)
    put(lead, B_END * BAR, x * decay(len(x), 1.5, 0.01), 0.16, pan)
lead = echo(filt(lead, "lowpass", 5500), 0.25, 0.3, 4)

# ---- the run itself: bells for pelicans, coins for canvas apps -----------------
def tones_for(t):
    _, triad = CHORDS[chord(int(t / BAR))]
    return sorted(triad + [m + 12 for m in triad])


def bell(m):
    n = int(1.1 * SR)
    f = mtof(m)
    return (sine(f, n) + 0.45 * sine(2 * f, n) * decay(n, 0.12) + 0.2 * sine(3.01 * f, n) * decay(n, 0.06)) * decay(n, 0.28, 0.003)


def knock(m):
    n = int(0.12 * SR)
    return sine(mtof(m - 12), n) * decay(n, 0.03) + filt(noise(n), "bandpass", [400, 1600]) * decay(n, 0.012) * 0.6


def coin(m1, m2):
    n1, n2 = int(0.055 * SR), int(0.3 * SR)
    return np.concatenate([pulse(mtof(m1), n1, 0.5) * 0.9, pulse(mtof(m2), n2, 0.5) * decay(n2, 0.09, 0.0005)])


slots = {}
for e in tl["events"]:
    if e["kind"] in ("pel_done", "pel_cut", "arc_boot"):
        slots.setdefault((round(e["t"] / S16), e["kind"]), []).append(e["i"])
for (slot, kind), agents in sorted(slots.items()):
    t = slot * S16
    tones = tones_for(min(t, (B_END - 1) * BAR))
    for i in agents:
        pan, g = (i % 8 - 3.5) / 3.5 * 0.8, 1 / np.sqrt(len(agents))
        if kind == "pel_done":
            put(bells, t, bell(tones[(i * 5) % 6]), 0.3 * g, pan)
        elif kind == "pel_cut":
            put(bells, t, knock(tones[0]), 0.4 * g, pan)
        else:
            k = (i * 5) % 5
            put(coins, t, coin(tones[k], tones[k + 1]), 0.2 * g, pan)
coins = filt(coins, "lowpass", 7000)

# ---- mix ----------------------------------------------------------------------
GAIN = {"drums": 0.75, "hats": 2.6, "bass": 1.4, "pad": 0.9, "arp": 3.0, "lead": 1.9, "bells": 1.1, "coins": 1.9, "fx": 1.0}
stems = {"drums": drums, "hats": hats, "bass": bass, "pad": pad, "arp": arp, "lead": lead, "bells": bells, "coins": coins, "fx": fx}
stems = {k: v * GAIN[k] for k, v in stems.items()}
dry = sum(stems.values())
S = stems
send = S['pad'] * 0.35 + S['lead'] * 0.5 + S['bells'] * 0.8 + S['coins'] * 0.45 + S['arp'] * 0.25 + S['fx'] * 0.4 + S['hats'] * 0.1
n_ir = int(2.4 * SR)
ir = filt(filt(noise(n_ir * 2).reshape(n_ir, 2) * np.exp(-np.arange(n_ir) / (0.42 * SR))[:, None], "lowpass", 6500), "highpass", 300)
ir = np.vstack([np.zeros((int(0.02 * SR), 2)), ir / np.sqrt((ir ** 2).sum(axis=0))])
wet = np.stack([signal.fftconvolve(send[:, c], ir[:, c])[:L] for c in range(2)], axis=1)
mix = filt(dry + 0.55 * wet, "highpass", 28)
fade = np.ones(L)
n_out = int(2.6 * SR)
i_out = int(round(BODY * SR))
i_fade = i_out - (int(0.6 * SR) if len(OUTRO) else n_out)  # with a closing card: fade from just before it to 2 s into it; without: end with the last frame
seg = fade[i_fade:i_fade + n_out]
seg[:] = (np.linspace(1, 0, n_out) ** 2)[: len(seg)]
fade[i_fade + n_out:] = 0
fade[: int(0.01 * SR)] = np.linspace(0, 1, int(0.01 * SR))
mix *= fade[:, None]
mix /= np.percentile(np.abs(mix), 99.9) / 0.7
mix = np.tanh(1.15 * mix) / np.tanh(1.15)  # soft clip
mix *= 0.89 / np.abs(mix).max()
mix *= 10 ** (-4.2 / 20)  # about -16 LUFS; the closing card's effects go in at their own level
mix[i_out:] += OUTRO
assert np.isfinite(mix).all() and np.abs(mix).max() < 0.96
wavfile.write(OUT, SR, mix.astype(np.float32))

db = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)), 1)
print(json.dumps({"seconds": round(L / SR, 3), "peak": round(float(np.abs(mix).max()), 3), "rms_db": db(mix),
                  "stems_rms_db_bars_12_17": {k: db(v[int(12 * BAR * SR):int(18 * BAR * SR)]) for k, v in stems.items()},
                  "stems_rms_db_bars_28_33": {k: db(v[int(28 * BAR * SR):int(34 * BAR * SR)]) for k, v in stems.items()}, "wet_rms_db": db(0.55 * wet),
                  "bells": sum(len(a) for (s, k), a in slots.items() if k != "arc_boot"), "coins": sum(len(a) for (s, k), a in slots.items() if k == "arc_boot")}))
