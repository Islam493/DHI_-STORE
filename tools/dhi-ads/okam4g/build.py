#!/usr/bin/env python3
"""O-KAM Pro 4G solar camera ads (3 angles, ~31-35 s each):
  1 «موتور البير»   farmer / well (emotion: loss -> peace of mind)            voice Khaled (take 1, x1.05)
  2 «الساعة 3»      3 a.m. alert on a building site (tension -> control)       voice Ayyoub (take 2)
  3 «يقطع الضو»     thieves cut the power first (logic -> proof, real shop)    voice Ayyoub (take 2)
Real shop footage (original sound removed) + flat motion graphics + 2 AI stills (labelled «مشهد تمثيلي»)
-> voice + synthesized SFX + soft pads (no licensed music) -> DHI Motion (captions, chips, price, logo).

usage: python3 build.py 1 2 3              (AUDIO_ONLY=1 re-mixes the sound and keeps the rendered picture)
       python3 build.py --scene 1 7        (renders scene 7 of ad 1 alone + a contact sheet, for checks)

Work folder (not in git): DHI_WORK (default: session scratchpad)/okam4g with
  clip1..clip7.mp4   the owner's shop footage (portrait phone videos)
  cut/product.png    product cutout (camera + solar panel), ai/farmer_full.png + ai/bed_57.00.png (AI stills from his montage)
  voice/a1.wav a2.wav a3.wav   ElevenLabs voices after norm.sh (-14 LUFS); a1 is take 1 sped up x1.05 with rubberband
"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gfx as g  # noqa: E402
import sfx as fxs  # noqa: E402

_spec = importlib.util.spec_from_file_location('dbell', os.path.join(HERE, '..', 'doorbell', 'build.py'))
db = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(db)

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
S = os.environ.get('DHI_WORK', '/tmp/claude-0/-home-user-dhi--store/e27646db-657d-5b33-84ec-8e1eedf7309b/scratchpad')
OK = f'{S}/okam4g'
BUILD = os.environ.get('DHI_BUILD', f'{OK}/build')
FONTS = f'{REPO}/tools/dhi-motion/fonts'
MOTION = f'{REPO}/tools/dhi-motion/dhimotion.py'
LOGO = f'{REPO}/public/logo.png'
W, H, FPS = 1080, 1920, 30
NAVY, BLUE, LIGHT, WHITE, RED = g.NAVY, g.BLUE, g.LIGHT, g.WHITE, g.RED
STROBE_BLUE = (40, 90, 255)
F, run, Writer = db.F, db.run, db.Writer
CLIP_CROP = {1: (160, 120, 880)}  # clip1: zoom on the phone screen (the night view), the rest is black
GRADES = {'day': 'eq=contrast=1.05:saturation=1.12:brightness=0.01', 'night': 'eq=contrast=1.06', 'none': 'null'}


def clip(n):
    return f'{OK}/clip{n}.mp4'


# ---------- footage ----------
def foot_cmd(c, a, b, n, crop=None, grade='day'):
    speed = (b - a) / (n / FPS)
    vf = [f'setpts=(PTS-STARTPTS)/{speed:.5f}', f'fps={FPS}']
    crop = crop or CLIP_CROP.get(c)
    if crop:
        x0, y0, cw = crop
        vf.append(f'crop={cw}:{round(cw * 16 / 9)}:{x0}:{y0}')
    vf += [f'scale={W}:{H}:flags=lanczos', 'setsar=1', GRADES[grade], 'tpad=stop_mode=clone:stop_duration=3',
           f'trim=end_frame={n}', 'setpts=PTS-STARTPTS']
    return ['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.4:.3f}', '-i', clip(c), '-an',
            '-vf', ','.join(vf)]


def foot(path, n, c, a, b, crop=None, grade='day'):
    run(foot_cmd(c, a, b, n, crop, grade) + ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt',
                                             'yuv420p', '-r', str(FPS), path])


def frames(c, a, b, n, crop=None, grade='day'):
    p = subprocess.Popen(foot_cmd(c, a, b, n, crop, grade) + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    out = []
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        out.append(Image.frombytes('RGB', (W, H), buf))
    p.stdout.close()
    p.wait()
    while len(out) < n:
        out.append(out[-1])
    return out


def foot_fx(path, n, c, a, b, fx, grade='day'):
    wr = Writer(path)
    for f, im in enumerate(frames(c, a, b, n, grade=grade)):
        fr = im.convert('RGBA')
        fx(fr, f / FPS)
        wr.add(fr)
    wr.close()


# footage overlays (t = seconds since the scene start)
def fx_ops(times):
    names = [('Mobilis', (0, 166, 81)), ('Djezzy', (230, 30, 40)), ('Ooredoo', (237, 28, 36))]
    pills = [g.pill_img(nm, 60, dot=col, padx=30) for nm, col in names]
    gap = 14
    total = sum(p.width for p in pills) + gap * 2
    xs, x = [], 540 + total / 2
    for p in pills:  # Arabic reading order: first name on the right
        xs.append(x - p.width / 2)
        x -= p.width + gap

    def fx(fr, t):
        for p, cx, t0 in zip(pills, xs, times):
            if t >= t0:
                g.paste_c(fr, p, cx, 360, s=0.55 + 0.45 * g.back((t - t0) * FPS / 8))
    return fx


def fx_solar(_=None):
    def fx(fr, t):
        k = g.back((t - 0.05) * FPS / 9)
        g.paste_c(fr, g.ic_sun(210, ang=t * 30), 850, 480, s=max(0.01, k))
        level = 0.2 + 0.8 * g.ease((t - 0.35) / 1.2)
        g.paste_c(fr, g.ic_battery(230, 110, level), 850, 720, s=max(0.01, g.back((t - 0.2) * FPS / 9)))
        lay = Image.new('RGBA', (240, 200), (0, 0, 0, 0))  # energy dots sun -> battery
        d = ImageDraw.Draw(lay)
        for j in range(4):
            u = ((t * 1.4) + j / 4) % 1
            y = 30 + 130 * u
            d.ellipse([120 - 9, y - 9, 120 + 9, y + 9], fill=g.YELLOW + (int(255 * math.sin(math.pi * u)),))
        if t > 0.3:
            fr.alpha_composite(lay, (850 - 120, 560))
    return fx


def fx_rotate(_=None):
    def fx(fr, t):
        g.paste_c(fr, g.ic_rotate(190, ang=t * 200), 880, 600, s=max(0.01, g.back(t * FPS / 8)))
    return fx


_LIVE = {}


def fx_live(_=None):
    if not _LIVE:
        _LIVE['on'] = g.pill_img('مباشر', 42, fill=(196, 28, 36), outline=WHITE, dot=WHITE, padx=26)
        _LIVE['off'] = g.pill_img('مباشر', 42, fill=(196, 28, 36), outline=WHITE, dot=(196, 28, 36), padx=26)

    def fx(fr, t):
        g.paste_c(fr, _LIVE['on' if (t % 1.0) < 0.6 else 'off'], 160, 330)
    return fx


def fx_strobe(t_on):
    def fx(fr, t):
        if t >= t_on:
            ph = int((t - t_on) * 7) % 2
            fr.alpha_composite(g.vignette(RED if ph == 0 else STROBE_BLUE, 0.85, 0.3))
    return fx


def fx_check(t_on):
    chk = g.ic_check(190)

    def fx(fr, t):
        if t >= t_on:
            u = t - t_on
            if u < 0.6:
                lay = Image.new('RGBA', (500, 500), (0, 0, 0, 0))
                r = 100 + 130 * g.ease(u / 0.6)
                ImageDraw.Draw(lay).ellipse([250 - r, 250 - r, 250 + r, 250 + r], outline=(34, 177, 90, int(230 * (1 - u / 0.6))), width=10)
                fr.alpha_composite(lay, (880 - 250, 600 - 250))
            g.paste_c(fr, chk, 880, 600, s=max(0.01, 0.4 + 0.6 * g.back(u * FPS / 9)))
    return fx


FX = {'ops': fx_ops, 'solar': fx_solar, 'rotate': fx_rotate, 'live': fx_live, 'strobe': fx_strobe, 'check': fx_check}


# ---------- the phone app (clip6), stabilized on the buttons, with taps ----------
APP_REF_T, APP_ALARM, APP_LIGHT, APP_Z, APP_C = 6.0, (254, 1100), (444, 1100), 1.2, (540, 980)


def _ncc_track(grays, ref):
    cx, cy = APP_ALARM
    r = 60
    tpl = ref[cy - r:cy + r, cx - r:cx + r]
    tpl = (tpl - tpl.mean()) / tpl.std()

    def score(fr, dx, dy):
        p = fr[cy + dy - r:cy + dy + r, cx + dx - r:cx + dx + r]
        if p.shape != tpl.shape:
            return -9
        return float(((p - p.mean()) / (p.std() + 1e-6) * tpl).mean())
    out, pos = [], None
    for fr in grays:
        if pos is None:
            cands = [(dx, dy) for dy in range(-96, 97, 4) for dx in range(-96, 97, 4)]
        else:
            cands = [(pos[0] + dx, pos[1] + dy) for dy in range(-20, 21, 2) for dx in range(-20, 21, 2)]
        best = max(cands, key=lambda c: score(fr, *c))
        best = max([(best[0] + dx, best[1] + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], key=lambda c: score(fr, *c))
        out.append(best)
        pos = best
    a = np.array(out, float)
    k = 5
    sm = np.array([a[max(0, i - k // 2):i + k // 2 + 1].mean(0) for i in range(len(a))])
    return sm


def app_scene(path, n, a, b, taps):
    """taps: [(t since scene start, 'light'|'alarm')]. The crop follows the phone, so the buttons stay still."""
    refp = f'{BUILD}/app_ref.png'
    if not os.path.exists(refp):
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(APP_REF_T), '-i', clip(6), '-frames:v', '1', refp])
    ref = np.asarray(Image.open(refp).convert('L'), np.float32)
    ims = frames(6, a, b, n)
    offs = _ncc_track([np.asarray(im.convert('L'), np.float32) for im in ims], ref)
    z = APP_Z
    scr = {k: ((p[0] - APP_C[0]) * z + W / 2, (p[1] - APP_C[1]) * z + H / 2) for k, p in (('alarm', APP_ALARM), ('light', APP_LIGHT))}
    labels = {'alarm': g.pill_img('الإنذار', 44, padx=24), 'light': g.pill_img('الضو', 44, padx=24)}
    wr = Writer(path)
    for f, im in enumerate(ims):
        t = f / FPS
        dx, dy = offs[f]
        x0, y0 = APP_C[0] + dx - W / z / 2, APP_C[1] + dy - H / z / 2
        fr = im.transform((W, H), Image.AFFINE, (1 / z, 0, x0, 0, 1 / z, y0), resample=Image.BICUBIC).convert('RGBA')
        for t0, key in taps:
            if t < t0:
                continue
            u = t - t0
            x, y = scr[key]
            lay = Image.new('RGBA', (420, 420), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            c = 210
            if u < 0.35:
                r = 44 + 18 * g.ease(u / 0.35)
                d.ellipse([c - r, c - r, c + r, c + r], fill=(255, 255, 255, int(190 * (1 - u / 0.35))))
            if u < 0.6:
                rr = 60 + 100 * g.ease(u / 0.6)
                d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(255, 255, 255, int(255 * (1 - u / 0.6))), width=7)
            rr = 80
            d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=BLUE + (int(170 + 85 * math.sin(2 * math.pi * 2 * u)),), width=9)
            fr.alpha_composite(lay, (int(x - c), int(y - c)))
            g.paste_c(fr, labels[key], x, y - 150, s=max(0.01, 0.5 + 0.5 * g.back(u * FPS / 8)))
        wr.add(fr)
    wr.close()


# ---------- AI stills (Ken Burns) ----------
_IMG = {}


def still_src(name, grade):
    key = (name, grade)
    if key in _IMG:
        return _IMG[key]
    path = {'farmer': f'{OK}/ai/farmer_full.png', 'bed': f'{OK}/ai/bed_57.00.png'}[name]
    a = np.asarray(Image.open(path).convert('RGB'), np.float32)
    if grade == 'cold':
        a = a * np.array([0.9, 0.97, 1.1])
        a = (a - 128) * 1.06 + 128
    elif grade == 'warm':
        a = a * np.array([1.05, 1.0, 0.93])
    elif grade == 'nightblue':  # 3 a.m.: dark blue room, only the phone glows
        base = a.mean(2, keepdims=True) * 0.25 + a * 0.75
        dark = base * np.array([0.30, 0.40, 0.72])
        yy, xx = np.mgrid[0:H, 0:W]
        m = np.clip(1 - np.sqrt((xx - 462) ** 2 + (yy - 690) ** 2) / 330, 0, 1)[..., None] ** 1.5
        a = dark * (1 - m) + a * np.array([0.85, 0.95, 1.15]) * m
    elif grade == 'blur_dark':
        a = a * np.array([0.42, 0.46, 0.55])
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGB')
    if grade == 'blur_dark':
        im = im.filter(ImageFilter.GaussianBlur(9))
    _IMG[key] = im
    return im


def kb(path, n, img, z, c, grade='none', hit=None, darken=None, fx=None):
    src = still_src(img, grade)
    rng = np.random.default_rng(5)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        k = g.ease(f / max(1, n - 1))
        zz = z[0] + (z[1] - z[0]) * k
        cx = c[0][0] + (c[1][0] - c[0][0]) * k
        cy = c[0][1] + (c[1][1] - c[0][1]) * k
        hk = 0.0
        if hit is not None and t >= hit:
            hk = math.exp(-(t - hit) / 0.22)
            zz += 0.07 * math.exp(-(t - hit) / 0.15)
            cx += rng.uniform(-1, 1) * 28 * hk / zz
            cy += rng.uniform(-1, 1) * 28 * hk / zz
        cx = min(max(cx, W / 2 / zz), W - W / 2 / zz)
        cy = min(max(cy, H / 2 / zz), H - H / 2 / zz)
        im = src.transform((W, H), Image.AFFINE, (1 / zz, 0, cx - W / 2 / zz, 0, 1 / zz, cy - H / 2 / zz), resample=Image.BICUBIC)
        fr = im.convert('RGBA')
        fr.alpha_composite(g.vignette((0, 0, 0), 0.55, 0.45))
        if hk > 0.01:
            fr.alpha_composite(Image.new('RGBA', (W, H), (200, 20, 20, int(110 * hk))))
        if darken:
            dk = darken[0] + (darken[1] - darken[0]) * k
            fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(255 * dk))))
        if fx:
            fx(fr, t, (zz, cx, cy))
        wr.add(fr)
    wr.close()


def to_screen(p, view):
    zz, cx, cy = view
    return ((p[0] - cx) * zz + W / 2, (p[1] - cy) * zz + H / 2)


def bed_night(path, n, buzz, notif):
    clock = {}
    note = g.notif_img()

    def fx(fr, t, view):
        key = (t % 1.0) < 0.6
        if key not in clock:
            clock[key] = g.clock_img(0.1 if key else 0.8)
        g.paste_c(fr, clock[key], 540, 470, s=max(0.01, g.back((t - 0.05) * FPS / 10)))
        if buzz <= t < buzz + 1.0:  # phone vibrating: little arcs beside the phone
            px, py = to_screen((462, 690), view)
            lay = Image.new('RGBA', (460, 300), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            jit = 4 * math.sin(t * 90)
            for side in (-1, 1):
                for j, rr in enumerate((95, 130)):
                    a = int(230 * (0.6 + 0.4 * math.sin(t * 30 + j)))
                    bx = 230 + side * 40 + jit
                    box = [bx - rr, 150 - rr, bx + rr, 150 + rr]
                    d.arc(box, -35 if side > 0 else 145, 35 if side > 0 else 215, fill=(255, 255, 255, a), width=7)
            fr.alpha_composite(lay, (int(px - 230), int(py - 150)))
        if t >= notif:
            u = t - notif
            wob = 5 * math.sin(u * 60) * math.exp(-u / 0.25)
            g.paste_c(fr, note, 540 + wob, 1060 + 40 * (1 - g.ease(u / 0.25)), alpha=min(1, u / 0.15))
    kb(path, n, 'bed', (1.10, 1.17), ((520, 900), (505, 880)), 'nightblue', fx=fx)


def no_icons(path, n, times):
    """dark blurred farmer + «no power, no WiFi» icons crossed out."""
    src = still_src('farmer', 'blur_dark')
    icons = {'bolt': g.ic_bolt(250), 'wifi': g.ic_wifi(250)}
    labels = {'bolt': g.label_img('الضو', 54), 'wifi': g.label_img('الويفي', 54)}
    pos = {'bolt': (750, 880), 'wifi': (330, 880)}  # Arabic order: the first one (power) on the right
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        zz = 1.04 + 0.04 * f / max(1, n - 1)
        im = src.transform((W, H), Image.AFFINE, (1 / zz, 0, 540 - W / 2 / zz, 0, 1 / zz, 960 - H / 2 / zz), resample=Image.BILINEAR)
        fr = im.convert('RGBA')
        for t0, key in times:
            if t < t0:
                continue
            u = t - t0
            x, y = pos[key]
            g.paste_c(fr, icons[key], x, y, s=max(0.01, 0.4 + 0.6 * g.back(u * FPS / 9)))
            g.paste_c(fr, labels[key], x, y + 190, alpha=min(1, u / 0.15))
            if u > 0.2:
                g.paste_c(fr, g.ic_cross(250, min(1, (u - 0.2) / 0.22)), x, y)
        wr.add(fr)
    wr.close()


def alert_scene(path, n):
    bg, stars = g.site_bg()
    person = g.ic_person(190)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        fr = bg.convert('RGBA')
        g.draw_stars(fr, stars, t)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy = 540, 900
        for j in range(3):
            ph = (t * 1.1 + j / 3) % 1
            r = 160 + 380 * ph
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(235, 64, 52, int(210 * (1 - ph))), width=10)
        on = (t % 0.5) < 0.25
        d.ellipse([780 - 10, 405 - 10, 780 + 10, 405 + 10], fill=(255, 40, 40, 255 if on else 90))
        fr.alpha_composite(lay)
        pop = g.back((f + 1) / 8) * (1 + 0.05 * math.sin(2 * math.pi * 2 * t))
        disc = Image.new('RGBA', (360, 360), (0, 0, 0, 0))
        ImageDraw.Draw(disc).ellipse([20, 20, 340, 340], fill=(235, 64, 52, 240), outline=(255, 255, 255, 255), width=8)
        disc.alpha_composite(person, (180 - person.width // 2, 180 - person.height // 2))
        g.paste_c(fr, disc, cx, cy, s=max(0.01, pop))
        if f < 4:
            fr.alpha_composite(Image.new('RGBA', (W, H), (255, 60, 40, int(120 * (1 - f / 4)))))
        wr.add(fr)
    wr.close()


# ---------- product (cutout) scenes ----------
PROD_BOX = (148, 390, 1839, 1672)  # bbox of camera + panel in cut/product.png
CAM_BOX = (1150, 400, 1840, 1615)  # camera only
TOP_LENS, PTZ_LENS = (1450, 1018), (1444, 1450)  # in cut/product.png
_SPR = {}


def prod_png(kind):
    p = f'{BUILD}/prod_{kind}.png'
    if not os.path.exists(p):
        os.makedirs(BUILD, exist_ok=True)
        Image.open(f'{OK}/cut/product.png').convert('RGBA').crop(PROD_BOX if kind == 'full' else CAM_BOX).save(p)
    return p


def prod_sprite(kind, k):
    key = (kind, k)
    if key not in _SPR:
        spr = db.sprite(prod_png(kind), k)
        box = PROD_BOX if kind == 'full' else CAM_BOX
        w, h = box[2] - box[0], box[3] - box[1]
        anchor = (spr[1][0] + w * k / 2, spr[1][1] + h * k / 2)
        _SPR[key] = (spr, anchor)
    return _SPR[key]


_D = {}


def shine(img, u, strength=0.55):
    """white light band sweeping diagonally across the product (masked by its alpha)."""
    key = img.size
    if key not in _D:
        yy, xx = np.mgrid[0:img.height, 0:img.width]
        _D[key] = (xx + yy * 0.6) / (img.width + img.height * 0.6)
    band = np.exp(-((_D[key] - (u * 1.3 - 0.15)) / 0.05) ** 2)
    a = np.asarray(img.getchannel('A'), np.float32) / 255
    lay = Image.new('RGBA', img.size, (255, 255, 255, 0))
    lay.putalpha(Image.fromarray((band * a * 255 * strength).astype(np.uint8), 'L'))
    out = img.copy()
    out.alpha_composite(lay)
    return out


RAIN = None


def rain_layer(t):
    global RAIN
    if RAIN is None:
        r = np.random.default_rng(9)
        RAIN = [(r.uniform(-200, W + 100), r.uniform(0, H + 300), r.uniform(1700, 2600), r.uniform(45, 95), r.uniform(70, 160)) for _ in range(170)]
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x0, y0, sp, ln, a in RAIN:
        y = (y0 + sp * t) % (H + 300) - 150
        x = x0 + 0.18 * (y - y0)
        d.line([(x, y), (x + 0.18 * ln, y + ln)], fill=(200, 225, 255, int(a)), width=3)
    return lay


def hero(path, n, mode='reveal', icons=(), lens=None, t0=0.0):
    """navy background + slow rays + sun flare, the product pops in with a flash and a light sweep.
    mode: reveal | nowires (icons crossed under it) | lens (camera only, ring on the fixed lens) | rain."""
    bg = g.navy_bg()
    if mode == 'rain':
        bg = Image.blend(bg, Image.new('RGB', (W, H), (4, 10, 22)), 0.35)
    rays = g.rays_layer(g.LIGHT, 55)
    if mode == 'lens':
        k = 0.86
        (spr, anchor) = prod_sprite('cam', k)
        at = (540, 830)
    else:
        k = 0.56
        (spr, anchor) = prod_sprite('full', k)
        at = (540, 760 if mode == 'nowires' else 820)
    ic = {'bolt': g.ic_bolt(190), 'wifi': g.ic_wifi(190)}
    icpos = {'wifi': (720, 1235), 'bolt': (360, 1235)}  # «لا ويفي، لا ضو»: the first one on the right
    drop = g.ic_drop(120)
    ring_lab = g.pill_img('فيكس', 64, padx=30)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        fr = bg.convert('RGBA')
        g.paste_c(fr, rays.rotate(t * 7, resample=Image.BILINEAR), 540, at[1], s=1.0)
        if mode != 'rain':
            g.sun_flare(fr, 930, 300, 300, k=0.75 + 0.1 * math.sin(t * 2))
        pop = 0.55 + 0.45 * g.back((f + 1) / 10)
        zz = 1 + 0.045 * g.ease(f / max(1, n - 1))
        img = spr[0]
        if 0.25 <= t <= 1.05 and mode in ('reveal', 'nowires'):
            img = shine(img, (t - 0.25) / 0.8)
        db.put(fr, (img, spr[1]), anchor, at, s=pop * zz)
        if mode == 'nowires':
            for t_ic, key in icons:
                u = t - (t_ic - t0)
                if u >= 0:
                    x, y = icpos[key]
                    g.paste_c(fr, ic[key], x, y, s=max(0.01, 0.4 + 0.6 * g.back(u * FPS / 9)))
                    if u > 0.2:
                        g.paste_c(fr, g.ic_cross(190, min(1, (u - 0.2) / 0.22)), x, y)
        if mode == 'lens' and lens is not None:
            u = t - (lens - t0)
            if u >= 0:
                lx = at[0] + (TOP_LENS[0] - (CAM_BOX[0] + CAM_BOX[2]) / 2) * k * pop * zz
                ly = at[1] + (TOP_LENS[1] - (CAM_BOX[1] + CAM_BOX[3]) / 2) * k * pop * zz
                lay = Image.new('RGBA', (440, 440), (0, 0, 0, 0))
                d = ImageDraw.Draw(lay)
                r = 120 * (1 + 0.25 * (1 - g.back(u * FPS / 8)))
                d.ellipse([220 - r, 220 - r, 220 + r, 220 + r], outline=BLUE + (255,), width=12)
                d.ellipse([220 - r + 8, 220 - r + 8, 220 + r - 8, 220 + r - 8], outline=LIGHT + (200,), width=4)
                fr.alpha_composite(lay, (int(lx - 220), int(ly - 220)))
                g.paste_c(fr, ring_lab, lx - 285, ly - 10, s=max(0.01, 0.5 + 0.5 * g.back((u - 0.05) * FPS / 8)))
        if mode == 'rain':
            fr.alpha_composite(rain_layer(t))
            g.paste_c(fr, drop, 540, 420 + 10 * math.sin(t * 6), s=max(0.01, g.back((t - 0.1) * FPS / 9)))
        if f < 6 and mode in ('reveal', 'rain'):
            fr.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(200 * (1 - f / 6)))))
        wr.add(fr)
    wr.close()


def price_scene(path, n, cta=None):
    """end card on the light brand background: the product + room for the DHI Motion price card + arrow."""
    k = 0.5
    (spr, anchor) = prod_sprite('full', k)
    at = (540, 600)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        fr = db.brand_bg().convert('RGBA')
        pop = 0.6 + 0.4 * g.back((f + 1) / 10)
        zz = 1 + 0.04 * g.ease(f / max(1, n - 1))
        img = spr[0]
        if 0.3 <= t <= 1.1:
            img = shine(img, (t - 0.3) / 0.8, 0.45)
        db.put(fr, (img, spr[1]), anchor, at, s=pop * zz)
        if cta is not None and t >= cta:
            db.arrow(fr, t - cta)
        wr.add(fr)
    wr.close()


# ---------- Ad 3 graphics ----------
def _bez(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


def _soft(poly_list, color, alpha, blur=6):
    q = 4
    m = Image.new('L', (W // q, H // q), 0)
    d = ImageDraw.Draw(m)
    for poly in poly_list:
        d.polygon([(x / q, y / q) for x, y in poly], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(blur)).resize((W, H), Image.BILINEAR).point(lambda v: int(v * alpha / 255))
    lay = Image.new('RGBA', (W, H), color + (0,))
    lay.putalpha(m)
    return lay


def house_scene(path, n, cut):
    """night house: lit windows, WiFi, camera with a red LED; a torch beam sweeps the wall;
    at `cut` the power line sparks and snaps: everything goes dark."""
    sky, stars = g.night_sky(5)
    cam = g.bullet_cam(0.36)
    cam_off = g.bullet_cam(0.36, led=False, dim=0.55)
    win_glow = _soft([[(300, 1080), (480, 1080), (480, 1250), (300, 1250)], [(560, 1080), (740, 1080), (740, 1250), (560, 1250)]], (255, 200, 90), 150, 10)
    p_pole, p_house = (900, 806), (792, 1050)
    ctrl = (850, 985)
    rng = np.random.default_rng(4)
    sparks = [(rng.uniform(-1, 1) * 700, rng.uniform(-900, 200), rng.uniform(0.25, 0.6)) for _ in range(40)]
    cut_pt = _bez(p_pole, ctrl, p_house, 0.45)
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        u = t - cut
        on = u < 0 or (u < 0.35 and rng.random() < 0.35)
        fr = sky.convert('RGBA')
        g.draw_stars(fr, stars, t)
        d = ImageDraw.Draw(fr)
        d.rectangle([0, 1430, W, H], fill=(8, 16, 30))
        d.rectangle([0, 1430, W, 1436], fill=(22, 40, 70))
        # pole
        d.rectangle([889, 760, 911, 1440], fill=(12, 20, 34))
        d.rectangle([846, 792, 954, 806], fill=(12, 20, 34))
        # house
        d.polygon([(215, 1026), (825, 1026), (520, 792)], fill=(24, 40, 72))
        d.line([(215, 1026), (520, 792), (825, 1026)], fill=(40, 64, 104), width=6)
        d.rectangle([250, 1026, 790, 1430], fill=(38, 60, 98))
        win = (255, 206, 110) if on else (16, 26, 44)
        for x0 in (320, 580):
            d.rectangle([x0, 1100, x0 + 140, 1230], fill=win)
            d.rectangle([x0 + 66, 1100, x0 + 74, 1230], fill=(38, 60, 98))
            d.rectangle([x0, 1161, x0 + 140, 1169], fill=(38, 60, 98))
        d.rectangle([472, 1270, 568, 1430], fill=(28, 22, 22))
        d.ellipse([548, 1346, 558, 1356], fill=(120, 110, 90))
        if on:
            fr.alpha_composite(win_glow)
            lay = Image.new('RGBA', (240, 160), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            for j, r in enumerate((26, 52, 78)):
                a = int(255 * (0.55 + 0.45 * math.sin(t * 5 - j)))
                dl.arc([120 - r, 140 - r, 120 + r, 140 + r], 225, 315, fill=LIGHT + (a,), width=10)
            dl.ellipse([112, 132, 128, 148], fill=LIGHT + (255,))
            fr.alpha_composite(lay, (520 - 120, 740 - 140))
        # camera on the wall (top-left corner), LED blinks
        c_img = cam if (on and (t % 0.8) < 0.5) else cam_off if not on else g.bullet_cam(0.36, led=False)
        fr.alpha_composite(c_img, (int(310 - c_img.width / 2), int(1052 - c_img.height / 2)))
        # power line
        if u < 0:
            pts = [_bez(p_pole, ctrl, p_house, s / 30) for s in range(31)]
            d.line(pts, fill=(6, 10, 18), width=7)
        else:
            k = g.ease(u / 0.5)
            end_a = (cut_pt[0] + (930 - cut_pt[0]) * k, cut_pt[1] + (1280 - cut_pt[1]) * k)
            end_b = (cut_pt[0] + (770 - cut_pt[0]) * k, cut_pt[1] + (1320 - cut_pt[1]) * k)
            for p0, p1 in ((p_pole, end_a), (p_house, end_b)):
                mid = ((p0[0] + p1[0]) / 2 + 10, (p0[1] + p1[1]) / 2 + 60)
                d.line([_bez(p0, mid, p1, s / 20) for s in range(21)], fill=(6, 10, 18), width=7)
        # torch beam (someone outside), stays after the blackout
        if 0.25 <= t:
            ang = 0.35 + 0.37 * g.ease((t - 0.25) / 1.75) + 0.03 * math.sin(t * 2.3)  # ground -> up the wall -> the wire
            ox, oy = -80, 1760
            L = 1500
            tx, ty = ox + L * math.cos(-ang), oy + L * math.sin(-ang)
            nx, ny = math.sin(-ang), -math.cos(-ang)
            wdt = 230
            beam = _soft([[(ox, oy), (tx + nx * wdt, ty + ny * wdt), (tx - nx * wdt, ty - ny * wdt)]], (255, 250, 225), 70 if on else 95, 8)
            fr.alpha_composite(beam)
        # blackout + sparks
        if u >= 0:
            fr.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(120 * g.ease(u / 0.35)))))
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            if u < 0.25:
                r = 40 + 160 * u / 0.25
                dl.ellipse([cut_pt[0] - r, cut_pt[1] - r, cut_pt[0] + r, cut_pt[1] + r], fill=(255, 240, 180, int(220 * (1 - u / 0.25))))
            for vx, vy, life in sparks:
                if u < life:
                    x = cut_pt[0] + vx * u
                    y = cut_pt[1] + vy * u + 1800 * u * u
                    a = int(255 * (1 - u / life))
                    dl.line([(x, y), (x - vx * 0.02, y - (vy + 3600 * u) * 0.02)], fill=(255, 220, 120, a), width=5)
            fr.alpha_composite(lay)
        # frame it closer: the house fills the upper-middle, the captions sit on the dark ground
        Z = 1.25
        fr = fr.transform((W, H), Image.AFFINE, (1 / Z, 0, 540 - 540 / Z, 0, 1 / Z, 1080 - 880 / Z), resample=Image.BICUBIC)
        wr.add(fr)
    wr.close()


def cam_off_scene(path, n, bolt, wifi, off):
    """the ordinary camera: needs power + WiFi (both crossed out), then it dies (old-TV switch-off)."""
    bg = Image.blend(g.navy_bg(), Image.new('RGB', (W, H), (0, 0, 0)), 0.35)
    cam_on, cam_dead = g.bullet_cam(1.4), g.bullet_cam(1.4, led=False, dim=0.5)
    ic = {'bolt': g.ic_bolt(220), 'wifi': g.ic_wifi(220)}
    wr = Writer(path)
    last = None
    for f in range(n):
        t = f / FPS
        if t >= off + 0.06:
            k = (t - off - 0.06) / 0.33
            wr.add(g.crt_off(last, k) if k < 1 else Image.new('RGB', (W, H), (0, 0, 0)))
            continue
        fr = bg.convert('RGBA')
        d = ImageDraw.Draw(fr)
        zz = 1 + 0.05 * g.ease(f / max(1, n - 1))
        cam = cam_on if t < off else cam_dead
        d.line([(540 + 120 * zz, 860), (560 + 120 * zz, 1060), (520, 1250), (540, 1930)], fill=(20, 26, 40), width=16, joint='curve')
        g.paste_c(fr, cam, 540, 760, s=zz * (0.6 + 0.4 * g.back((f + 1) / 9)))
        if t < off and (t % 0.8) < 0.45:
            lay = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([40, 40, 160, 160], fill=(255, 60, 50, 90))
            fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)), (int(540 + (200 - 320) * 1.4 * zz) - 100 + 0, int(760 + (178 - 165) * 1.4 * zz) - 100))
        for t_ic, key, x in ((bolt, 'bolt', 780), (wifi, 'wifi', 300)):  # «بالضو والويفي»: power first, on the right
            u = t - t_ic
            if u >= 0:
                g.paste_c(fr, ic[key], x, 1180, s=max(0.01, 0.4 + 0.6 * g.back(u * FPS / 9)))
                if u > 0.2:
                    g.paste_c(fr, g.ic_cross(220, min(1, (u - 0.2) / 0.22)), x, 1180)
        last = fr
        wr.add(fr)
    wr.close()


def black(path, n):
    wr = Writer(path)
    im = Image.new('RGB', (W, H), (2, 4, 10))
    for _ in range(n):
        wr.add(im)
    wr.close()


def photos_scene(path, n, x_at):
    """«ماشي صور من الأنترنت»: generic stock-photo cards, then a red cross stamp."""
    bg = g.navy_bg()
    card = g.ic_photo(330, 400)
    cross = {}
    wr = Writer(path)
    for f in range(n):
        t = f / FPS
        u = t - x_at
        fr = bg.convert('RGBA')
        sh = 0
        if u >= 0:
            sh = 18 * math.exp(-u / 0.12) * math.sin(u * 80)
        for j, (x, y, rot) in enumerate(((300, 900, 9), (780, 900, -9), (540, 860, 0))):
            s = max(0.01, 0.5 + 0.5 * g.back((t - j * 0.07) * FPS / 9)) if t >= j * 0.07 else 0
            g.paste_c(fr, card, x + sh, y, s=s, rot=rot, alpha=0.55 if u >= 0 else 1.0)
        if u >= 0:
            k = min(1, u / 0.14)
            kk = round(k, 2)
            if kk not in cross:
                cross[kk] = g.ic_cross(520, kk)
            g.paste_c(fr, cross[kk], 540 + sh, 880, s=1 + 0.35 * (1 - g.back(u * FPS / 6)))
        wr.add(fr)
    wr.close()


# ---------- ads ----------
SUB = 'توصيل مجاني · الدفع عند الاستلام'
ADS = {
    1: dict(
        name='DHI-4G-1-موتور-البير', voice='a1.wav', tempo=1.05, delay=0.10, total=34.95,
        # (display text with *keywords*, raw ElevenLabs word starts, raw end) — raw = the take's own timeline
        lines=[
            ('قدّاش من *فلاح* ناض الصباح…', [0.267, 0.56, 0.72, 1.2, 1.467], 2.25),
            ('لقا *موتور البير راح!*', [2.56, 2.88, 3.28, 3.84], 4.11),
            ('الأرض *بعيدة…*', [4.912, 5.24], 5.95),
            ('*لا ضو، لا ويفي…*', [6.12, 6.32, 6.8, 7.0], 7.45),
            ('وشكون *يحرسها فالليل؟*', [7.96, 8.28, 8.84], 9.26),
            ('هادي كاميرا *4G*', [9.92, 10.32, 10.72], 11.2),
            ('*بالطاقة الشمسية*', [11.28, 11.72], 12.31),
            ('تحطّلها *لابيس:*', [12.56, 13.0], 13.6),
            ('*موبيليس، جيزي ولا أوريدو*', [13.68, 14.52, 14.92, 15.16], 15.55),
            ('وتتشارجا *وحدها بالشمس*', [15.8, 16.44, 16.8], 17.52),
            ('فيها *زوج كاميرات:*', [17.6, 17.84, 18.12], 18.8),
            ('وحدة *فيكس،*', [18.88, 19.12], 19.55),
            ('ووحدة *تدور على كل جيهة*', [19.64, 20.0, 20.28, 20.52, 20.68], 20.99),
            ('وتشوف أرضك *من تيليفونك*', [21.2, 21.56, 22.0, 22.12], 22.95),
            ('حتى *فنص الليل*', [23.04, 23.36, 23.68], 24.02),
            ('وإذا قرّب *شي واحد،*', [24.2, 24.48, 24.8, 24.96], 25.45),
            ('تشعلّو *الضو والإنذار!*', [25.52, 25.88, 26.24], 26.78),
            ('*32,000 دج،*', [27.253, 28.08], 28.55),
            ('والتوصيل *مجاني،*', [28.6, 29.24], 29.85),
            ('وما تخلّص *حتى توصلك*', [29.92, 30.24, 30.76, 31.0], 31.5),
            ('*رقد مهني…*', [31.92, 32.24], 32.69),
            ('وعينك *على رزقك*', [33.12, 33.52, 33.68], 34.14),
            ('*اطلبها دروك!*', [34.624, 35.0], 35.45),
        ],
        scenes=[  # (start, end, kind, args) in final video seconds
            (0.00, 2.45, 'kb', dict(img='farmer', z=(1.0, 1.10), c=((540, 960), (560, 860)), grade='cold')),
            (2.45, 4.72, 'kb', dict(img='farmer', z=(1.32, 1.5), c=((800, 1040), (810, 1060)), grade='cold', hit=4.04)),
            (4.72, 5.85, 'kb', dict(img='farmer', z=(1.25, 1.0), c=((700, 1000), (540, 960)), grade='cold', darken=(0.0, 0.45))),
            (5.85, 7.62, 'noicons', dict(times=[(5.929, 'bolt'), (6.576, 'wifi')])),
            (7.62, 9.30, 'kb', dict(img='farmer', z=(1.5, 1.62), c=((430, 780), (420, 760)), grade='cold', darken=(0.2, 0.32))),
            (9.30, 12.00, 'hero', dict(mode='reveal')),
            (12.00, 12.98, 'foot', (5, 0.05, 1.03)),
            (12.98, 14.96, 'footfx', (4, 3.25, 5.23, 'ops', [13.129, 13.929, 14.538])),
            (14.96, 16.84, 'footfx', (5, 1.25, 2.60, 'solar', None)),
            (16.84, 18.05, 'foot', (5, 2.60, 3.30)),
            (18.05, 18.78, 'hero', dict(mode='lens', lens=18.081)),
            (18.78, 20.22, 'footfx', (7, 12.0, 14.2, 'rotate', None)),
            (20.22, 22.00, 'foot', (6, 1.5, 3.3)),
            (22.00, 23.08, 'footfx', (1, 0.2, 1.28, 'live', None)),
            (23.08, 24.02, 'app', dict(a=5.0, b=5.94, taps=[(23.30, 'light'), (23.62, 'alarm')])),
            (24.02, 25.20, 'footfx', (2, 4.15, 5.30, 'strobe', 25.09)),
            (25.20, 26.02, 'footfx', (2, 0.72, 1.54, 'strobe', 25.20)),
            (26.02, 30.42, 'price', dict(cta=None)),
            (30.42, 32.95, 'kb', dict(img='bed', z=(1.0, 1.08), c=((540, 960), (520, 900)), grade='warm')),
            (32.95, 34.95, 'price', dict(cta=33.10)),
        ],
        chips=[(9.42, 11.95, 'كاميرا 4G بالطاقة الشمسية'), (15.02, 16.80, 'تتشارجا بالشمس'), (16.90, 18.00, 'زوج عدسات'),
               (18.84, 20.18, 'تدور 360 درجة'), (22.04, 23.04, 'رؤية ليلية'), (24.42, 25.98, 'إنذار بالضو والصوت')],
        ai=[(0.0, 9.30), (30.42, 32.95)],
        price=[dict(start=26.06, end=30.42), dict(start=33.0, end=34.95)],
        sfx=[(0.0, 'wind:9.7', -4), (0.0, 'crickets:9.7', 0), (4.03, 'boom', 0),
             (5.929, 'click', -4), (6.13, 'nope', -6), (6.576, 'click', -4), (6.78, 'nope', -6), (7.25, 'heartbeat', -6),
             (8.30, 'riser', -2), (9.28, 'whoosh', 0), (9.30, 'boom', -5), (9.30, 'shine', 0),
             (13.13, 'click', -6), (13.93, 'click', -6), (14.54, 'click', -6), (14.96, 'shine', -6), (18.08, 'ping', -8),
             (18.80, 'servo', 0), (23.30, 'tap', -2), (23.62, 'tap', -2), (24.38, 'light', 0), (25.15, 'siren:1.0', -7),
             (32.95, 'whoosh', -2)],
        bed=[(0.0, 'dark:9.6', -5), (9.27, 'warm:25.7', -6)],
    ),
    2: dict(
        name='DHI-4G-2-الساعة-3', voice='a2.wav', tempo=1.0, delay=0.10, total=30.6,
        lines=[
            ('*الساعة 3* تاع الليل…', [0.206, 0.56, 0.96, 1.2], 1.66),
            ('تيليفونك *يصوني…*', [1.96, 2.6], 2.93),
            ('*حركة فالشانطي!*', [3.36, 3.76], 4.48),
            ('تحلّ *التطبيق…*', [5.152, 5.32], 6.08),
            ('وتشوف كلش *بالمباشر،*', [6.16, 6.56, 6.96], 7.84),
            ('حتى *فالظلام.*', [7.96, 8.24], 8.62),
            ('تشعل *الضو والإنذار*', [9.086, 9.36, 9.72], 10.16),
            ('من *تيليفونك…*', [10.24, 10.36], 11.28),
            ('*وهو يهرب!*', [11.36, 11.76], 12.23),
            ('وانت *فدارك…*', [12.872, 13.2], 14.0),
            ('*مرتاح.*', [14.12], 14.7),
            ('هادي كاميرا *4G*', [15.12, 15.44, 15.84], 16.35),
            ('*بالطاقة الشمسية:*', [16.4, 16.76], 17.52),
            ('*لا ويفي، لا ضو.*', [17.6, 17.72, 18.4, 18.56], 18.92),
            ('تخدم *بلابيس:*', [19.0, 19.36], 20.0),
            ('*موبيليس، جيزي ولا أوريدو*', [20.08, 20.92, 21.28, 21.6], 22.12),
            ('*زوج عدسات،*', [22.2, 22.52], 23.1),
            ('تدور *على كل جيهة،*', [23.16, 23.36, 23.6, 23.84], 24.32),
            ('*وضد الماء.*', [24.44, 24.8], 25.2),
            ('*32,000 دج،*', [25.413, 26.16], 26.64),
            ('التوصيل *مجاني،*', [26.72, 27.12], 27.76),
            ('وتخلّص *كي توصلك.*', [27.88, 28.4, 28.52], 29.12),
            ('*اطلبها دروك!*', [29.257, 29.64], 30.3),
        ],
        scenes=[
            (0.00, 3.22, 'bednight', dict(buzz=1.80, notif=2.10)),
            (3.22, 5.10, 'alert', {}),
            (5.10, 8.78, 'footfx', (1, 0.0, 3.68, 'live', None)),
            (8.78, 10.25, 'foot', (2, 3.85, 5.30)),
            (10.25, 11.42, 'app', dict(a=5.0, b=6.17, taps=[(10.42, 'light'), (10.74, 'alarm')])),
            (11.42, 12.75, 'footfx', (2, 0.70, 2.03, 'strobe', 11.42)),
            (12.75, 15.12, 'kb', dict(img='bed', z=(1.0, 1.07), c=((540, 960), (520, 900)), grade='warm')),
            (15.12, 16.45, 'hero', dict(mode='reveal')),
            (16.45, 17.66, 'footfx', (5, 1.30, 2.55, 'solar', None)),
            (17.66, 19.06, 'hero', dict(mode='nowires', icons=[(17.70, 'wifi'), (18.50, 'bolt')])),
            (19.06, 20.12, 'foot', (5, 0.05, 1.11)),
            (20.12, 22.30, 'footfx', (4, 3.25, 5.43, 'ops', [20.18, 21.02, 21.70])),
            (22.30, 23.24, 'foot', (5, 2.60, 3.30)),
            (23.24, 24.50, 'footfx', (7, 12.0, 14.2, 'rotate', None)),
            (24.50, 25.47, 'hero', dict(mode='rain')),
            (25.47, 30.60, 'price', dict(cta=29.40)),
        ],
        chips=[(5.30, 8.70, 'بالمباشر · حتى فالليل'), (10.30, 11.38, 'تتحكم من تيليفونك'), (11.48, 12.70, 'إنذار بالضو والصوت'),
               (15.25, 16.40, 'كاميرا 4G'), (16.50, 17.60, 'بالطاقة الشمسية'), (22.35, 23.20, 'زوج عدسات'),
               (23.30, 24.45, 'تدور 360 درجة'), (24.55, 25.42, 'ضد الماء')],
        ai=[(0.0, 3.22), (12.75, 15.12)],
        price=[dict(start=25.52, end=30.6)],
        sfx=[(0.0, 'crickets:3.4', -2), (0.0, 'wind:3.4', -8), (0.15, 'tick', -6), (0.75, 'tick', -6), (1.35, 'tick', -6),
             (1.80, 'buzz', -11), (2.10, 'ping', -4), (3.10, 'alert', -2), (3.30, 'heartbeat', -8), (5.08, 'whoosh', -2),
             (9.44, 'light', 0), (9.84, 'siren:3.4', -7), (10.42, 'tap', -2), (10.74, 'tap', -2),
             (14.12, 'riser', -4), (15.12, 'boom', -6), (15.12, 'shine', -2), (16.45, 'shine', -8),
             (17.70, 'click', -4), (17.92, 'nope', -8), (18.50, 'click', -4), (18.72, 'nope', -8),
             (20.18, 'click', -6), (21.02, 'click', -6), (21.70, 'click', -6), (23.24, 'servo', 0), (24.50, 'rain:1.1', 0),
             (29.35, 'whoosh', -2)],
        bed=[(0.0, 'dark:13.2', -3), (12.75, 'warm:17.85', -6)],
    ),
    3: dict(
        name='DHI-4G-3-يقطع-الضو', voice='a3.wav', tempo=1.0, delay=0.10, total=32.2,
        lines=[
            ('أول حاجة *يديرها السرّاق…*', [0.067, 0.4, 0.76, 1.08], 1.88),
            ('*يقطع الضو!*', [2.08, 2.48], 3.0),
            ('والكاميرا اللي *تخدم بالضو والويفي…*', [3.712, 4.12, 4.28, 4.68, 5.04], 5.72),
            ('*تطفى.*', [5.92], 6.45),
            ('*هادي لا!*', [6.96, 7.36], 7.95),
            ('كاميرا *4G*', [8.08, 8.56], 9.1),
            ('*بالطاقة الشمسية.*', [9.16, 9.56], 10.24),
            ('تخدم *بالشمس،*', [10.4, 10.8], 11.32),
            ('وبلابيس *تاعك:*', [11.44, 12.0], 12.44),
            ('*موبيليس، جيزي ولا أوريدو*', [12.56, 13.36, 13.76, 14.0], 14.64),
            ('*زوج عدسات:*', [14.8, 15.04], 15.64),
            ('وحدة *فيكس،*', [15.76, 16.08], 16.52),
            ('ووحدة *تدور على كل جيهة*', [16.64, 17.04, 17.28, 17.52, 17.76], 18.3),
            ('تشوف *حتى فالليل،*', [18.373, 18.68, 18.88], 19.4),
            ('فيها *إنذار بالصوت والضو،*', [19.52, 19.84, 20.28, 20.64], 21.16),
            ('*وضد الماء.*', [21.2, 21.64], 22.09),
            ('وماشي *صور من الأنترنت…*', [22.16, 22.56, 22.84, 22.92], 23.68),
            ('هادي *عندنا فالمحل.*', [23.84, 24.08, 24.4], 25.3),
            ('*32,000 دج،*', [25.333, 26.08], 26.52),
            ('التوصيل *مجاني لـ58 ولاية،*', [26.56, 27.04, 27.52, 28.32], 29.04),
            ('وتخلّص *كي توصلك.*', [29.12, 29.52, 29.64], 30.26),
            ('*اطلبها دروك!*', [30.38, 30.72], 31.3),
        ],
        scenes=[
            (0.00, 3.80, 'house', dict(cut=2.18)),
            (3.80, 6.40, 'camoff', dict(bolt=4.78, wifi=5.14, off=6.02)),
            (6.40, 7.06, 'black', {}),
            (7.06, 8.15, 'foot', (2, 0.30, 1.39)),
            (8.15, 10.42, 'hero', dict(mode='reveal')),
            (10.42, 11.50, 'footfx', (5, 1.30, 2.45, 'solar', None)),
            (11.50, 12.62, 'foot', (5, 0.05, 1.17)),
            (12.62, 14.84, 'footfx', (4, 3.25, 5.47, 'ops', [12.66, 13.46, 14.10])),
            (14.84, 15.80, 'foot', (5, 2.60, 3.30)),
            (15.80, 16.70, 'hero', dict(mode='lens', lens=15.86)),
            (16.70, 18.42, 'footfx', (7, 12.0, 14.2, 'rotate', None)),
            (18.42, 19.58, 'footfx', (1, 0.2, 1.36, 'live', None)),
            (19.58, 20.80, 'footfx', (2, 4.15, 5.30, 'strobe', 19.94)),
            (20.80, 21.25, 'footfx', (2, 0.75, 1.20, 'strobe', 20.80)),
            (21.25, 22.22, 'hero', dict(mode='rain')),
            (22.22, 23.30, 'photos', dict(x=23.02)),
            (23.30, 24.25, 'footfx', (4, 0.0, 1.0, 'check', 23.94)),
            (24.25, 25.48, 'foot', (7, 14.4, 15.63)),
            (25.48, 32.20, 'price', dict(cta=30.50)),
        ],
        chips=[(8.25, 10.35, 'كاميرا 4G بالطاقة الشمسية'), (10.50, 11.45, 'تخدم بالشمس'), (14.90, 15.75, 'زوج عدسات'),
               (16.75, 18.35, 'تدور 360 درجة'), (18.47, 19.52, 'رؤية ليلية'), (19.62, 21.20, 'إنذار بالصوت والضو'),
               (21.30, 22.15, 'ضد الماء'), (23.35, 25.40, 'فيديو حقيقي من المحل')],
        ai=[],
        price=[dict(start=25.52, end=32.2)],
        sfx=[(0.0, 'wind:3.9', -6), (0.0, 'crickets:3.9', -4), (0.55, 'step', -6), (0.95, 'step', -8), (1.35, 'step', -6),
             (1.75, 'step', -8), (2.18, 'zap', 0), (2.22, 'clunk', -2), (2.96, 'powerdown', 0),
             (4.78, 'click', -4), (5.00, 'nope', -6), (5.14, 'click', -4), (5.36, 'nope', -6), (6.10, 'crt', 0),
             (6.43, 'riser', -2), (7.43, 'boom', -10), (7.43, 'light', -4), (7.43, 'shine', -4), (8.13, 'whoosh', -2),
             (10.42, 'shine', -6), (12.66, 'click', -6), (13.46, 'click', -6), (14.10, 'click', -6), (15.86, 'ping', -8),
             (16.70, 'servo', 0), (19.96, 'light', 0), (19.98, 'siren:1.5', -8), (21.25, 'rain:1.0', 0),
             (23.02, 'stamp', -4), (23.94, 'success', -2), (30.45, 'whoosh', -2)],
        bed=[(0.0, 'dark:7.5', -3), (7.43, 'warm:24.8', -6)],
    ),
}


def T(ad, raw):
    return raw / ad['tempo'] + ad['delay']


def render_scene(ad, i, p):
    a, b, kind, arg = ad['scenes'][i]
    nf = F(b) - F(a)
    if kind == 'foot':
        c, sa, sb = arg
        foot(p, nf, c, sa, sb)
    elif kind == 'footfx':
        c, sa, sb, name, x = arg
        x = [t - a for t in x] if isinstance(x, list) else (x - a if isinstance(x, (int, float)) else x)
        foot_fx(p, nf, c, sa, sb, FX[name](x))
    elif kind == 'kb':
        kw = dict(arg)
        if kw.get('hit') is not None:
            kw['hit'] -= a
        kb(p, nf, **kw)
    elif kind == 'bednight':
        bed_night(p, nf, arg['buzz'] - a, arg['notif'] - a)
    elif kind == 'noicons':
        no_icons(p, nf, [(t - a, k) for t, k in arg['times']])
    elif kind == 'alert':
        alert_scene(p, nf)
    elif kind == 'hero':
        hero(p, nf, mode=arg['mode'], icons=arg.get('icons', ()), lens=arg.get('lens'), t0=a)
    elif kind == 'app':
        app_scene(p, nf, arg['a'], arg['b'], [(t - a, k) for t, k in arg['taps']])
    elif kind == 'price':
        price_scene(p, nf, None if arg.get('cta') is None else arg['cta'] - a)
    elif kind == 'house':
        house_scene(p, nf, arg['cut'] - a)
    elif kind == 'camoff':
        cam_off_scene(p, nf, arg['bolt'] - a, arg['wifi'] - a, arg['off'] - a)
    elif kind == 'black':
        black(p, nf)
    elif kind == 'photos':
        photos_scene(p, nf, arg['x'] - a)
    else:
        raise ValueError(kind)
    return nf


def sound_file(wd, name):
    """'boom' -> shared effect; 'wind:9.7' -> effect generated at that length; 'dark:9.8' / 'warm:25' -> pads."""
    shared = f'{BUILD}/sfx'
    if not os.path.exists(f'{shared}/boom.wav'):
        fxs.make_all(shared)
    if ':' not in name:
        return f'{shared}/{name}.wav' if name in fxs.EFFECTS else db.sfx_files()[name]
    base, d = name.split(':')
    out = f'{wd}/{base}_{d}.wav'
    if not os.path.exists(out):
        if base in ('dark', 'warm'):
            fxs.pad(base, float(d), out, fade_in=0.4 if base == 'dark' else 1.2, fade_out=0.7 if base == 'dark' else 1.5)
        else:
            y = fxs.EFFECTS[base](float(d))
            fxs.write_wav(out, y if y.ndim == 2 else fxs.st(y))
    return out


def build(n):
    ad = ADS[n]
    wd = f'{BUILD}/ad{n}'
    os.makedirs(wd, exist_ok=True)
    total = ad['total']
    vid = f'{wd}/base_v.mp4'
    audio_only = os.environ.get('AUDIO_ONLY') and os.path.exists(vid)
    if not audio_only:
        segs = []
        reuse = os.environ.get('REUSE') == '1'
        redo = {int(x) for x in os.environ.get('REDO', '').split(',') if x}
        for i, sc in enumerate(ad['scenes']):
            p = f'{wd}/seg{i:02d}.mp4'
            if reuse and i not in redo and os.path.exists(p):
                segs.append(p)
                continue
            nf = render_scene(ad, i, p)
            segs.append(p)
            print(f'ad{n} scene {i} {sc[2]} {nf} frames', flush=True)
        assert abs(ad['scenes'][-1][1] - total) < 1e-6
        lst = f'{wd}/list.txt'
        open(lst, 'w').write(''.join(f"file '{p}'\n" for p in segs))
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c:v', 'libx264', '-preset', 'veryfast',
             '-crf', '15', '-pix_fmt', 'yuv420p', '-r', str(FPS), vid])
    # sound: voice + effects (duck 15 dB) + soft pads (duck 8 dB)
    wav = f'{wd}/mix.wav'
    cfg = {'voice': f'{OK}/voice/{ad["voice"]}', 'delay': ad['delay'], 'total': total, 'duck_db': db.DUCK_DB,
           'sfx': [[t, sound_file(wd, name), gain] for t, name, gain in ad['sfx']],
           'bed': [[t, sound_file(wd, name), gain] for t, name, gain in ad['bed']], 'bed_duck_db': 8}
    db.dhimix.mix(cfg, wav)
    base = f'{wd}/base.mkv'
    run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'pcm_s16le', '-shortest', base])
    # captions (word starts mapped from the take's timeline to the video)
    words, lines = [], []
    for text, starts, end in ad['lines']:
        disp = text.split()
        assert len(disp) == len(starts), (text, len(disp), len(starts))
        for w, s in zip(disp, starts):
            words.append({'w': w.strip('*'), 's': round(T(ad, s), 3)})
        lines.append([round(T(ad, starts[0]), 3), round(T(ad, end), 3), text])
    lines[-1][1] = round(total - 0.05, 3)  # the call to action stays until the last frame
    for ls, le, text in lines:
        hits = [x for x in words if ls - 0.15 <= x['s'] < le - 0.05]
        assert len(hits) == len(text.split()), (text, [h['w'] for h in hits])
    json.dump(words, open(f'{wd}/words.json', 'w'), ensure_ascii=False)
    out = f'{wd}/{ad["name"]}.mp4'
    mcfg = {
        'video': base, 'words': f'{wd}/words.json', 'out': out, 'work': f'{wd}/motion', 'fontsdir': FONTS,
        'end': total, 'caption_y': 1400, 'caption_max_width': 800, 'caption_size': 92, 'chip_y': 250, 'zoom': 1.06,
        'lines': lines, 'chips': [list(c) for c in ad['chips']], 'ai_label': [list(x) for x in ad['ai']], 'ai_label_y': 330,
        'price': [dict(p, price='32,000 دج', sub=SUB, y=1080) for p in ad['price']],
        'logo': {'image': LOGO, 'x': 36, 'y': 120, 'size': 128, 'opacity': 0.95},
    }
    json.dump(mcfg, open(f'{wd}/cfg.json', 'w'), ensure_ascii=False, indent=1)
    run(['python3', MOTION, f'{wd}/cfg.json'])
    print(out)


def sheet(path, out, cols=6):
    """contact sheet of a rendered segment (for checks)."""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                               capture_output=True, text=True).stdout)
    ims = []
    for j in range(cols):
        t = dur * (j + 0.5) / cols
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1', '-vf', 'scale=270:480',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        ims.append(Image.frombytes('RGB', (270, 480), raw))
    sh = Image.new('RGB', (270 * cols, 480), 'white')
    for j, im in enumerate(ims):
        sh.paste(im, (270 * j, 0))
    sh.save(out, quality=85)


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--scene':
        n = int(sys.argv[2])
        os.makedirs(f'{BUILD}/ad{n}', exist_ok=True)
        for i in map(int, sys.argv[3:]):
            p = f'{BUILD}/ad{n}/test{i:02d}.mp4'
            render_scene(ADS[n], i, p)
            sheet(p, f'{BUILD}/ad{n}/test{i:02d}.jpg')
            print(f'{BUILD}/ad{n}/test{i:02d}.jpg')
    else:
        for a in sys.argv[1:]:
            build(int(a))
