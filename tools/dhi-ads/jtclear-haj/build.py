#!/usr/bin/env python3
"""JT-CLEAR «الحاج» ad: the talking man stays on screen (full, split or in a round window) over real camera shots.

    python build.py scenes [i,j]   # render the scenes (4 at a time)
    python build.py still T [T..]  # one PNG per time, for checking the layout
    python build.py join           # scenes -> base.mp4 (silent)

Clips: UPLOADS dir. Work: WORK dir. Needs opencv-python-headless, Pillow (raqm), ffmpeg.
"""
import glob, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 30
UP = os.environ["UPLOADS"]; WORK = os.environ["WORK"]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FD = f"{REPO}/tools/dhi-motion/fonts/Tajawal-"
NAVY, BLUE, LIGHT, WHITE = (11, 31, 58), (47, 128, 237), (142, 197, 255), (255, 255, 255)
HAJ = "1000090237"
# corrected voice: (source start s, frames). Cut out: the dead air, the false start «وتراقب دارك ولا…», the first «دير طلبك», the
# formal word «الآن» and the unfinished «لـ» at the end
EDL = [(0.12, 228), (10.30, 258), (19.9667, 173), (26.98, 85)]
SPEECH = sum(n for _, n in EDL)          # 744 frames
TOTAL = SPEECH + 99                      # + end card
sec = lambda s: int(round(s * FPS))

# id, start, end (output s), kind, options
SCENES = [
    dict(s=0.00, e=2.50, k="haj", z=(1.00, 1.07), hook=True),
    dict(s=2.50, e=5.64, k="split", top=dict(c="1000089850", at=21.2, sp=1.0, cx=.37, cy=.60, z=1.0, blur=[(745, 670, 100, 115)]), tag=(40, 130)),
    dict(s=5.64, e=7.60, k="roll", c="1000089850", at=39.95, sp=1.0, cx=.19, cy=.5, z=(1.0, 1.06), pip=True, tag=(40, 400), dark=.35, blur=[(745, 495, 100, 115)]),
    dict(s=7.60, e=9.45, k="haj", z=(1.12, 1.17)),
    dict(s=9.45, e=11.43, k="roll", c="1000089904", at=18.55, sp=1.12, cx=.5, cy=.45, z=(1.0, 1.05), pip=True),
    dict(s=11.43, e=13.13, k="roll", c="1000089904", at=39.75, sp=0.92, cx=.5, cy=.45, z=(1.0, 1.04), pip=True),
    dict(s=13.13, e=14.87, k="split2", top=dict(c="1000089901", at=57.3, sp=1.7, cx=.40, cy=.44, z=1.0),
         bot=dict(c="1000089903", at=0.35, sp=1.35, cx=.46, cy=.47, z=1.25, wb=True), pip=True),
    dict(s=14.87, e=16.20, k="roll", c="1000089901", at=49.05, sp=1.0, cx=.5, cy=.5, z=(1.05, 1.12), pip=True, dark=.45),
    dict(s=16.20, e=18.363, k="roll", c="1000089902", at=13.95, sp=1.0, cx=.5, cy=.42, z=(1.0, 1.08), pip=True, wb=True),
    dict(s=18.363, e=20.153, k="haj", z=(1.00, 1.05)),
    dict(s=20.153, e=21.963, k="haj", z=(1.14, 1.20)),
    dict(s=21.963, e=23.613, k="roll", c="1000089892", at=6.55, sp=1.0, cx=.5, cy=.5, z=(1.0, 1.04)),
    dict(s=23.613, e=SPEECH / FPS, k="roll", c="1000089892", at=2.2, sp=1.1, cx=.5, cy=.45, z=(1.0, 1.05)),
    dict(s=SPEECH / FPS, e=TOTAL / FPS, k="end", c="1000089890", at=9.3, sp=0.9),
]


def clip(name):
    return sorted(glob.glob(f"{UP}/*-{name}.mp4"))[0]


