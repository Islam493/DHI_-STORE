#!/usr/bin/env python3
"""4G solar camera (okam-pro-4g-solar-dual): «طريقة الاستعمال» for the product page.

  * a silent how-to video (1080×1920, ~47 s: captions + light sound effects, no voice, no music)
  * the guide images (flow 720×900, steps 600×600, power, poster) in public/guides/okam-pro-4g-solar-dual/

Everything comes from the owner's own shop clips (DHI_WORK/okam4g/clip1..7.mp4, 1080×1920) plus drawn diagrams where
there is no footage. Facts only from the footage and the owner:
  clip5  a 4G SIM (Ooredoo) + the V380 Pro page on Play Store      clip4  the SIM goes under a cover on the black head
  clip6  two live views at once, PTZ by swiping, the More panel     clip1  the night view on the phone
  clip2  the white light switched on from the phone                 owner  waterproof + dustproof, panel joined by its cable
The add-device step («+», QR on the camera) is a drawn diagram, never a fake screenshot. The SIM serial is blurred.
Drawing helpers (text, cards, badges, drawn phone, captions, header, sound) come from ../doorbell/howto.py.

usage: python3 guide.py [all|video|images]     (DHI_WORK as in ../doorbell/build.py; DHI_GUIDE_OUT for the work folder)
       python3 guide.py still N T              scene N at T s -> OUT/still.png (layout checks)
"""
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'doorbell'))
import howto as D  # noqa: E402  (it imports the doorbell build.py as D.B)

B = D.B
W, H, FPS = B.W, B.H, B.FPS
NAVY, BLUE, LIGHT, WHITE = B.NAVY, B.BLUE, B.LIGHT, B.WHITE
INK, GREEN, GREY = D.INK, D.GREEN, D.GREY
SUN, SUN2 = (245, 166, 35), (255, 206, 84)
NB = D.NB
RLM = '\u200f'  # keeps Latin names in RTL order: «Mobilis، Djezzy ولا Ooredoo»
fade, ease, back, text, titles = D.fade, B.ease, B.back, D.text, D.titles

CLIPS = f'{B.S}/okam4g'
OUT = os.environ.get('DHI_GUIDE_OUT', f'{B.S}/okam4g/guide/out')
SITE = f'{B.REPO}/public/guides/okam-pro-4g-solar-dual'
ASSETS = f'{HERE}/assets'
SIM_DIGITS = (280, 545, 800, 820)  # the SIM serial in clip5 (full frame, 0-1.2 s): always blurred

# points inside the assets (pixels of kit.png / cam.png)
KIT_PLUG = (359, 685)      # the end of the panel cable
KIT_CAM = (738, 662)       # bottom of the camera's black head
KIT_PANEL = (254, 335)     # middle of the solar panel
CAM_STICKER = (208, 300)   # where the drawn QR sticker goes on cam.png (white housing)


# ---------- footage ----------
_NAT = {}


def native(c, ts):
    """one full frame (1080×1920) of clip c at ts seconds."""
    k = (c, ts)
    if k not in _NAT:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ts:.3f}', '-i', f'{CLIPS}/clip{c}.mp4', '-frames:v', '1',
                              '-vf', 'eq=contrast=1.03:saturation=1.06', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                             capture_output=True, check=True).stdout
        _NAT[k] = Image.frombuffer('RGB', (1080, 1920), raw).copy()
    return _NAT[k].copy()


def nine16(im, crop):
    if crop is None:
        return im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
    x0, y0, cw = crop
    return im.crop((x0, y0, x0 + cw, y0 + round(cw * 16 / 9))).resize((W, H), Image.LANCZOS)


def blur(im, box, r=22):
    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(r)), box[:2])
    return im


def clip(c, a, b, n, crop=None):
    """frames of clip c between a and b seconds (stretched to n frames), cropped (x0, y0, width) to 9:16."""
    speed = (b - a) / (n / FPS)
    vf = [f'setpts=(PTS-STARTPTS)/{speed:.5f}', f'fps={FPS}']
    if crop:
        x0, y0, cw = crop
        vf += [f'crop={cw}:{round(cw * 16 / 9)}:{x0}:{y0}']
    vf += [f'scale={W}:{H}:flags=lanczos', 'eq=contrast=1.03:saturation=1.06', 'tpad=stop_mode=clone:stop_duration=3',
           f'trim=end_frame={n}', 'format=rgb24']
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.25:.3f}', '-i', f'{CLIPS}/clip{c}.mp4',
                          '-an', '-vf', ','.join(vf), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    last = None
    try:
        for _ in range(n):
            buf = p.stdout.read(W * H * 3)
            if len(buf) == W * H * 3:
                last = Image.frombuffer('RGB', (W, H), buf).convert('RGBA')
            yield last.copy()
    finally:  # also when a still stops early
        p.stdout.close()
        if p.poll() is None:
            p.kill()
        p.wait()


