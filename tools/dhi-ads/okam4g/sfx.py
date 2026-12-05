#!/usr/bin/env python3
"""Synthesized sound effects + soft pads for the O-KAM 4G ads (numpy only: no samples, no licence issue).

    python3 tools/dhi-ads/okam4g/sfx.py OUT_DIR      # writes every effect as OUT_DIR/<name>.wav (48 kHz stereo)

pad(kind, dur, path): 'dark' (A minor drone, the problem part) or 'warm' (C-G-Am-F, the solution part),
very soft, meant to sit ~16 dB under the voice (mix.py 'bed', ducked 8 dB more while a word is spoken).
"""
import os
import sys

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'dhi-voice'))
from mix import write_wav  # noqa: E402

rng = np.random.default_rng(11)


def tt(d):
    return np.arange(int(round(d * SR))) / SR


def filt(x, lo=None, hi=None, order=2):
    """zero-phase butterworth-shaped band filter in the FFT domain."""
    n = len(x)
    N = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, N)
    f = np.fft.rfftfreq(N, 1 / SR)
    Hm = np.ones_like(f)
    if hi:
        Hm /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        Hm /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * Hm, N)[:n]


def fade(x, a=0.005, r=0.01):
    x = x.copy()
    na, nr = int(a * SR), int(r * SR)
    sh = (slice(None), None) if x.ndim == 2 else (slice(None),)
    if na:
        x[:na] *= np.linspace(0, 1, na)[sh]
    if nr:
        x[-nr:] *= np.linspace(1, 0, nr)[sh]
    return x


def norm(x, peak):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def st(l, r=None):
    return np.stack([l, l if r is None else r], 1)


def noise(d):
    return rng.standard_normal(int(round(d * SR)))


def bell(f0, d, tau, partials=((1, 1.0), (2.76, 0.25), (5.4, 0.08))):
    t = tt(d)
    y = sum(a * np.sin(2 * np.pi * f0 * k * t) * np.exp(-t / (tau / k ** 0.5)) for k, a in partials)
    return fade(y, 0.002, 0.02)


def place(buf, y, at):
    i = int(round(at * SR))
    m = min(len(y), len(buf) - i)
    if m > 0:
        buf[i:i + m] += y[:m]


# ---------- effects ----------
def boom():
    t = tt(1.6)
    f = 38 + 52 * np.exp(-t / 0.18)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.45)
    thump = filt(noise(1.6), hi=160) * np.exp(-t / 0.25) * 0.6
    click = filt(noise(1.6), hi=2500) * np.exp(-t / 0.012) * 0.5
    return norm(fade(sub + thump + click, 0.001, 0.2), 0.55)


def riser():
    d = 1.0
    t = tt(d)
    env = (t / d) ** 2.2
    nz = filt(noise(d), lo=500, hi=7000) * env
    y = np.zeros_like(t)
    for f0 in (220, 330, 440):
        f = f0 * 2 ** (1.4 * t / d)
        y += np.sin(2 * np.pi * np.cumsum(f) / SR)
    y *= env * (0.75 + 0.25 * np.sin(2 * np.pi * (4 + 10 * t / d) * t))
    return norm(fade(0.6 * nz / np.abs(nz).max() + 0.4 * y / np.abs(y).max(), 0.01, 0.03), 0.32)


def shine():
    d = 1.3
    out = np.zeros(int(d * SR))
    for _ in range(9):
        place(out, bell(rng.uniform(2300, 5200), 0.9, 0.22) * rng.uniform(0.4, 1.0), rng.uniform(0.0, 0.45))
    t = tt(0.35)
    g = np.sin(2 * np.pi * np.cumsum(1800 * 2 ** (t / 0.35)) / SR) * np.sin(np.pi * t / 0.35) * 0.5
    place(out, g, 0.0)
    return norm(fade(out, 0.002, 0.2), 0.24)


def wind(d=12.0):
    t = tt(d)
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.13 * t + 1.0) * np.sin(2 * np.pi * 0.31 * t)
    l = filt(noise(d), lo=60, hi=480) * lfo
    r = filt(noise(d), lo=60, hi=480) * lfo
    m = max(np.abs(l).max(), np.abs(r).max())
    return fade(st(l, r) / m * 0.5, 1.0, 1.5)


def crickets(d=12.0):
    out_l, out_r = np.zeros(int(d * SR)), np.zeros(int(d * SR))
    for fq, out in ((4400, out_l), (4950, out_r)):
        at = rng.uniform(0, 0.5)
        while at < d - 0.3:
            for k in range(rng.integers(3, 5)):
                t = tt(0.018)
                place(out, np.sin(2 * np.pi * fq * t) * np.sin(np.pi * t / 0.018), at + k * 0.031)
            at += rng.uniform(0.45, 0.95)
    return fade(st(out_l, out_r) * 0.09, 1.0, 1.5)