class Reader:
    """frames of a clip at 30 fps (RGB), at its own size (rotation applied), optional speed."""
    def __init__(self, name, at, n, sp=1.0):
        path = clip(name)
        p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:stream_side_data=rotation", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
        v = [x for x in p.replace("\n", ",").split(",") if x.strip()]
        w, h = int(v[0]), int(v[1])
        if len(v) > 2 and abs(int(float(v[2]))) == 90:
            w, h = h, w
        self.w, self.h, self.last = w, h, None
        self.p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-ss", f"{at:.3f}", "-i", path, "-an", "-vf",
                                   f"setpts=(PTS-STARTPTS)/{sp},fps={FPS}", "-frames:v", str(n + 3), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)

    def next(self):
        b = self.p.stdout.read(self.w * self.h * 3)
        if len(b) == self.w * self.h * 3:
            self.last = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
        return self.last

    def close(self):
        self.p.stdout.close(); self.p.kill(); self.p.wait()


def fit(src, w, h, z=1.0, cx=.5, cy=.5):
    """cover-crop src to w x h, zoom z around the normalised point (cx, cy); sub-pixel, so slow pushes do not shake."""
    sh, sw = src.shape[:2]
    k = max(w / sw, h / sh) * z
    x0 = min(max(cx * sw * k - w / 2, 0), sw * k - w); y0 = min(max(cy * sh * k - h / 2, 0), sh * k - h)
    M = np.float32([[k, 0, -x0 + (k - 1) / 2], [0, k, -y0 + (k - 1) / 2]])
    out = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    if k > 1.15:
        out = cv2.addWeighted(out, 1.35, cv2.GaussianBlur(out, (0, 0), 1.6), -0.35, 0)
    return out


def unpink(im):
    """the phone screen films pink: pull bright pink pixels (R>G, B>G, so never skin) back to neutral."""
    f = im.astype(np.float32); r, g, b = f[..., 0], f[..., 1], f[..., 2]
    ss = lambda x, a, c: np.clip((x - a) / (c - a), 0, 1)
    w = ss(r, 95, 165) * ss(r - g, 5, 20) * ss(b - g, 0, 9)
    w = cv2.GaussianBlur(w, (0, 0), 1.5)[..., None] * .9
    tgt = np.stack([r * .985, g + (r - g) * .93, b + (r - b) * .95], -1)
    return np.clip(f * (1 - w) + tgt * w, 0, 255).astype(np.uint8)


def grade(im, dark=0.0):
    f = im.astype(np.float32) / 255
    f = f + 0.10 * (f - .5) * (1 - np.abs(2 * f - 1))          # a little contrast
    l = f.mean(-1, keepdims=True); f = l + (f - l) * 1.06
    if dark:
        f *= vignette(im.shape[1], im.shape[0], dark)
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


_v = {}
def vignette(w, h, d):
    if (w, h, d) not in _v:
        y, x = np.mgrid[0:h, 0:w]
        r = np.sqrt(((x - w / 2) / (w * .75)) ** 2 + ((y - h / 2) / (h * .62)) ** 2)
        _v[(w, h, d)] = (1 - d * np.clip(r - .25, 0, 1) ** 1.2 - d * .25)[..., None].astype(np.float32)
    return _v[(w, h, d)]


def font(sz, bold="ExtraBold"):
    return ImageFont.truetype(f"{FD}{bold}.ttf", sz, layout_engine=ImageFont.Layout.RAQM)


