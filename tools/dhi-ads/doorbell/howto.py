#!/usr/bin/env python3
"""«طريقة الاستعمال»: how-to video for the doorbell (1080×1920, ~50 s, captions + sound effects, no voice, no music).

- the app screens are the supplier's real footage (v1); the setup steps are drawn diagrams, never fake screenshots
- facts only from the box side and the ULooka manual: red light = charging (off = full), RESET 3 s («tit»),
  «+» → Video Doorbell with QR code, 2.4G WiFi only, QR at 10-15 cm, chime pairing 3 s, Share QR Code,
  low-battery push, sleeps between rings, no metal walls
usage: python3 howto.py [out_dir]       (DHI_WORK as in build.py)
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402  shared helpers (brand background, product sprites, footage crops)
from build import FPS, H, W, BLUE, LIGHT, NAVY, WHITE, back, ease, put, sprite  # noqa: E402

sys.path.insert(0, f'{B.REPO}/tools/dhi-voice')
import mix as dhimix  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else f'{B.S}/guide/howto'
INK = (47, 74, 109)
GREEN, RED, AMBER, GREY = (22, 163, 74), (220, 38, 38), (217, 119, 6), (148, 163, 184)
BELL_BTN, BELL_LENS = (255, 610), (252, 245)  # in bell.png pixels
CARD_TOP = 236

# ---------- text ----------
_F = {}


def font(size, w='x'):
    k = (size, w)
    if k not in _F:
        _F[k] = ImageFont.truetype(f"{B.FONTS}/Tajawal-{'ExtraBold' if w == 'x' else 'Bold'}.ttf", size,
                                   layout_engine=ImageFont.Layout.RAQM)
    return _F[k]


def tlen(s, f):
    return f.getlength(s, direction='rtl', language='ar')


NB = '\u00a0'  # no-break space: keeps «QR code», «3 ثواني»… on one line (Tajawal has no ← glyph: never use arrows)


def wrap(s, f, maxw):
    lines, cur = [], ''
    for wd in [w for w in s.split(' ') if w]:  # only plain spaces break lines
        t = f'{cur} {wd}'.strip()
        if cur and tlen(t, f) > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    return lines + ([cur] if cur else [])


def block_h(s, size, maxw, w='x', lh=1.3):
    return len(wrap(s, font(size, w), maxw)) * size * lh


def text(img, s, cx, cy, size, color=NAVY, w='x', alpha=1.0, maxw=920, lh=1.3, dy=0.0):
    """centred RTL text block (wrapped) at (cx, cy); returns its bottom y."""
    f = font(size, w)
    lines = wrap(s, f, maxw)
    bh = len(lines) * size * lh
    lw = int(max(tlen(x, f) for x in lines)) + 40
    layer = Image.new('RGBA', (lw, int(bh) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i, ln in enumerate(lines):
        d.text((lw / 2, 15 + size * lh * (i + 0.5)), ln, font=f, fill=color + (255,), anchor='mm', direction='rtl', language='ar')
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    img.alpha_composite(layer, (int(cx - lw / 2), int(cy - bh / 2 - 15 + dy)))
    return cy + bh / 2


# ---------- shapes ----------
def fade(t, a, d=0.3):
    return ease((t - a) / d)


def layer_alpha(layer, alpha):
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    return layer


def card(img, box, r=42, fill=WHITE, alpha=1.0, outline=None, ow=0, shadow=70):
    x0, y0, x1, y1 = [int(v) for v in box]
    pad = 44
    layer = Image.new('RGBA', (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 14, pad + x1 - x0, pad + 14 + y1 - y0], r, fill=NAVY + (shadow,))
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(layer).rounded_rectangle([pad, pad, pad + x1 - x0, pad + y1 - y0], r, fill=fill + (255,),
                                            outline=(outline + (255,)) if outline else None, width=ow)
    img.alpha_composite(layer_alpha(layer, alpha), (x0 - pad, y0 - pad))


def badge(img, label, cx, cy, s=1.0, r=50, color=BLUE):
    if s <= 0.01:
        return
    rr = r * s
    layer = Image.new('RGBA', (int(rr * 2 + 40), int(rr * 2 + 40)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = layer.width / 2
    d.ellipse([c - rr - 8, c - rr - 8, c + rr + 8, c + rr + 8], fill=WHITE + (255,))
    d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=color + (255,))
    d.text((c, c + 3 * s), label, font=font(max(8, int(58 * s * r / 50))), fill=WHITE, anchor='mm')
    img.alpha_composite(layer, (int(cx - c), int(cy - c)))


def check(img, cx, cy, s=1.0, r=46, ok=True):
    """green tick (or red cross) in a circle, popping with scale s."""
    if s <= 0.01:
        return
    rr = r * s
    d = ImageDraw.Draw(img)
    d.ellipse([cx - rr - 6, cy - rr - 6, cx + rr + 6, cy + rr + 6], fill=WHITE + (255,))
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(GREEN if ok else RED) + (255,))
    k = rr / 46
    if ok:
        d.line([(cx - 20 * k, cy + 1 * k), (cx - 5 * k, cy + 16 * k), (cx + 22 * k, cy - 14 * k)], fill=WHITE, width=max(2, int(10 * k)), joint='curve')
    else:
        for sgn in (1, -1):
            d.line([(cx - 16 * k, cy - 16 * k * sgn), (cx + 16 * k, cy + 16 * k * sgn)], fill=WHITE, width=max(2, int(10 * k)))


def ripple(img, cx, cy, t, start, n=2, rmax=110, color=BLUE):
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    drew = False
    for i in range(n):
        u = (t - start - i * 0.22) / 0.7
        if 0 <= u <= 1:
            r = 20 + rmax * ease(u)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (int(230 * (1 - u)),), width=10)
            drew = True
    if drew:
        img.alpha_composite(layer)


def waves(img, cx, cy, t, start, side=1, color=BLUE, n=3, size=1.0):
    """sound waves (arcs) to one side (1 = right, -1 = left)."""
    if t < start:
        return
    d = ImageDraw.Draw(img)
    for i in range(n):
        u = ((t - start) * 1.6 - i * 0.25) % 1.0
        r = (40 + 90 * u) * size
        a = int(255 * (1 - u))
        a0, a1 = (-40, 40) if side > 0 else (140, 220)
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=color + (a,), width=int(10 * size))


def timer(img, cx, cy, frac, label, sub, r=86):
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], fill=WHITE + (255,))
    d.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=(220, 230, 244, 255), width=14)
    if frac > 0:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * min(frac, 1), fill=BLUE + (255,), width=14)
    d.text((cx, cy - 6), label, font=font(40), fill=NAVY, anchor='mm')
    d.text((cx, cy + r + 58), sub, font=font(40, 'b'), fill=INK, anchor='mm', direction='rtl', language='ar')


def wifi_icon(img, cx, cy, s=1.0, color=BLUE, cross=False):
    d = ImageDraw.Draw(img)
    for i, r in enumerate((26, 52, 78)):
        rr = r * s
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], 225, 315, fill=color + (255,), width=int(11 * s))
    d.ellipse([cx - 9 * s, cy - 9 * s, cx + 9 * s, cy + 9 * s], fill=color + (255,))
    if cross:
        d.line([(cx - 60 * s, cy - 70 * s), (cx + 60 * s, cy + 10 * s)], fill=RED + (255,), width=int(10 * s))


def phone(img, cx, cy, w=440, h=860, alpha=1.0):
    """a plain drawn phone (diagram), returns the screen box."""
    layer = Image.new('RGBA', (w + 80, h + 80), (0, 0, 0, 0))
    sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 56, 40 + w, 56 + h], 64, fill=NAVY + (90,))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([40, 40, 40 + w, 40 + h], 64, fill=NAVY + (255,))
    d.rounded_rectangle([54, 54, 26 + w, 26 + h], 52, fill=(246, 249, 255, 255))
    d.rounded_rectangle([40 + w / 2 - 60, 66, 40 + w / 2 + 60, 92], 13, fill=NAVY + (255,))
    img.alpha_composite(layer_alpha(layer, alpha), (int(cx - w / 2 - 40), int(cy - h / 2 - 40)))
    return (cx - w / 2 + 14, cy - h / 2 + 14, cx + w / 2 - 14, cy + h / 2 - 14)


_QR = None


def qr_img(size):
    """a generic QR-looking pattern (illustration, not a real code)."""
    global _QR
    if _QR is None:
        n = 25
        rng = np.random.default_rng(11)
        m = rng.random((n, n)) > 0.52
        for ox, oy in ((0, 0), (n - 7, 0), (0, n - 7)):
            m[oy:oy + 7, ox:ox + 7] = False
            m[oy, ox:ox + 7] = m[oy + 6, ox:ox + 7] = m[oy:oy + 7, ox] = m[oy:oy + 7, ox + 6] = True
            m[oy + 2:oy + 5, ox + 2:ox + 5] = True
        img = Image.fromarray(np.where(m, 0, 255).astype(np.uint8)).resize((n * 20, n * 20), Image.NEAREST)
        _QR = img.convert('RGBA')
    return _QR.resize((size, size), Image.NEAREST)


def battery(img, cx, cy, level, w=210, h=380):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - w / 2 - 10, cy - h / 2 - 10, cx + w / 2 + 10, cy + h / 2 + 10], 44, fill=WHITE + (255,))
    d.rounded_rectangle([cx - 46, cy - h / 2 - 38, cx + 46, cy - h / 2 + 6], 12, fill=NAVY + (255,))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 38, outline=NAVY + (255,), width=16)
    inner = h - 52
    fh = inner * max(0.0, min(1.0, level))
    col = GREEN if level > 0.35 else AMBER
    if fh > 4:
        d.rounded_rectangle([cx - w / 2 + 26, cy + h / 2 - 26 - fh, cx + w / 2 - 26, cy + h / 2 - 26], 18, fill=col + (255,))
    bolt = [(cx + 14, cy - 92), (cx - 44, cy + 12), (cx - 2, cy + 12), (cx - 16, cy + 94), (cx + 46, cy - 16), (cx + 4, cy - 16)]
    d.polygon(bolt, fill=WHITE + (255,), outline=NAVY + (255,))


def status_row(img, y, color, s, t, a, done=False, glow=False):
    """white row: coloured light at the right (RTL start) + text; slides in at time a."""
    k = fade(t, a)
    if k <= 0:
        return
    x0, x1 = 80, 1000
    dy = 30 * (1 - k)
    card(img, (x0, y - 54 + dy, x1, y + 54 + dy), r=34, alpha=k, shadow=50)
    d = ImageDraw.Draw(img)
    lx, ly = x1 - 70, y + dy
    if glow:
        g = 0.5 + 0.5 * math.sin(t * 9)
        d.ellipse([lx - 34, ly - 34, lx + 34, ly + 34], fill=color + (int(90 * g * k),))
    d.ellipse([lx - 20, ly - 20, lx + 20, ly + 20], fill=color + (int(255 * k),), outline=(203, 213, 225, int(255 * k)), width=3)
    text(img, s, (x0 + x1 - 110) / 2 - (30 if done else 0), y + dy, 44, NAVY, 'b', k, maxw=760)
    if done:
        check(img, x0 + 64, y + dy, back((t - a - 0.1) / 0.35) * 0.72)


# ---------- layout pieces ----------
_LOGO = None


def header(img):
    global _LOGO
    if _LOGO is None:
        _LOGO = Image.open(B.LOGO).convert('RGBA').resize((112, 112), Image.LANCZOS)
    img.alpha_composite(_LOGO, (44, 58))
    B.pill(img, 'طريقة الاستعمال', 820, 114, size=40)


def progress(img, frac):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 1868, 1020, 1880], 6, fill=WHITE + (170,))
    d.rounded_rectangle([60, 1868, 60 + 960 * min(1, frac), 1880], 6, fill=BLUE + (255,))


def titles(img, t, step, title, sub, y=300):
    """diagram scenes: step badge, title and subtitle on the brand background."""
    badge(img, step, 540, y, back(t / 0.4)) if step else None
    k = fade(t, 0.12, 0.35)
    yb = text(img, title, 540, y + 128, 74, NAVY, 'x', k, dy=24 * (1 - k))
    if sub:
        k2 = fade(t, 0.3, 0.35)
        text(img, sub, 540, yb + 20 + block_h(sub, 46, 900, 'b') / 2, 46, INK, 'b', k2, maxw=900, dy=20 * (1 - k2))


def caption(img, t, step, title, sub, where='top', t0=0.0):
    """footage scenes: white card with the step badge, title and subtitle."""
    hb = block_h(title, 64, 800) + (block_h(sub, 42, 820, 'b') + 16 if sub else 0) + 70
    y0 = CARD_TOP if where == 'top' else 1790 - hb
    k = fade(t, t0, 0.3)
    dy = (-30 if where == 'top' else 30) * (1 - k)
    card(img, (70, y0 + dy, 1010, y0 + hb + dy), r=40, alpha=k)
    if step:
        badge(img, step, 1010 - 6, y0 + 6 + dy, back((t - t0) / 0.4) * 0.8)
    yb = text(img, title, 540, y0 + 36 + block_h(title, 64, 800) / 2 + dy, 64, NAVY, 'x', k, maxw=800)
    if sub:
        text(img, sub, 540, yb + 16 + block_h(sub, 42, 820, 'b') / 2, 42, INK, 'b', k, maxw=820)


# ---------- footage ----------
def clip(a, b, n, crop=(100, 560, 765)):
    """frames of the supplier video (cropped under its burned-in title), as RGBA images."""
    x0, y0, cw = crop
    ch = round(cw * 16 / 9)
    speed = (b - a) / (n / FPS)
    vf = [f'setpts=(PTS-STARTPTS)/{speed:.5f}']
    if speed < 0.6:
        vf.append(f'minterpolate=fps={FPS}:mi_mode=blend')
    vf += [f'fps={FPS}', f'crop={cw}:{ch}:{x0}:{y0}', f'scale={W}:{H}:flags=lanczos', 'eq=contrast=1.04:saturation=1.08',
           'tpad=stop_mode=clone:stop_duration=3', f'trim=end_frame={n}', 'format=rgb24']
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.25:.3f}', '-i', B.V1, '-an',
                          '-vf', ','.join(vf), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        yield Image.frombuffer('RGB', (W, H), buf).convert('RGBA')
    p.stdout.close()
    p.wait()


_FR = {}


def frame_at(ts, crop):
    """one frame of the supplier video, cropped under its burned-in title."""
    k = (ts, crop)
    if k not in _FR:
        x0, y0, cw = crop
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ts:.3f}', '-i', B.V1, '-frames:v', '1', '-vf',
                              f'crop={cw}:{round(cw * 16 / 9)}:{x0}:{y0},scale={W}:{H}:flags=lanczos,eq=contrast=1.04:saturation=1.08',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        _FR[k] = Image.frombuffer('RGB', (W, H), raw).convert('RGBA')
    return _FR[k]


def hold(ts, crop, n, s0=1.0, s1=1.08, at=(540, 1000)):
    """a held frame with a slow zoom (for shots that are only clean for a moment, e.g. the app home before a popup)."""
    base = frame_at(ts, crop)
    for k in range(n):
        s = s0 + (s1 - s0) * ease(k / max(1, n - 1))
        im = base.resize((int(W * s), int(H * s)), Image.BICUBIC)
        ox, oy = at[0] * s - at[0], at[1] * s - at[1]
        yield im.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))


# ---------- scenes ----------
SPR = {}


def spr(name, scale):
    k = (name, scale)
    if k not in SPR:
        path = {'bell': B.BELL, 'chime': B.CHIME, 'kit': B.KIT}[name]
        SPR[k] = sprite(path, scale)
    return SPR[k]


def place(img, name, scale, at, s=1.0, rot=0.0, alpha=1.0, anchor=None):
    sp = spr(name, scale)
    img_, (ox, oy) = sp
    src = Image.open({'bell': B.BELL, 'chime': B.CHIME, 'kit': B.KIT}[name])
    if anchor is None:  # centre of the product
        anchor = (src.width / 2, src.height / 2)
    put(img, sp, (ox + anchor[0] * scale, oy + anchor[1] * scale), at, s=s, rot=rot, alpha=alpha)


def bell_pt(scale, at, p, s=1.0):
    """screen position of a bell.png pixel p when the bell is centred at `at`."""
    return (at[0] + (p[0] - 225) * scale * s, at[1] + (p[1] - 374) * scale * s)


def s_intro(img, t, T):
    k = fade(t, 0.0, 0.35)
    text(img, 'طريقة الاستعمال', 540, 380, 100, NAVY, 'x', k, dy=26 * (1 - k))
    k2 = fade(t, 0.2, 0.35)
    text(img, 'جرس الباب بالكاميرا WiFi', 540, 500, 56, BLUE, 'x', k2, dy=20 * (1 - k2))
    place(img, 'kit', 0.66, (540, 1060), s=max(0.01, back((t - 0.15) / 0.5)))
    if t > 0.9:
        B.pill(img, 'ساهلة: 7 خطوات وخلاص', 540, 1560, size=50, alpha=fade(t, 0.9, 0.3), scale=0.9 + 0.1 * back((t - 0.9) / 0.35))


def s_charge(img, t, T):
    titles(img, t, '1', 'شارجيه قبل ما تبدا', f'بالكابل{NB}USB اللي معاه، فأي شارجور تاع تيليفون')
    place(img, 'bell', 0.92, (350, 1040), s=max(0.01, back((t - 0.2) / 0.45)))
    if t > 0.45:
        battery(img, 760, 1050, 0.12 + 0.88 * ease((t - 0.9) / 1.9))
    status_row(img, 1560, RED, 'الضو الأحمر شاعل: راهو يتشارجا', t, 0.85, glow=True)
    status_row(img, 1700, (226, 232, 240), 'يطفى: شارجا كامل', t, 2.75, done=True)


def s_power(img, t, T):
    titles(img, t, '3', 'شعّل الجرس', f'اضغط على البوطون تاعو، ومن بعد شد RESET{NB}3{NB}ثواني حتى تسمع «تيت»')
    at, sc = (430, 1120), 1.0
    place(img, 'bell', sc, at, s=max(0.01, back((t - 0.15) / 0.45)))
    btn = bell_pt(sc, at, BELL_BTN)
    ripple(img, btn[0], btn[1], t, 0.6)
    if t > 1.05:
        timer(img, 850, 1060, (t - 1.15) / 1.65, 'RESET', '3 ثواني')
    if t > 2.85:
        waves(img, at[0] + 250, at[1] - 120, t, 2.85, side=1, color=GREEN)
        check(img, 850, 1060, back((t - 2.85) / 0.35) * 1.2)
        B.pill(img, '«تيت» = واجد', 540, 1690, size=48, alpha=fade(t, 2.95, 0.25))


def s_add(img, t, T):
    titles(img, t, '4', 'زيد الجرس فالتطبيق', f'اضغط «+»، اختار {NB.join("Video Doorbell with QR code".split())}، ومن بعد الويفي تاع الدار وكلمة السر تاعو')
    k = fade(t, 0.2, 0.3)
    sx0, sy0, sx1, sy1 = phone(img, 540, 1250, 470, 760, alpha=k)
    if k < 0.98:
        return
    d = ImageDraw.Draw(img)
    cx = (sx0 + sx1) / 2
    if t < 1.5:  # «+»
        px, py = sx1 - 80, sy0 + 110
        d.ellipse([px - 46, py - 46, px + 46, py + 46], fill=BLUE + (255,))
        d.line([(px - 22, py), (px + 22, py)], fill=WHITE, width=10)
        d.line([(px, py - 22), (px, py + 22)], fill=WHITE, width=10)
        ripple(img, px, py, t, 0.75, rmax=80)
        for i in range(3):
            d.rounded_rectangle([sx0 + 40, sy0 + 220 + i * 120, sx1 - 40, sy0 + 310 + i * 120], 22, fill=(228, 236, 248, 255))
    elif t < 2.75:  # the list: «Video doorbell with QR code»
        rows = ['Surveillance camera', 'Video doorbell', 'Video doorbell with QR code']
        for i, r in enumerate(rows):
            y = sy0 + 120 + i * 140
            hl = i == 2 and t > 2.05
            d.rounded_rectangle([sx0 + 30, y, sx1 - 30, y + 110], 24, fill=(WHITE if hl else (234, 240, 250)) + (255,),
                                outline=(BLUE + (255,)) if hl else None, width=6)
            d.text((sx0 + 60, y + 55), r, font=font(30, 'b'), fill=NAVY, anchor='lm')
        ripple(img, cx, sy0 + 120 + 2 * 140 + 55, t, 1.95, rmax=90)
    else:  # WiFi 2.4G ✓ / 5G ✗ + password      row: [tick] [WiFi 2.4G] [icon]
        for i, (lab, ok) in enumerate((('2.4G', True), ('5G', False))):
            y = sy0 + 110 + i * 170
            d.rounded_rectangle([sx0 + 30, y, sx1 - 30, y + 130], 26, fill=WHITE + (255,), outline=((GREEN if ok else RED) + (255,)), width=6)
            ix = sx1 - 88
            wifi_icon(img, ix, y + 88, 0.55, GREEN if ok else GREY)
            tx0, tx1 = sx0 + 124, ix - 56  # free space between the tick and the icon
            s = f'WiFi {lab}'
            sz = next(z for z in range(42, 20, -2) if font(z).getlength(s) <= tx1 - tx0)
            d.text(((tx0 + tx1) / 2, y + 66), s, font=font(sz), fill=NAVY, anchor='mm')
            check(img, sx0 + 80, y + 65, back((t - 2.9 - i * 0.25) / 0.3) * 0.7, ok=ok)
        y = sy0 + 470
        d.rounded_rectangle([sx0 + 30, y, sx1 - 30, y + 110], 24, fill=WHITE + (255,), outline=(203, 213, 225, 255), width=4)
        dots = int(min(8, max(0, (t - 3.3) * 14)))
        d.text((sx0 + 60, y + 58), '•' * dots, font=font(48), fill=NAVY, anchor='lm')
        d.text((sx1 - 60, y + 58), 'كلمة السر', font=font(32, 'b'), fill=INK, anchor='rm', direction='rtl', language='ar')
    if t > 2.9:
        B.pill(img, 'الويفي لازم يكون 2.4G، ماشي 5G', 540, 1730, size=44, alpha=fade(t, 2.9, 0.25))


def s_qr(img, t, T):
    titles(img, t, '5', 'ورّي الكود لكاميرا الجرس', 'التطبيق يخرّجلك كود: ورّيه للعدسة من قريب حتى تسمع الصوت')
    k = fade(t, 0.15, 0.3)
    sx0, sy0, sx1, sy1 = phone(img, 330, 1130, 360, 640, alpha=k)
    if k > 0.98:
        q = qr_img(250)
        img.alpha_composite(q, (int((sx0 + sx1) / 2 - 125), int((sy0 + sy1) / 2 - 150)))
    at, sc = (790, 1080), 0.74
    place(img, 'bell', sc, at, s=max(0.01, back((t - 0.25) / 0.45)))
    lens = bell_pt(sc, at, BELL_LENS)
    if 0.8 < t < 2.9:  # scan beam from the lens to the screen
        g = 0.55 + 0.45 * math.sin(t * 10)
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon([lens, (sx1 - 10, sy0 + 120), (sx1 - 10, sy1 - 200)], fill=LIGHT + (int(110 * g),))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    y = 1530
    d.line([(sx1 + 20, y), (at[0] - 150, y)], fill=NAVY + (255,), width=8)
    for xx, sg in ((sx1 + 20, 1), (at[0] - 150, -1)):
        d.polygon([(xx, y), (xx + 30 * sg, y - 20), (xx + 30 * sg, y + 20)], fill=NAVY + (255,))
    text(img, f'بين{NB}10{NB}و15{NB}سم', (sx1 + at[0] - 130) / 2, y - 52, 40, NAVY, 'x', maxw=600)
    if t > 2.9:
        waves(img, at[0] + 170, at[1] - 170, t, 2.9, side=1, color=GREEN)
        check(img, 540, 1690, back((t - 2.9) / 0.35) * 1.1)
        text(img, 'تربط!', 400, 1690, 54, GREEN, 'x', fade(t, 3.0, 0.25))
    if t > 1.2:
        B.pill(img, 'نحّي البلاستيك اللي على العدسة قبل', 540, 1810, size=38, alpha=fade(t, 1.2, 0.3))


def s_chime(img, t, T):
    titles(img, t, '6', 'الجرس اللي داخل الدار', f'حطو فشارجور USB، اضغط البوطون تاعو 3{NB}ثواني حتى يرمش الضو، ومن بعد دق الجرس اللي برّا')
    wob = 0.0
    if t > 2.75:
        u = t - 2.75
        wob = 7 * math.sin(u * 26) * math.exp(-u * 3)
    cat = (330, 1130)
    place(img, 'chime', 1.35, cat, s=max(0.01, back((t - 0.15) / 0.45)), rot=wob)
    B.pill(img, 'USB', cat[0], cat[1] + 250, size=40, alpha=fade(t, 0.5, 0.25))
    if 0.6 < t < 2.75:
        timer(img, cat[0], cat[1] - 330, (t - 0.7) / 1.3, '3', 'ثواني', r=70)
        if t > 2.0 and int(t * 8) % 2 == 0:
            d = ImageDraw.Draw(img)
            d.ellipse([cat[0] + 120, cat[1] - 40, cat[0] + 150, cat[1] - 10], fill=LIGHT + (255,), outline=BLUE + (255,), width=4)
    bat, sc = (800, 1110), 0.62
    place(img, 'bell', sc, bat, s=max(0.01, back((t - 0.35) / 0.45)))
    btn = bell_pt(sc, bat, BELL_BTN)
    ripple(img, btn[0], btn[1], t, 2.45, rmax=80)
    if t > 2.75:
        waves(img, cat[0] + 210, cat[1] - 20, t, 2.75, side=1)
        waves(img, cat[0] - 210, cat[1] - 20, t, 2.75, side=-1)
    if t > 3.25:
        check(img, 540, 1640, back((t - 3.25) / 0.35) * 1.1)
        text(img, 'تربطو!', 400, 1640, 54, GREEN, 'x', fade(t, 3.3, 0.25))


def s_share(img, t, T):
    titles(img, t, '', 'شاركو مع العائلة', f'فالتطبيق: الإعدادات، ومن بعد Share{NB}QR{NB}Code. هوما ينزّلو ULooka ويسكانيو الكود، ويشوفو حتى هوما')
    k = fade(t, 0.15, 0.3)
    sx0, sy0, sx1, sy1 = phone(img, 540, 1130, 330, 600, alpha=k)
    if k > 0.98:
        img.alpha_composite(qr_img(220), (int(540 - 110), int((sy0 + sy1) / 2 - 130)))
    d = ImageDraw.Draw(img)
    for i, (x, a) in enumerate(((190, 1.1), (890, 1.5))):
        kk = fade(t, a, 0.3)
        if kk <= 0:
            continue
        phone(img, x, 1240, 190, 360, alpha=kk)
        for j in range(4):
            xx = 540 + (x - 540) * (0.36 + 0.1 * j)
            d.ellipse([xx - 7, 1240 - 7, xx + 7, 1240 + 7], fill=BLUE + (int(255 * kk),))
        check(img, x, 1240, back((t - a - 0.4) / 0.35) * 0.8)
    if t > 2.0:
        B.pill(img, 'الوالدين ولا خاوتك: يسمعو الجرس وحتى هوما', 540, 1650, size=40, alpha=fade(t, 2.0, 0.3))


def s_tips(img, t, T):
    titles(img, t, '', 'نصائح مهمة', '')
    rows = [('الويفي 2.4G برك، ماشي 5G', BLUE), ('الويفي لازم يوصل حتى للباب', BLUE),
            ('كي تنقص الباتري، التطبيق يبعثلك تنبيه', GREEN), ('يرقد باش يوفّر الباتري، ويفيق كي يدقو', LIGHT)]
    for i, (s, col) in enumerate(rows):
        status_row(img, 700 + i * 190, col, s, t, 0.35 + i * 0.55)
    if t > 2.6:
        B.pill(img, 'ما تركبوش على حيط ولا باب تاع حديد', 540, 1560, size=42, alpha=fade(t, 2.6, 0.3))


def s_cta(img, t, T):
    logo = Image.open(B.LOGO).convert('RGBA')
    s = back(t / 0.45)
    if s > 0.02:
        lg = logo.resize((int(380 * s), int(380 * s)), Image.LANCZOS)
        img.alpha_composite(lg, (int(540 - lg.width / 2), int(700 - lg.height / 2)))
    k = fade(t, 0.3, 0.3)
    text(img, 'جرس الباب بالكاميرا', 540, 1010, 72, NAVY, 'x', k, dy=20 * (1 - k))
    text(img, 'تشوف وتهدر مع اللي عند الباب من تيليفونك', 540, 1110, 46, INK, 'b', k)
    if t > 0.7:
        B.pill(img, 'اطلب درك · الدفع عند الاستلام', 540, 1330, size=52, alpha=fade(t, 0.7, 0.25), scale=0.92 + 0.08 * back((t - 0.7) / 0.35))
        B.arrow(img, t, y=1470)


def on_footage(cap):
    def draw(img, t, T):
        caption(img, t, *cap)
    return draw


# (duration, background, draw, sound effects at local times)
def scenes():
    return [
        (2.4, None, s_intro, [(0.2, 'pop', 0)]),
        (4.0, None, s_charge, [(0.2, 'pop', 0), (0.85, 'pop', -2), (2.8, 'check', 0)]),
        # the app home is clean only 21.0-21.5 (a thumb before, a Chinese popup after): hold one frame
        (3.4, lambda n: hold(21.2, (100, 560, 765), n, 1.0, 1.06, (540, 200)),
         on_footage(('2', 'نزّل تطبيق ULooka', f'من Play{NB}Store ولا App{NB}Store، بلاش', 'bottom')), [(0.1, 'pop', -2)], {'header': False}),
        (4.0, None, s_power, [(0.6, 'pop', 0), (1.15, 'tick', 0), (1.7, 'tick', 0), (2.25, 'tick', 0), (2.85, 'check', 0)]),
        (4.6, None, s_add, [(0.75, 'pop', 0), (1.95, 'pop', 0), (2.9, 'check', 0), (3.15, 'pop', -4)]),
        (4.2, None, s_qr, [(0.3, 'pop', -2), (2.9, 'check', 0)]),
        (4.4, None, s_chime, [(0.7, 'tick', 0), (1.15, 'tick', 0), (1.6, 'tick', 0), (2.45, 'pop', 0), (2.75, 'dingdong', -3), (3.25, 'check', -2)]),
        (2.8, lambda n: hold(0.6, (212, 560, 765), n, 1.0, 1.06, (540, 620)),
         on_footage(('7', 'ركّبو حدا الباب', 'ما يحتاج حتى خيط تاع الضو', 'bottom')), [(0.1, 'pop', -2)], {'header': False}),
        (1.4, lambda n: clip(2.60, 3.75, n, B.CROP['P']), on_footage(('', 'وكي يدقو الجرس…', '', 'top')), [(0.36, 'dingdong', 0)]),
        (2.1, lambda n: clip(7.60, 9.50, n, B.CROP['RING']), on_footage(('', 'تيليفونك يرنّ… وين ما كنت', 'تجيك تنبيه فالتطبيق', 'top')), [(0.08, 'ring', 2)]),
        (4.9, lambda n: clip(12.60, 17.60, n, B.CROP['LIVE']), on_footage(('', 'تشوفو، وتهدر معاه', 'اضغط على الميكرو وهدر، وهو يسمعك', 'top')), []),
        (2.7, lambda n: clip(18.00, 20.60, n, B.CROP['HIST']), on_footage(('', 'وكل مرة يدقو، تتحفظ تصويرة', 'تعرف شكون جا حتى وانت غايب', 'bottom')), [(0.25, 'shutter', -2)]),
        (3.6, None, s_share, [(1.5, 'pop', -2), (1.9, 'check', -2)]),
        (3.8, None, s_tips, [(0.35, 'pop', -4), (0.9, 'pop', -4), (1.45, 'pop', -4), (2.0, 'pop', -4)]),
        (2.6, None, s_cta, [(0.1, 'pop', 0)]),
    ]


def make_sfx(d):
    dhimix.make_sfx(d)
    sr = dhimix.SR
    t = np.arange(int(sr * 0.12)) / sr
    dhimix.write_wav(f'{d}/pop.wav', np.sin(2 * np.pi * 880 * t) * np.exp(-t * 38) * 0.32)
    t = np.arange(int(sr * 0.34)) / sr
    y = np.zeros_like(t)
    for st, f in ((0.0, 1046.5), (0.09, 1568.0)):
        tt = t - st
        m = tt >= 0
        y[m] += np.sin(2 * np.pi * f * tt[m]) * np.exp(-tt[m] * 16)
    dhimix.write_wav(f'{d}/check.wav', y / np.abs(y).max() * 0.3)
    t = np.arange(int(sr * 0.04)) / sr
    dhimix.write_wav(f'{d}/tick.wav', np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 120) * 0.25)


def main():
    os.makedirs(OUT, exist_ok=True)
    sc = scenes()
    total = sum(s[0] for s in sc)
    raw = f'{OUT}/howto_v.mp4'
    wr = B.Writer(raw)
    t0, events = 0.0, []
    for i, (dur, bg, draw, sfx, *opt) in enumerate(sc):
        opt = opt[0] if opt else {}
        n = B.F(t0 + dur) - B.F(t0)
        frames = bg(n) if bg else None
        for k in range(n):
            t = k / FPS
            img = next(frames) if frames else B.brand_bg().convert('RGBA')
            draw(img, t, dur)
            if opt.get('header', True):
                header(img)
            progress(img, (t0 + t) / total)
            wr.add(img)
        if i and bg is None or (i and sc[i - 1][1] is None and bg is not None):
            events.append((t0, 'whoosh', -2))
        events += [(t0 + a, name, g) for a, name, g in sfx]
        print(f'scene {i}: {dur:.1f}s', flush=True)
        t0 += dur
    wr.close()
    sfx_dir = f'{OUT}/sfx'
    make_sfx(sfx_dir)
    silence = f'{OUT}/silence.wav'
    dhimix.write_wav(silence, np.zeros(int(total * dhimix.SR)))
    wav = f'{OUT}/howto.wav'
    dhimix.mix({'voice': silence, 'total': total, 'duck_db': 0,
                'sfx': [[a, f'{sfx_dir}/{name}.wav', g] for a, name, g in sorted(events)]}, wav)
    master = f'{OUT}/DHI-جرس-طريقة-الاستعمال.mp4'
    B.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow',
           '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', master])
    print(master, f'{total:.1f}s')


if __name__ == '__main__':
    main()