def heartbeat(beats=3, period=0.85):
    out = np.zeros(int((beats * period + 0.6) * SR))

    def thump(f0, amp):
        t = tt(0.35)
        f = f0 * (1 + 0.6 * np.exp(-t / 0.02))
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
        y += filt(noise(0.35), hi=220) * np.exp(-t / 0.03) * 0.25
        return amp * fade(y, 0.002, 0.05)
    for b in range(beats):
        place(out, thump(58, 1.0), b * period)
        place(out, thump(50, 0.7), b * period + 0.22)
    return norm(out, 0.62)


def buzz():
    out = np.zeros(int(1.2 * SR))
    for at in (0.0, 0.6):
        t = tt(0.42)
        y = np.tanh(3 * np.sin(2 * np.pi * 165 * t)) * (0.85 + 0.15 * np.sin(2 * np.pi * 31 * t))
        place(out, fade(filt(y, hi=1400), 0.012, 0.03), at)
    return norm(out, 0.33)


def ping():
    out = np.zeros(int(0.9 * SR))
    place(out, bell(1318.5, 0.8, 0.22), 0.0)
    place(out, bell(1975.5, 0.7, 0.2) * 0.9, 0.11)
    return norm(out, 0.24)


def alert():
    out = np.zeros(int(0.6 * SR))
    for at in (0.0, 0.18):
        t = tt(0.11)
        y = np.sign(np.sin(2 * np.pi * 1050 * t)) * 0.6 + np.sin(2 * np.pi * 1050 * t)
        place(out, fade(filt(y, hi=4000), 0.004, 0.01), at)
    return norm(out, 0.2)


def siren(d=3.0):
    t = tt(d)
    phase = 0.5 + 0.5 * np.tanh(4 * np.sin(2 * np.pi * 2.6 * t))
    f = 700 + 260 * phase
    p = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(p) + 0.3 * np.sin(3 * p) + 0.15 * np.sin(5 * p)
    y = filt(y, hi=4000) * (0.9 + 0.1 * np.sin(2 * np.pi * 9 * t))
    return norm(fade(y, 0.05, 0.4), 0.26)


def clunk():
    t = tt(0.4)
    y = filt(noise(0.4), lo=2000) * np.exp(-t / 0.004) * 0.7
    y += np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.05)
    y += np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.04) * 0.15
    return norm(fade(y, 0.001, 0.05), 0.5)


def zap():
    d = 0.7
    t = tt(d)
    imp = np.zeros_like(t)
    idx = np.nonzero(rng.random(len(t)) < 450 / SR)[0]
    imp[idx] = rng.uniform(-1, 1, len(idx))
    crackle = filt(imp, lo=1500) * np.exp(-t / 0.22)
    hum = sum(np.sin(2 * np.pi * 120 * k * t) / k for k in range(1, 9)) * np.exp(-t / 0.15) * 0.25
    burst = filt(noise(d), lo=800, hi=9000) * np.exp(-t / 0.05) * 0.4
    return norm(fade(crackle / np.abs(crackle).max() + hum + burst, 0.001, 0.08), 0.45)


def powerdown():
    d = 1.1
    t = tt(d)
    f = 30 + 390 * np.exp(-t / 0.28)
    p = 2 * np.pi * np.cumsum(f) / SR
    y = (np.sin(p) + 0.4 * np.sin(2 * p) + 0.2 * np.sin(3 * p)) * np.exp(-t / 0.5)
    y += (np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t)) * np.exp(-t / 0.25) * 0.3
    return norm(fade(y, 0.002, 0.15), 0.34)


def rain(d=2.0):
    t = tt(d)
    l = filt(noise(d), lo=900, hi=9000)
    r = filt(noise(d), lo=900, hi=9000)
    drops = np.zeros_like(t)
    idx = np.nonzero(rng.random(len(t)) < 90 / SR)[0]
    drops[idx] = rng.uniform(0.5, 1, len(idx))
    drops = filt(drops, lo=2500, hi=7000)
    m = max(np.abs(l).max(), np.abs(r).max())
    y = st(l / m + drops / (np.abs(drops).max() + 1e-9) * 0.5, r / m + drops / (np.abs(drops).max() + 1e-9) * 0.5)
    env = np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.5)
    return y * env[:, None] * 0.24


def tap():
    t = tt(0.12)
    y = np.sin(2 * np.pi * 1600 * t) * np.exp(-t / 0.008) + filt(noise(0.12), lo=1500) * np.exp(-t / 0.003) * 0.4
    return norm(fade(y, 0.0005, 0.02), 0.3)


def crt():
    t = tt(0.7)
    y = np.sin(2 * np.pi * 80 * t) * np.exp(-t / 0.09)
    y += np.sin(2 * np.pi * 7800 * t) * np.exp(-t / 0.18) * 0.08
    y += filt(noise(0.7), lo=1200) * np.exp(-t / 0.04) * 0.3
    return norm(fade(y, 0.001, 0.1), 0.36)


def servo():
    d = 0.9
    t = tt(d)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 30 * t)
    y = np.sin(2 * np.pi * np.cumsum(520 * vib) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(1040 * vib) / SR)
    y += filt(noise(d), lo=2000, hi=4500) * 0.3
    env = np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.15)
    return norm(y * env, 0.14)


