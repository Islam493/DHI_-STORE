#!/usr/bin/env python3
"""DHI Motion: takes a vertical ad video + its spoken lines and adds the DHI motion-graphics layer.

- kinetic Arabic captions: words pop in as they are spoken, the active word sits on a brand-blue pill
- feature chips that slide in at the top when a feature is named
- product card that pops in (B-roll still) so scenes don't drag
- punch-in zoom that alternates every line (jump-cut feel)
- thin progress bar, «مشهد تمثيلي» label for AI scenes, price card, soft pop/whoosh sounds

usage: python3 dhimotion.py config.json
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
NAVY, BLUE, LIGHT, WHITE, GREEN = "0B1F3A", "2F80ED", "8EC5FF", "FFFFFF", "12A150"


def col(rgb, a=0):  # ASS colour &HAABBGGRR&
    return f"&H{a:02X}{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}&"


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


class Measure:
    """Word widths in ASS pixels (libass scales a font so winAscent+winDescent = Fontsize)."""

    def __init__(self, path, size):
        from fontTools.ttLib import TTFont
        f = TTFont(path)
        o = f["OS/2"]
        em = size * f["head"].unitsPerEm / (o.usWinAscent + o.usWinDescent)
        self.font = ImageFont.truetype(path, round(em), layout_engine=ImageFont.Layout.RAQM)

    def width(self, text):
        return self.font.getlength(text, direction="rtl", language="ar")


class LibassMeasure:
    """Exact ink widths: renders every text once with libass (same fonts, same fallback) and measures it."""

    def __init__(self, fontname, size, fontsdir, work):
        self.fontname, self.size, self.fontsdir, self.work, self.cache = fontname, size, fontsdir, work, {}

    def prime(self, texts):
        rows = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if not rows:
            return
        rowh = int(self.size * 1.7)
        cw, ch = 2400, rowh * (len(rows) + 1)
        ass = os.path.join(self.work, "measure.ass")
        ev = "\n".join(f"Dialogue: 0,0:00:00.00,0:00:01.00,M,,0,0,0,,{{\\an4\\pos(40,{rowh * (i + 0.5):.0f})}}{t}" for i, t in enumerate(rows))
        open(ass, "w").write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {cw}
PlayResY: {ch}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: M,{self.fontname},{self.size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{ev}
""")
        png = os.path.join(self.work, "measure.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s={cw}x{ch}:d=1", "-vf",
                        f"ass={ass}:fontsdir={self.fontsdir}:shaping=complex", "-frames:v", "1", png], check=True)
        im = Image.open(png).convert("L").point(lambda v: 255 if v > 60 else 0)
        for i, t in enumerate(rows):
            bb = im.crop((0, rowh * i, cw, rowh * (i + 1))).getbbox()
            self.cache[t] = (bb[2] - bb[0]) if bb else self.size * 0.5

    def width(self, text):
        if text not in self.cache:
            self.prime([text])
        return self.cache[text]


def rrect(w, h, r):
    r = min(r, h / 2, w / 2)
    k = r * 0.45
    return (f"m {r} 0 l {w - r} 0 b {w - k} 0 {w} {k} {w} {r} l {w} {h - r} b {w} {h - k} {w - k} {h} {w - r} {h} "
            f"l {r} {h} b {k} {h} 0 {h - k} 0 {h - r} l 0 {r} b 0 {k} {k} 0 {r} 0")


def circle(d):
    r = d / 2
    k = r * 0.552
    return (f"m {r} 0 b {r + k} 0 {d} {r - k} {d} {r} b {d} {r + k} {r + k} {d} {r} {d} "
            f"b {r - k} {d} 0 {r + k} 0 {r} b 0 {r - k} {r - k} 0 {r} 0")


def word_times(lines, whisper):
    """Each line: (start, end, text). Text marks keywords with *...*. Returns per-line list of (word, start, keyword)."""
    out = []
    for line in lines:
        ls, le, text = line[0], line[1], line[2]
        ly = line[3] if len(line) > 3 else None
        words, kw = [], False
        for raw in text.split():
            start_kw = raw.startswith("*")
            w = raw.strip("*")
            if start_kw:
                kw = True
            words.append([w, None, kw])
            if raw.endswith("*"):
                kw = False
        hits = [x for x in whisper if ls - 0.15 <= x["s"] < le - 0.05]
        if len(hits) == len(words):
            for i, x in enumerate(hits):
                words[i][1] = max(ls, x["s"])
        else:  # spread by length inside the line
            total = sum(len(w[0]) + 1 for w in words)
            acc = 0
            for w in words:
                w[1] = ls + (le - ls) * acc / total
                acc += len(w[0]) + 1
        out.append((ls, le, words, ly))
    return out