def hold(c, ts, crop, n, s0=1.0, s1=1.06, at=(540, 960), fix=None):
    """one frame held with a slow zoom towards `at`."""
    base = native(c, ts)
    if fix:
        base = fix(base)
    base = nine16(base, crop).convert('RGBA')
    for k in range(n):
        s = s0 + (s1 - s0) * ease(k / max(1, n - 1))
        im = base.resize((int(W * s), int(H * s)), Image.BICUBIC)
        ox, oy = at[0] * s - at[0], at[1] * s - at[1]
        yield im.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))


# ---------- drawing ----------
_SP, _SZ = {}, {}


def size(name):
    if name not in _SZ:
        _SZ[name] = Image.open(f'{ASSETS}/{name}.png').size
    return _SZ[name]


def place(img, name, scale, at, s=1.0, rot=0.0, alpha=1.0):
    """product sprite (glow + shadow) centred on `at`."""
    k = (name, scale)
    if k not in _SP:
        _SP[k] = B.sprite(f'{ASSETS}/{name}.png', scale)
    spr = _SP[k]
    w, h = size(name)
    ox, oy = spr[1]
    B.put(img, spr, (ox + w / 2 * scale, oy + h / 2 * scale), at, s=s, rot=rot, alpha=alpha)


def pt(name, scale, at, p):
    """screen position of the asset pixel p when the asset is centred on `at`."""
    w, h = size(name)
    return (at[0] + (p[0] - w / 2) * scale, at[1] + (p[1] - h / 2) * scale)


def sun(img, cx, cy, r, t, alpha=1.0):
    if alpha <= 0.01:
        return
    c = int(r * 2.2)
    layer = Image.new('RGBA', (2 * c, 2 * c), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([c - r * 1.25, c - r * 1.25, c + r * 1.25, c + r * 1.25], fill=SUN2 + (90,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.25))
    d = ImageDraw.Draw(layer)
    for i in range(12):
        a = t * 0.5 + i * math.pi / 6
        d.line([(c + math.cos(a) * r * 1.3, c + math.sin(a) * r * 1.3), (c + math.cos(a) * r * 1.85, c + math.sin(a) * r * 1.85)],
               fill=SUN + (255,), width=max(3, int(r * 0.17)))
    d.ellipse([c - r, c - r, c + r, c + r], fill=SUN + (255,))
    d.ellipse([c - r * 0.74, c - r * 0.74, c + r * 0.74, c + r * 0.74], fill=SUN2 + (255,))
    img.alpha_composite(D.layer_alpha(layer, alpha), (int(cx - c), int(cy - c)))


def beams(img, a, b, t, start, spread=46, n=3, alpha=1.0):
    """sunlight from a to b: dashes running along a few parallel lines."""
    if t < start or alpha <= 0.01:
        return
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    k = fade(t, start, 0.3) * alpha
    for i in range(n):
        off = (i - (n - 1) / 2) * spread
        s = ((t - start) * 260 + i * 23) % 70 - 70
        while s < L - 30:
            s0, s1 = max(0, s), min(L - 30, s + 38)
            if s1 > s0:
                p0 = (a[0] + ux * s0 + px * off, a[1] + uy * s0 + py * off)
                p1 = (a[0] + ux * s1 + px * off, a[1] + uy * s1 + py * off)
                d.line([p0, p1], fill=SUN + (int(230 * k),), width=9)
            s += 70
    img.alpha_composite(layer)


def bezier(p0, p1, p2, n=40):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]


