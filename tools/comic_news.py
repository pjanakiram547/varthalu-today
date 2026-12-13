"""Comic-book (pop-art) news Reel renderer (1080x1920, 30 fps), frames piped to ffmpeg.
Usage: python tools/comic_news.py scenes.json voice.mp3 out.mp4
Same scenes.json as cartoon_news.py. Halftone panels, ink outlines, action bursts, zoom-punch cuts.
No real people are drawn.
"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards as M

W, H, FPS = 1080, 1920, 30
INK, YEL, RED, CYAN, PINK, WHITE = "#111111", "#ffd23f", "#e63946", "#3ec1d3", "#ff5d8f", "#fffdf5"
SW = 8  # ink line width

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t):  # overshoot ease
    t = max(0.0, min(1.0, t)); c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def halftone(base, dot, step=26, grad=True):
    im = Image.new("RGB", (W, H), base); d = ImageDraw.Draw(im)
    for j, y in enumerate(range(0, H + step, step)):
        for x in range((j % 2) * step // 2, W + step, step):
            r = (step * 0.42) * ((y / H) if grad else 0.6)
            if r > 1: d.ellipse([x - r, y - r, x + r, y + r], fill=dot)
    return im

def OT(d, x, y, t, w, s, fill, sw=6, stroke=INK):
    for r, tel in M.runs(t):
        f = M.font(w, s, tel)
        d.text((x, y), r, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
        x += d.textlength(r, font=f)

def OTc(d, cx, y, t, w, s, fill, sw=6, stroke=INK):
    OT(d, cx - M.tlen(d, t, w, s) / 2, y, t, w, s, fill, sw, stroke)

def burst(d, cx, cy, r1, r2, n=14, rot=0.0, fill=YEL, seed=1):
    rnd = random.Random(seed); pts = []
    for i in range(n * 2):
        a = rot + i * math.pi / n; r = (r2 * rnd.uniform(0.85, 1.1)) if i % 2 == 0 else r1
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill, outline=INK, width=SW)

def speed_lines(d, cx, cy, t, n=48, inner=320, col=INK, seed=5):
    rnd = random.Random(seed)
    for i in range(n):
        a = i * 2 * math.pi / n + rnd.uniform(-0.04, 0.04)
        r0 = inner + rnd.uniform(0, 160) + (t * 600 % 120)
        d.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + 1500 * math.cos(a), cy + 1500 * math.sin(a)],
               fill=col, width=rnd.choice([3, 5, 8]))

def word_burst(d, cx, cy, word, st, t0, fill=YEL, txt=RED, size=120, seed=3):
    if st < t0: return
    k = back((st - t0) / 0.35); wob = math.sin(st * 9) * 0.04
    tw = M.tlen(d, word, 800, int(size * k))
    burst(d, cx, cy, (tw / 2 + 40) * k, (tw / 2 + 120) * k, 16, wob, fill, seed)
    OTc(d, cx, cy - size * k * 0.62, word, 800, int(size * k), txt, 7)

# ---------- scenes ----------
def scene_intro(im, d, t, st):
    speed_lines(d, W / 2, 820, t, col=RED)
    word_burst(d, W / 2, 820, "BREAKING!", st, 0.15, YEL, RED, 130, 11)
    k = back((st - 0.6) / 0.4) if st > 0.6 else 0
    if k > 0:
        d.rectangle([60, 1130, W - 60, 1130 + 170 * k], fill=CYAN, outline=INK, width=SW)
        OTc(d, W / 2, 1150, "వార్తలు టుడే", 800, int(110 * k), WHITE, 3)
    if st > 1.2:
        k2 = back((st - 1.2) / 0.35)
        d.rectangle([180, 1340, W - 180, 1340 + 120 * k2], fill=PINK, outline=INK, width=SW)
        OTc(d, W / 2, 1355, "కామిక్ న్యూస్", 800, int(70 * k2), WHITE, 3)

def plane(d, x, y, s=1.0):
    d.polygon([(x, y), (x + 170 * s, y + 10 * s), (x + 190 * s, y + 25 * s), (x, y + 30 * s)], fill=WHITE, outline=INK, width=5)
    d.polygon([(x + 60 * s, y + 12 * s), (x + 100 * s, y - 50 * s), (x + 120 * s, y + 12 * s)], fill=CYAN, outline=INK, width=5)
    for i in range(3): d.line([x - 30 - i * 40, y + 8 + i * 8, x - 120 - i * 40, y + 8 + i * 8], fill=INK, width=5)

def scene_g20(im, d, t, st):
    gx, gy = W / 2, 700; r = 260 * back(st / 0.5)
    d.ellipse([gx - r, gy - r, gx + r, gy + r], fill="#4d96ff", outline=INK, width=SW + 2)
    off = st * 90
    for bx, by, br in [(-150, -80, 110), (80, 40, 130), (180, -170, 70), (-60, 170, 90)]:
        x = gx - r + ((bx + r + off) % (2 * r)); y = gy + by * r / 300
        if (x - gx) ** 2 + (y - gy) ** 2 < (r - br * 0.5) ** 2:
            d.ellipse([x - br * .7, y - br * .5, x + br * .7, y + br * .5], fill="#6bd16b", outline=INK, width=5)
    for i in range(2):
        p = (st * 0.32 + i * 0.5) % 1.0; plane(d, -250 + p * (W + 400), 330 + i * 690, 1.1)
    word_burst(d, W / 2, 1160, "G20 · MIAMI", st, 0.5, YEL, RED, 84, 21)

def hand(d, x, y, sleeve, flip):
    s = -1 if flip else 1
    d.rectangle(sorted_box(x - s * 520, y - 70, x - s * 150, y + 70), fill=sleeve, outline=INK, width=SW)
    d.rounded_rectangle(sorted_box(x - s * 170, y - 85, x + s * 20, y + 85), 60, fill="#f4c18e", outline=INK, width=SW)
    for i in range(3):
        fy = y - 50 + i * 40
        d.line([x - s * 20, fy, x + s * 40, fy], fill=INK, width=5)

def sorted_box(x1, y1, x2, y2): return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]

def scene_trade(im, d, t, st):
    speed_lines(d, W / 2, 900, t, n=36, inner=380, col="#ffffff")
    M_ = ease(st / 1.2); pump = math.sin(st * 14) * 18 if st > 1.2 else 0
    hand(d, W / 2 - 40 - (1 - M_) * 500, 800 + pump, "#ff9933", False)   # India saffron sleeve
    hand(d, W / 2 + 40 + (1 - M_) * 500, 800 + pump, "#d52b1e", True)    # Canada red sleeve
    d.rounded_rectangle([110, 360, 470, 470], 20, fill=WHITE, outline=INK, width=SW); OTc(d, 290, 375, "INDIA", 800, 64, "#ff9933", 5)
    d.rounded_rectangle([610, 360, 970, 470], 20, fill=WHITE, outline=INK, width=SW); OTc(d, 790, 375, "CANADA", 800, 64, "#d52b1e", 5)
    if st > 2.6:
        q = min(1, (st - 2.6) / 0.6)
        d.rounded_rectangle([W / 2 - 200, 520 + q * 30, W / 2 + 200, 640 + q * 40], 20, fill=WHITE, outline=INK, width=SW)
        OTc(d, W / 2, 535 + q * 30, "TARIFF", 800, 70, RED, 4)
        d.line([W / 2 - 220, 650 + q * 30, W / 2 + 220, 510 + q * 30], fill=RED, width=18)
    word_burst(d, W / 2, 1150, "DEAL!", st, 3.8, YEL, "#138808", 140, 33)

def scene_cricket(im, d, t, st):
    speed_lines(d, 820, 560, t, n=40, inner=220)
    ang = -1.9 + ease(st / 0.5) * 1.3; bx, by = 200, 1330
    pts = [(0, -20), (150, -20), (170, -42), (480, -48), (480, 48), (170, 42), (150, 20), (0, 20)]
    d.polygon([(bx + px * math.cos(ang) - py * math.sin(ang), by + px * math.sin(ang) + py * math.cos(ang)) for px, py in pts],
              fill="#e0a96d", outline=INK, width=SW)
    q = ease((st - 0.4) / 1.2) if st > 0.4 else 0
    x, y = 470 + q * 420, 1000 - q * 460
    if q > 0:
        for k in range(1, 4): d.line([x - k * 60, y + k * 90, x - k * 60 - 50, y + k * 90 + 75], fill=INK, width=6)
    d.ellipse([x - 45, y - 45, x + 45, y + 45], fill="#d62828", outline=INK, width=SW)
    d.arc([x - 32, y - 45, x + 32, y + 45], 250, 110, fill=WHITE, width=6)
    word_burst(d, 380, 760, "SIX!", st, 1.0, YEL, RED, 150, 41)
    d.rectangle([90, 360, W - 90, 300 + 60], fill=INK)
    d.rectangle([150, 300, W - 150, 400], fill=WHITE, outline=INK, width=SW)
    OTc(d, W / 2, 312, "IND vs SL · VIZAG", 800, 64, "#1f4fa3", 4)

def scene_market(im, d, t, st):
    d.rectangle([80, 330, W - 80, 1290], fill=WHITE, outline=INK, width=SW)
    for i in range(1, 6): d.line([80, 330 + i * 160, W - 80, 330 + i * 160], fill="#d9d9d9", width=3)
    pts = [(130, 1200), (260, 1120), (380, 1160), (520, 960), (650, 1010), (780, 760), (900, 600)]
    p = ease(st / 2.0); n = 1 + p * (len(pts) - 1); seg = pts[:int(n)]
    if int(n) < len(pts):
        a, b = pts[int(n) - 1], pts[int(n)]; f = n - int(n); seg = seg + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]
    if len(seg) > 1:
        d.line(seg, fill=INK, width=30, joint="curve"); d.line(seg, fill="#2dc653", width=18, joint="curve")
    hx, hy = seg[-1]
    d.polygon([(hx, hy - 60), (hx - 45, hy + 10), (hx + 45, hy + 10)], fill="#2dc653", outline=INK, width=6)
    for i, (lab, val) in enumerate([("SENSEX", "84,605"), ("NIFTY", "25,922")]):
        x = 130 + i * 430
        OT(d, x, 360, lab, 800, 44, "#1f4fa3", 0); OT(d, x, 415, val, 800, 64, INK, 0)
    OT(d, 130, 500, "+0.96%  WEEK", 800, 40, "#2dc653", 0); OT(d, 560, 500, "+0.87%  WEEK", 800, 40, "#2dc653", 0)
    word_burst(d, 360, 880, "UP! UP!", st, 2.0, YEL, "#2dc653", 84, 51)

def scene_outro(im, d, t, st):
    speed_lines(d, W / 2, 860, t, col=CYAN)
    word_burst(d, W / 2, 860, "FOLLOW!", st, 0.1, YEL, RED, 150, 61)
    if st > 0.7:
        k = back((st - 0.7) / 0.35); h = "@varthalu.today"; tw = M.tlen(d, h, 800, int(84 * k))
        d.rectangle([(W - tw) / 2 - 40, 1200, (W + tw) / 2 + 40, 1200 + 130 * k], fill=PINK, outline=INK, width=SW)
        OTc(d, W / 2, 1215, h, 800, int(84 * k), WHITE, 6)
    if st > 1.4:
        OTc(d, W / 2, 1420, "రోజూ తాజా వార్తలు", 800, 64, WHITE, 3)

SCENES = {"intro": (scene_intro, ("#ffd23f", "#f4a259")), "g20": (scene_g20, ("#ff8fab", "#e5577c")),
          "trade": (scene_trade, ("#3ec1d3", "#2a9aa8")), "cricket": (scene_cricket, ("#ffe066", "#f4a259")),
          "market": (scene_market, ("#9bf6a1", "#55c46a")), "outro": (scene_outro, ("#4361ee", "#2b3fb8"))}

def chrome(im, d, caption, t, st):
    # comic caption plates: title strip on top, narrative box bottom
    d.rectangle([40, 60, W - 40, 200], fill=YEL, outline=INK, width=SW)
    OT(d, 80, 82, "వార్తలు టుడే", 800, 56, RED, 0)
    OT(d, 470, 104, "· COMIC NEWS", 800, 40, INK, 0)
    if int(t * 2) % 2 == 0: d.ellipse([W - 120, 112, W - 84, 148], fill=RED, outline=INK, width=4)
    if caption:
        a = back(st / 0.35); lines = M.wrap(d, caption, 800, 62, W - 220)[:3]
        hgt = 60 + len(lines) * 80; y0 = H - 230 - hgt
        x0 = 60 - (1 - a) * 900
        d.rectangle([x0 + 14, y0 + 14, x0 + W - 106, y0 + hgt + 14], fill=INK)
        d.rectangle([x0, y0, x0 + W - 120, y0 + hgt], fill=WHITE, outline=INK, width=SW)
        yy = y0 + 28
        for ln in lines: OT(d, x0 + 40, yy, ln, 800, 62, INK, 0); yy += 80
    d.rectangle([0, 0, W - 1, H - 1], outline=INK, width=24)  # panel border

def main():
    scenes = json.load(open(sys.argv[1], encoding="utf8")); voice, out = sys.argv[2], sys.argv[3]
    total = scenes[-1]["start"] + scenes[-1]["dur"]
    bgs = {k: halftone(*v[1]) for k, v in SCENES.items()}
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", voice, "-filter_complex", "[1:a]adelay=200|200[a]",
                           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    only = float(os.environ.get("ONLY_T", "-1"))
    n = int(total * FPS)
    for f in range(n):
        t = f / FPS
        if only >= 0 and abs(t - only) > 1e-6: continue
        sc = next((s for s in reversed(scenes) if t >= s["start"]), scenes[0])
        st = t - sc["start"]; fn, _ = SCENES[sc["kind"]]
        im = bgs[sc["kind"]].copy(); d = ImageDraw.Draw(im)
        fn(im, d, t, st)
        chrome(im, d, sc.get("caption"), t, st)
        # zoom-punch + flash on each cut
        if st < 0.3:
            z = 1 + 0.12 * (1 - ease(st / 0.3)); cw, ch = int(W / z), int(H / z)
            im = im.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2)).resize((W, H))
            if st < 0.1: im = Image.blend(im, Image.new("RGB", (W, H), "white"), 0.7 * (1 - st / 0.1))
        if only >= 0: im.save(os.environ.get("ONLY_OUT", "frame.png")); ff.stdin.close(); ff.kill(); return
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    print("frames", n, "seconds", round(total, 2))

if __name__ == "__main__":
    main()