def build_ass(cfg, M):
    fs = cfg.get("caption_size", 96)
    y = cfg.get("caption_y", 1080)
    maxw = cfg.get("caption_max_width", 860)
    gap = fs * cfg.get("caption_gap", 0.28)
    padx, pady = 22, 14
    boxh = fs * 0.92 + pady
    whisper = json.load(open(cfg["words"])) if cfg.get("words") else []
    lines = word_times(cfg["lines"], whisper)
    M.prime([w[0] for _, _, ws, _ in lines for w in ws])
    ev = []
    pop = r"\fscx60\fscy60\t(0,110,\fscx114\fscy114)\t(110,210,\fscx100\fscy100)"
    word_style = rf"\bord6\shad4\3c{col(NAVY)}\4c{col(NAVY, 0x70)}"
    y0 = y
    for li, (ls, le, words, ly) in enumerate(lines):
        y = ly if ly is not None else y0
        next_line = lines[li + 1][0] if li + 1 < len(lines) else le + 1
        # chunk words so a chunk fits on one row
        chunks, cur, curw = [], [], 0
        for w in words:
            ww = M.width(w[0])
            need = ww + (gap if cur else 0)
            if cur and (curw + need > maxw or len(cur) >= 4):
                chunks.append(cur)
                cur, curw = [], 0
                need = ww
            cur.append(w + [ww])
            curw += need
        if cur:
            chunks.append(cur)
        for ci, ch in enumerate(chunks):
            c_start = ch[0][1]
            c_end = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else min(le + 0.25, next_line - 0.02)
            total = sum(w[3] for w in ch) + gap * (len(ch) - 1)
            x_right = W / 2 + total / 2
            for wi, (text, ws, kw, ww) in enumerate(ch):
                cx = x_right - ww / 2
                x_right -= ww + gap
                active_end = ch[wi + 1][1] if wi + 1 < len(ch) else c_end
                colour = col(LIGHT) if kw else col(WHITE)
                # the word: pops in when spoken, stays until the chunk ends
                ev.append(f"Dialogue: 3,{ts(ws)},{ts(c_end)},Word,,0,0,0,,{{\\an5\\pos({cx:.0f},{y})\\1c{colour}{word_style}{pop}}}{text}")
                # while spoken: white text on the blue pill
                bw, bh = ww + padx * 2, boxh
                ev.append(f"Dialogue: 2,{ts(ws)},{ts(active_end)},Box,,0,0,0,,{{\\an5\\pos({cx:.0f},{y + 8})\\p1\\1c{col(BLUE)}\\bord0\\shad3\\4c{col(NAVY, 0x60)}{pop}}}{rrect(bw, bh, 22)}{{\\p0}}")
                if kw:
                    ev.append(f"Dialogue: 4,{ts(ws)},{ts(active_end)},Word,,0,0,0,,{{\\an5\\pos({cx:.0f},{y})\\1c{col(WHITE)}{word_style}{pop}}}{text}")

    # feature chips (top)
    cfs, cy = 50, cfg.get("chip_y", 300)
    Mc = LibassMeasure("Tajawal ExtraBold", cfs, cfg["fontsdir"], cfg["work"])
    Mc.prime([c[2] for c in cfg.get("chips", [])])
    cy0 = cy
    for c in cfg.get("chips", []):  # [start, end, text, y?]
        s, e, text = c[:3]
        cy = c[3] if len(c) > 3 else cy0
        tw = Mc.width(text)
        dot = 30
        pw, ph = tw + dot + 26 + 56, 92
        x0 = W / 2
        mv = lambda x, yy: f"\\move({x + 90:.0f},{yy:.0f},{x:.0f},{yy:.0f},0,220)"
        fad = r"\fad(160,180)"
        ev.append(f"Dialogue: 5,{ts(s)},{ts(e)},Box,,0,0,0,,{{\\an5{mv(x0, cy)}\\p1\\1c{col(NAVY, 0x18)}\\bord3\\3c{col(BLUE)}\\shad0{fad}}}{rrect(pw, ph, ph / 2)}{{\\p0}}")
        # dot on the right (start of an Arabic line), text to its left
        dx = x0 + pw / 2 - 28 - dot / 2
        ev.append(f"Dialogue: 6,{ts(s)},{ts(e)},Box,,0,0,0,,{{\\an5{mv(dx, cy)}\\p1\\1c{col(BLUE)}\\bord0\\shad0{fad}}}{circle(dot)}{{\\p0}}")
        tx = x0 + pw / 2 - 28 - dot - 16 - tw / 2
        ev.append(f"Dialogue: 6,{ts(s)},{ts(e)},Chip,,0,0,0,,{{\\an5{mv(tx, cy)}{fad}}}{text}")

    # «مشهد تمثيلي»
    for s, e in cfg.get("ai_label", []):
        ev.append(f"Dialogue: 7,{ts(s)},{ts(e)},Label,,0,0,0,,{{\\an4\\pos(40,{cfg.get('ai_label_y', 1460)})}}مشهد تمثيلي")

    # price card
    prices = cfg.get("price") or []
    for p in (prices if isinstance(prices, list) else [prices]):  # one card, or a list of cards
        s, e, py = p["start"], p["end"], p.get("y", 760)
        pw, ph = 860, 300
        cpop = r"\fscx70\fscy70\t(0,140,\fscx106\fscy106)\t(140,240,\fscx100\fscy100)\fad(120,200)"
        ev.append(f"Dialogue: 8,{ts(s)},{ts(e)},Box,,0,0,0,,{{\\an5\\pos(540,{py})\\p1\\1c{col(NAVY, 0x08)}\\bord4\\3c{col(BLUE)}\\shad6\\4c{col('000000', 0x80)}{cpop}}}{rrect(pw, ph, 40)}{{\\p0}}")
        ev.append(f"Dialogue: 9,{ts(s)},{ts(e)},Price,,0,0,0,,{{\\an5\\pos(540,{py - 52}){cpop}}}{p['price']}")
        ev.append(f"Dialogue: 9,{ts(s + 0.15)},{ts(e)},Chip,,0,0,0,,{{\\an5\\pos(540,{py + 78}){cpop}}}{p['sub']}")

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Tajawal ExtraBold,{fs},{col(WHITE)},{col(WHITE)},{col(NAVY)},{col(NAVY, 0x70)},0,0,0,0,100,100,0,0,1,6,4,5,0,0,0,-1
Style: Box,Tajawal ExtraBold,{fs},{col(BLUE)},{col(BLUE)},{col(NAVY)},{col(NAVY, 0x60)},0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,-1
Style: Chip,Tajawal ExtraBold,{cfs},{col(WHITE)},{col(WHITE)},{col(NAVY)},{col(NAVY)},0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,-1
Style: Label,Tajawal Bold,34,{col(WHITE)},{col(WHITE)},{col('000000', 0x70)},{col('000000', 0x70)},0,0,0,0,100,100,0,0,3,10,0,4,0,0,0,-1
Style: Price,Tajawal ExtraBold,118,{col(WHITE)},{col(WHITE)},{col(NAVY)},{col(NAVY)},0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return head + "\n".join(ev) + "\n"


