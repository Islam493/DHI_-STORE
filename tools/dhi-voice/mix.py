#!/usr/bin/env python3
"""DHI mix: voice + sound effects, no music. The effects duck under the voice so no word is ever covered.

    python3 tools/dhi-voice/mix.py mix.json out.wav
    python3 tools/dhi-voice/mix.py --sfx DIR        # writes the house sounds: dingdong, ring, shutter, whoosh

mix.json:
    {
      "voice": "voice.wav",     # already at -14 LUFS (norm.sh)
      "delay": 0.55,            # where the voice starts in the video (s)
      "total": 33.2,            # video length (s)
      "duck_db": 15,            # how far the effects go down while a word is spoken
      "sfx": [[0.40, "sfx/dingdong.wav", 0], [2.88, "sfx/ring.wav", 6]],   # [time s, file, gain dB]
      "bed": [[0, "pad_dark.wav", -6]],     # optional soft music bed, same format
      "bed_duck_db": 8                      # the bed ducks less than the effects (no pumping)
    }

Rules that worked (doorbell ads, Dec 2026): put the key effect in a pause of the voice (or 0.3-0.4 s before
the cut it belongs to: J-cut), duck everything else 15 dB, and check that the effects stay at least 12 dB under
the voice while a word is spoken (printed at the end). All the house sounds are synthesized here: no licence issue.
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

SR = 48000


def load_audio(path, sr=SR):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(p, np.float32).reshape(-1, 2).copy()


def write_wav(path, st, sr=SR):
    if st.ndim == 1:
        st = np.stack([st, st], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((st.clip(-1, 1) * 32767).astype(np.int16).tobytes())
    return path


def duck_gain(voice, sr=SR, depth_db=15.0, floor_db=-45.0, knee_db=15.0, attack=0.012, release=0.15, lookahead=0.03):
    """per-sample linear gain for the effects: down by depth_db while the voice speaks
    (fast attack + small look-ahead so the first syllable is never covered, quick release so the
    effects come back up in the pauses)."""
    hop = int(sr * 0.005)
    win = hop * 4
    n = len(voice) // hop
    pad = np.pad(voice.astype(np.float64), (win // 2, win // 2 + hop))
    sq = np.concatenate([[0.0], np.cumsum(pad ** 2)])
    idx = np.arange(n) * hop
    env = 10 * np.log10((sq[idx + win] - sq[idx]) / win + 1e-12)
    target = -depth_db * np.clip((env - floor_db) / knee_db, 0, 1)
    ahead = target.copy()
    for k in range(1, int(lookahead / 0.005) + 1):
        ahead[:-k] = np.minimum(ahead[:-k], target[k:])
    a_dn, a_up = math.exp(-0.005 / attack), math.exp(-0.005 / release)
    g = np.empty(n)
    cur = 0.0
    for k in range(n):
        a = a_dn if ahead[k] < cur else a_up
        cur = a * cur + (1 - a) * ahead[k]
        g[k] = cur
    return 10 ** (np.interp(np.arange(len(voice)), idx, g) / 20)


def mix(cfg, out, base_dir='.'):
    path = lambda p: p if os.path.isabs(p) else os.path.join(base_dir, p)
    n = int(round(cfg['total'] * SR))
    v = np.zeros((n, 2), np.float32)
    x = load_audio(path(cfg['voice']))
    d = int(round(cfg.get('delay', 0) * SR))
    m = max(0, min(len(x), n - d))
    v[d:d + m] = x[:m]
    bus = np.zeros((n, 2), np.float32)
    for t, f, gain in cfg.get('sfx', []):
        y = load_audio(path(f)) * 10 ** (gain / 20)
        i = int(round(t * SR))
        m = max(0, min(len(y), n - i))
        bus[i:i + m] += y[:m]
    depth = cfg.get('duck_db', 15)
    if depth:
        bus *= duck_gain(v.mean(axis=1), SR, depth)[:, None]
    # optional soft music bed (synth pads): ducks less than the effects so it does not pump
    bed = np.zeros((n, 2), np.float32)
    for t, f, gain in cfg.get('bed', []):
        y = load_audio(path(f)) * 10 ** (gain / 20)
        i = int(round(t * SR))
        m = max(0, min(len(y), n - i))
        bed[i:i + m] += y[:m]
    if cfg.get('bed') and cfg.get('bed_duck_db', 8):
        bed *= duck_gain(v.mean(axis=1), SR, cfg.get('bed_duck_db', 8))[:, None]
    mixed = v + bus + bed
    peak = float(np.abs(mixed).max())
    if peak > 0.97:  # never clip
        mixed *= 0.97 / peak
    write_wav(out, mixed)
    # check: effects vs voice while a word is spoken (20 ms frames)
    hop = SR // 50
    vm, bm = v.mean(1), bus.mean(1)
    worst = None
    for k in range(0, n - hop, hop):
        rv = 10 * np.log10(np.mean(vm[k:k + hop] ** 2) + 1e-12)
        rb = 10 * np.log10(np.mean(bm[k:k + hop] ** 2) + 1e-12)
        if rv > -22 and rb > -60 and (worst is None or rb - rv > worst[1]):
            worst = (k / SR, rb - rv)
    if worst:
        flag = 'ok' if worst[1] <= -12 else 'TOO LOUD: move it into a pause or lower its gain'
        print(f'effects under the voice: worst {worst[1]:+.1f} dB at {worst[0]:.2f}s ({flag})')
    return out


def make_sfx(d):
    """the house sounds (all synthesized)."""
    os.makedirs(d, exist_ok=True)
    # ding-dong: E5 then C5, soft bell partials
    t = np.arange(int(SR * 1.6)) / SR

    def tone(f0, st, dec):
        tt = t - st
        e = np.exp(-np.clip(tt, 0, None) * dec) * (tt >= 0)
        a = np.minimum(1, np.clip(tt, 0, None) / 0.004)
        return (np.sin(2 * np.pi * f0 * tt) + 0.35 * np.sin(2 * np.pi * 2 * f0 * tt) + 0.12 * np.sin(2 * np.pi * 3 * f0 * tt)) * e * a
    y = tone(659.25, 0.0, 3.2) + tone(523.25, 0.42, 2.6)
    write_wav(f'{d}/dingdong.wav', y / np.abs(y).max() * 0.32)
    # phone ring: soft marimba phrase x2
    t = np.arange(int(SR * 1.5)) / SR
    y = np.zeros_like(t)
    for st, fq in [(0.0, 1318.5), (0.14, 1760.0), (0.28, 1318.5), (0.75, 1318.5), (0.89, 1760.0), (1.03, 1318.5)]:
        tt = t - st
        m = tt >= 0
        e = np.exp(-tt[m] * 14)
        y[m] += e * (np.sin(2 * np.pi * fq * tt[m]) + 0.35 * np.sin(2 * np.pi * fq * 2 * tt[m]) + 0.12 * np.sin(2 * np.pi * fq * 3.01 * tt[m]))
    write_wav(f'{d}/ring.wav', y / np.abs(y).max() * 0.2)
    # camera shutter: two short clicks
    rng = np.random.default_rng(7)
    t = np.arange(int(SR * 0.2)) / SR
    y = np.zeros_like(t)
    for st, amp in [(0.0, 1.0), (0.055, 0.7)]:
        tt = t - st
        m = tt >= 0
        y[m] += amp * rng.standard_normal(m.sum()) * np.exp(-tt[m] * 160)
    y = np.convolve(y, np.ones(3) / 3, mode='same')
    write_wav(f'{d}/shutter.wav', y / np.abs(y).max() * 0.3)
    # whoosh (same as DHI Motion)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anoisesrc=d=0.32:c=pink:a=0.5', '-af',
                    'highpass=f=500,lowpass=f=5000,afade=t=in:d=0.12,afade=t=out:st=0.14:d=0.18,volume=0.45,'
                    'aformat=channel_layouts=stereo:sample_rates=48000', f'{d}/whoosh.wav'], check=True)
    print('\n'.join(f'{d}/{n}.wav' for n in ('dingdong', 'ring', 'shutter', 'whoosh')))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--sfx':
        make_sfx(sys.argv[2])
    elif len(sys.argv) == 3:
        cfg_path = sys.argv[1]
        print(mix(json.load(open(cfg_path, encoding='utf-8')), sys.argv[2], os.path.dirname(os.path.abspath(cfg_path))))
    else:
        sys.exit(__doc__)