def step():
    t = tt(0.25)
    y = np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.04) + filt(noise(0.25), hi=900) * np.exp(-t / 0.03) * 0.8
    return norm(fade(y, 0.001, 0.05), 0.33)


def stamp():
    t = tt(0.5)
    f = 60 + 30 * np.exp(-t / 0.03)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.08)
    y += filt(noise(0.5), lo=800, hi=4000) * np.exp(-t / 0.03) * 0.7
    return norm(fade(y, 0.001, 0.08), 0.5)


def success():
    out = np.zeros(int(1.1 * SR))
    place(out, bell(1046.5, 1.0, 0.35), 0.0)
    place(out, bell(1318.5, 0.9, 0.35), 0.09)
    return norm(out, 0.24)


def light():
    t = tt(0.8)
    y = filt(noise(0.8), lo=1500) * np.exp(-t / 0.004) * 0.8
    y += np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.12)
    y += (np.sin(2 * np.pi * 100 * t) + 0.4 * np.sin(2 * np.pi * 200 * t)) * np.exp(-t / 0.3) * 0.25
    return norm(fade(y, 0.0005, 0.1), 0.42)


def tick():
    t = tt(0.05)
    return norm(fade(filt(noise(0.05), lo=3000, hi=6500) * np.exp(-t / 0.003), 0.0005, 0.005), 0.22)


def click():
    t = tt(0.09)
    f = 300 + 300 * np.exp(-t / 0.015)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.02)
    return norm(fade(y, 0.0005, 0.01), 0.25)


def nope():
    out = np.zeros(int(0.35 * SR))
    for at in (0.0, 0.14):
        t = tt(0.09)
        y = np.tanh(2.5 * np.sin(2 * np.pi * 180 * t))
        place(out, fade(filt(y, hi=2000), 0.004, 0.01), at)
    return norm(out, 0.2)


EFFECTS = dict(boom=boom, riser=riser, shine=shine, wind=wind, crickets=crickets, heartbeat=heartbeat, buzz=buzz,
               ping=ping, alert=alert, siren=siren, clunk=clunk, zap=zap, powerdown=powerdown, rain=rain, tap=tap,
               crt=crt, servo=servo, step=step, stamp=stamp, success=success, light=light, tick=tick, click=click,
               nope=nope)


def make_all(d):
    os.makedirs(d, exist_ok=True)
    for name, fn in EFFECTS.items():
        y = fn()
        write_wav(f'{d}/{name}.wav', y if y.ndim == 2 else st(y))
    return {n: f'{d}/{n}.wav' for n in EFFECTS}


# ---------- pads (soft synth bed) ----------
def _voice(f, t, detune=0.0025, nh=8, tilt=1.7):
    l = sum(np.sin(2 * np.pi * f * (1 - detune) * k * t + k) / k ** tilt for k in range(1, nh + 1))
    r = sum(np.sin(2 * np.pi * f * (1 + detune) * k * t + 2 * k) / k ** tilt for k in range(1, nh + 1))
    return l, r


def pad(kind, dur, path, fade_in=1.2, fade_out=1.5):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    L, R = np.zeros(n), np.zeros(n)
    if kind == 'dark':
        for f, a in ((55.0, 0.8), (110.0, 0.6), (130.81, 0.45), (164.81, 0.45), (329.63, 0.12)):
            l, r = _voice(f, t)
            L += a * l
            R += a * r
        lfo = 0.8 + 0.2 * np.sin(2 * np.pi * 0.15 * t)
        L, R = filt(L * lfo, hi=900), filt(R * lfo, hi=900)
    else:
        chords = [(130.81, 196.0, 261.63, 329.63), (98.0, 146.83, 246.94, 293.66),
                  (110.0, 164.81, 261.63, 329.63), (87.31, 130.81, 220.0, 349.23)]
        seg, xf = 3.2, 1.2
        k = 0
        while k * seg < dur:
            ch = chords[k % 4]
            s0 = k * seg
            env = np.clip((t - s0 + xf / 2) / xf, 0, 1) * np.clip((s0 + seg + xf / 2 - t) / xf, 0, 1)
            m = env > 0
            for j, f in enumerate(ch):
                l, r = _voice(f, t[m])
                a = (0.7, 0.55, 0.45, 0.32)[j]
                L[m] += a * env[m] * l
                R[m] += a * env[m] * r
            top = ch[-1] * 2
            L[m] += 0.05 * env[m] * np.sin(2 * np.pi * top * t[m]) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * t[m]))
            R[m] += 0.05 * env[m] * np.sin(2 * np.pi * top * 1.003 * t[m]) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * t[m] + 1))
            k += 1
        L, R = filt(L, hi=1600), filt(R, hi=1600)
    env = np.minimum(1, t / fade_in) * np.minimum(1, np.maximum(0, (dur - t) / fade_out))
    y = st(L * env, R * env)
    write_wav(path, norm(y, 0.22))
    return path


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print('\n'.join(make_all(sys.argv[1]).values()))