def product_card(img_path, out_dir, size=380, frames_in=9, hold=60, frames_out=6):
    """PNG sequence: white rounded card with the product, pops in (ease-out-back), holds, shrinks out."""
    os.makedirs(out_dir, exist_ok=True)
    pad = 26
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    card = Image.new("RGBA", (size - 20, size - 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, card.width - 1, card.height - 1], 40, fill=(255, 255, 255, 255), outline=(47, 128, 237, 255), width=6)
    prod = Image.open(img_path).convert("RGBA")
    prod.thumbnail((card.width - pad * 2, card.height - pad * 2), Image.LANCZOS)
    card.alpha_composite(prod, ((card.width - prod.width) // 2, (card.height - prod.height) // 2))
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([14, 18, size - 6, size - 2], 40, fill=(11, 31, 58, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(9))
    base.alpha_composite(shadow)
    base.alpha_composite(card, (10, 10))

    def back(x):  # ease-out-back
        c1, c3 = 1.70158, 2.70158
        return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

    scales = [back((i + 1) / frames_in) for i in range(frames_in)] + [1.0] * hold + [1 - (i + 1) / frames_out for i in range(frames_out)]
    for i, s in enumerate(scales):
        fr = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        if s > 0.02:
            im = base.resize((max(1, int(size * s)), max(1, int(size * s))), Image.LANCZOS)
            fr.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
        fr.save(f"{out_dir}/f_{i:03d}.png")
    return len(scales)


def sfx(work):
    pop, whoosh = f"{work}/pop.wav", f"{work}/whoosh.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=880:d=0.09", "-af",
                    "volume=0.5,afade=t=out:st=0.02:d=0.07,aformat=channel_layouts=stereo:sample_rates=48000", pop], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.32:c=pink:a=0.5", "-af",
                    "highpass=f=500,lowpass=f=5000,afade=t=in:d=0.12,afade=t=out:st=0.14:d=0.18,volume=0.45,aformat=channel_layouts=stereo:sample_rates=48000", whoosh], check=True)
    return pop, whoosh


