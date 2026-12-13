"""Cartoon news Reel renderer (1080x1920, 30 fps), frames piped to ffmpeg.
Usage: python tools/cartoon_news.py scenes.json voice.mp3 out.mp4
scenes.json: [{"kind":"intro|g20|trade|cricket|market|outro","start":s,"dur":s,"caption":"..."}]
Mascot: Chilaka, an original cartoon parrot reporter. No real people are drawn.
"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards as M  # Telugu + Latin text helpers

W, H, FPS = 1080, 1920, 30
NAVY, RED = "#12213f", "#d0152e"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def pop(t, d=0.35):
    t = max(0.0, min(1.0, t / d))
    return 1 + 0.18 * math.sin(t * math.pi) * (1 - t) if t < 1 else 1.0

# ---------- shared pieces ----------
def sky(top, bottom):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    a, b = Image.new("RGB", (1, 1), top).getpixel((0, 0)), Image.new("RGB", (1, 1), bottom).getpixel((0, 0))
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return im

def cloud(d, x, y, s, fill="white"):
    for dx, dy, r in [(0, 0, 60), (55, -25, 70), (120, 0, 60), (60, 20, 60)]:
        d.ellipse([x + dx * s - r * s, y + dy * s - r * s, x + dx * s + r * s, y + dy * s + r * s], fill=fill)

def india_flag(d, x, y, w, wave=0):
    h = w * 2 / 3; s = h / 3
    for i, c in enumerate(["#ff9933", "#ffffff", "#138808"]):
        off = math.sin(wave + i) * 4
        d.rectangle([x, y + i * s + off, x + w, y + (i + 1) * s + off], fill=c)
    cx, cy, r = x + w / 2, y + h / 2 + math.sin(wave + 1) * 4, s * 0.42
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline="#000080", width=max(2, int(w / 60)))
    for k in range(24):
        a = k * math.pi / 12; d.line([cx, cy, cx + r * math.cos(a), cy + r * math.sin(a)], fill="#000080", width=1)
    d.rectangle([x, y, x + w, y + h], outline="#333", width=2)

def maple(d, cx, cy, r, fill="#d52b1e"):
    pts = [(0, -1), (.13, -.62), (.32, -.72), (.25, -.3), (.62, -.48), (.55, -.32), (.86, -.2), (.74, -.05),
           (.83, .1), (.45, .2), (.5, .42), (.08, .3), (.08, .75), (-.08, .75), (-.08, .3), (-.5, .42), (-.45, .2),
           (-.83, .1), (-.74, -.05), (-.86, -.2), (-.55, -.32), (-.62, -.48), (-.25, -.3), (-.32, -.72), (-.13, -.62)]
    d.polygon([(cx + px * r, cy + py * r) for px, py in pts], fill=fill)

def canada_flag(d, x, y, w, wave=0):
    h = w / 2; off = math.sin(wave) * 4
    d.rectangle([x, y + off, x + w, y + h + off], fill="white")
    d.rectangle([x, y + off, x + w / 4, y + h + off], fill="#d52b1e")
    d.rectangle([x + 3 * w / 4, y + off, x + w, y + h + off], fill="#d52b1e")
    maple(d, x + w / 2, y + h / 2 + off + h * 0.04, h * 0.38)
    d.rectangle([x, y + off, x + w, y + h + off], outline="#333", width=2)

def pole(d, x, y1, y2):
    d.rectangle([x - 6, y1, x + 6, y2], fill="#8a8f98"); d.ellipse([x - 14, y1 - 22, x + 14, y1 + 6], fill="#f2c230")

def parrot(im, cx, cy, s, t, talking, wave=False):
    """Chilaka the parrot reporter, holding a mic; beak opens while talking."""
    L = Image.new("RGBA", (int(420 * s), int(520 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    k = s; bob = math.sin(t * 6) * 6 * k
    def E(x1, y1, x2, y2, f): d.ellipse([x1 * k, y1 * k + bob, x2 * k, y2 * k + bob], fill=f)
    E(110, 300, 250, 500, "#1e8f3e")                      # tail
    E(80, 170, 330, 450, "#2fbf55")                       # body
    E(125, 260, 285, 445, "#bff0a8")                      # belly
    wing_a = math.sin(t * 10) * 25 if wave else 0
    d.polygon([(285 * k, 250 * k + bob), (370 * k, (190 - wing_a) * k + bob), (330 * k, 330 * k + bob)], fill="#1e8f3e")  # wing
    E(95, 40, 325, 260, "#36cf60")                        # head
    E(180, 95, 250, 165, "white"); E(205, 112, 243, 150, "#111"); E(220, 118, 232, 130, "white")  # eye
    open_ = (abs(math.sin(t * 22)) * 26 * k) if talking else 0
    d.polygon([(245 * k, 150 * k + bob), (345 * k, 175 * k + bob), (300 * k, 205 * k + bob), (245 * k, 205 * k + bob)], fill="#ff6b2c")  # upper beak
    d.polygon([(250 * k, 205 * k + bob), (300 * k, 205 * k + bob + open_ * 0.2), (262 * k, 232 * k + bob + open_)], fill="#d9481b")  # lower beak
    E(120, 150, 165, 195, "#ff8fa3")                      # cheek
    d.rectangle([40 * k, 250 * k + bob, 58 * k, 380 * k + bob], fill="#333")     # mic stick
    E(20, 200, 80, 270, "#555"); E(28, 208, 72, 262, "#888")                     # mic head
    d.rectangle([30 * k, 262 * k + bob, 70 * k, 292 * k + bob], fill=RED)        # mic flag
    im.paste(L, (int(cx - L.width / 2), int(cy - L.height / 2)), L)

def chrome(im, d, caption, t, scene_t):
    # top bar
    d.rounded_rectangle([36, 70, W - 36, 210], 36, fill=NAVY)
    logo = Image.open(os.path.join(ROOT, "tools", "logo.png")).convert("RGB").crop((190, 350, 910, 750)).resize((140, 78))
    box = Image.new("RGB", (166, 100), "white"); box.paste(logo, (13, 11)); im.paste(box, (64, 90))
    M.text(d, 256, 92, "వార్తలు టుడే", 800, 46, "white")
    M.text(d, 258, 150, "కార్టూన్ న్యూస్ · Cartoon News", 400, 28, "#cfe0ff")
    # live dot
    if int(t * 2) % 2 == 0: d.ellipse([W - 110, 125, W - 80, 155], fill=RED)
    # caption box
    if caption:
        a = ease(scene_t / 0.4); y0 = H - 560 + (1 - a) * 200
        lines = M.wrap(d, caption, 800, 60, W - 200)[:3]
        hgt = 60 + len(lines) * 78
        d.rounded_rectangle([60, y0, W - 60, y0 + hgt], 40, fill="white", outline=NAVY, width=6)
        yy = y0 + 30
        for ln in lines:
            M.text(d, 100, yy, ln, 800, 60, NAVY); yy += 78

# ---------- scenes ----------
def scene_intro(im, d, t, st):
    rnd = random.Random(7)
    for i in range(70):
        x = rnd.randrange(W); sp = rnd.uniform(150, 380); y = (rnd.randrange(H) + st * sp) % H
        c = rnd.choice(["#ffd166", "#ef476f", "#06d6a0", "#118ab2", "#ffffff"])
        d.rectangle([x, y, x + 18, y + 30], fill=c)
    s = pop(st, 0.5)
    M.text(d, 0, 0, "", 400, 10, "white")
    title = "వార్తలు టుడే"
    tw = M.tlen(d, title, 800, int(120 * s))
    M.text(d, (W - tw) / 2, 330, title, 800, int(120 * s), "white")
    sub = "కార్టూన్ న్యూస్"
    tw = M.tlen(d, sub, 800, 80)
    d.rounded_rectangle([(W - tw) / 2 - 40, 500, (W + tw) / 2 + 40, 620], 60, fill=RED)
    M.text(d, (W - tw) / 2, 510, sub, 800, 80, "white")
    parrot(im, W / 2, 1180, 1.6 * s, t, talking=True, wave=True)

def scene_g20(im, d, t, st):
    # sun + palms + globe + planes heading to Miami
    d.ellipse([780, 300, 1000, 520], fill="#ffd34d")
    for i in range(3): cloud(d, (120 + i * 360 + st * 40) % (W + 200) - 100, 330 + i * 60, 0.8)
    d.rectangle([0, 1250, W, H], fill="#36c2d6"); d.rectangle([0, 1180, W, 1260], fill="#f6dd9e")
    for px in (110, 960):
        d.line([px, 1210, px + 30, 860], fill="#8b5a2b", width=26)
        for a in range(5):
            ang = -2.6 + a * 0.55 + math.sin(t * 2 + a) * 0.06
            d.line([px + 30, 860, px + 30 + 170 * math.cos(ang), 860 + 170 * math.sin(ang) + 40], fill="#2e9e4f", width=22)
    gx, gy, r = W / 2, 800, 250 * pop(st)
    d.ellipse([gx - r, gy - r, gx + r, gy + r], fill="#3a86ff", outline=NAVY, width=8)
    off = (st * 120) % (2 * r)
    for bx, by, br in [(-120, -60, 90), (60, 40, 110), (150, -120, 60), (-40, 140, 70)]:
        x = gx - r + ((bx + r + off) % (2 * r)); y = gy + by
        if (x - gx) ** 2 + (y - gy) ** 2 < (r - br * 0.4) ** 2:
            d.ellipse([x - br * .7, y - br * .5, x + br * .7, y + br * .5], fill="#4cc96b")
    tag = "G20 · MIAMI"; tw = M.tlen(d, tag, 800, 64)
    d.rounded_rectangle([gx - tw / 2 - 30, gy - 40, gx + tw / 2 + 30, gy + 50], 30, fill="white")
    M.text(d, gx - tw / 2, gy - 34, tag, 800, 64, NAVY)
    for i in range(3):
        p = ((st * 0.35 + i * 0.33) % 1.0); x = -150 + p * (W + 300); y = 560 + i * 40 - math.sin(p * math.pi) * 60
        d.polygon([(x, y), (x + 110, y + 8), (x, y + 18)], fill="white"); d.polygon([(x + 30, y + 8), (x + 55, y - 30), (x + 70, y + 8)], fill="#e6e6e6")

def scene_trade(im, d, t, st):
    d.rectangle([0, 1150, W, H], fill="#2b7bd6")
    for i in range(10):
        wx = (i * 130 + st * 80) % (W + 130) - 65; d.arc([wx, 1150, wx + 120, 1200], 0, 180, fill="#9fd0ff", width=6)
    pole(d, 170, 330, 1150); india_flag(d, 176, 340, 260, t * 4)
    pole(d, 910, 330, 1150); canada_flag(d, 916 - 280 - 12, 340, 280, t * 4 + 1)
    # ship crossing between the flags
    p = ease(st / 4.5); sx = 120 + p * 520; sy = 1080 + math.sin(t * 3) * 8
    d.polygon([(sx, sy), (sx + 360, sy), (sx + 320, sy + 90), (sx + 40, sy + 90)], fill=NAVY)
    for i, (lab, c) in enumerate([("TEXTILES", "#ff9933"), ("PHARMA", "#06d6a0"), ("SHOES", "#ffd166")]):
        bx = sx + 20 + i * 112; d.rectangle([bx, sy - 90, bx + 100, sy], fill=c, outline=NAVY, width=4)
        tw = M.tlen(d, lab, 700, 20); M.text(d, bx + 50 - tw / 2, sy - 58, lab, 700, 20, NAVY)
    # tariff tag dropping off
    if st > 2.0:
        q = min(1, (st - 2.0) / 1.2); tx, ty = 540, 650 + q * 90
        d.rounded_rectangle([tx - 190, ty, tx + 190, ty + 120], 24, fill="white", outline=RED, width=6)
        M.text(d, tx - 150, ty + 18, "TARIFF", 800, 52, RED)
        d.line([tx - 170, ty + 100, tx + 170, ty + 20], fill=RED, width=12)
    if st > 3.6:
        tw = M.tlen(d, "DEAL DONE!", 800, 56)
        d.rounded_rectangle([W / 2 - tw / 2 - 30, 880, W / 2 + tw / 2 + 30, 970], 30, fill="#06d6a0")
        M.text(d, W / 2 - tw / 2, 890, "DEAL DONE!", 800, 56, "white")

def scene_cricket(im, d, t, st):
    d.rectangle([0, 950, W, H], fill="#3fae49")
    for i in range(8): d.rectangle([0, 950 + i * 120, W, 1010 + i * 120], fill="#47bd52")
    d.pieslice([-200, 420, W + 200, 1100], 180, 360, fill="#6c7a89")
    for row in range(5):
        for col in range(26):
            c = ["#ff9933", "#ffffff", "#138808", "#1f4fa3", "#ffd166"][(row + col) % 5]
            x = 30 + col * 40; y = 640 + row * 50 + abs(col - 13) * 6 + math.sin(t * 8 + col) * (6 if row % 2 else 0)
            d.ellipse([x, y, x + 26, y + 26], fill=c)
    for lx in (120, W - 120):
        d.rectangle([lx - 8, 300, lx + 8, 640], fill="#777")
        d.rectangle([lx - 60, 280, lx + 60, 330], fill="#ffeaa0")
    # bat + ball
    bx, by = 330, 1300
    ang = -0.9 + min(1.0, st * 1.6) * 1.4
    pts = [(0, -12), (260, -24), (260, 24), (0, 12)]
    rot = [(bx + px * math.cos(ang) - py * math.sin(ang), by + px * math.sin(ang) + py * math.cos(ang)) for px, py in pts]
    d.polygon(rot, fill="#d9a066", outline="#8b5a2b")
    if st > 0.6:
        q = (st - 0.6) * 1.1; x = 480 + q * 700; y = 1250 - q * 900 + q * q * 260
        for k in range(6): d.ellipse([x - 22 - k * 40, y - 22 + k * 30, x + 22 - k * 40, y + 22 + k * 30], fill=(255, 255, 255))
        d.ellipse([x - 30, y - 30, x + 30, y + 30], fill="#c8102e"); d.arc([x - 22, y - 30, x + 22, y + 30], 250, 110, fill="white", width=4)
    tag = "IND vs SL · VIZAG"; tw = M.tlen(d, tag, 800, 58)
    d.rounded_rectangle([W / 2 - tw / 2 - 30, 440, W / 2 + tw / 2 + 30, 540], 30, fill="white")
    M.text(d, W / 2 - tw / 2, 452, tag, 800, 58, NAVY)

def scene_market(im, d, t, st):
    d.rounded_rectangle([90, 330, W - 90, 1250], 40, fill="#0f1b33")
    for i in range(6): d.line([130, 400 + i * 140, W - 130, 400 + i * 140], fill="#22355c", width=3)
    pts = [(150, 1110), (290, 1040), (420, 1080), (560, 900), (700, 940), (840, 700), (930, 560)]
    p = ease(st / 2.5); n = 1 + p * (len(pts) - 1); seg = []
    for i in range(int(n)): seg.append(pts[i])
    if int(n) < len(pts):
        a, b = pts[int(n) - 1], pts[int(n)]; f = n - int(n); seg.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    if len(seg) > 1: d.line(seg, fill="#2ee86b", width=18, joint="curve")
    hx, hy = seg[-1]; d.ellipse([hx - 22, hy - 22, hx + 22, hy + 22], fill="#2ee86b")
    if st > 2.3:
        d.polygon([(930, 470), (870, 570), (990, 570)], fill="#2ee86b")
    for i in range(5):
        cx = 220 + i * 160; bounce = abs(math.sin(t * 5 + i)) * 50
        d.ellipse([cx - 45, 1330 - bounce, cx + 45, 1420 - bounce], fill="#f2c230", outline="#b8860b", width=6)
        d.ellipse([cx - 25, 1350 - bounce, cx + 25, 1400 - bounce], outline="#b8860b", width=5)
    for i, (lab, val) in enumerate([("SENSEX · WEEK", "84,605 (+0.96%)"), ("NIFTY · WEEK", "25,922 (+0.87%)")]):
        x = 140 + i * 420
        M.text(d, x, 360, lab, 700, 34, "#9fb4d9"); M.text(d, x, 400, val, 800, 42, "#2ee86b")

def scene_outro(im, d, t, st):
    rnd = random.Random(3)
    for i in range(40):
        x = rnd.randrange(W); y = (rnd.randrange(H) + st * rnd.uniform(100, 300)) % H
        d.ellipse([x, y, x + 16, y + 16], fill=rnd.choice(["#ffd166", "#06d6a0", "#ef476f"]))
    parrot(im, W / 2, 900, 1.4, t, talking=st < 3.3, wave=True)
    s = pop(st, 0.5); txt = "Follow"; tw = M.tlen(d, txt, 800, int(80 * s))
    M.text(d, (W - tw) / 2, 1330, txt, 800, int(80 * s), "white")
    h = "@varthalu.today"; tw = M.tlen(d, h, 800, 84)
    d.rounded_rectangle([(W - tw) / 2 - 40, 1440, (W + tw) / 2 + 40, 1560], 60, fill=RED)
    M.text(d, (W - tw) / 2, 1452, h, 800, 84, "white")

SCENES = {"intro": (scene_intro, ("#ff8a3d", "#ffcf5a")), "g20": (scene_g20, ("#8fd3ff", "#e8f7ff")),
          "trade": (scene_trade, ("#a7e3ff", "#f3fbff")), "cricket": (scene_cricket, ("#7cc6ff", "#d9f0ff")),
          "market": (scene_market, ("#1b2a4a", "#3b5998")), "outro": (scene_outro, ("#12213f", "#2b4c8c"))}

def main():
    scenes = json.load(open(sys.argv[1], encoding="utf8")); voice, out = sys.argv[2], sys.argv[3]
    total = scenes[-1]["start"] + scenes[-1]["dur"]
    bgs = {k: sky(*v[1]) for k, v in SCENES.items()}
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", voice, "-filter_complex", "[1:a]adelay=200|200[a]",
                           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    n = int(total * FPS)
    for f in range(n):
        t = f / FPS
        sc = next((s for s in reversed(scenes) if t >= s["start"]), scenes[0])
        st = t - sc["start"]; fn, _ = SCENES[sc["kind"]]
        im = bgs[sc["kind"]].copy(); d = ImageDraw.Draw(im)
        fn(im, d, t, st)
        if sc["kind"] not in ("intro", "outro"):
            parrot(im, 190, H - 190, 0.62, t, talking=True)
        chrome(im, d, sc.get("caption"), t, st)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    print("frames", n, "seconds", round(total, 2))

if __name__ == "__main__":
    main()