def panel(img, cx, cy, w, h, rot=0.0, alpha=1.0):
    """a drawn solar panel (diagram)."""
    layer = Image.new('RGBA', (int(w + 80), int(h + 80)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([40, 40, 40 + w, 40 + h], 14, fill=(214, 222, 233, 255))
    d.rounded_rectangle([52, 52, 28 + w, 28 + h], 8, fill=(22, 44, 92, 255))
    for i in range(1, 4):
        x = 52 + (w - 24) * i / 4
        d.line([(x, 52), (x, 28 + h)], fill=(120, 150, 205, 255), width=3)
    for j in range(1, 6):
        y = 52 + (h - 24) * j / 6
        d.line([(52, y), (28 + w, y)], fill=(120, 150, 205, 255), width=3)
    d.polygon([(60, 60), (60 + w * 0.35, 60), (60, 60 + h * 0.3)], fill=(255, 255, 255, 40))
    if rot:
        layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(D.layer_alpha(layer, alpha), (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def qr_sticker(img, cx, cy, s=1.0, alpha=1.0):
    if s <= 0.01:
        return
    q = 74 * s
    D.card(img, (cx - q / 2 - 12, cy - q / 2 - 12, cx + q / 2 + 12, cy + q / 2 + 12), r=10, alpha=alpha, shadow=40)
    img.alpha_composite(D.layer_alpha(D.qr_img(max(8, int(q))), alpha), (int(cx - q / 2), int(cy - q / 2)))


def label(img, s, cx, cy, ok_t, t, size=46):
    """a white label with a tick that pops at ok_t."""
    k = fade(t, ok_t - 0.25, 0.3)
    if k <= 0:
        return
    tw = D.tlen(s, D.font(size)) + 150
    D.card(img, (cx - tw / 2, cy - 52, cx + tw / 2, cy + 52), r=52, alpha=k, shadow=50)
    text(img, s, cx - 30, cy + 2, size, NAVY, 'x', k, maxw=600)
    D.check(img, cx + tw / 2 - 52, cy, back((t - ok_t) / 0.35) * 0.72)


# ---------- scenes ----------
def s_intro(img, t, T):
    k = fade(t, 0.0, 0.35)
    text(img, 'طريقة الاستعمال', 540, 380, 100, NAVY, 'x', k, dy=26 * (1 - k))
    k2 = fade(t, 0.2, 0.35)
    text(img, 'كاميرا 4G بالطاقة الشمسية', 540, 500, 56, BLUE, 'x', k2, dy=20 * (1 - k2))
    place(img, 'kit', 0.95, (540, 1060), s=max(0.01, back((t - 0.15) / 0.5)))
    if t > 0.9:
        B.pill(img, 'ساهلة: 6 خطوات وخلاص', 540, 1560, size=50, alpha=fade(t, 0.9, 0.3), scale=0.9 + 0.1 * back((t - 0.9) / 0.35))


def s_panel(img, t, T):
    titles(img, t, '3', 'اربط اللوحة الشمسية', 'بالخيط اللي يجي معاها، والشمس تشارجي الباتري')
    at, sc = (540, 1090), 0.95
    sun(img, 104, 640, 50, t, fade(t, 2.0, 0.4))
    beams(img, (160, 700), pt('kit', sc, at, KIT_PANEL), t, 2.2, alpha=fade(t, 2.2, 0.3))
    place(img, 'kit', sc, at, s=max(0.01, back((t - 0.1) / 0.45)))
    if t < 0.6:
        return
    a, b = pt('kit', sc, at, KIT_PLUG), pt('kit', sc, at, KIT_CAM)
    path = bezier(a, ((a[0] + b[0]) / 2, max(a[1], b[1]) + 120), b)
    u = ease((t - 0.7) / 1.0)
    m = max(2, int(len(path) * u))
    d = ImageDraw.Draw(img)
    d.line(path[:m], fill=(20, 24, 30, 255), width=14, joint='curve')
    d.line(path[:m], fill=(70, 78, 92, 255), width=5, joint='curve')
    hx, hy = path[m - 1]
    if u < 1:
        d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], fill=BLUE + (255,))
    else:  # current flowing to the camera
        for j in range(3):
            v = ((t - 1.75) * 0.9 + j / 3) % 1.0
            x, y = path[int(v * (len(path) - 1))]
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=SUN2 + (255,), outline=SUN + (255,), width=3)
        D.check(img, b[0] + 70, b[1] - 10, back((t - 1.75) / 0.35) * 0.8)
    if t > 2.7:
        B.pill(img, 'ما تحتاج حتى خيط تاع الضو من الدار', 540, 1700, size=44, alpha=fade(t, 2.7, 0.3))


def s_add(img, t, T):
    titles(img, t, '5', 'زيد الكاميرا فالتطبيق', f'حل V380{NB}Pro، اضغط «+» وسكاني الكود QR اللي على الكاميرا')
    k = fade(t, 0.2, 0.3)
    sx0, sy0, sx1, sy1 = D.phone(img, 330, 1180, 400, 760, alpha=k)
    at, sc = (810, 1130), 0.66
    place(img, 'cam', sc, at, s=max(0.01, back((t - 0.25) / 0.45)))
    st = pt('cam', sc, at, CAM_STICKER)
    qr_sticker(img, st[0], st[1], back((t - 0.6) / 0.35))
    if k < 0.98:
        return
    d = ImageDraw.Draw(img)
    cx = (sx0 + sx1) / 2
    d.text((sx0 + 34, sy0 + 92), 'V380 Pro', font=D.font(34), fill=NAVY, anchor='lm')
    if t < 1.55:  # the app home: «+» top right
        px, py = sx1 - 64, sy0 + 92
        d.ellipse([px - 38, py - 38, px + 38, py + 38], fill=BLUE + (255,))
        d.line([(px - 18, py), (px + 18, py)], fill=WHITE, width=9)
        d.line([(px, py - 18), (px, py + 18)], fill=WHITE, width=9)
        D.ripple(img, px, py, t, 0.75, rmax=70)
        for i in range(3):
            d.rounded_rectangle([sx0 + 30, sy0 + 170 + i * 150, sx1 - 30, sy0 + 290 + i * 150], 22, fill=(228, 236, 248, 255))
        return
    # scanning: dark viewfinder with corner marks, the code, a moving line
    vx0, vy0, vx1, vy1 = sx0 + 24, sy0 + 150, sx1 - 24, sy1 - 110
    d.rounded_rectangle([vx0, vy0, vx1, vy1], 24, fill=(26, 32, 44, 255))
    q = 190
    qx, qy = cx - q / 2, (vy0 + vy1) / 2 - q / 2 - 20
    if t > 1.9:
        img.alpha_composite(D.qr_img(q), (int(qx), int(qy)))
    for (ex, ey, sx, sy) in ((qx - 22, qy - 22, 1, 1), (qx + q + 22, qy - 22, -1, 1), (qx - 22, qy + q + 22, 1, -1), (qx + q + 22, qy + q + 22, -1, -1)):
        d.line([(ex, ey), (ex + 46 * sx, ey)], fill=BLUE + (255,), width=8)
        d.line([(ex, ey), (ex, ey + 46 * sy)], fill=BLUE + (255,), width=8)
    if t < 3.0:
        yy = qy + (q * (0.5 + 0.5 * math.sin((t - 1.55) * 4)))
        d.line([(qx - 10, yy), (qx + q + 10, yy)], fill=LIGHT + (255,), width=5)
        g = 0.55 + 0.45 * math.sin(t * 10)
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon([(sx1 - 8, sy0 + 260), (sx1 - 8, sy1 - 260), st], fill=LIGHT + (int(100 * g),))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))
    else:
        D.check(img, cx, qy + q / 2, back((t - 3.0) / 0.35) * 1.3)
        text(img, 'تزادت!', cx, vy1 - 70, 50, GREEN, 'x', fade(t, 3.1, 0.25))
    if t > 3.2:
        B.pill(img, 'تبّع الخطوات اللي يقولك التطبيق', 540, 1730, size=42, alpha=fade(t, 3.2, 0.3))


