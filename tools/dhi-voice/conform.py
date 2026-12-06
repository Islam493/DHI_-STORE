#!/usr/bin/env python3
"""conform.py — re-voice a finished ad without touching the edit.

A new take of the same script (same voice, same text) is laid on the timeline of the old voice file,
phrase by phrase: the pauses of the old file cut it into phrases, Whisper finds the same words in the
new take, and each new phrase is time-stretched with rubberband to the length of the old phrase and put
where the old one started. Scenes, captions and effects built for the old voice stay in sync, so the
video only needs AUDIO_ONLY=1 (new mix + DHI Motion).

usage (run with the Whisper venv):
  python conform.py OLD.wav NEW.mp3 OUT.wav [--models DIR] [--model large-v3-turbo] [--report r.json]
then normalise:  norm.sh OUT.wav OUT_norm.wav   (and listen: stretch > ±12 % is printed as a warning)
"""
import argparse
import bisect
import json
import re
import subprocess
import sys
import tempfile

import numpy as np

SR = 48000
HOP = 0.01
MAX_STRETCH, MIN_STRETCH = 1.10, 0.90  # beyond this a phrase borrows from the pauses instead


def load(path, sr=SR):
    pcm = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy()


def save(path, y, sr=SR):
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-',
                    '-c:a', 'pcm_s16le', path], input=np.asarray(y, np.float32).tobytes(), check=True)


_AR = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ة': 'ه', 'ى': 'ي', 'ؤ': 'و', 'ئ': 'ي', 'ـ': None})


def norm(w):
    w = re.sub(r'[ً-ْٰ]', '', w).translate(_AR)
    return re.sub(r'[^\w]', '', w).lower()


def words(model, y):
    """Whisper words [(token, start, end)] of a 48 kHz signal."""
    y16 = y[::3].copy()  # 48 kHz -> 16 kHz (speech band is well below 8 kHz; TTS has no energy there to alias)
    segs, _ = model.transcribe(y16, language='ar', word_timestamps=True, vad_filter=False, beam_size=5)
    out = []
    for s in segs:
        for w in s.words or []:
            t = norm(w.word)
            if t:
                out.append((t, float(w.start), float(w.end)))
    return out


def envelope(y):
    n = int(HOP * SR)
    m = len(y) // n
    r = np.sqrt(np.mean(y[:m * n].reshape(m, n) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(r)


def regions(E, thr, min_gap=0.14, min_len=0.06):
    """sound regions [(s, e)] in seconds: envelope above thr, gaps shorter than min_gap merged."""
    on = E > thr
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            out.append([i * HOP, j * HOP])
            i = j
        else:
            i += 1
    merged = []
    for s, e in out:
        if merged and s - merged[-1][1] < min_gap:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [r for r in merged if r[1] - r[0] >= min_len]


def anchors(ref_w, new_w):
    """matched word starts (ref_t, new_t), strictly increasing in both."""
    import difflib
    sm = difflib.SequenceMatcher(None, [w[0] for w in ref_w], [w[0] for w in new_w], autojunk=False)
    pts = []
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            pts.append((ref_w[a + k][1], new_w[b + k][1]))
    clean = []
    for r, n in pts:
        if not clean or (r > clean[-1][0] and n > clean[-1][1]):
            clean.append((r, n))
    return clean, sm.ratio()


def mapper(pts, ref_len, new_len):
    """piecewise-linear ref time -> new time through the anchors (ends pinned to 0 and the lengths)."""
    xs = [0.0] + [p[0] for p in pts] + [ref_len]
    ys = [0.0] + [p[1] for p in pts] + [new_len]
    return lambda t: float(np.interp(t, xs, ys))


def snap(E, t, thr, direction, limit):
    """move a cut point to the edge of the sound: direction -1 = onset (look left), +1 = offset (look right)."""
    i = int(round(t / HOP))
    i = max(0, min(len(E) - 1, i))
    lim = int(round(limit / HOP))
    if direction < 0:
        if E[i] > thr:  # inside the sound: walk back to where it starts
            while i > lim and E[i - 1] > thr:
                i -= 1
        else:  # in silence: walk forward to the onset (but not past the limit window)
            k = i
            while k < len(E) - 1 and E[k] <= thr and k - i < 30:
                k += 1
            i = k if E[k] > thr else i
        return max(i, lim) * HOP
    else:
        if E[i] > thr:
            while i < lim and i + 1 < len(E) and E[i + 1] > thr:
                i += 1
            i += 1
        else:
            k = i
            while k > 0 and E[k - 1] <= thr and i - k < 30:
                k -= 1
            i = k if E[max(k - 1, 0)] > thr else i
        return min(i, lim) * HOP


def stretch(seg, target_n):
    """rubberband (ffmpeg) to exactly target_n samples."""
    if target_n <= 0:
        return np.zeros(0, np.float32)
    tempo = len(seg) / target_n
    if abs(tempo - 1) < 0.004:
        out = seg
    else:
        with tempfile.NamedTemporaryFile(suffix='.wav') as a, tempfile.NamedTemporaryFile(suffix='.wav') as b:
            pad = np.zeros(int(0.05 * SR), np.float32)  # rubberband eats a little at the edges
            save(a.name, np.concatenate([pad, seg, pad]))
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', a.name, '-af',
                            f'rubberband=tempo={tempo:.6f}:pitchq=quality:transients=mixed', b.name], check=True)
            out = load(b.name)
            p = int(round(len(pad) / tempo))
            out = out[p:p + target_n]
    if len(out) < target_n:
        out = np.concatenate([out, np.zeros(target_n - len(out), np.float32)])
    return out[:target_n].astype(np.float32)


