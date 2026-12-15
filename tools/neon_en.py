"""English neon-night news Reel for 14 Dec 2026 stories. Reuses neon_news drawing helpers.
Usage: python tools/neon_en.py scenes.json voice.wav out.mp4
Scene kinds: intro_en, cricket_res, trade95, health, tv, outro_en. No real people are drawn.
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards as M
import neon_news as N
from neon_news import W, H, FPS, PINK, CYAN, YEL, GRN, ORG, WHT, LW, ease, flick, floor, sign, dim

RED = "#ff3355"
TAG = "NIGHT NEWS"

def ctext(d, y, t, s, col):
    M.text(d, W / 2 - M.tlen(d, t, 800, s) / 2, y, t, 800, s, col)

def intro_en(d, t, st):
    floor(d, t)
    sign(d, W / 2, 480, "VARTHALU", 130, PINK, flick(st, 1))
    sign(d, W / 2, 700, "TODAY", 130, PINK, flick(st - 0.2, 9) if st > 0.2 else 0)
    if st > 0.7: sign(d, W / 2, 950, TAG, 70, CYAN, flick(st - 0.7, 2))

def cricket_res(d, t, st):
    floor(d, t, "#1f5a3a")
    for lx in (130, W - 130):
        d.line([lx, 330, lx, 700], fill=dim(WHT, .7), width=6)
        for i in range(3):
            for j in range(3): d.ellipse([lx - 60 + j * 44, 270 + i * 30, lx - 30 + j * 44, 296 + i * 30], outline=YEL, width=4)
    # scoreboard
    d.rounded_rectangle([200, 360, W - 200, 900], 26, outline=CYAN, width=LW)
    ctext(d, 385, "1st ODI · VIZAG", 44, CYAN)
    rows = [("SRI LANKA", "345/4", GRN), ("INDIA", "340", ORG)]
    for i, (tm, sc, c) in enumerate(rows):
        a = ease((st - 0.3 - i * 0.3) / 0.4)
        if a <= 0: continue
        y = 480 + i * 130
        M.text(d, 250, y, tm, 800, 60, dim(c, a)); M.text(d, W - 250 - M.tlen(d, sc, 800, 60), y, sc, 800, 60, dim(WHT, a))
    if st > 1.4: ctext(d, 760, "SL WIN BY 6 WICKETS", 50, dim(YEL, flick(st - 1.4, 3)))
    if st > 2.6:
        sign(d, 300, 990, "KOHLI 136", 50, PINK, flick(st - 2.6, 4), 24)
        sign(d, W - 300, 990, "ROHIT 116", 50, PINK, flick(st - 2.9, 5) if st > 2.9 else 0, 24)

def trade95(d, t, st):
    floor(d, t, "#2a3a8a")
    x, y, w = 110, 380, 300; h = w * 2 / 3
    for i, c in enumerate([ORG, WHT, GRN]): d.rectangle([x, y + i * h / 3, x + w, y + (i + 1) * h / 3], outline=c, width=5)
    d.ellipse([x + w / 2 - 28, y + h / 2 - 28, x + w / 2 + 28, y + h / 2 + 28], outline="#4d7bff", width=5)
    x2 = W - 110 - 340; d.rectangle([x2, y + 15, x2 + 340, y + 185], outline=RED, width=5)
    d.rectangle([x2 + 85, y + 15, x2 + 255, y + 185], outline=WHT, width=5)
    pts = [(0, -.9), (.25, -.45), (.7, -.35), (.45, .05), (.55, .3), (.12, .25), (.06, .8), (-.06, .8), (-.12, .25), (-.55, .3), (-.45, .05), (-.7, -.35), (-.25, -.45)]
    d.polygon([(x2 + 170 + px * 70, y + 100 + py * 70) for px, py in pts], outline=RED, width=5)
    ax, bx = 260, W - 280
    d.line([(ax + (bx - ax) * u, 930 - 240 * math.sin(u * math.pi)) for u in [i / 60 for i in range(61)]], fill=dim(YEL, .5), width=4)
    for j in range(6):
        u = ((st * 0.35) + j / 6) % 1; px, py = ax + (bx - ax) * u, 930 - 240 * math.sin(u * math.pi)
        d.rounded_rectangle([px - 26, py - 18, px + 26, py + 18], 6, outline=YEL, width=5)
    if st > 1.0: sign(d, W / 2, 1000, "TALKS DONE", 70, GRN, flick(st - 1.0, 6))
    if st > 3.2:
        k = ease((st - 3.2) / 0.5); n = int(95 * k)
        ctext(d, 1170 - 20, f"TARIFF CUT ON {n}% OF GOODS", 52, YEL)

def health(d, t, st):
    floor(d, t, "#1f4a5a")
    cx, cy = W / 2, 650; s = 1 + 0.03 * math.sin(t * 4)
    sh = [(0, -1), (0.8, -0.7), (0.75, 0.15), (0, 1), (-0.75, 0.15), (-0.8, -0.7)]
    d.polygon([(cx + px * 260 * s, cy + py * 300 * s) for px, py in sh], outline=CYAN, width=LW)
    a = 70; b = 22
    d.polygon([(cx - b, cy - a), (cx + b, cy - a), (cx + b, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx + b, cy + b),
               (cx + b, cy + a), (cx - b, cy + a), (cx - b, cy + b), (cx - a, cy + b), (cx - a, cy - b), (cx - b, cy - b)], outline=GRN, width=6)
    sign(d, W / 2, 1010, "0 NEW CASES", 80, GRN, flick(st - 0.6, 7) if st > 0.6 else 0)
    if st > 1.6: ctext(d, 1170, "TELANGANA · NIPAH UPDATE", 44, CYAN)

def tv(d, t, st):
    floor(d, t, "#3b2a8a")
    d.rounded_rectangle([200, 380, W - 200, 900], 50, outline=ORG, width=LW)
    d.rounded_rectangle([250, 430, W - 330, 850], 40, outline=CYAN, width=5)
    for k in range(2): d.ellipse([W - 300, 470 + k * 110, W - 240, 530 + k * 110], outline=ORG, width=5)
    d.line([430, 380, 340, 270], fill=ORG, width=5); d.line([650, 380, 740, 270], fill=ORG, width=5)
    # star in the screen
    cx, cy, r = (250 + W - 330) / 2, 640, 120 * (1 + 0.04 * math.sin(t * 3))
    pts = [(cx + (r if i % 2 == 0 else r * .42) * math.cos(-math.pi / 2 + i * math.pi / 5),
            cy + (r if i % 2 == 0 else r * .42) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, outline=YEL, width=6)
    if st > 0.5: sign(d, W / 2, 990, "LEE MAJORS · 87", 66, PINK, flick(st - 0.5, 8))
    if st > 1.5: ctext(d, 1160, "THE SIX MILLION DOLLAR MAN", 44, CYAN)

def outro_en(d, t, st):
    floor(d, t)
    sign(d, W / 2, 560, "FOLLOW", 120, PINK, flick(st, 7))
    if st > 0.5: sign(d, W / 2, 820, "@varthalu.today", 80, CYAN, flick(st - 0.5, 8))
    if st > 1.1: ctext(d, 1030, "News every day", 60, YEL)

SC = {"intro_en": intro_en, "cricket_res": cricket_res, "trade95": trade95, "health": health, "tv": tv, "outro_en": outro_en}

def chrome(d, caption, t, st):
    d.rounded_rectangle([36, 60, W - 36, 196], 30, fill=(12, 8, 34), outline=PINK, width=4)
    M.text(d, 80, 92, "VARTHALU TODAY", 800, 52, WHT)
    M.text(d, 560, 102, "· " + TAG, 800, 38, CYAN)
    if int(t * 2) % 2 == 0: d.ellipse([W - 110, 112, W - 80, 142], fill=RED)
    if caption:
        a = ease(st / 0.4); lines = M.wrap(d, caption, 800, 58, W - 220)[:3]
        hgt = 56 + len(lines) * 76; y0 = H - 240 - hgt + (1 - a) * 120
        d.rounded_rectangle([60, y0, W - 60, y0 + hgt], 34, fill=(14, 10, 40), outline=CYAN, width=5)
        yy = y0 + 26
        for ln in lines: M.text(d, 100, yy, ln, 800, 58, WHT); yy += 76

def main():
    scenes = json.load(open(sys.argv[1], encoding="utf8")); voice, out = sys.argv[2], sys.argv[3]
    total = scenes[-1]["start"] + scenes[-1]["dur"]; BG = N.background()
    only = float(os.environ.get("ONLY_T", "-1"))
    ff = None if only >= 0 else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = int(total * FPS)
    for f in range(n):
        t = f / FPS
        if only >= 0 and abs(t - only) > 1e-6: continue
        sc = next((s for s in reversed(scenes) if t >= s["start"]), scenes[0]); st = t - sc["start"]
        L = Image.new("RGB", (W, H)); SC[sc["kind"]](ImageDraw.Draw(L), t, st)
        im = ImageChops.add(BG, N.glow(L)); d = ImageDraw.Draw(im)
        chrome(d, sc.get("caption"), t, st)
        if st < 0.25: im = Image.blend(Image.new("RGB", (W, H)), im, ease(st / 0.25))
        if only >= 0: im.save(os.environ.get("ONLY_OUT", "frame.png")); return
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait(); print("frames", n, "seconds", round(total, 2))

if __name__ == "__main__":
    main()