def s_mount(img, t, T):
    titles(img, t, '6', 'ركّبها فالعالي', 'واللوحة فبلاصة تضربها الشمس نهار كامل، بلا ظل')
    d = ImageDraw.Draw(img)
    k = fade(t, 0.15, 0.3)
    d.rounded_rectangle([90, 1560, 990, 1578], 9, fill=(203, 213, 225, int(255 * k)))
    d.rounded_rectangle([744, 720, 776, 1566], 12, fill=(148, 163, 184, int(255 * k)))
    sun(img, 175, 760, 62, t, fade(t, 0.9, 0.4))
    panel(img, 760, 760, 250, 320, rot=18, alpha=fade(t, 0.35, 0.3))
    beams(img, (245, 800), (700, 790), t, 1.1, spread=60, alpha=fade(t, 1.1, 0.3))
    place(img, 'cam', 0.5, (632, 1110), s=max(0.01, back((t - 0.55) / 0.45)))
    if t > 0.75:  # the arm to the pole
        d.rounded_rectangle([706, 1004, 760, 1022], 7, fill=(100, 116, 139, int(255 * fade(t, 0.75, 0.2))))
    if t > 1.7:  # height arrow
        kk = fade(t, 1.7, 0.3)
        x = 862
        d.line([(x, 1540), (x, 1060)], fill=NAVY + (int(255 * kk),), width=8)
        for yy, sg in ((1060, 1), (1540, -1)):
            d.polygon([(x, yy), (x - 22, yy + 32 * sg), (x + 22, yy + 32 * sg)], fill=NAVY + (int(255 * kk),))
        text(img, 'فالعالي', 966, 1300, 42, NAVY, 'x', kk, maxw=220)
    if t > 1.2:
        B.pill(img, 'اللوحة مقابلة الشمس، بلا ظل', 540, 1680, size=44, alpha=fade(t, 1.2, 0.3))
    if t > 2.3:
        B.pill(img, 'الكاميرا فالعالي: تشوف البلاصة كاملة', 540, 1790, size=40, alpha=fade(t, 2.3, 0.3))


