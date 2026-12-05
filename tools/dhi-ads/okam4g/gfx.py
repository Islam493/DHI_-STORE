"""Flat motion-graphics pieces for the O-KAM 4G ads (Pillow, drawn at 3x then downsampled = smooth edges).
Brand colours: navy #0B1F3A, blue #2F80ED, light blue #8EC5FF, white. Font: Tajawal (no emoji: libass/Tajawal has none)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
NAVY, BLUE, LIGHT, WHITE = (11, 31, 58), (47, 128, 237), (142, 197, 255), (255, 255, 255)
RED, GREEN, YELLOW, AMBER = (235, 64, 52), (34, 177, 90), (255, 200, 70), (255, 120, 60)
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'dhi-motion', 'fonts')
Q = 3
_cache = {}


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def back(x):
    x = min(max(x, 0.0), 1.0)
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


def font(size, weight='Bold'):
    key = ('font', size, weight)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(f'{FONTS}/Tajawal-{weight}.ttf', size, layout_engine=ImageFont.Layout.RAQM)
    return _cache[key]


def is_ar(s):
    return any('؀' <= c <= 'ۿ' for c in s)


def text(d, xy, s, size, fill=WHITE, weight='Bold', anchor='mm', stroke=0, stroke_fill=NAVY):
    kw = dict(direction='rtl', language='ar') if is_ar(s) else {}
    d.text(xy, s, font=font(size, weight), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill, **kw)


def text_w(s, size, weight='Bold'):
    kw = dict(direction='rtl', language='ar') if is_ar(s) else {}
    return font(size, weight).getlength(s, **kw)


def canvas(w, h):
    im = Image.new('RGBA', (int(w * Q), int(h * Q)), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def down(im):
    return im.resize((max(1, round(im.width / Q)), max(1, round(im.height / Q))), Image.LANCZOS)


def paste_c(frame, im, cx, cy, s=1.0, alpha=1.0, rot=0.0):
    """composite RGBA `im` centred on (cx, cy), scaled by s, rotated (deg), faded."""
    if s <= 0.01 or alpha <= 0.01:
        return
    if abs(s - 1) > 1e-3:
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    frame.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


def glow(im, radius, strength=1.0, color=None):
    """soft glow behind an RGBA image (same size, padded by the caller)."""
    a = im.getchannel('A').filter(ImageFilter.GaussianBlur(radius))
    if strength != 1:
        a = a.point(lambda v: min(255, int(v * strength)))
    g = Image.new('RGBA', im.size, (color or WHITE) + (0,))
    g.putalpha(a)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(im)
    return out


def pad(im, p):
    out = Image.new('RGBA', (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
    out.alpha_composite(im, (p, p))
    return out


# ---------- backgrounds ----------
def vgrad(top, bot, w=W, h=H):
    a = np.linspace(0, 1, h)[:, None, None]
    g = np.array(top, float) * (1 - a) + np.array(bot, float) * a
    return Image.fromarray(np.repeat(g, w, 1).clip(0, 255).astype(np.uint8), 'RGB')


def navy_bg():
    if 'navy' not in _cache:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt((xx - 540) ** 2 + ((yy - 820) * 0.75) ** 2) / 900
        k = np.clip(1 - r, 0, 1) ** 1.6
        c0, c1 = np.array([6, 16, 34.0]), np.array([30, 72, 128.0])
        g = c0 * (1 - k[..., None]) + c1 * k[..., None]
        _cache['navy'] = Image.fromarray(g.clip(0, 255).astype(np.uint8), 'RGB')
    return _cache['navy'].copy()


def night_sky(seed=3):
    key = ('sky', seed)
    if key not in _cache:
        im = vgrad((4, 10, 24), (20, 42, 82))
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(seed)
        stars = [(rng.uniform(0, W), rng.uniform(0, H * 0.55), rng.uniform(1.0, 2.6), rng.uniform(0, 6.28)) for _ in range(90)]
        _cache[key] = (im, stars)
    im, stars = _cache[key]
    return im.copy(), stars


def draw_stars(frame, stars, t, alpha=1.0):
    d = ImageDraw.Draw(frame)
    for x, y, r, ph in stars:
        a = int(255 * alpha * (0.45 + 0.4 * math.sin(t * 2.3 + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(220, 232, 255, max(0, a)))


def vignette(color, strength=0.6, inner=0.55):
    key = ('vig', color, strength, inner)
    if key not in _cache:
        yy, xx = np.mgrid[0:H // 4, 0:W // 4]
        r = np.sqrt(((xx - W / 8) / (W / 8)) ** 2 + ((yy - H / 8) / (H / 8)) ** 2) / 1.2
        a = (np.clip((r - inner) / (1 - inner), 0, 1) ** 1.5 * 255 * strength).astype(np.uint8)
        m = Image.fromarray(a, 'L').resize((W, H), Image.BILINEAR)
        lay = Image.new('RGBA', (W, H), color + (0,))
        lay.putalpha(m)
        _cache[key] = lay
    return _cache[key]


def rays_layer(color=LIGHT, alpha=60, n=16, size=1500):
    key = ('rays', color, alpha, n, size)
    if key not in _cache:
        q = 2
        s = size // q
        im = Image.new('L', (s, s), 0)
        d = ImageDraw.Draw(im)
        for i in range(n):
            a0 = 360 / n * i
            d.pieslice([0, 0, s - 1, s - 1], a0, a0 + 360 / n * 0.45, fill=255)
        yy, xx = np.mgrid[0:s, 0:s]
        r = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2)
        fall = (np.clip(1 - r, 0, 1) ** 1.2 * np.clip(r / 0.12, 0, 1))
        a = (np.asarray(im, float) / 255 * fall * alpha).astype(np.uint8)
        m = Image.fromarray(a, 'L').filter(ImageFilter.GaussianBlur(3)).resize((size, size), Image.BILINEAR)
        lay = Image.new('RGBA', (size, size), color + (0,))
        lay.putalpha(m)
        _cache[key] = lay
    return _cache[key]


def sun_flare(frame, cx, cy, r=260, k=1.0):
    key = ('flare', r)
    if key not in _cache:
        s = r * 2
        yy, xx = np.mgrid[0:s, 0:s]
        d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
        a = (np.clip(1 - d, 0, 1) ** 2.2 * 255).astype(np.uint8)
        lay = Image.new('RGBA', (s, s), (255, 214, 140, 0))
        lay.putalpha(Image.fromarray(a, 'L'))
        _cache[key] = lay
    paste_c(frame, _cache[key], cx, cy, alpha=k)


# ---------- icons (RGBA, transparent) ----------
def _badge(size, fill=NAVY, ring=BLUE):
    im, d = canvas(size, size)
    s = size * Q
    d.ellipse([0, 0, s - 1, s - 1], fill=ring + (255,))
    b = int(s * 0.05)
    d.ellipse([b, b, s - 1 - b, s - 1 - b], fill=fill + (255,))
    return im, d, s


def ic_bolt(size=220, fill=NAVY, fg=YELLOW):
    im, d, s = _badge(size, fill)
    pts = [(0.58, 0.16), (0.30, 0.56), (0.48, 0.56), (0.40, 0.86), (0.72, 0.42), (0.53, 0.42), (0.63, 0.16)]
    d.polygon([(x * s, y * s) for x, y in pts], fill=fg + (255,))
    return down(im)


def ic_wifi(size=220, fill=NAVY, fg=WHITE):
    im, d, s = _badge(size, fill)
    cx, cy = 0.5 * s, 0.68 * s
    for r in (0.15, 0.28, 0.41):
        R = r * s
        d.arc([cx - R, cy - R, cx + R, cy + R], 225, 315, fill=fg + (255,), width=int(0.075 * s))
    rr = 0.055 * s
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=fg + (255,))
    return down(im)


def ic_cross(size=220, k=1.0):
    im, d = canvas(size, size)
    s = size * Q
    k1, k2 = min(1, max(0, k * 2)), min(1, max(0, k * 2 - 1))
    for (x0, y0, x1, y1), kk in (((0.16, 0.16, 0.84, 0.84), k1), ((0.84, 0.16, 0.16, 0.84), k2)):
        if kk <= 0:
            continue
        xe, ye = x0 + (x1 - x0) * kk, y0 + (y1 - y0) * kk
        seg = [(x0 * s, y0 * s), (xe * s, ye * s)]
        d.line(seg, fill=WHITE + (255,), width=int(0.19 * s))
        d.line(seg, fill=RED + (255,), width=int(0.12 * s))
        for (px, py), w in ((seg[0], 0.095), (seg[1], 0.095)):
            d.ellipse([px - w * s, py - w * s, px + w * s, py + w * s], fill=WHITE + (255,))
            d.ellipse([px - 0.06 * s, py - 0.06 * s, px + 0.06 * s, py + 0.06 * s], fill=RED + (255,))
    return down(im)


def ic_check(size=200):
    im, d = canvas(size, size)
    s = size * Q
    d.ellipse([0, 0, s - 1, s - 1], fill=WHITE + (255,))
    b = int(0.06 * s)
    d.ellipse([b, b, s - 1 - b, s - 1 - b], fill=GREEN + (255,))
    d.line([(0.28 * s, 0.53 * s), (0.44 * s, 0.68 * s), (0.74 * s, 0.36 * s)], fill=WHITE + (255,), width=int(0.11 * s), joint='curve')
    for x, y in ((0.28, 0.53), (0.74, 0.36)):
        r = 0.055 * s
        d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=WHITE + (255,))
    return down(im)


def ic_rotate(size=200, ang=0.0):
    im, d, s = _badge(size)
    m = 0.24 * s
    w = int(0.085 * s)
    d.arc([m, m, s - m, s - m], 40, 320, fill=WHITE + (255,), width=w)
    # arrowhead at 320 deg (clockwise end), pointing clockwise
    a = math.radians(320)
    R = (s - 2 * m) / 2
    cx, cy = s / 2 + R * math.cos(a), s / 2 + R * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)  # clockwise tangent in screen coords
    nx, ny = math.cos(a), math.sin(a)
    L = 0.17 * s
    d.polygon([(cx + tx * L, cy + ty * L), (cx - nx * L * 0.75, cy - ny * L * 0.75), (cx + nx * L * 0.75, cy + ny * L * 0.75)], fill=WHITE + (255,))
    out = down(im)
    return out.rotate(-ang, resample=Image.BICUBIC) if ang else out


def ic_drop(size=200):
    im, d = canvas(size, size * 1.25)
    s = size * Q
    cx, cy, r = 0.5 * s, 0.78 * s, 0.36 * s
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(84, 166, 255, 255))
    d.polygon([(cx, 0.06 * s), (cx - r * 0.93, cy - r * 0.36), (cx + r * 0.93, cy - r * 0.36)], fill=(84, 166, 255, 255))
    d.ellipse([cx - r * 0.55, cy - r * 0.45, cx - r * 0.2, cy + r * 0.1], fill=(255, 255, 255, 170))
    return down(im)


def ic_sun(size=240, ang=0.0):
    im, d = canvas(size, size)
    s = size * Q
    c = s / 2
    for i in range(12):
        a = math.radians(ang + i * 30)
        d.line([(c + math.cos(a) * 0.31 * s, c + math.sin(a) * 0.31 * s), (c + math.cos(a) * 0.46 * s, c + math.sin(a) * 0.46 * s)],
               fill=YELLOW + (255,), width=int(0.055 * s))
    r = 0.24 * s
    d.ellipse([c - r, c - r, c + r, c + r], fill=YELLOW + (255,))
    return glow(pad(down(im), 40), 22, 1.4, YELLOW)


def ic_battery(w=230, h=110, level=1.0):
    im, d = canvas(w + 24, h)
    W_, H_ = w * Q, h * Q
    lw = int(0.08 * H_)
    d.rounded_rectangle([lw / 2, lw / 2, W_ - lw / 2, H_ - lw / 2], radius=0.22 * H_, outline=WHITE + (255,), width=lw)
    d.rounded_rectangle([W_ + 4 * Q, 0.32 * H_, W_ + 20 * Q, 0.68 * H_], radius=6 * Q, fill=WHITE + (255,))
    ins = lw * 1.9
    fw = (W_ - 2 * ins) * max(0.0, min(1.0, level))
    if fw > 2:
        d.rounded_rectangle([ins, ins, ins + fw, H_ - ins], radius=0.12 * H_, fill=GREEN + (255,))
    pts = [(0.56, 0.12), (0.40, 0.55), (0.51, 0.55), (0.44, 0.9), (0.62, 0.42), (0.51, 0.42), (0.58, 0.12)]
    d.polygon([(W_ * (0.5 + (x - 0.5) * 0.45), H_ * y) for x, y in pts], fill=WHITE + (255,))
    return down(im)


def ic_bell(size=120, fill=RED):
    im, d = canvas(size, size)
    s = size * Q
    d.ellipse([0, 0, s - 1, s - 1], fill=fill + (255,))
    c = s / 2
    d.ellipse([c - 0.2 * s, 0.22 * s, c + 0.2 * s, 0.6 * s], fill=WHITE + (255,))
    d.rectangle([c - 0.2 * s, 0.42 * s, c + 0.2 * s, 0.64 * s], fill=WHITE + (255,))
    d.rounded_rectangle([c - 0.29 * s, 0.6 * s, c + 0.29 * s, 0.69 * s], radius=0.04 * s, fill=WHITE + (255,))
    d.ellipse([c - 0.07 * s, 0.68 * s, c + 0.07 * s, 0.8 * s], fill=WHITE + (255,))
    d.ellipse([c - 0.045 * s, 0.16 * s, c + 0.045 * s, 0.25 * s], fill=WHITE + (255,))
    return down(im)


def ic_person(size=200, col=WHITE):
    im, d = canvas(size, size)
    s = size * Q
    w = int(0.11 * s)
    c = col + (255,)

    def L(*pts):
        P = [(x * s, y * s) for x, y in pts]
        d.line(P, fill=c, width=w, joint='curve')
        for x, y in (P[0], P[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    r = 0.085 * s
    d.ellipse([0.56 * s - r, 0.14 * s - r, 0.56 * s + r, 0.14 * s + r], fill=c)
    L((0.53, 0.29), (0.47, 0.55))
    L((0.53, 0.32), (0.66, 0.43), (0.74, 0.36))
    L((0.51, 0.32), (0.40, 0.42), (0.33, 0.52))
    L((0.47, 0.55), (0.58, 0.71), (0.56, 0.9))
    L((0.47, 0.55), (0.38, 0.72), (0.27, 0.86))
    return down(im)


def ic_photo(w=300, h=360):
    im, d = canvas(w, h)
    W_, H_ = w * Q, h * Q
    d.rounded_rectangle([0, 0, W_ - 1, H_ - 1], radius=0.07 * W_, fill=(250, 251, 253, 255))
    x0, y0, x1, y1 = 0.08 * W_, 0.07 * H_, 0.92 * W_, 0.72 * H_
    d.rounded_rectangle([x0, y0, x1, y1], radius=0.04 * W_, fill=(214, 222, 234, 255))
    d.polygon([(x0, y1), (x0 + 0.33 * (x1 - x0), y0 + 0.38 * (y1 - y0)), (x0 + 0.62 * (x1 - x0), y1)], fill=(160, 172, 192, 255))
    d.polygon([(x0 + 0.35 * (x1 - x0), y1), (x0 + 0.68 * (x1 - x0), y0 + 0.5 * (y1 - y0)), (x1, y1)], fill=(140, 152, 175, 255))
    r = 0.09 * W_
    d.ellipse([x1 - 0.3 * (x1 - x0) - r, y0 + 0.22 * (y1 - y0) - r, x1 - 0.3 * (x1 - x0) + r, y0 + 0.22 * (y1 - y0) + r], fill=(238, 242, 248, 255))
    for yy, ww in ((0.8, 0.8), (0.89, 0.55)):
        d.rounded_rectangle([0.1 * W_, yy * H_, (0.1 + ww * 0.8) * W_, (yy + 0.04) * H_], radius=0.02 * H_, fill=(205, 212, 224, 255))
    return down(im)


def pill_img(s, size=54, fill=NAVY, outline=BLUE, fg=WHITE, dot=None, padx=36):
    tw = text_w(s, size)
    ph = size * 1.7
    pw = tw + 2 * padx + (size * 0.75 if dot else 0)
    im, d = canvas(pw + 8, ph + 8)
    o = 4 * Q
    d.rounded_rectangle([o, o, o + pw * Q, o + ph * Q], radius=ph * Q / 2, fill=fill + (240,), outline=outline + (255,), width=int(3.5 * Q))
    x_text = o + (pw * Q) / 2
    if dot:
        r = size * 0.22 * Q
        dx = o + (padx * 0.8 + size * 0.2) * Q
        d.ellipse([dx - r, o + ph * Q / 2 - r, dx + r, o + ph * Q / 2 + r], fill=dot + (255,))
        x_text += size * 0.36 * Q
    text(d, (x_text, o + ph * Q / 2 + 3 * Q), s, int(size * Q), fill=fg)
    return down(im)


def label_img(s, size=46, fg=WHITE):
    tw = text_w(s, size)
    im, d = canvas(tw + 30, size * 1.6)
    text(d, ((tw + 30) * Q / 2, size * 0.8 * Q), s, int(size * Q), fill=fg, stroke=int(5 * Q), stroke_fill=NAVY)
    return down(im)


# ---------- scenes pieces ----------
def clock_img(t, size=230):
    """bedside alarm clock digits «03:00» (red glow), colon blinks."""
    colon = (t % 1.0) < 0.6
    s = '03:00' if colon else '03 00'
    tw = text_w('03:00', size, 'ExtraBold')
    im, d = canvas(tw + 80, size * 1.3)
    text(d, ((tw + 80) * Q / 2, size * 0.68 * Q), s, int(size * Q), fill=(255, 92, 64), weight='ExtraBold')
    return glow(pad(down(im), 50), 18, 1.3, (255, 70, 40))


def notif_img(title='تنبيه: كاين حركة', sub='الكاميرا · دروك'):
    w, h = 760, 170
    im, d = canvas(w, h)
    d.rounded_rectangle([0, 0, w * Q - 1, h * Q - 1], radius=36 * Q, fill=(16, 32, 58, 235), outline=BLUE + (255,), width=4 * Q)
    bell = ic_bell(108)
    big = bell.resize((bell.width * Q, bell.height * Q), Image.LANCZOS)
    im.alpha_composite(big, (int((w - 40 - 108) * Q), int((h - 108) / 2 * Q)))
    text(d, ((w - 180) * Q, 62 * Q), title, 50 * Q, anchor='rm')
    text(d, ((w - 180) * Q, 120 * Q), sub, 36 * Q, fill=(170, 190, 220), anchor='rm')
    return down(im)


def site_bg():
    """night building site: crane + concrete skeleton as dark silhouettes against a glowing horizon (city light),
    with a cold rim light on their edges so they read on a phone screen."""
    if 'site' not in _cache:
        yy = np.linspace(0, 1, H)[:, None, None]
        top, bot = np.array([4, 10, 24.0]), np.array([30, 54, 96.0])
        g = top * (1 - yy) + bot * yy
        y = np.arange(H)[:, None, None]
        g = g + np.exp(-((y - 1400) / 300.0) ** 2) * np.array([46, 62, 92.0])
        im = Image.fromarray(np.repeat(g, W, 1).clip(0, 255).astype(np.uint8), 'RGB')
        _, stars = night_sky(7)
        sil = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(sil)
        # skeleton building (left): floors + columns
        for i in range(5):
            y0 = 1450 - i * 120
            d.rectangle([90, y0 - 16, 600, y0], fill=255)
        for x in (100, 230, 360, 490, 586):
            d.rectangle([x, 970, x + 16, 1450], fill=255)
        # crane (right): mast, jib, counter-jib, cables, hook
        d.rectangle([760, 520, 800, 1450], fill=255)
        for y0 in range(540, 1440, 60):
            d.line([(760, y0), (800, y0 + 60)], fill=255, width=5)
        d.rectangle([250, 500, 1060, 532], fill=255)
        d.polygon([(780, 420), (758, 500), (802, 500)], fill=255)
        d.line([(780, 420), (300, 505)], fill=255, width=5)
        d.line([(780, 420), (1040, 505)], fill=255, width=5)
        d.rectangle([930, 532, 1040, 602], fill=255)
        d.line([(430, 532), (430, 900)], fill=255, width=4)
        d.rectangle([412, 900, 448, 944], fill=255)
        d.rectangle([0, 1450, W, H], fill=255)
        # rim light: the silhouette edge, offset up-left, in cold blue
        edge = sil.filter(ImageFilter.MaxFilter(5))
        rim = Image.fromarray(np.clip(np.asarray(edge, np.int16) - np.asarray(sil.transform(sil.size, Image.AFFINE, (1, 0, 3, 0, 1, 3)), np.int16), 0, 255).astype(np.uint8), 'L')
        dark = Image.new('RGB', (W, H), (5, 10, 20))
        im.paste(dark, (0, 0), sil)
        im.paste(Image.new('RGB', (W, H), (92, 132, 196)), (0, 0), rim.point(lambda v: int(v * 0.8)))
        # ground line
        ImageDraw.Draw(im).rectangle([0, 1450, W, 1454], fill=(60, 92, 140))
        _cache['site'] = (im, stars)
    im, stars = _cache['site']
    return im.copy(), stars


def bullet_cam(scale=1.0, led=True, dim=0.0):
    """generic wired bullet camera (pointing left), mount on the right. returns RGBA."""
    w, h = 640, 330
    im, d = canvas(w, h)

    def P(x, y):
        return (x * Q, y * Q)
    body = (236, 240, 246)
    # mount
    d.rectangle([*P(430, 150), *P(470, 300)], fill=(150, 160, 176, 255))
    d.rounded_rectangle([*P(390, 290), *P(600, 320)], radius=8 * Q, fill=(120, 130, 148, 255))
    # body (cylinder) + hood
    d.rounded_rectangle([*P(120, 70), *P(520, 200)], radius=60 * Q, fill=body + (255,))
    d.rectangle([*P(120, 70), *P(330, 200)], fill=body + (255,))
    d.rounded_rectangle([*P(70, 50), *P(260, 210)], radius=22 * Q, fill=(250, 252, 255, 255))
    d.rectangle([*P(120, 182), *P(520, 200)], fill=(205, 212, 224, 255))
    # lens
    d.ellipse([*P(48, 82), *P(158, 192)], fill=(24, 30, 44, 255))
    d.ellipse([*P(70, 104), *P(136, 170)], fill=(36, 68, 120, 255))
    d.ellipse([*P(84, 112), *P(104, 132)], fill=(170, 210, 255, 220))
    if led:
        d.ellipse([*P(190, 168), *P(210, 188)], fill=RED + (255,))
    out = down(im)
    if dim > 0:
        dark = Image.new('RGBA', out.size, (5, 10, 20, 0))
        dark.putalpha(out.getchannel('A').point(lambda v: int(v * dim * 0.78)))
        out.alpha_composite(dark)
    if scale != 1:
        out = out.resize((round(out.width * scale), round(out.height * scale)), Image.LANCZOS)
    return out


def crt_off(frame, k):
    """old-TV switch-off: the picture collapses to a bright line, then to a dot. k: 0 -> 1."""
    out = Image.new('RGB', (W, H), (0, 0, 0))
    src = frame.convert('RGB')
    k1, k2 = ease(k / 0.55), ease((k - 0.55) / 0.35)
    sy = max(0.006, 1 - k1)
    sx = max(0.004, 1 - k2)
    if k >= 0.95:
        return out
    w, h = max(2, int(W * sx)), max(2, int(H * sy))
    im = src.resize((w, h), Image.BILINEAR)
    bright = Image.new('RGB', (w, h), (235, 245, 255))
    im = Image.blend(im, bright, min(1, k1 * 1.1))
    out.paste(im, ((W - w) // 2, (H - h) // 2))
    return out