def render(cfg):
    work = cfg["work"]
    os.makedirs(work, exist_ok=True)
    M = LibassMeasure("Tajawal ExtraBold", cfg.get("caption_size", 96), cfg["fontsdir"], work)
    ass = f"{work}/motion.ass"
    open(ass, "w").write(build_ass(cfg, M))

    t0, t1 = cfg.get("start", 0.0), cfg["end"]
    dur = t1 - t0
    inputs = ["-ss", str(t0), "-t", str(dur), "-i", cfg["video"]]
    fg = []
    # punch-in zoom, alternating at each spoken line
    cuts = sorted({0.0} | {max(0.0, l[0] - t0) for l in cfg["lines"] if t0 < l[0] < t1})
    cuts = [c for c in cuts if c < dur - 0.2] + [dur]
    n = len(cuts) - 1
    fg.append(f"[0:v]fps={FPS},scale={W}:{H},setsar=1,split={n}" + "".join(f"[s{i}]" for i in range(n)))
    zoom = cfg.get("zoom", 1.07)
    for i in range(n):
        z = zoom if i % 2 else 1.0
        zz = f",scale=iw*{z}:-2,crop={W}:{H}" if z != 1.0 else ""
        fg.append(f"[s{i}]trim=start={cuts[i]:.3f}:end={cuts[i + 1]:.3f},setpts=PTS-STARTPTS{zz},setsar=1[z{i}]")
    fg.append("".join(f"[z{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[base]")
    last = "base"

    # product cards
    pops = cfg.get("pops", [])
    for k, pp in enumerate(pops):
        seq = f"{work}/pop{k}"
        hold = max(1, int((pp["end"] - pp["start"]) * FPS) - 15)
        product_card(pp["image"], seq, size=pp.get("size", 380), hold=hold)
        inputs += ["-framerate", str(FPS), "-i", f"{seq}/f_%03d.png"]
        idx = 1 + k
        fg.append(f"[{idx}:v]format=rgba,setpts=PTS-STARTPTS+{pp['start'] - t0:.3f}/TB[pc{k}]")
        fg.append(f"[{last}][pc{k}]overlay=x={pp.get('x', 40)}:y={pp.get('y', 420)}:eof_action=pass[v{k}]")
        last = f"v{k}"

    logo = cfg.get("logo")
    if logo:
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", logo["image"]]
        li = 1 + len(pops)
        sz = logo.get("size", 120)
        fg.append(f"[{li}:v]scale={sz}:{sz},format=rgba,colorchannelmixer=aa={logo.get('opacity', 0.92)}[lg]")
        fg.append(f"[{last}][lg]overlay=x={logo.get('x', 40)}:y={logo.get('y', 150)}:shortest=1[vl]")
        last = "vl"

    fontsdir = cfg["fontsdir"]
    # progress bar: a blue strip that slides in (drawbox reads `t` as its thickness, so it cannot grow with time)
    fg.append(f"color=c=0x{BLUE}:s={W}x12:r={FPS}:d={dur:.3f}[bar]")
    fg.append(f"[{last}]ass={ass}:fontsdir={fontsdir}:shaping=complex[va]")
    fg.append(f"[va][bar]overlay=x='-W+W*t/{dur:.3f}':y=0:eof_action=pass,format=yuv420p[v]")

    # audio: voice + soft sfx on chips/pops/price
    pop_wav, whoosh_wav = sfx(work)
    marks = [(c[0], whoosh_wav) for c in cfg.get("chips", [])] + [(p["start"], pop_wav) for p in pops]
    prices = cfg.get("price") or []
    for p in (prices if isinstance(prices, list) else [prices]):
        marks.append((p["start"], pop_wav))
    marks = [(t - t0, f) for t, f in marks if t0 <= t < t1]
    base_idx = 1 + len(pops) + (1 if logo else 0)
    alabels = ["[0:a]aformat=channel_layouts=stereo:sample_rates=48000[a0]"]
    mix = ["[a0]"]
    for j, (t, f) in enumerate(marks):
        inputs += ["-i", f]
        ms = int(t * 1000)
        alabels.append(f"[{base_idx + j}:a]adelay={ms}|{ms}[x{j}]")
        mix.append(f"[x{j}]")
    alabels.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[a]")
    fg += alabels

    out = cfg["out"]
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fg), "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    return out


if __name__ == "__main__":
    print(render(json.load(open(sys.argv[1]))))