_RAIN = np.random.default_rng(5).random((46, 3))
_DUST = np.random.default_rng(9).random((40, 4))


def s_weather(img, t, T):
    titles(img, t, '', 'ضد الماء والغبار', 'تتركّب برّا: تقعد تحرس فالشتا، فالشمس وفالريح')
    place(img, 'cam', 0.82, (540, 1110), s=max(0.01, back((t - 0.1) / 0.45)))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    kr = fade(t, 0.3, 0.4)
    for x, y0, sp in _RAIN:  # rain on the left
        y = 640 + ((y0 * 900 + (t * (900 + 300 * sp))) % 900)
        xx = 110 + x * 360 - (y - 640) * 0.18
        d.line([(xx, y), (xx - 9, y + 44)], fill=(96, 165, 250, int(220 * kr)), width=6)
    kd = fade(t, 0.6, 0.4)
    for x0, y0, sp, r in _DUST:  # dust drifting on the right
        x = 990 - ((x0 * 420 + t * (120 + 140 * sp)) % 420)
        y = 700 + y0 * 820 + 18 * math.sin(t * 2 + x0 * 9)
        rr = 4 + r * 6
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(180, 140, 92, int(200 * kd)))
    img.alpha_composite(layer)
    label(img, 'ضد الماء', 290, 1620, 1.2, t)
    label(img, 'ضد الغبار', 790, 1620, 1.7, t)


def s_tips(img, t, T):
    titles(img, t, '', 'نصائح مهمة', '')
    rows = [('الشريحة لازم فيها الأنترنت', BLUE), ('شوف التغطية 4G فالبلاصة قبل', BLUE),
            ('اللوحة مقابلة الشمس، بلا ظل', SUN), ('سكّر الغطا تاع الشريحة مليح', GREEN)]
    for i, (s, col) in enumerate(rows):
        D.status_row(img, 700 + i * 190, col, s, t, 0.35 + i * 0.55)
    if t > 2.6:
        B.pill(img, 'إذا الشريحة فيها كود PIN، نحّيه قبل', 540, 1560, size=42, alpha=fade(t, 2.6, 0.3))


def s_cta(img, t, T):
    logo = Image.open(B.LOGO).convert('RGBA')
    s = back(t / 0.45)
    if s > 0.02:
        lg = logo.resize((int(380 * s), int(380 * s)), Image.LANCZOS)
        img.alpha_composite(lg, (int(540 - lg.width / 2), int(700 - lg.height / 2)))
    k = fade(t, 0.3, 0.3)
    text(img, 'كاميرا 4G بالطاقة الشمسية', 540, 1010, 68, NAVY, 'x', k, dy=20 * (1 - k))
    text(img, 'تحرس رزقك… وانت تشوف من تيليفونك', 540, 1110, 46, INK, 'b', k)
    if t > 0.7:
        B.pill(img, 'اطلب درك · الدفع عند الاستلام', 540, 1330, size=52, alpha=fade(t, 0.7, 0.25), scale=0.92 + 0.08 * back((t - 0.7) / 0.35))
        B.arrow(img, t, y=1470)


