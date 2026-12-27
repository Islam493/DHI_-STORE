#!/usr/bin/env python3
"""Captions (DHI Motion) + sound for the JT-CLEAR «الحاج» ad.   WORK=dir python finish.py captions|sound|mux"""
import json, os, subprocess, sys
W = os.environ["WORK"]; REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [f"{REPO}/tools/dhi-motion", f"{REPO}/tools/dhi-voice", f"{REPO}/tools/dhi-ads/okam4g"]
TOTAL = 28.1
# (word, start) on the corrected voice, checked with Whisper alignment
WORDS = """المشكل .06 كي .50 تكون .72 بعيد .92 على 1.28 دارك 1.38 ولا 1.84 حانوتك 1.96 وما 2.56 عندكش 3.10 كاميرا 3.46 تراقبلك 3.92 واش 4.62 راه 4.80 صاري 4.98
تقدر 5.86 تخسر 6.08 صوارد 6.42 وانت 6.80 ماكش 6.92 حاس 7.16 ما 7.62 تخممش 7.72 بزاف 8.10 جبنالك 8.48 الحل 8.92 كاميرا 9.64 لمبة 9.96 JT-CLEAR 10.38 جودة 11.58 ممتازة 12.36
تدور 13.30 360 13.56 درجة 13.86 رؤية 14.95 ليلية 15.29 وتراقب 16.20 دارك 16.56 ولا 16.80 حانوتك 16.96 من 17.48 تيليفونك 17.60 وين 18.56 ما 18.70 تكون 18.86 فالعالم 19.14
ما 20.32 تستناش 20.40 دير 21.02 طلبك 21.42 من 21.97 DHI 22.09 Electronics 22.63 والتوصيل 23.74 متوفر 24.28""".split()
LINES = [[0.0, 1.25, "المشكل كي تكون بعيد"], [1.27, 2.5, "على *دارك* ولا *حانوتك*"], [2.55, 3.88, "وما عندكش *كاميرا*", 862], [3.9, 5.5, "تراقبلك واش راه *صاري*", 862],
         [5.84, 6.78, "تقدر تخسر *صوارد*"], [6.8, 7.5, "وانت ماكش *حاس*"], [7.6, 8.46, "ما تخممش بزاف"], [8.48, 9.4, "*جبنالك* *الحل*"],
         [9.6, 11.35, "كاميرا لمبة *JT-CLEAR*"], [11.55, 13.0, "جودة *ممتازة*", 1480], [13.28, 14.8, "تدور *360* درجة", 862], [14.93, 16.0, "رؤية *ليلية*", 1520],
         [16.2, 17.46, "وتراقب دارك ولا *حانوتك*", 1010], [17.48, 18.25, "من *تيليفونك*", 1010], [18.54, 19.9, "وين ما تكون *فالعالم*"],
         [20.3, 21.0, "ما تستناش"], [21.02, 21.9, "*دير* *طلبك*"], [21.96, 23.5, "من *DHI* *Electronics*", 1520], [23.72, 24.76, "والتوصيل *متوفر*", 1520]]
CHIPS = [[9.75, 11.38, "تركّبها كيما اللمبة"], [11.6, 13.08, "تصويرة Full HD"], [13.35, 14.82, "تحرّكها بصبعك", 1000], [14.98, 16.15, "فيها ضو قوي"],
         [16.4, 18.3, "تطبيق Yoosee"], [23.8, 24.76, "لـ 58 ولاية"]]


CUTS = [2.5, 5.633, 7.6, 9.467, 11.433, 13.133, 14.867, 16.2, 18.367, 20.167, 21.967, 23.6, 24.8]  # scene cuts


def captions():
    import dhimotion
    for ln in LINES:  # a caption never hangs over into the next shot (the tool holds it 0.25 s after its end)
        ln[1] = min([ln[1]] + [c - .27 for c in CUTS if ln[0] < c - .3 and c < ln[1] + .27])
    words = [dict(w=WORDS[i], s=float(WORDS[i + 1]), e=float(WORDS[i + 1]) + .2) for i in range(0, len(WORDS), 2)]
    for ln in LINES:  # every caption word must have its own spoken time
        hit = [x["w"] for x in words if ln[0] - .15 <= x["s"] < ln[1] - .05]
        assert hit == ln[2].replace("*", "").split(), (ln, hit)
    json.dump(words, open(f"{W}/words.json", "w"), ensure_ascii=False)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"{W}/base.mp4", "-i", f"{W}/voice.wav", "-c:v", "copy", "-c:a", "aac", "-shortest", f"{W}/base_v.mp4"], check=True)
    fd = f"{REPO}/tools/dhi-motion/fonts"; os.makedirs(f"{W}/cw", exist_ok=True)
    dhimotion.render(dict(video=f"{W}/base_v.mp4", words=f"{W}/words.json", out=f"{W}/cap.mp4", work=f"{W}/cw", fontsdir=fd, font_extra=f"{fd}/Tajawal-ExtraBold.ttf",
                          font_bold=f"{fd}/Tajawal-Bold.ttf", start=0, end=TOTAL, caption_y=1400, zoom=1.0, chip_y=246, caption_gap=.40, lines=LINES, chips=CHIPS))


def sound():
    import mix, sfx
    f = sfx.make_all(f"{W}/sfx"); sfx.pad("dark", 7.9, f"{W}/dark.wav", .15, .8); sfx.pad("warm", TOTAL - 7.5, f"{W}/warm.wav", .5, 1.4)
    fx = [[0, "boom", -8], [2.47, "tick", -4], [5.54, "boom", -9], [9.32, "shine", -4], [11.42, "click", -4], [13.06, "servo", -6], [15.17, "light", -5], [15.60, "light", -5],
          [16.30, "tap", -2], [18.36, "tap", -8], [21.95, "tick", -4], [24.86, "stamp", -6], [25.15, "success", -7], [25.85, "tap", -4]]
    cfg = dict(voice=f"{W}/voice.wav", delay=0, total=TOTAL, duck_db=15, sfx=[[t, f[n], g] for t, n, g in fx], bed=[[0, f"{W}/dark.wav", -9], [7.5, f"{W}/warm.wav", -10]], bed_duck_db=8)
    print(mix.mix(cfg, f"{W}/mix.wav"))
    subprocess.run(["bash", f"{REPO}/tools/dhi-voice/norm.sh", f"{W}/mix.wav", f"{W}/master.wav"], check=True)


def mux():
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"{W}/cap.mp4", "-i", f"{W}/master.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", f"{W}/jtclear_haj.mp4"], check=True)


if __name__ == "__main__":
    for a in sys.argv[1:]: globals()[a]()
