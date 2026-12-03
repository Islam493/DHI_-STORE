#!/usr/bin/env python3
"""Doorbell ads (3 × ~32 s): supplier footage (cropped, muted) + box/product motion stills
-> base video with the ElevenLabs voice + SFX (no music) -> DHI Motion layer (captions, chips, price, logo).
usage: python3 build.py 1|2|3          (AUDIO_ONLY=1 re-mixes the sound and keeps the rendered picture)

Work folder (not in git): DHI_WORK (default: the session scratchpad) holding
  db-ads/raw/v1.mp4         supplier demo footage (cropped under its burned-in title, muted)
  db-ads/raw/box-side.jpg   photo of the box side with the feature icons (DHI_BOX_PHOTO to override)
  db-ads/voice/sN-voice.wav ElevenLabs voice, comped + norm.sh (-14 LUFS)
Product cutouts are in assets/. Sound: tools/dhi-voice/mix.py (effects duck 15 dB under the voice, no music).
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = os.environ.get('DHI_WORK', '/tmp/claude-0/-home-user-dhi--store/e27646db-657d-5b33-84ec-8e1eedf7309b/scratchpad')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
V1 = f'{S}/db-ads/raw/v1.mp4'
BOXP = os.environ.get('DHI_BOX_PHOTO', f'{S}/db-ads/raw/box-side.jpg')
BELL, CHIME, KIT = (f'{HERE}/assets/{n}.png' for n in ('bell', 'chime', 'kit'))
LOGO = f'{REPO}/public/logo.png'
FONTS = f'{REPO}/tools/dhi-motion/fonts'
MOTION = f'{REPO}/tools/dhi-motion/dhimotion.py'
VOICE = f'{S}/db-ads/voice'
BUILD = os.environ.get('DHI_BUILD', f'{S}/db-ads/build')
DUCK_DB = 15.0  # sound effects go down this much under the voice (phone speakers mask easily)
W, H, FPS = 1080, 1920, 30
NAVY, BLUE, LIGHT, WHITE = (11, 31, 58), (47, 128, 237), (142, 197, 255), (255, 255, 255)
TOP = 330  # caption row for scenes where the phone UI fills the lower half


def F(t):
    return int(round(t * FPS))


def run(cmd):
    subprocess.run(cmd, check=True)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def back(x):  # ease-out-back
    x = min(max(x, 0.0), 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15',
                                   '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
        self.n = 0

    def add(self, im):
        self.p.stdin.write(im.convert('RGB').tobytes())
        self.n += 1

    def close(self):
        self.p.stdin.close()
        assert self.p.wait() == 0


# ---------- shared visuals ----------
_BG = None


def brand_bg():
    global _BG
    if _BG is None:
        a = np.linspace(0, 1, H)[:, None]
        top, bot = np.array([247, 250, 255.0]), np.array([208, 224, 249.0])
        g = np.zeros((H, W, 3))
        g[:] = (top * (1 - a) + bot * a)[:, None, :]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt((xx - 540) ** 2 + ((yy - 760) * 0.8) ** 2) / 700
        k = np.clip(1 - r, 0, 1) ** 2 * 0.55
        g = g * (1 - k[..., None]) + np.array([255, 255, 255.0]) * k[..., None]
        _BG = Image.fromarray(g.clip(0, 255).astype(np.uint8), 'RGB')
    return _BG.copy()


def sprite(path, scale):
    """product at `scale` with a soft blue glow and a navy drop shadow, on a padded RGBA canvas.
    returns (image, (ox, oy)) where (ox, oy) is the product's top-left inside the canvas."""
    p = Image.open(path).convert('RGBA')
    p = p.resize((max(1, round(p.width * scale)), max(1, round(p.height * scale))), Image.LANCZOS)
    pad = int(max(p.size) * 0.22) + 40
    cw, ch = p.width + 2 * pad, p.height + 2 * pad
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    glow = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([pad - 30, pad - 10, pad + p.width + 30, pad + p.height + 30], fill=BLUE + (95,))
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(pad * 0.45)))
    sh = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    a = p.getchannel('A').point(lambda v: int(v * 0.55))
    shadow = Image.new('RGBA', p.size, NAVY + (255,))
    shadow.putalpha(a)
    sh.alpha_composite(shadow, (pad + 14, pad + 26))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    canvas.alpha_composite(p, (pad, pad))
    return canvas, (pad, pad)


def put(frame, spr, anchor, at, s=1.0, rot=0.0, alpha=1.0):
    """paste sprite so that sprite pixel `anchor` (canvas coords) lands on screen point `at`, scaled by s."""
    img, _ = spr
    if abs(s - 1) > 1e-3:
        img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.BICUBIC)
    ax, ay = anchor[0] * s, anchor[1] * s
    if rot:
        cx, cy = img.width / 2, img.height / 2
        img = img.rotate(rot, resample=Image.BICUBIC, center=(ax, ay))
    if alpha < 1:
        img = img.copy()
        img.putalpha(img.getchannel('A').point(lambda v: int(v * alpha)))
    frame.alpha_composite(img, (int(round(at[0] - ax)), int(round(at[1] - ay))))