def on_footage(cap):
    def draw(img, t, T):
        D.caption(img, t, *cap)
    return draw


def scenes():
    sim = lambda im: blur(im, SIM_DIGITS)  # noqa: E731
    return [
        (2.6, None, s_intro, [(0.2, 'pop', 0)]),
        (3.0, lambda n: hold(5, 0.45, None, n, 1.0, 1.07, (540, 900), fix=sim),
         on_footage(('1', 'حضّر شريحة 4G فيها الأنترنت', f'Mobilis{RLM}، Djezzy{RLM} ولا Ooredoo', 'top')), [(0.1, 'pop', -2)]),
        (3.8, lambda n: clip(4, 3.3, 6.9, n, (60, 300, 900)),
         on_footage(('2', 'دخّل الشريحة فالكاميرا', 'تحت الراس الكحلة كاين غطا: حلّو، دخّل الشريحة وسكّرو مليح', 'bottom')),
         [(0.1, 'pop', -2)]),
        (4.2, None, s_panel, [(0.15, 'pop', 0), (1.75, 'check', 0), (2.0, 'pop', -4)]),
        (3.0, lambda n: hold(5, 3.894, (150, 620, 480), n, 1.0, 1.04, (540, 300)),
         on_footage(('4', f'نزّل تطبيق V380{NB}Pro', f'من Play{NB}Store ولا App{NB}Store، بلاش', 'bottom')), [(0.1, 'pop', -2)]),
        (4.4, None, s_add, [(0.3, 'pop', -2), (0.75, 'pop', 0), (1.9, 'tick', 0), (3.0, 'check', 0)]),
        (4.0, None, s_mount, [(0.6, 'pop', -2), (1.2, 'pop', -4), (2.3, 'pop', -4)]),
        (3.0, lambda n: clip(6, 0.0, 2.0, n),
         on_footage(('', 'تشوف بالزوج عدسات', 'الثابتة واللي تدور، فنفس الوقت', 'bottom')), []),
        (2.8, lambda n: clip(6, 2.0, 3.9, n), on_footage(('', 'تدوّرها بصبعك', 'تمسح على التصويرة، والعدسة تدور', 'bottom')), []),
        (3.0, lambda n: clip(1, 0.6, 3.4, n, (170, 200, 740)), on_footage(('', 'وحتى فالليل تشوف', 'رؤية ليلية', 'bottom')), []),
        (3.0, lambda n: clip(2, 0.3, 2.9, n), on_footage(('', 'تشعل الضو من تيليفونك', f'Light{NB}control فالتطبيق', 'top')),
         [(0.55, 'tick', -2)]),
        (3.4, None, s_weather, [(0.15, 'pop', 0), (1.2, 'check', -2), (1.7, 'check', -2)]),
        (4.0, None, s_tips, [(0.35, 'pop', -4), (0.9, 'pop', -4), (1.45, 'pop', -4), (2.0, 'pop', -4)]),
        (2.6, None, s_cta, [(0.1, 'pop', 0)]),
    ]


def render_frame(i, t, header=True, total=None, t0=0.0, bare=False):
    """scene i at local time t on the brand background (diagram scenes) or its footage frame.
    bare: without the step title (the page prints the title next to the image)."""
    global titles
    dur, bg, draw, _sfx = scenes()[i]
    if bg is None:
        img = B.brand_bg().convert('RGBA')
    else:
        n = max(1, B.F(dur))
        k = min(n - 1, int(round(t * FPS)))
        for j, im in enumerate(bg(n)):
            if j == k:
                img = im
                break
    keep = titles
    if bare:
        titles = lambda *a, **k: None  # noqa: E731
    try:
        draw(img, t, dur)
    finally:
        titles = keep
    if header:
        D.header(img)
    if total:
        D.progress(img, (t0 + t) / total)
    return img