def pill(text, sz, fg, bg, padx=36, pady=20, r=None, line=None, bold="ExtraBold", shadow=True):
    f = font(sz, bold); bb = f.getbbox(text, direction="rtl", language="ar"); tw, th = bb[2] - bb[0], int(sz * .95)
    w, h, m = tw + 2 * padx, th + 2 * pady, 24
    im = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    if bg is not None:
        if shadow:
            ImageDraw.Draw(im).rounded_rectangle([m, m + 8, m + w, m + h + 8], r or h // 2, fill=(5, 15, 30, 130)); im = im.filter(ImageFilter.GaussianBlur(8))
        ImageDraw.Draw(im).rounded_rectangle([m, m, m + w, m + h], r or h // 2, fill=bg + (255,), outline=line and line + (255,), width=4 if line else 0)
    ImageDraw.Draw(im).text((m + padx - bb[0], m + h / 2 + sz * .06), text, font=f, fill=fg + (255,), anchor="lm", direction="rtl", language="ar")
    return np.array(im)


def paste(dst, rgba, cx, cy, sc=1.0, al=1.0):
    if sc <= .02 or al <= 0:
        return
    if sc != 1.0:
        rgba = cv2.resize(rgba, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
    h, w = rgba.shape[:2]; x, y = int(round(cx - w / 2)), int(round(cy - h / 2))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32); a = s[..., 3:] / 255 * al
    dst[y0:y1, x0:x1] = (dst[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a).astype(np.uint8)


def back(x):
    x = min(max(x, 0), 1); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def out3(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3


def logo():
    im = Image.open(f"{REPO}/public/logo.png").convert("RGBA"); im.thumbnail((128, 128), Image.LANCZOS); return np.array(im)


_ring = None
def pip(dst, haj, sc):
    global _ring
    D, B = 232, 7
    face = fit(haj, D, D, z=1.62, cx=.465, cy=.335)
    if _ring is None:
        S = 4; m = Image.new("L", (D * S, D * S), 0); ImageDraw.Draw(m).ellipse([B * S, B * S, (D - B) * S, (D - B) * S], fill=255)
        r = Image.new("RGBA", ((D + 40) * S // 2, (D + 40) * S // 2), (0, 0, 0, 0)); q = S // 2
        ImageDraw.Draw(r).ellipse([20 * q, 26 * q, (20 + D) * q, (26 + D) * q], fill=(5, 15, 30, 150)); r = r.filter(ImageFilter.GaussianBlur(14))
        ImageDraw.Draw(r).ellipse([20 * q, 20 * q, (20 + D) * q, (20 + D) * q], fill=BLUE + (255,))
        _ring = (np.array(r.resize((D + 40, D + 40), Image.LANCZOS)), np.array(m.resize((D, D), Image.LANCZOS)))
    im = _ring[0].copy().astype(np.float32); a = _ring[1][..., None] / 255
    im[20:20 + D, 20:20 + D, :3] = im[20:20 + D, 20:20 + D, :3] * (1 - a) + face * a
    paste(dst, im.astype(np.uint8), 40 + D / 2, 130 + D / 2, sc)


def haj_at(frame, n):
    """reader on the man's video for output frames [frame, frame+n) (a scene never crosses an edit point except where masked)."""
    pos, acc = [], 0
    for s, c in EDL:
        lo, hi = max(frame, acc), min(frame + n, acc + c)
        if lo < hi:
            pos.append(Reader(HAJ, s + (lo - acc) / FPS, hi - lo)); pos[-1].left = hi - lo
        acc += c
    return pos


def blurbox(im, boxes, t):
    if boxes:
        im = im.copy()
        for x, y, w, h in boxes:
            im[y:y + h, x:x + w] = cv2.GaussianBlur(im[y:y + h, x:x + w], (0, 0), 16)
    return im


def render(i, only=None):
    sc = SCENES[i]; f0, f1 = sec(sc["s"]), sec(sc["e"]); n = f1 - f0; k = sc["k"]
    hs = haj_at(f0, n) if k != "end" else []
    roll = Reader(sc["c"], sc["at"], n, sc["sp"]) if "c" in sc else None
    top = Reader(sc["top"]["c"], sc["top"]["at"], n, sc["top"]["sp"]) if "top" in sc else None
    bot = Reader(sc["bot"]["c"], sc["bot"]["at"], n, sc["bot"]["sp"]) if "bot" in sc else None
    lg = logo(); tag = pill("تصويرة الكاميرا • مشهد تمثيلي", 32, WHITE, NAVY, 24, 12, 16, None, "Bold", False) if "tag" in sc else None
    hook = pill("شكون راهو يعسّ دارك؟", 72, NAVY, WHITE, 38, 24, 28) if sc.get("hook") else None
    first_pip = sc.get("pip") and not SCENES[i - 1].get("pip")
    if k == "end":
        E = [(pill("كاميرا لمبة JT-CLEAR", 66, WHITE, None), 1035, .15), (pill("6,200 دج", 168, WHITE, None), 1190, .35),
             (pill("الدفع عند الاستلام", 42, NAVY, WHITE, 30, 16, None, None, "Bold", False), 1345, .65),
             (pill("توصيل لـ 58 ولاية", 42, NAVY, WHITE, 30, 16, None, None, "Bold", False), 1345, .75),
             (pill("اطلب درك", 76, WHITE, BLUE, 130, 26), 1475, 1.0), (pill("www.dhielectronics.store", 38, LIGHT, None, bold="Bold"), 1575, 1.15)]
        g = np.clip((np.arange(H) - 780) / 250, 0, 1)[:, None, None] ** 1.1 * .97
    enc = None
    if only is None:
        enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", f"{WORK}/sc{i:02d}.mp4"], stdin=subprocess.PIPE)
    res = None
    for j in range(n):
        t, p = j / FPS, j / max(1, n - 1); haj = None
        if hs:
            while hs and hs[0].left == 0:
                hs[0].close(); hs.pop(0)
            haj = hs[0].next(); hs[0].left -= 1
        R = roll.next() if roll else None; T = top.next() if top else None; B = bot.next() if bot else None
        if only is not None and j != only:
            continue
        punch = 1 + (0.10 * (1 - out3(t / .22)) if i and k != "end" else 0)
        if k == "haj":
            z = sc["z"][0] + (sc["z"][1] - sc["z"][0]) * p
            fr = grade(fit(haj, W, H, z, .5, .36))
        elif k == "roll":
            z = (sc["z"][0] + (sc["z"][1] - sc["z"][0]) * p) * punch
            src = blurbox(R, sc.get("blur"), t)
            if sc.get("wb"): src = unpink(src)
            fr = grade(fit(src, W, H, z, sc["cx"], sc["cy"]), sc.get("dark", 0))
        elif k in ("split", "split2"):
            o = sc["top"]; h1 = 860; fr = np.empty((H, W, 3), np.uint8)
            fr[:h1] = grade(fit(blurbox(T, o.get("blur"), t), W, h1, o["z"] * punch * (1 + .04 * p), o["cx"], o["cy"]))
            if k == "split":
                fr[h1:] = grade(fit(haj, W, H - h1, 1.0 + .03 * p, .5, .41))
            else:
                q = sc["bot"]; fr[h1:] = grade(fit(unpink(B) if q.get("wb") else B, W, H - h1, q["z"] * (1 + .04 * p), q["cx"], q["cy"]))
            fr[h1 - 4:h1 + 4] = BLUE
        else:
            fr = grade(fit(R, W, H, 1.24 + .05 * p, .5, .62)).astype(np.float32)
            a = g * out3(t / .3); fr = (fr * (1 - a) + np.float32(NAVY) * a).astype(np.uint8)
            xs = [540, 540, 540 + 232, 540 - 232, 540, 540]
            for (im, y, at), x in zip(E, xs):
                u = (t - at) / .28
                if u > 0:
                    pulse = 1 + (.035 * np.sin((t - at) * 2 * np.pi / .9) if y == 1475 and u > 1 else 0)
                    paste(fr, im, x, y, (.6 + .4 * back(u)) * pulse, min(1, u * 2))
        if not fr.flags.writeable:
            fr = fr.copy()
        if sc.get("pip"):
            pip(fr, haj, back(t / .3) if first_pip else 1.0)
        if hook is not None:
            u = (t - (n / FPS - .2)) / .2
            paste(fr, hook, 540, 172, (1.12 - .12 * out3(t / .2)), 1 - min(max(u, 0), 1))
        else:
            paste(fr, lg, 976, 194, 1.0 if i > 1 else back(t / .3), .96)
        if tag is not None:
            x, y = sc["tag"]; paste(fr, tag, x - 24 + tag.shape[1] / 2, y - 24 + tag.shape[0] / 2)
        if only is not None:
            res = fr; break
        enc.stdin.write(fr.tobytes())
    for r in [roll, top, bot] + hs:
        if r: r.close()
    if enc:
        enc.stdin.close(); assert enc.wait() == 0
        return i, n
    return res


def still(t):
    i = next(k for k, s in enumerate(SCENES) if sec(s["s"]) <= sec(t) < sec(s["e"]))
    f = render(i, sec(t) - sec(SCENES[i]["s"])); cv2.imwrite(f"{WORK}/st_{t:05.2f}.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR)); return t


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if sys.argv[1] == "still":
        with ProcessPoolExecutor(4) as ex: list(ex.map(still, map(float, sys.argv[2:])))
    elif sys.argv[1] == "scenes":
        ids = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(len(SCENES))
        with ProcessPoolExecutor(4) as ex: print(list(ex.map(render, ids)))
    elif sys.argv[1] == "join":
        open(f"{WORK}/list.txt", "w").write("".join(f"file 'sc{i:02d}.mp4'\n" for i in range(len(SCENES))))
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{WORK}/list.txt", "-c", "copy", f"{WORK}/base.mp4"], check=True)