def arrow(frame, t, y=1610):
    """bouncing double chevron pointing down (towards TikTok's order button)."""
    d = ImageDraw.Draw(frame)
    off = 16 * abs(math.sin(math.pi * t / 0.55))
    for i, a in enumerate((255, 170)):
        yy = y + i * 46 + off
        pts = [(540 - 52, yy - 22), (540, yy + 22), (540 + 52, yy - 22)]
        d.line(pts, fill=WHITE + (a,), width=26, joint='curve')
        d.line(pts, fill=BLUE + (a,), width=14, joint='curve')


def pill(frame, text, cx, cy, size=50, alpha=1.0, scale=1.0):
    font = ImageFont.truetype(f'{FONTS}/Tajawal-Bold.ttf', size, layout_engine=ImageFont.Layout.RAQM)
    tw = font.getlength(text, direction='rtl', language='ar')
    pw, ph = tw + 64, size * 1.75
    layer = Image.new('RGBA', (int(pw) + 20, int(ph) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([10, 10, 10 + pw, 10 + ph], radius=ph / 2, fill=NAVY + (240,), outline=BLUE + (255,), width=4)
    d.text((10 + pw / 2, 10 + ph / 2 + 4), text, font=font, fill=WHITE, anchor='mm', direction='rtl', language='ar')
    if scale != 1:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BICUBIC)
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    frame.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


# ---------- scene renderers ----------
CROP = {  # footage crops (x0, y0, width): everything below the supplier's burned-in title (rows 353-526)
    'P': (147, 560, 765), 'RING': (100, 560, 765), 'APPHOME': (100, 560, 765), 'POPUP': (110, 560, 765),
    'LIVE': (100, 560, 765), 'HIST': (60, 560, 765),
}


def footage(path, n, a, b, crop):
    x0, y0, cw = crop
    ch = round(cw * 16 / 9)
    speed = (b - a) / (n / FPS)
    vf = [f'setpts=(PTS-STARTPTS)/{speed:.5f}']
    if speed < 0.6:
        vf.append(f'minterpolate=fps={FPS}:mi_mode=blend')
    vf += [f'fps={FPS}', f'crop={cw}:{ch}:{x0}:{y0}', f'scale={W}:{H}:flags=lanczos', 'setsar=1',
           'eq=contrast=1.04:saturation=1.08', 'tpad=stop_mode=clone:stop_duration=2', f'trim=end_frame={n}',
           'setpts=PTS-STARTPTS', 'format=yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.2:.3f}', '-i', V1, '-an', '-vf', ','.join(vf),
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-r', str(FPS), path])


_BOX = None
ICONS = {'hd': (1511, 981), 'talk': (1938, 989), 'wifi': (2373, 997), 'capture': (2816, 1005),
         'battery': (1503, 1305), 'cloud': (1927, 1313), 'notif': (2357, 1321), 'night': (2792, 1329)}


def boximg():
    global _BOX
    if _BOX is None:
        _BOX = Image.open(BOXP).convert('RGB')
    return _BOX


def box_icon(path, n, name):
    """the real box side: zoom on one feature icon, everything else dims, a blue ring pops around the icon."""
    src = boximg()
    ix, iy = ICONS[name]
    cw = 600.0
    ch = cw * H / W
    sc0 = W / cw
    x0 = min(max(ix - 540 / sc0, 0), src.width - cw)
    y0 = min(max(iy - 790 / sc0, 0), src.height - ch)
    px, py = (ix - x0) * sc0, (iy - y0) * sc0
    hw = 222 if name in ('capture', 'notif', 'cloud') else 190
    wr = Writer(path)
    for f in range(n):
        z = 1 + 0.10 * ease(f / max(1, n - 1))
        sc = sc0 * z
        sx0, sy0 = ix - px / sc, iy - py / sc
        im = src.transform((W, H), Image.AFFINE, (1 / sc, 0, sx0, 0, 1 / sc, sy0), resample=Image.BICUBIC)
        k = ease((f - 2) / 7)
        if k > 0:  # spotlight (mask drawn at 1/4 size, then upscaled)
            q = 4
            m = Image.new('L', (W // q, H // q), 0)
            ImageDraw.Draw(m).rounded_rectangle([(px - hw * sc) / q, (py - 110 * sc) / q, (px + hw * sc) / q, (py + 240 * sc) / q],
                                                radius=36 * sc / q, fill=255)
            m = m.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
            a = m.point(lambda v, k=k: int((255 - v) * 0.64 * k))
            im = Image.composite(Image.new('RGB', (W, H), NAVY), im, a)
        im = im.convert('RGBA')
        kr = (f - 3) / 8
        if kr > 0:  # ring
            s = 1 + 0.35 * (1 - back(kr))
            hs = 100 * sc * s
            al = int(255 * min(1, kr * 2))
            box = int(hs + 40)
            lay = Image.new('RGBA', (2 * box, 2 * box), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            d.rounded_rectangle([box - hs, box - hs, box + hs, box + hs], radius=hs * 0.28, outline=BLUE + (al,), width=12)
            glow = lay.filter(ImageFilter.GaussianBlur(10))
            im.alpha_composite(glow, (int(px - box), int(py - box)))
            im.alpha_composite(glow, (int(px - box), int(py - box)))
            d2 = ImageDraw.Draw(lay)
            d2.rounded_rectangle([box - hs, box - hs, box + hs, box + hs], radius=hs * 0.28, outline=LIGHT + (al,), width=5)
            im.alpha_composite(lay, (int(px - box), int(py - box)))
        wr.add(im)
    wr.close()


def box_hand(path, n):
    """the box in his hand (real photo), slow zoom-out."""
    src = boximg()
    cw = 1720.0
    x0 = 1336.0
    sc0 = W / cw
    ax, ay = 2150, 1200
    px, py = (ax - x0) * sc0, ay * sc0
    wr = Writer(path)
    for f in range(n):
        z = 1.14 - 0.14 * ease(f / max(1, n - 1))
        sc = sc0 * z
        im = src.transform((W, H), Image.AFFINE, (1 / sc, 0, ax - px / sc, 0, 1 / sc, ay - py / sc), resample=Image.BICUBIC)
        wr.add(im)
    wr.close()


def parcel_scene(path, n, check_at):
    """a parcel drops in, then a green check pops: the parcel stays with you."""
    q = 2  # draw at 2x, downsample (smooth edges)
    cw = 720
    lay = Image.new('RGBA', (cw * q, cw * q), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    o = (180, 400)  # canvas origin in screen coords

    def P(x, y):
        return ((x - o[0]) * q, (y - o[1]) * q)
    T, R, B, L = (540, 520), (800, 650), (540, 780), (280, 650)
    hgt = 300
    Lb, Bb, Rb = (L[0], L[1] + hgt), (B[0], B[1] + hgt), (R[0], R[1] + hgt)
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([*P(300, 1040), *P(800, 1130)], fill=NAVY + (120,))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))
    d.polygon([P(*L), P(*B), P(*Bb), P(*Lb)], fill=(201, 146, 90, 255))
    d.polygon([P(*B), P(*R), P(*Rb), P(*Bb)], fill=(178, 122, 67, 255))
    d.polygon([P(*T), P(*R), P(*B), P(*L)], fill=(226, 181, 126, 255))
    # tape along the flap seam and down the right face
    m1 = ((T[0] + L[0]) / 2, (T[1] + L[1]) / 2)
    m2 = ((R[0] + B[0]) / 2, (R[1] + B[1]) / 2)
    tw = 34
    d.polygon([P(m1[0] + tw, m1[1] - tw * 0.5), P(m2[0] + tw, m2[1] - tw * 0.5), P(m2[0] - tw, m2[1] + tw * 0.5), P(m1[0] - tw, m1[1] + tw * 0.5)], fill=(240, 212, 168, 255))
    d.polygon([P(m2[0] - tw, m2[1] + tw * 0.5), P(m2[0] + tw, m2[1] - tw * 0.5), P(m2[0] + tw, m2[1] - tw * 0.5 + 170), P(m2[0] - tw, m2[1] + tw * 0.5 + 170)], fill=(230, 196, 146, 255))
    # edges
    for a_, b_ in [(T, R), (R, B), (B, L), (L, T), (L, Lb), (B, Bb), (R, Rb), (Lb, Bb), (Bb, Rb)]:
        d.line([P(*a_), P(*b_)], fill=(140, 92, 48, 255), width=3 * q)
    box = lay.resize((cw, cw), Image.LANCZOS)
    # check badge
    r = 100
    cb = Image.new('RGBA', (2 * r * q + 40, 2 * r * q + 40), (0, 0, 0, 0))
    dc = ImageDraw.Draw(cb)
    c0 = cb.width / 2
    dc.ellipse([c0 - r * q - 10, c0 - r * q - 10, c0 + r * q + 10, c0 + r * q + 10], fill=(255, 255, 255, 255))
    dc.ellipse([c0 - r * q, c0 - r * q, c0 + r * q, c0 + r * q], fill=(22, 163, 74, 255))
    dc.line([(c0 - 44 * q, c0 + 2 * q), (c0 - 12 * q, c0 + 34 * q), (c0 + 48 * q, c0 - 30 * q)], fill=(255, 255, 255, 255), width=22 * q, joint='curve')
    badge = cb.resize((cb.width // q, cb.height // q), Image.LANCZOS)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        fr = brand_bg().convert('RGBA')
        drop = 1 - back(t / 0.45)
        zz = 1 + 0.04 * ease(t / (n / FPS))
        bx = box.resize((int(cw * zz), int(cw * zz)), Image.BICUBIC) if zz != 1 else box
        fr.alpha_composite(bx, (int(540 - bx.width / 2 + (o[0] + cw / 2 - 540) * zz), int(o[1] - (bx.height - cw) / 2 - 220 * drop)))
        if t >= check_at:
            k = back((t - check_at) * FPS / 9)
            sz = max(1, int(badge.width * (0.3 + 0.7 * k)))
            bg_ = badge.resize((sz, sz), Image.BICUBIC)
            fr.alpha_composite(bg_, (int(770 - sz / 2), int(520 - sz / 2)))
            ph = (t - check_at) / 0.5
            if ph < 1:
                rr = 110 + 90 * ph
                ImageDraw.Draw(fr).ellipse([770 - rr, 520 - rr, 770 + rr, 520 + rr], outline=(22, 163, 74, int(220 * (1 - ph))), width=8)
        wr.add(fr)
    wr.close()


def door_still(path, n):
    """the bell on the door (frame from the footage, no finger), slow push-in."""
    png = f'{BUILD}/door_frame.png'
    if not os.path.exists(png):
        run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.6', '-i', V1, '-frames:v', '1', png])
    src = Image.open(png).convert('RGB')
    x0, y0, cw = 251.0, 560.0, 700.0
    sc0 = W / cw
    ax, ay = 601, 998
    px, py = (ax - x0) * sc0, (ay - y0) * sc0
    wr = Writer(path)
    for f in range(n):
        z = 1 + 0.10 * ease(f / max(1, n - 1))
        sc = sc0 * z
        im = src.transform((W, H), Image.AFFINE, (1 / sc, 0, ax - px / sc, 0, 1 / sc, ay - py / sc), resample=Image.BICUBIC)
        wr.add(im)
    wr.close()


def hero(path, n, lens=False):
    """the bell pops in on the brand background; lens=True pushes in towards the camera with a scan pulse."""
    k0 = 900 / 748
    spr = sprite(BELL, k0)
    ox, oy = spr[1]
    lx, ly = 255, 245  # lens in bell.png
    cy = 880
    anchor = (ox + lx * k0, oy + ly * k0)
    at = (540 + (lx - 225) * k0, cy + (ly - 374) * k0)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        pop = 0.55 + 0.45 * back((f + 1) / 9)
        z = (1 + 0.32 * ease(f / max(1, n - 1))) if lens else (1 + 0.05 * ease(f / max(1, n - 1)))
        fr = brand_bg().convert('RGBA')
        put(fr, spr, anchor, at, s=pop * z)
        if lens and f > 6:
            d = ImageDraw.Draw(fr)
            for j in range(2):
                ph = ((t - 0.2) / 0.7 + j * 0.5) % 1
                r = (60 + 150 * ph) * z
                d.ellipse([at[0] - r, at[1] - r, at[0] + r, at[1] + r], outline=BLUE + (int(230 * (1 - ph)),), width=8)
        if f < 6:  # flash
            fl = Image.new('RGBA', (W, H), (255, 255, 255, int(150 * (1 - f / 6))))
            fr.alpha_composite(fl)
        wr.add(fr)
    wr.close()


def chime_scene(path, n, ring_at):
    """outside: the bell sends the ring over the air; inside: the chime rings (wobble + sound waves)."""
    kb, kc = 600 / 748, 400 / 320
    sb, sc = sprite(BELL, kb), sprite(CHIME, kc)
    ab = (sb[1][0] + 225 * kb, sb[1][1] + 374 * kb)
    ac = (sc[1][0] + 160 * kc, sc[1][1] + 127 * kc)
    pb, pc = (265, 800), (770, 840)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        z = 1 + 0.03 * ease(f / max(1, n - 1))
        fr = brand_bg().convert('RGBA')
        popb = 0.5 + 0.5 * back((f + 1) / 9)
        put(fr, sb, ab, pb, s=popb * z)
        tau = t - ring_at
        rot = 6 * math.sin(2 * math.pi * 7 * tau) * math.exp(-2.5 * tau) if 0 <= tau < 1.6 else 0
        if f >= 3:
            popc = 0.5 + 0.5 * back((f - 2) / 9)
            put(fr, sc, ac, pc, s=popc * z, rot=rot)
        d = ImageDraw.Draw(fr)
        # signal: dots jump from the bell to the chime along an arc, just before the ring
        for j in range(4):
            u = (t - (ring_at - 0.75) - j * 0.09) / 0.6
            if 0 <= u <= 1:
                x = pb[0] + 60 + (pc[0] - pb[0] - 60) * u
                y = 470 - 190 * math.sin(math.pi * u) + (560 - 470) * u
                r = 13 - j * 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=BLUE + (255 - j * 45,))
        if tau >= 0 and tau < 1.9:
            for j in range(3):
                ph = (tau - j * 0.16) / 0.75
                if 0 <= ph <= 1:
                    r = 205 + 140 * ph
                    al = int(240 * (1 - ph))
                    bx = [pc[0] - r, pc[1] - r, pc[0] + r, pc[1] + r]
                    d.arc(bx, 232, 308, fill=BLUE + (al,), width=12)
                    d.arc(bx, -32, 32, fill=BLUE + (al,), width=12)
        if t >= 0.25:
            pill(fr, 'برّا', pb[0], 1185, size=46, scale=0.6 + 0.4 * back((t - 0.25) * FPS / 8))
        if t >= 0.4:
            pill(fr, 'داخل الدار', pc[0], 1185, size=46, scale=0.6 + 0.4 * back((t - 0.4) * FPS / 8))
        wr.add(fr)
    wr.close()


def price_scene(path, n, cta_at):
    """end card: the full kit, room for the price card (DHI Motion) and a bouncing arrow."""
    k0 = 820 / 1313
    spr = sprite(KIT, k0)
    ox, oy = spr[1]
    anchor = (ox + 1313 * k0 / 2, oy + 921 * k0 / 2)
    at = (548, 610)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        pop = 0.6 + 0.4 * back((f + 1) / 10)
        z = 1 + 0.04 * ease(f / max(1, n - 1))
        fr = brand_bg().convert('RGBA')
        put(fr, spr, anchor, at, s=pop * z)
        if t >= cta_at:
            arrow(fr, t - cta_at)
        wr.add(fr)
    wr.close()


def pair_scene(path, n, label_times, move_at, cta_at):
    """offer: two bells (one for your home, one for the parents'), then they slide up for the price card."""
    k0 = 720 / 748
    spr = sprite(BELL, k0)
    ox, oy = spr[1]
    anchor = (ox + 225 * k0, oy + 374 * k0)
    labels = ['لدارك', 'لدار الوالدين']
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        m = ease((t - move_at) / 0.45)
        s_move = 1 - 0.3 * m
        cy = 790 - 250 * m
        fr = brand_bg().convert('RGBA')
        for i, cx0 in enumerate((292, 788)):
            st = i * 0.12
            pop = 0.5 + 0.5 * back((t - st) * FPS / 9 + 1 / 9) if t >= st else 0
            if pop <= 0:
                continue
            cx = 540 + (cx0 - 540) * (1 - 0.18 * m)
            put(fr, spr, anchor, (cx, cy), s=pop * s_move)
            lt = label_times[i]
            if t >= lt and m < 1:
                ls = 0.6 + 0.4 * back((t - lt) * FPS / 8)
                pill(fr, labels[i], cx, cy + 420 * s_move, size=50, alpha=1 - m, scale=ls)
        if t >= cta_at:
            arrow(fr, t - cta_at)
        wr.add(fr)
    wr.close()


# ---------- audio ----------
sys.path.insert(0, f'{REPO}/tools/dhi-voice')
import mix as dhimix  # noqa: E402


def sfx_files():
    d = f'{BUILD}/sfx'
    if not os.path.exists(f'{d}/whoosh.wav'):
        dhimix.make_sfx(d)
    return {n: f'{d}/{n}.wav' for n in ('dingdong', 'ring', 'shutter', 'whoosh')}


def mix_audio(out, voice, delay, total, events, duck_db=DUCK_DB):
    """voice + sound effects; the effects duck under the voice so no word is ever covered."""
    sfx = sfx_files()
    cfg = {'voice': voice, 'delay': delay, 'total': total, 'duck_db': duck_db,
           'sfx': [[t, sfx[name], gain] for t, name, gain in events]}
    dhimix.mix(cfg, out)


# ---------- ads ----------
# lines: (text with *keywords*, raw ElevenLabs word starts, raw end, part, caption_y or None)
# parts: offset that maps the take's own timeline to the final video (comp cut + voice delay)
ADS = {
    1: dict(
        name='DHI-جرس-1-يعيطلك', voice='s1-voice.wav', delay=0.55, total=33.2,
        parts={'A': 0.55, 'B': 0.61},
        lines=[
            ('هاد الجرس… *يعيّطلي فالتيليفون!*', [0.08, 0.32, 1.12, 1.573], 2.56, 'A', None),
            ('كي يدقو الباب،', [3.008, 3.12, 3.44], 3.92, 'A', None),
            ('يجيني *تنبيه وتصويرة*', [4.04, 4.44, 4.88], 5.44, 'A', None),
            ('تاع اللي راهو برّا.', [5.48, 5.627, 5.76, 6.16], 6.64, 'A', None),
            ('نحلّ، نشوفو،', [6.72, 7.4], 8.08, 'A', TOP),
            ('ونهدر معاه *بصوتي…*', [8.16, 8.56, 8.8], 9.52, 'A', TOP),
            ('حتى وأنا *بعيد*', [9.6, 9.96, 10.28], 10.48, 'A', TOP),
            ('*على الدار!*', [10.56, 10.72], 11.2, 'A', TOP),
            ('وكل مرة يدقو،', [11.504, 11.8, 12.04], 12.56, 'B', None),
            ('يدير *تصويرة وحدو…*', [12.6, 12.88, 13.36], 14.0, 'B', None),
            ('تعرف شكون جا', [14.16, 14.36, 14.76], 14.88, 'B', None),
            ('حتى وانت *غايب.*', [14.96, 15.28, 15.6], 16.24, 'B', None),
            ('يبان حتى *فالليل،*', [16.458, 16.64, 16.96], 17.6, 'B', None),
            ('يخدم *بالويفي* تاع الدار،', [17.68, 18.08, 18.44, 18.68], 19.12, 'B', None),
            ('*والباتري* تاعو تدوم', [19.2, 19.68, 20.0], 20.24, 'B', None),
            ('*مدة طويلة.*', [20.32, 20.68], 21.36, 'B', None),
            ('وفالدار، *الجرس اللي داخل*', [21.44, 22.24, 22.68, 23.0], 23.2, 'B', None),
            ('يرنّ *كيما العادة.*', [23.36, 23.76, 24.04], 24.72, 'B', None),
            ('*5,900 دج* برك!', [24.8, 25.76, 26.2], 26.64, 'B', None),
            ('*الدفع عند الاستلام،*', [26.72, 27.08, 27.28], 28.0, 'B', None),
            ('والتوصيل *لـ58 ولاية.*', [28.04, 28.56, 29.44], 30.16, 'B', None),
            ('*اضغط تحت…* واطلب درك!', [30.297, 30.56, 31.16, 31.6], 32.08, 'B', None),
        ],
        scenes=[  # (start, end, kind, args)
            (0.00, 1.55, 'foot', ('P', 2.60, 3.75)),
            (1.55, 3.55, 'foot', ('RING', 7.60, 9.50)),
            (3.55, 4.61, 'foot', ('APPHOME', 6.45, 7.30)),
            (4.61, 7.23, 'foot', ('POPUP', 20.80, 22.75)),
            (7.23, 9.03, 'foot', ('LIVE', 11.85, 13.30)),
            (9.03, 12.05, 'foot', ('LIVE', 14.60, 17.62)),
            (12.05, 14.65, 'foot', ('HIST', 18.00, 20.60)),
            (14.65, 17.03, 'box', 'capture'),
            (17.03, 18.25, 'box', 'night'),
            (18.25, 19.77, 'box', 'wifi'),
            (19.77, 22.01, 'box', 'battery'),
            (22.01, 25.37, 'chime', 23.97),
            (25.37, 33.20, 'price', 30.90),
        ],
        chips=[
            (1.60, 3.50, 'يرنّ تيليفونك كي يدقو'),
            (14.70, 16.98, 'يصوّر كي يدقو الجرس'),
            (17.08, 18.20, 'يبان فالليل'),
            (18.30, 19.72, 'يخدم بالويفي'),
            (19.82, 21.96, 'باتري تدوم مدة طويلة'),
            (22.06, 25.30, 'جرس داخلي يرنّ فالدار'),
        ],
        sfx=[(0.40, 'dingdong', 0), (2.88, 'ring', 6), (12.08, 'shutter', -3), (14.70, 'shutter', -4), (23.97, 'dingdong', -5)],
        price=dict(start=25.41, price='5,900 دج', sub='الدفع عند الاستلام · 58 ولاية'),
    ),
    2: dict(
        name='DHI-جرس-2-الكولي', voice='s2-voice.wav', delay=0.10, total=31.9,
        parts={'A': 0.10, 'B': 0.025},
        lines=[
            ('قدّاش من *كولي رجع…*', [0.2, 0.48, 0.64, 1.12], 1.56, 'A', None),
            ('على خاطر *ماكنتش فالدار؟*', [1.76, 1.96, 2.24, 2.64], 3.24, 'A', None),
            ('*هاد المرة لا!*', [3.52, 3.76, 4.16], 4.56, 'A', None),
            ('الليفرور *يدق الجرس،*', [4.72, 5.32, 5.6], 6.08, 'A', None),
            ('*وتيليفونك يرنّ*', [6.16, 6.92], 7.2, 'A', None),
            ('حتى وانت *فالخدمة.*', [7.32, 7.56, 7.84], 8.56, 'A', None),
            ('تشوفو، وتهدر معاه *مباشرة:*', [8.64, 9.28, 9.68, 10.0], 10.88, 'A', TOP),
            ('«سلام خويا،', [10.987, 11.28], 11.68, 'A', TOP),
            ('استناني *عشر دقايق،*', [11.8, 12.2, 12.48], 12.827, 'A', TOP),
            ('*راني جاي!»*', [12.853, 13.12], 13.78, 'A', TOP),
            ('والكولي… *ما يرجعش.*', [13.98, 14.76, 14.92], 15.55, 'A', None),
            ('*جرس الباب بالكاميرا:*', [16.138, 16.32, 16.68], 17.36, 'B', None),
            ('يخدم *بالويفي،*', [17.44, 17.84], 18.48, 'B', None),
            ('يبعثلك *تصويرة*', [18.56, 19.04], 19.44, 'B', None),
            ('كل ما يدقو،', [19.52, 19.72, 19.88], 20.4, 'B', None),
            ('يبان حتى *فالليل،*', [20.48, 20.8, 21.2], 21.68, 'B', None),
            ('*والباتري تدوم*', [21.8, 22.36], 22.64, 'B', None),
            ('*مدة طويلة.*', [22.68, 23.0], 23.68, 'B', None),
            ('*وتركّبو وحدك،*', [23.72, 24.32], 24.72, 'B', None),
            ('بلا ما تمدّ', [24.76, 24.96, 25.16], 25.36, 'B', None),
            ('*حتى خيط.*', [25.48, 25.72], 26.32, 'B', None),
            ('*5,900 دج*', [26.52, 27.36], 27.84, 'B', None),
            ('*والدفع عند الاستلام.*', [27.92, 28.36, 28.56], 29.44, 'B', None),
            ('*اضغط تحت…* واطلب درك!', [29.577, 29.88, 30.4, 30.72], 31.36, 'B', None),
        ],
        scenes=[
            (0.00, 3.40, 'foot', ('P', 0.00, 2.75)),
            (3.40, 4.75, 'hero', False),
            (4.75, 6.20, 'foot', ('P', 2.60, 3.75)),
            (6.20, 8.70, 'foot', ('RING', 7.60, 9.50)),
            (8.70, 10.60, 'foot', ('LIVE', 11.85, 13.30)),
            (10.60, 14.00, 'foot', ('LIVE', 14.50, 17.90)),
            (14.00, 16.10, 'parcel', 14.86),
            (16.10, 17.45, 'hero', True),
            (17.45, 18.55, 'box', 'wifi'),
            (18.55, 20.48, 'foot', ('HIST', 18.00, 20.00)),
            (20.48, 21.78, 'box', 'night'),
            (21.78, 23.74, 'box', 'battery'),
            (23.74, 26.47, 'door', None),
            (26.47, 31.90, 'price', 29.60),
        ],
        chips=[
            (6.25, 8.65, 'يرنّ تيليفونك حتى فالخدمة'),
            (16.15, 17.40, 'جرس الباب بالكاميرا'),
            (17.50, 18.50, 'يخدم بالويفي'),
            (18.60, 20.43, 'تصويرة كل ما يدقو'),
            (20.53, 21.73, 'يبان فالليل'),
            (21.83, 23.69, 'باتري تدوم مدة طويلة'),
        ],
        sfx=[(3.40, 'whoosh', 6), (5.13, 'dingdong', 0), (6.25, 'ring', 0), (18.60, 'shutter', -3)],
        price=dict(start=26.55, price='5,900 دج', sub='الدفع عند الاستلام · 58 ولاية'),
    ),
    3: dict(
        name='DHI-جرس-3-الوالدين', voice='s3-voice.wav', delay=0.10, total=32.3,
        parts={'A': 0.10, 'B': -0.395, 'C': 0.07},
        lines=[
            ('*الوالدة* وحدها فالدار…', [0.133, 0.68, 1.04], 1.72, 'A', None),
            ('وواحد *يدق الباب.*', [2.0, 2.4, 2.64], 3.28, 'A', None),
            ('*تحلّ ولا ما تحلّش؟*', [3.4, 3.6, 3.8, 3.92], 4.52, 'A', None),
            ('قبل ما تحلّ هي،', [4.936, 5.0, 5.12, 5.44], 5.84, 'A', None),
            ('تشوف انت *شكون*', [6.0, 6.36, 6.52], 6.72, 'A', None),
            ('*من تيليفونك…*', [6.8, 6.92], 7.68, 'A', None),
            ('وتهدر معاه *بصوتك:*', [7.72, 8.16, 8.4], 9.2, 'A', TOP),
            ('«شكون؟ *خلّيلي رقمك*', [9.227, 10.08, 10.44], 10.72, 'A', TOP),
            ('*ونعيطلك أنا.»*', [10.76, 11.24], 11.874, 'A', TOP),
            ('وتقدر *تشارك الجرس*', [12.046, 12.32, 12.72], 13.12, 'A', None),
            ('مع *خوك ولا أختك،*', [13.24, 13.4, 13.68, 13.88], 14.4, 'A', None),
            ('باش حتى هوما *يشوفو.*', [14.44, 14.64, 14.88, 15.12], 15.84, 'A', None),
            ('يبان حتى *فالليل،*', [15.92, 16.24, 16.48], 17.04, 'A', None),
            ('يخدم *بالويفي،*', [17.12, 17.44], 18.16, 'A', None),
            ('*والباتري تدوم*', [18.24, 18.72], 18.96, 'A', None),
            ('*مدة طويلة.*', [19.0, 19.32], 19.8, 'A', None),
            ('ودرك كاين *عرض:*', [20.778, 21.04, 21.52], 21.92, 'B', None),
            ('*خوذ زوج…*', [21.96, 22.24], 22.72, 'B', None),
            ('واحد *لدارك،*', [22.8, 23.04], 23.68, 'B', None),
            ('وواحد *لدار الوالدين،*', [23.72, 24.08, 24.4], 25.12, 'B', None),
            ('*10,900 دج* برك!', [25.24, 26.4, 26.8], 27.28, 'B', None),
            ('*والدفع عند الاستلام.*', [27.4, 27.8, 28.0], 28.7, 'B', None),
            ('ريّح بالك *على والديك…*', [28.537, 28.84, 29.12, 29.32], 29.92, 'C', None),
            ('*اضغط تحت* واطلب درك.', [30.0, 30.4, 30.8, 31.28], 31.76, 'C', None),
        ],
        scenes=[
            (0.00, 2.60, 'foot', ('P', 0.30, 2.90)),
            (2.60, 4.85, 'foot', ('P', 2.90, 3.75)),
            (4.85, 6.85, 'foot', ('RING', 7.60, 9.50)),
            (6.85, 8.75, 'foot', ('LIVE', 11.85, 13.30)),
            (8.75, 12.05, 'foot', ('LIVE', 14.60, 17.90)),
            (12.05, 14.05, 'box', 'notif'),
            (14.05, 16.00, 'foot', ('POPUP', 20.80, 22.75)),
            (16.00, 17.18, 'box', 'night'),
            (17.18, 18.30, 'box', 'wifi'),
            (18.30, 20.30, 'box', 'battery'),
            (20.30, 32.30, 'pair', None),
        ],
        chips=[
            (4.90, 6.80, 'تشوف شكون قبل ما تحلّ'),
            (12.10, 14.00, 'شارك الجرس مع العائلة'),
            (16.05, 17.13, 'يبان فالليل'),
            (17.23, 18.25, 'يخدم بالويفي'),
            (18.35, 20.25, 'باتري تدوم مدة طويلة'),
            (20.40, 24.50, 'عرض خاص: زوج'),
        ],
        sfx=[(2.62, 'dingdong', 0), (4.46, 'ring', 6)],
        price=dict(start=24.85, price='10,900 دج', sub='زوج · الدفع عند الاستلام'),
        pair=dict(labels=(22.645, 23.685), move=24.45, cta=30.07),
    ),
}


def build(n):
    ad = ADS[n]
    wd = f'{BUILD}/ad{n}'
    os.makedirs(wd, exist_ok=True)
    total = ad['total']
    vid = f'{wd}/base_v.mp4'
    audio_only = os.environ.get('AUDIO_ONLY') and os.path.exists(vid)  # re-mix the sound, keep the rendered picture
    # scenes -> segments (frame-exact)
    segs = []
    for i, (a, b, kind, arg) in enumerate([] if audio_only else ad['scenes']):
        nf = F(b) - F(a)
        p = f'{wd}/seg{i:02d}.mp4'
        if kind == 'foot':
            key, sa, sb = arg
            footage(p, nf, sa, sb, CROP[key])
        elif kind == 'box':
            box_icon(p, nf, arg)
        elif kind == 'boxhand':
            box_hand(p, nf)
        elif kind == 'parcel':
            parcel_scene(p, nf, arg - a)
        elif kind == 'door':
            door_still(p, nf)
        elif kind == 'hero':
            hero(p, nf, lens=arg)
        elif kind == 'chime':
            chime_scene(p, nf, arg - a)
        elif kind == 'price':
            price_scene(p, nf, arg - a)
        elif kind == 'pair':
            pr = ad['pair']
            pair_scene(p, nf, [x - a for x in pr['labels']], pr['move'] - a, pr['cta'] - a)
        segs.append(p)
        print('scene', i, kind, nf, 'frames', flush=True)
    if not audio_only:
        lst = f'{wd}/list.txt'
        open(lst, 'w').write(''.join(f"file '{p}'\n" for p in segs))
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c:v', 'libx264', '-preset', 'veryfast',
             '-crf', '15', '-pix_fmt', 'yuv420p', '-r', str(FPS), vid])
    # audio
    wav = f'{wd}/mix.wav'
    mix_audio(wav, f'{VOICE}/{ad["voice"]}', ad['delay'], total, ad['sfx'])
    base = f'{wd}/base.mkv'
    run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'pcm_s16le', '-shortest', base])
    # captions
    words, lines = [], []
    for text, starts, end, part, y in ad['lines']:
        off = ad['parts'][part]
        disp = text.split()
        assert len(disp) == len(starts), (text, len(disp), len(starts))
        for w, s in zip(disp, starts):
            words.append({'w': w.strip('*'), 's': round(s + off, 3)})
        ln = [round(starts[0] + off, 3), round(end + off, 3), text]
        if y is not None:
            ln.append(y)
        lines.append(ln)
    for ls, le, text, *_ in lines:  # every line must find exactly its own words
        hits = [x for x in words if ls - 0.15 <= x['s'] < le - 0.05]
        assert len(hits) == len(text.split()), (text, [h['w'] for h in hits])
    json.dump(words, open(f'{wd}/words.json', 'w'), ensure_ascii=False)
    out = f'{wd}/{ad["name"]}.mp4'
    cfg = {
        'video': base, 'words': f'{wd}/words.json', 'out': out, 'work': f'{wd}/motion', 'fontsdir': FONTS,
        'end': total, 'caption_y': 1400, 'caption_max_width': 800, 'caption_size': 92, 'chip_y': 250,
        'zoom': 1.06, 'lines': lines, 'chips': [list(c) for c in ad['chips']],
        'price': dict(ad['price'], end=total, y=1080),
        'logo': {'image': LOGO, 'x': 36, 'y': 120, 'size': 128, 'opacity': 0.95},
    }
    json.dump(cfg, open(f'{wd}/cfg.json', 'w'), ensure_ascii=False, indent=1)
    run(['python3', MOTION, f'{wd}/cfg.json'])
    print(out)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        build(int(a))