# ---------- video ----------
def video():
    os.makedirs(OUT, exist_ok=True)
    sc = scenes()
    total = sum(s[0] for s in sc)
    raw = f'{OUT}/howto_v.mp4'
    wr = B.Writer(raw)
    t0, events = 0.0, []
    for i, (dur, bg, draw, sfx) in enumerate(sc):
        n = B.F(t0 + dur) - B.F(t0)
        frames = bg(n) if bg else None
        for k in range(n):
            t = k / FPS
            img = next(frames) if frames else B.brand_bg().convert('RGBA')
            draw(img, t, dur)
            D.header(img)
            D.progress(img, (t0 + t) / total)
            wr.add(img)
        if i and (bg is None) != (sc[i - 1][1] is None):
            events.append((t0, 'whoosh', -2))
        events += [(t0 + a, name, g) for a, name, g in sfx]
        print(f'scene {i}: {dur:.1f}s', flush=True)
        t0 += dur
    wr.close()
    sfx_dir = f'{OUT}/sfx'
    D.make_sfx(sfx_dir)
    silence = f'{OUT}/silence.wav'
    D.dhimix.write_wav(silence, np.zeros(int(total * D.dhimix.SR)))
    wav = f'{OUT}/howto.wav'
    D.dhimix.mix({'voice': silence, 'total': total, 'duck_db': 0,
                  'sfx': [[a, f'{sfx_dir}/{name}.wav', g] for a, name, g in sorted(events)]}, wav)
    master = f'{OUT}/DHI-كاميرا-4G-طريقة-الاستعمال.mp4'
    B.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow',
           '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', master])
    os.makedirs(SITE, exist_ok=True)
    B.run(['ffmpeg', '-v', 'error', '-y', '-i', master, '-vf', 'scale=720:1280:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow',
           '-crf', '27', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '32k', '-ac', '1', '-movflags', '+faststart', f'{SITE}/how-to.mp4'])
    print(master, f'{total:.1f}s')


# ---------- page images ----------
def webp(im, name, wh, q=80):
    os.makedirs(SITE, exist_ok=True)
    im = ImageEnhance.Sharpness(im.convert('RGB').resize(wh, Image.LANCZOS)).enhance(1.08)
    im.save(f'{SITE}/{name}.webp', 'WEBP', quality=q, method=6)
    print(name, wh)


def images():
    # what you can do from the phone (real app footage), 4:5
    webp(native(6, 0.3).crop((40, 0, 1000, 1200)), 'flow-1', (720, 900))
    webp(native(6, 2.2).crop((120, 180, 1000, 1280)), 'flow-2', (720, 900))
    webp(native(1, 2.0).crop((220, 300, 860, 1100)), 'flow-3', (720, 900))
    webp(native(2, 1.3).crop((150, 450, 950, 1450)), 'flow-4', (720, 900))
    # the 7 setup steps, square
    webp(blur(native(5, 0.45), SIM_DIGITS).crop((77, 450, 977, 1350)), 'step-1', (600, 600))
    webp(native(4, 5.6).crop((80, 700, 780, 1400)), 'step-2', (600, 600))
    webp(render_frame(3, 3.9, header=False, bare=True).crop((0, 560, 1080, 1640)), 'step-3', (600, 600))
    webp(native(5, 3.894).crop((150, 640, 630, 1120)), 'step-4', (600, 600))
    webp(render_frame(5, 2.5, header=False, bare=True).crop((0, 640, 1080, 1720)), 'step-5', (600, 600))
    webp(render_frame(6, 3.6, header=False, bare=True).crop((0, 540, 1080, 1620)), 'step-6', (600, 600))
    webp(native(6, 0.3).crop((40, 680, 1000, 1640)), 'step-7', (600, 600))
    # power: the kit in the sun
    img = B.brand_bg().convert('RGBA').crop((0, 420, 1080, 1500))
    sun(img, 170, 170, 70, 1.0)
    at, sc = (560, 600), 0.9
    beams(img, (245, 240), pt('kit', sc, at, KIT_PANEL), 1.0, 0.0)
    place(img, 'kit', sc, at)
    webp(img, 'power', (600, 600))
    # poster: the intro, settled
    webp(render_frame(0, 2.4), 'how-to-poster', (720, 1280), q=78)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what == 'still':
        i, t = int(sys.argv[2]), float(sys.argv[3])
        os.makedirs(OUT, exist_ok=True)
        render_frame(i, t).convert('RGB').save(f'{OUT}/still.png')
        print(f'{OUT}/still.png')
        return
    if what in ('all', 'images'):
        images()
    if what in ('all', 'video'):
        video()
    if what == 'all':
        shutil.copy(f'{SITE}/how-to-poster.webp', f'{OUT}/poster.webp')


if __name__ == '__main__':
    main()
