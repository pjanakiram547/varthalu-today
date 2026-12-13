"""Neon-night news Reel renderer (1080x1920, 30 fps), frames piped to ffmpeg.
Usage: python tools/neon_news.py scenes.json voice.mp3 out.mp4
Same scenes.json as cartoon_news.py. Glowing neon line art on a dark synthwave floor. No real people.
"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards as M

W, H, FPS = 1080, 1920, 30
PINK, CYAN, YEL, GRN, ORG, VIO, WHT = "#ff2fd1", "#22e6ff", "#ffe14d", "#39ff88", "#ff9a3c", "#a46bff", "#ffffff"
LW = 7

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def flick(st, seed=0):
    """neon switch-on flicker over the first 0.6 s"""
    if st > 0.6: return 1.0
    r = random.Random(int(st * 30) + seed * 100).random()
    return 1.0 if r > 0.45 else 0.15

def background():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=(int(10 + 30 * t), int(6 + 4 * t), int(30 + 40 * t)))
    rnd = random.Random(4)
    for _ in range(120):
        x, y = rnd.randrange(W), rnd.randrange(1150); r = rnd.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 200, 255))
    return im

def floor(d, t, col=VIO):
    hy = 1180
    for i in range(14):  # moving horizontal lines
        p = ((i + t * 1.2) % 14) / 14; y = hy + (H - hy) * p ** 2
        d.line([0, y, W, y], fill=col, width=3)
    for i in range(-10, 11):
        d.line([W / 2 + i * 40, hy, W / 2 + i * 260, H], fill=col, width=3)

def dim(c, k):
    r, g, b = Image.new("RGB", (1, 1), c).getpixel((0, 0)); return (int(r * k), int(g * k), int(b * k))

def sign(d, cx, y, txt, size, col, k=1.0, pad=36):
    tw = M.tlen(d, txt, 800, size)
    d.rounded_rectangle([cx - tw / 2 - pad, y - 20, cx + tw / 2 + pad, y + size * 1.25 + 20], 30, outline=dim(col, k), width=LW)
    M.text(d, cx - tw / 2, y, txt, 800, size, dim(col, k))

# ---------- scenes (draw on the glow layer L) ----------
def scene_intro(d, t, st):
    floor(d, t)
    k = flick(st, 1); sign(d, W / 2, 520, "వార్తలు టుడే", 120, PINK, k)
    k2 = flick(st - 0.5, 2) if st > 0.5 else 0
    if k2: sign(d, W / 2, 800, "NIGHT NEWS", 84, CYAN, k2)
    if st > 1.1 and int(t * 2) % 2 == 0:
        d.ellipse([W / 2 - 22, 1040, W / 2 + 22, 1084], fill="#ff3355"); M.text(d, W / 2 + 40, 1032, "LIVE", 800, 48, "#ff3355")

def scene_g20(d, t, st):
    floor(d, t, "#3b2a8a")
    cx, cy, r = W / 2, 720, 290 * ease(st / 0.6)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN, width=LW)
    for i in range(1, 6):  # latitudes
        yy = cy - r + i * 2 * r / 6; w = math.sqrt(max(0, r * r - (yy - cy) ** 2))
        d.ellipse([cx - w, yy - w * 0.12, cx + w, yy + w * 0.12], outline=dim(CYAN, .6), width=3)
    for i in range(6):  # rotating meridians
        a = (st * 0.9 + i * math.pi / 6) % math.pi; w = abs(math.cos(a)) * r
        d.ellipse([cx - w, cy - r, cx + w, cy + r], outline=dim(CYAN, .6), width=3)
    sign(d, W / 2, 1080, "G20 · MIAMI", 92, PINK, flick(st - 0.4, 3) if st > 0.4 else 0)
    for px, s in ((120, 1), (960, -1)):  # neon palms
        d.line([px, 1180, px + s * 30, 900], fill=GRN, width=LW)
        for a in range(5):
            ang = -2.6 + a * 0.55 + math.sin(t * 2 + a) * 0.06
            ex = px + s * 30 + s * 150 * math.cos(ang if s > 0 else math.pi - ang); ey = 900 + 150 * math.sin(ang) + 40
            d.line([px + s * 30, 900, ex, ey], fill=GRN, width=5)

def scene_trade(d, t, st):
    floor(d, t, "#2a3a8a")
    # India flag (outline neon)
    x, y, w = 110, 420, 300; h = w * 2 / 3
    for i, c in enumerate([ORG, WHT, GRN]): d.rectangle([x, y + i * h / 3, x + w, y + (i + 1) * h / 3], outline=c, width=5)
    d.ellipse([x + w / 2 - 28, y + h / 2 - 28, x + w / 2 + 28, y + h / 2 + 28], outline="#4d7bff", width=5)
    # Canada flag outline
    x2 = W - 110 - 340; d.rectangle([x2, y, x2 + 340, y + 170], outline="#ff3355", width=5)
    d.rectangle([x2 + 85, y, x2 + 255, y + 170], outline=WHT, width=5)
    pts = [(0, -1), (.3, -.5), (.75, -.25), (.5, .1), (.15, .4), (0, .9), (-.15, .4), (-.5, .1), (-.75, -.25), (-.3, -.5)]
    d.polygon([(x2 + 170 + px * 60, y + 85 + py * 60) for px, py in pts], outline="#ff3355", width=5)
    # trade route arc with flowing dots
    ax, bx = 260, W - 280
    path = [(ax + (bx - ax) * u, 980 - 240 * math.sin(u * math.pi)) for u in [i / 60 for i in range(61)]]
    d.line(path, fill=dim(YEL, .5), width=4)
    for j in range(6):
        u = ((st * 0.35) + j / 6) % 1; px, py = ax + (bx - ax) * u, 980 - 240 * math.sin(u * math.pi)
        d.rounded_rectangle([px - 26, py - 18, px + 26, py + 18], 6, outline=YEL, width=5)
    if st > 2.4:
        q = flick(st - 2.4, 4); sign(d, W / 2, 1080, "TARIFF", 70, "#ff3355", q)
        if st > 2.9: d.line([W / 2 - 200, 1200, W / 2 + 200, 1060], fill="#ff3355", width=12)
    if st > 4.0: sign(d, W / 2, 1270 - 40, "DEAL DONE", 80, GRN, flick(st - 4.0, 5))

def scene_cricket(d, t, st):
    floor(d, t, "#1f5a3a")
    for lx in (150, W - 150):  # flood lights
        d.line([lx, 330, lx, 760], fill=dim(WHT, .7), width=6)
        for i in range(3):
            for j in range(3): d.ellipse([lx - 60 + j * 44, 270 + i * 30, lx - 30 + j * 44, 296 + i * 30], outline=YEL, width=4)
    sign(d, W / 2, 470, "IND vs SL", 96, CYAN, flick(st, 6))
    M.text(d, W / 2 - M.tlen(d, "VIZAG · 1st ODI", 800, 46) / 2, 640, "VIZAG · 1st ODI", 800, 46, dim(PINK, 1))
    for i in range(3): d.line([W / 2 - 60 + i * 60, 1150, W / 2 - 60 + i * 60, 920], fill=YEL, width=LW)
    d.line([W / 2 - 75, 915, W / 2 + 75, 915], fill=YEL, width=5)
    q = ease(st / 2.2); pts = [(160 + u * 760, 1100 - 700 * math.sin(u * math.pi * 0.9) + u * 200) for u in [i / 40 * q for i in range(41)]]
    if len(pts) > 1: d.line(pts, fill=PINK, width=5)
    bx, by = pts[-1]; d.ellipse([bx - 26, by - 26, bx + 26, by + 26], outline="#ff3355", width=LW)

def scene_market(d, t, st):
    floor(d, t, "#1f4a5a")
    for i, (lab, val, pc) in enumerate([("SENSEX", "84,605", "+0.96%"), ("NIFTY", "25,922", "+0.87%")]):
        x = 110 + i * 460
        M.text(d, x, 350, lab, 800, 44, CYAN); M.text(d, x, 410, val, 800, 76, WHT); M.text(d, x, 510, pc + " WEEK", 800, 40, GRN)
    for i in range(5): d.line([110, 640 + i * 120, W - 110, 640 + i * 120], fill="#1d3550", width=2)
    pts = [(130, 1110), (270, 1040), (400, 1080), (540, 900), (670, 950), (800, 760), (930, 640)]
    p = ease(st / 2.2); n = 1 + p * (len(pts) - 1); seg = pts[:int(n)]
    if int(n) < len(pts):
        a, b = pts[int(n) - 1], pts[int(n)]; f = n - int(n); seg = seg + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]
    if len(seg) > 1: d.line(seg, fill=GRN, width=10, joint="curve")
    hx, hy = seg[-1]; d.ellipse([hx - 18, hy - 18, hx + 18, hy + 18], fill=GRN)
    if st > 2.2: d.polygon([(930, 560), (885, 630), (975, 630)], outline=GRN, width=6)

def scene_outro(d, t, st):
    floor(d, t)
    sign(d, W / 2, 560, "FOLLOW", 120, PINK, flick(st, 7))
    if st > 0.6: sign(d, W / 2, 820, "@varthalu.today", 80, CYAN, flick(st - 0.6, 8))
    if st > 1.3: M.text(d, W / 2 - M.tlen(d, "రోజూ తాజా వార్తలు", 800, 60) / 2, 1030, "రోజూ తాజా వార్తలు", 800, 60, YEL)

SCENES = {"intro": scene_intro, "g20": scene_g20, "trade": scene_trade, "cricket": scene_cricket,
          "market": scene_market, "outro": scene_outro}

def glow(L):
    small = L.resize((W // 3, H // 3)); g1 = small.filter(ImageFilter.GaussianBlur(6)).resize((W, H))
    g2 = small.filter(ImageFilter.GaussianBlur(16)).resize((W, H))
    return ImageChops.add(ImageChops.add(g2, g1), L)

def chrome(im, d, caption, t, st):
    d.rounded_rectangle([36, 60, W - 36, 196], 30, fill=(12, 8, 34), outline=PINK, width=4)
    M.text(d, 80, 80, "వార్తలు టుడే", 800, 54, WHT)
    M.text(d, 450, 102, "· NIGHT NEWS", 800, 38, CYAN)
    if int(t * 2) % 2 == 0: d.ellipse([W - 110, 112, W - 80, 142], fill="#ff3355")
    if caption:
        a = ease(st / 0.4); lines = M.wrap(d, caption, 800, 60, W - 220)[:3]
        hgt = 56 + len(lines) * 78; y0 = H - 240 - hgt + (1 - a) * 120
        d.rounded_rectangle([60, y0, W - 60, y0 + hgt], 34, fill=(14, 10, 40), outline=CYAN, width=5)
        yy = y0 + 26
        for ln in lines: M.text(d, 100, yy, ln, 800, 60, WHT); yy += 78

def main():
    scenes = json.load(open(sys.argv[1], encoding="utf8")); voice, out = sys.argv[2], sys.argv[3]
    total = scenes[-1]["start"] + scenes[-1]["dur"]; BG = background()
    only = float(os.environ.get("ONLY_T", "-1"))
    ff = None if only >= 0 else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice, "-filter_complex", "[1:a]adelay=200|200[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = int(total * FPS)
    for f in range(n):
        t = f / FPS
        if only >= 0 and abs(t - only) > 1e-6: continue
        sc = next((s for s in reversed(scenes) if t >= s["start"]), scenes[0]); st = t - sc["start"]
        L = Image.new("RGB", (W, H)); SCENES[sc["kind"]](ImageDraw.Draw(L), t, st)
        im = ImageChops.add(BG, glow(L)); d = ImageDraw.Draw(im)
        chrome(im, d, sc.get("caption"), t, st)
        if st < 0.25:  # fade-through-black cut
            im = Image.blend(Image.new("RGB", (W, H)), im, ease(st / 0.25))
        if only >= 0: im.save(os.environ.get("ONLY_OUT", "frame.png")); return
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait(); print("frames", n, "seconds", round(total, 2))

if __name__ == "__main__":
    main()