def fade(seg, fin=0.006, fout=0.015):
    seg = seg.copy()
    a, b = min(len(seg), int(fin * SR)), min(len(seg), int(fout * SR))
    if a:
        seg[:a] *= np.linspace(0, 1, a, dtype=np.float32)
    if b:
        seg[-b:] *= np.linspace(1, 0, b, dtype=np.float32)
    return seg


def conform(old, new, model, warn=0.12):
    E_old, E_new = envelope(old), envelope(new)
    thr_old, thr_new = E_old.max() - 38, E_new.max() - 38
    ref_w, new_w = words(model, old), words(model, new)
    pts, ratio = anchors(ref_w, new_w)
    if ratio < 0.6 or len(pts) < 5:
        sys.exit(f'the takes do not say the same thing (match {ratio:.2f}, {len(pts)} anchors) — check the text')
    f = mapper(pts, len(old) / SR, len(new) / SR)
    phrases = regions(E_old, thr_old)
    out = np.zeros(len(old), np.float32)
    report = []
    for k, (rs, re_) in enumerate(phrases):
        lo = phrases[k - 1][1] if k else 0.0
        hi = phrases[k + 1][0] if k + 1 < len(phrases) else len(old) / SR
        # the same stretch of speech in the new take, cut at its own silences
        n_lo = f((lo + rs) / 2) if k else 0.0
        n_hi = f((re_ + hi) / 2) if k + 1 < len(phrases) else len(new) / SR
        ns = snap(E_new, f(rs), thr_new, -1, n_lo)
        ne = snap(E_new, f(re_), thr_new, +1, n_hi)
        if ne - ns < 0.05:
            report.append({'phrase': k, 'ref': [rs, re_], 'skipped': True})
            continue
        seg = new[int(ns * SR):int(ne * SR)]
        ref_n = int(round((re_ - rs) * SR))
        target, start = ref_n, int(round(rs * SR))
        r = len(seg) / max(ref_n, 1)
        if r > MAX_STRETCH:
            # the new phrase is slower: let it run into the pauses around it (mostly the one after, so the
            # phrase still starts on its cut) before squeezing it harder than MAX_STRETCH
            want = len(seg) / MAX_STRETCH - ref_n
            after = (hi - re_) * 0.6 * SR if k + 1 < len(phrases) else max(0, len(out) - start - ref_n)
            before = (rs - lo) * 0.4 * SR if k else 0
            use_a = min(want, after)
            use_b = min(want - use_a, before)
            target = int(ref_n + use_a + use_b)
            start -= int(use_b)
            target = max(target, int(len(seg) / 1.25))  # never squeeze more than x1.25
        elif r < MIN_STRETCH:  # faster take: slow it a little, the rest becomes pause
            target = int(len(seg) / MIN_STRETCH)
        piece = fade(stretch(seg, target))
        start = max(0, start)
        end = min(len(out), start + len(piece))
        out[start:end] += piece[:end - start]
        applied = len(seg) / max(target, 1)
        report.append({'phrase': k, 'ref': [round(rs, 3), round(re_, 3)], 'new': [round(ns, 3), round(ne, 3)],
                       'stretch': round(applied, 3), 'shift_ms': int((start / SR - rs) * 1000),
                       'longer_ms': int((target - ref_n) / SR * 1000), 'warn': abs(applied - 1) > warn})
    return out, report, ref_w, pts


def check(model, old, out):
    """Whisper the result again: how far are the words from where they were in the old file?"""
    a, b = words(model, old), words(model, out)
    pts, ratio = anchors(a, b)
    d = np.array([abs(n - r) for r, n in pts]) if pts else np.array([9.9])
    return {'match': round(ratio, 3), 'words': len(pts), 'mean_ms': int(d.mean() * 1000), 'max_ms': int(d.max() * 1000),
            'over_120ms': int((d > 0.12).sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('out')
    ap.add_argument('--models', default=None)
    ap.add_argument('--model', default='large-v3-turbo')
    ap.add_argument('--report', default=None)
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    model = WhisperModel(a.model, device='cpu', compute_type='int8', download_root=a.models)
    old, new = load(a.old), load(a.new)
    out, report, _, _ = conform(old, new, model)
    peak = float(np.abs(out).max())
    if peak > 0.99:
        out *= 0.99 / peak
    save(a.out, out)
    for r in report:
        flag = '  <-- listen' if r.get('warn') else ''
        print(f"phrase {r['phrase']:2d} ref {r['ref']} new {r.get('new')} stretch {r.get('stretch')} "
              f"start {r.get('shift_ms', 0):+d}ms longer {r.get('longer_ms', 0):+d}ms{flag}")
    res = {'phrases': report}
    if not a.no_check:
        res['check'] = check(model, old, out)
        print('check:', res['check'])
    if a.report:
        json.dump(res, open(a.report, 'w'), indent=1)


if __name__ == '__main__':
    main()
