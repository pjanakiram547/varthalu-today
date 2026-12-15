"""Daily English neon news Reel, fully data-driven. No real people are drawn.
Usage: python tools/neon_daily.py spec.json out.mp4
spec.json: {"lines_dir": "...", "scenes": [{"icon": "intro|phone|globe|flags|cricket|chart|film|outro", "tag" (top-level, e.g. "MIDDAY NEWS"),
            "wav": "l1.wav", "caption": "...", "signs": [["TEXT", "pink|cyan|yellow|green|orange|red"], ...],
            "flags": ["india","us"]}]}
Each scene lasts its wav length + 0.5 s; voice is the wavs joined in order.
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cards as M
import neon_news as N
import neon_en as E
from neon_news import W, H, FPS, PINK, CYAN, YEL, GRN, ORG, WHT, LW, ease, flick, floor, sign, dim

RED = E.RED
COL = {"pink": PINK, "cyan": CYAN, "yellow": YEL, "green": GRN, "orange": ORG, "red": RED, "white": WHT}

def ic_globe(d, t, st, sc):
    cx, cy, r = W / 2, 640, 260 * ease(st / 0.6)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN, width=LW)
    for i in range(1, 6):
        yy = cy - r + i * 2 * r / 6; w = math.sqrt(max(0, r * r - (yy - cy) ** 2))
        d.ellipse([cx - w, yy - w * 0.12, cx + w, yy + w * 0.12], outline=dim(CYAN, .6), width=3)
    for i in range(6):
        a = (st * 0.9 + i * math.pi / 6) % math.pi; w = abs(math.cos(a)) * r
        d.ellipse([cx - w, cy - r, cx + w, cy + r], outline=dim(CYAN, .6), width=3)

def ic_phone(d, t, st, sc):
    x0, y0, w, h = W / 2 - 170, 330, 340, 620
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 48, outline=CYAN, width=LW)
    d.rounded_rectangle([x0 + 120, y0 + 22, x0 + 220, y0 + 40], 9, outline=CYAN, width=4)
    down = (not sc.get("ok")) and st < 0.55 * sc["dur"]  # "ok": true = phone working, no outage look
    col = RED if down else GRN
    # generic app tiles: chat bubble, camera, people
    tiles = [(x0 + 55, y0 + 110), (x0 + 195, y0 + 110), (x0 + 55, y0 + 260), (x0 + 195, y0 + 260)]
    for i, (tx, ty) in enumerate(tiles):
        k = flick(st * 3 + i, i) if down else 1.0
        d.rounded_rectangle([tx, ty, tx + 90, ty + 90], 22, outline=dim(col, k), width=5)
    cx, cy = x0 + w / 2, y0 + 500
    for i, r in enumerate((90, 60, 30)):  # wifi arcs
        d.arc([cx - r, cy - r, cx + r, cy + r], 225, 315, fill=col, width=7)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=col)
    if down and int(t * 4) % 2 == 0:
        d.line([cx - 80, cy - 100, cx + 80, cy + 20], fill=RED, width=10)

def us_flag(d, x, y, w):
    h = w * 0.53
    for i in range(7): d.line([x, y + i * h / 6.5, x + w, y + i * h / 6.5], fill=RED if i % 2 == 0 else WHT, width=4)
    d.rectangle([x, y, x + w * 0.4, y + h * 0.54], outline="#4d7bff", width=5)
    for i in range(3):
        for j in range(4): d.ellipse([x + 14 + j * 28, y + 12 + i * 28, x + 22 + j * 28, y + 20 + i * 28], fill=WHT)
    d.rectangle([x, y, x + w, y + h], outline=WHT, width=4)

def india_flag(d, x, y, w):
    h = w * 2 / 3
    for i, c in enumerate([ORG, WHT, GRN]): d.rectangle([x, y + i * h / 3, x + w, y + (i + 1) * h / 3], outline=c, width=5)
    d.ellipse([x + w / 2 - 26, y + h / 2 - 26, x + w / 2 + 26, y + h / 2 + 26], outline="#4d7bff", width=5)

def ic_flags(d, t, st, sc):
    p = ease(st / 0.8)
    india_flag(d, 110 + (1 - p) * -300, 420, 300)
    us_flag(d, W - 110 - 340 + (1 - p) * 300, 430, 340)
    ax, bx = 260, W - 280
    d.line([(ax + (bx - ax) * u, 880 - 200 * math.sin(u * math.pi)) for u in [i / 60 for i in range(61)]], fill=dim(YEL, .5), width=4)
    for j in range(5):
        u = ((st * 0.35) + j / 5) % 1; px, py = ax + (bx - ax) * u, 880 - 200 * math.sin(u * math.pi)
        d.rounded_rectangle([px - 26, py - 18, px + 26, py + 18], 6, outline=YEL, width=5)

def ic_cricket(d, t, st, sc):
    for i in range(3): d.line([W / 2 + 220 + i * 50, 960, W / 2 + 220 + i * 50, 760], fill=YEL, width=LW)
    q = ease(st / 2.0)
    pts = [(200 + u * 700, 900 - 620 * math.sin(u * math.pi * 0.85)) for u in [i / 40 * q for i in range(41)]]
    if len(pts) > 1: d.line(pts, fill=PINK, width=5)
    bx, by = pts[-1]; d.ellipse([bx - 24, by - 24, bx + 24, by + 24], outline=RED, width=LW)
    a = -1.6 + ease(st / 0.5) * 1.2; ox, oy = 200, 920
    bat = [(0, -18), (130, -18), (150, -38), (420, -44), (420, 44), (150, 38), (130, 18), (0, 18)]
    d.polygon([(ox + px * math.cos(a) - py * math.sin(a), oy + px * math.sin(a) + py * math.cos(a)) for px, py in bat], outline=ORG, width=6)

def ic_chart(d, t, st, sc):
    for i in range(5): d.line([110, 400 + i * 120, W - 110, 400 + i * 120], fill="#1d3550", width=2)
    pts = [(130, 640), (250, 600), (370, 690), (490, 620), (610, 680), (730, 610), (850, 650), (950, 630)]
    p = ease(st / 2.2); n = 1 + p * (len(pts) - 1); seg = pts[:int(n)]
    if int(n) < len(pts):
        a, b = pts[int(n) - 1], pts[int(n)]; f = n - int(n); seg = seg + [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]
    if len(seg) > 1: d.line(seg, fill=CYAN, width=10, joint="curve")
    hx, hy = seg[-1]; d.ellipse([hx - 16, hy - 16, hx + 16, hy + 16], fill=CYAN)

def ic_film(d, t, st, sc):
    x0, y0, w, h = W / 2 - 300, 470, 600, 380
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 24, outline=CYAN, width=LW)
    ang = -0.35 * (1 - ease((st % 2.0) / 0.3)) if (st % 2.0) < 0.3 else 0.0
    px, py = x0, y0 - 10
    bar = [(0, 0), (w, 0), (w, -90), (0, -90)]
    d.polygon([(px + bx * math.cos(ang) - by * math.sin(ang), py + bx * math.sin(ang) + by * math.cos(ang)) for bx, by in bar], outline=PINK, width=LW)
    for i in range(5):
        sx = 40 + i * 120
        d.line([(px + sx * math.cos(ang), py + sx * math.sin(ang)),
                (px + (sx + 70) * math.cos(ang) + 90 * math.sin(ang), py + (sx + 70) * math.sin(ang) - 90 * math.cos(ang))], fill=PINK, width=6)
    for i in range(3): d.line([x0 + 40, y0 + 110 + i * 90, x0 + w - 40, y0 + 110 + i * 90], fill=dim(CYAN, .5), width=4)
    cx, cy = x0 + w / 2, y0 + h / 2 + 20
    d.polygon([(cx - 40, cy - 55), (cx - 40, cy + 55), (cx + 60, cy)], outline=YEL, width=6)

ICONS = {"globe": ic_globe, "phone": ic_phone, "flags": ic_flags, "cricket": ic_cricket, "chart": ic_chart, "film": ic_film}

def draw_scene(d, t, st, sc):
    ic = sc["icon"]
    if ic == "intro": E.intro_en(d, t, st); return
    if ic == "outro": E.outro_en(d, t, st); return
    floor(d, t, sc.get("floor", "#2a3a8a"))
    ICONS[ic](d, t, st, sc)
    y = 1000
    for i, (txt, c) in enumerate(sc.get("signs", [])):
        t0 = 0.5 + i * 0.7
        if st < t0: continue
        size = 66 if i == 0 else 48
        if i == 0: sign(d, W / 2, y, txt, size, COL[c], flick(st - t0, 10 + i))
        else: E.ctext(d, y, txt, size, COL[c])
        y += 150 if i == 0 else 80

def main():
    spec = json.load(open(sys.argv[1], encoding="utf8")); out = sys.argv[2]; base = spec["lines_dir"]
    E.TAG = spec.get("tag", "NIGHT NEWS")
    sc = spec["scenes"]; start = 0.0
    for s in sc:
        s["dur"] = round(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "csv=p=0", os.path.join(base, s["wav"])])) + 0.5 + (0.6 if s["icon"] == "outro" else 0), 2)
        s["start"] = round(start, 2); start += s["dur"]
    voice = os.path.join(base, "_voice.wav"); n_ = len(sc)
    flt = "".join(f"[{i}:a]aresample=44100,apad=whole_dur={sc[i]['dur']}[a{i}];" for i in range(n_)) + \
          "".join(f"[a{i}]" for i in range(n_)) + f"concat=n={n_}:v=0:a=1[o]"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error"] + sum([["-i", os.path.join(base, s["wav"])] for s in sc], []) +
                          ["-filter_complex", flt, "-map", "[o]", voice])
    total = start; BG = N.background(); only = float(os.environ.get("ONLY_T", "-1"))
    ff = None if only >= 0 else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(int(total * FPS)):
        t = f / FPS
        if only >= 0 and abs(t - only) > 1e-6: continue
        s = next((x for x in reversed(sc) if t >= x["start"]), sc[0]); st = t - s["start"]
        L = Image.new("RGB", (W, H)); draw_scene(ImageDraw.Draw(L), t, st, s)
        im = ImageChops.add(BG, N.glow(L)); d = ImageDraw.Draw(im)
        E.chrome(d, s.get("caption"), t, st)
        if st < 0.25: im = Image.blend(Image.new("RGB", (W, H)), im, ease(st / 0.25))
        if only >= 0: im.save(os.environ.get("ONLY_OUT", "frame.png")); return
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait(); print("seconds", round(total, 2), [(x["icon"], x["start"]) for x in sc])

if __name__ == "__main__":
    main()
