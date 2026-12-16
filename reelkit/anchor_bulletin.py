"""Varthalu Today talking-anchor news bulletin renderer.

Usage:  python reelkit/anchor_bulletin.py spec.json OUT_BASE
Writes  OUT_BASE.mp4 (1280x720) and OUT_BASE-reel.mp4 (1080x1920, for Instagram Reels).

spec.json:
{
  "slot": "EVENING",                      # MORNING / AFTERNOON / EVENING / NIGHT
  "date_label": "16 DEC 2026",
  "segments": [                           # in order; first and last should use "img": "anchor"
    {"img": "anchor", "cat": "GOOD EVENING", "head": "Tonight's top headlines",
     "audio": "/abs/seg0.mp3", "text": "Good evening, and welcome to Varthalu Today. Here are tonight's top headlines."},
    {"img": "/abs/story1.png", "cat": "MARKETS", "head": "Sensex crashes ~900 pts", "audio": "/abs/seg1.mp3",
     "text": "...exact words spoken in seg1, used for subtitles (digits are fine here)..."},
    ...
  ]
}
- "img": "anchor" uses reelkit/anchor.png with a mouth animated from the voice loudness.
- Story images: any 16:9 picture (1280x720 is ideal). Headlines up to ~45 chars, cat up to ~14 chars.
- Needs ffmpeg, Pillow, numpy. Subtitles are timed by text length within each segment.
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1280, 720, 30, 44100
LEAD, GAP, TAIL, XF = 2.0, 0.45, 2.2, 0.5
MX, MY = 627, 193          # mouth centre on anchor.png (1280x720)

def font(bold, size):
    for p in (f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
              f"/usr/share/fonts/truetype/liberation/LiberationSans-{'Bold' if bold else 'Regular'}.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)
fCat, fHead, fSub, fK, fTick, fBrand = font(1, 22), font(1, 34), font(1, 28), font(1, 22), font(0, 24), font(1, 26)
ease = lambda x: 1 - (1 - max(0, min(1, x))) ** 3

def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16)

# ---------- anchor with animated mouth ----------
_anchor = Image.open(os.path.join(HERE, "anchor.png")).convert("RGB").resize((W, H))
_a = np.asarray(_anchor).astype(int)
_skin = tuple(int(v) for v in np.median(np.concatenate(
    [_a[205:215, 600:655].reshape(-1, 3), _a[180:188, 585:600].reshape(-1, 3)]), axis=0))
_m = Image.new("L", (W, H), 0); ImageDraw.Draw(_m).ellipse([MX - 30, MY - 15, MX + 30, MY + 15], fill=255)
_erased = Image.composite(Image.new("RGB", (W, H), _skin), _anchor, _m.filter(ImageFilter.GaussianBlur(4)))
_mouth_cache = {}
def anchor_frame(o):
    o = round(o * 8) / 8
    if o not in _mouth_cache:
        im = _erased.copy(); d = ImageDraw.Draw(im)
        if o < 0.12:
            d.arc([MX - 22, MY - 14, MX + 22, MY + 6], 20, 160, fill=(90, 35, 30), width=3)
        else:
            h = 5 + 17 * o; w = 20 + 4 * o
            d.ellipse([MX - w, MY - h / 2 + 1, MX + w, MY + h / 2 + 1], fill=(95, 22, 28), outline=(70, 25, 22), width=2)
            d.chord([MX - w + 3, MY - h / 2 + 2, MX + w - 3, MY - h / 2 + 2 + h * 0.55], 180, 360, fill="white")
            if h > 12: d.ellipse([MX - w * .5, MY + h / 2 - 7, MX + w * .5, MY + h / 2 + 1], fill=(205, 90, 100))
        _mouth_cache[o] = big(im)
    return _mouth_cache[o]

def big(im):
    r = max(W * 1.18 / im.width, H * 1.18 / im.height)
    return im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)

def chunks(text):
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p.strip()]
    out = []
    for p in parts:
        while len(p) > 70 and "," in p[20:-10]:
            i = p.index(",", 20) + 1
            if i > len(p) - 10: break
            out.append(p[:i].strip()); p = p[i:].strip()
        out.append(p)
    return out

def main(spec_path, out_base):
    spec = json.load(open(spec_path))
    segs = spec["segments"]
    # ---- audio timeline ----
    pieces, t, scenes, cues = [np.zeros(int(SR * LEAD), np.int16)], LEAD, [], []
    for i, s in enumerate(segs):
        a = decode(s["audio"]); d = len(a) / SR
        scenes.append({"start": 0.0 if i == 0 else t - 0.25, "img": s["img"], "cat": s["cat"], "head": s["head"]})
        cs = chunks(s["text"]); tot = sum(len(c) for c in cs) or 1; ct = t
        for c in cs:
            cd = d * len(c) / tot; cues.append((ct, ct + cd, c)); ct += cd
        pieces += [a, np.zeros(int(SR * GAP), np.int16)]; t += d + GAP
    pieces.append(np.zeros(int(SR * TAIL), np.int16))
    audio = np.concatenate(pieces); DUR = len(audio) / SR; N = int(DUR * FPS)
    wav = out_base + ".wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", wav],
                   input=audio.tobytes(), check=True)
    hop = SR // FPS; af = audio.astype(float)
    env = np.array([np.sqrt(np.mean(af[k * hop:(k + 1) * hop] ** 2)) for k in range(len(af) // hop)])
    env = np.convolve(env / max(1, np.percentile(env[env > 0], 95) if (env > 0).any() else 1), [.25, .5, .25], "same")
    def openness(tt):
        k = int(tt * FPS)
        if k >= len(env): return 0.0
        v = env[k]; return 0.0 if v < 0.18 else min(1.0, (v - 0.18) / 0.7)
    imgs = {s["img"]: big(Image.open(s["img"]).convert("RGB")) for s in scenes if s["img"] != "anchor"}
    ticker = "  •  " + "  •  ".join(s["head"] for s in scenes[1:-1])
    slot_label = f"{spec['date_label'][:6]} | {spec['slot'][:3]}"

    def scene_frame(k, tt):
        s = scenes[k]; im = anchor_frame(openness(tt)) if s["img"] == "anchor" else imgs[s["img"]]
        end = scenes[k + 1]["start"] if k + 1 < len(scenes) else DUR
        p = (tt - s["start"]) / max(.1, end - s["start"])
        z = 1.0 + .12 * p if k % 2 == 0 else 1.12 - .12 * p
        if s["img"] == "anchor": z = 1.0 + .04 * p
        cw, ch = min(int(W * 1.18 / z), im.width), min(int(H * 1.18 / z), im.height)
        pan = 0 if s["img"] == "anchor" else (p - .5) * (im.width - cw) * (1 if k % 3 else -1) * .8
        cx = max(0, min(im.width - cw, int((im.width - cw) / 2 + pan))); cy = (im.height - ch) // 2
        return im.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.BILINEAR)

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                            out_base + ".mp4"], stdin=subprocess.PIPE)
    for i in range(N):
        tt = i / FPS
        k = max(j for j, s in enumerate(scenes) if s["start"] <= tt)
        fr = scene_frame(k, tt)
        if k + 1 < len(scenes) and tt > scenes[k + 1]["start"] - XF:
            a = (tt - (scenes[k + 1]["start"] - XF)) / XF
            fr = Image.blend(fr, scene_frame(k + 1, tt), max(0, min(1, a)))
            if a > .5: k += 1
        s = scenes[k]; d = ImageDraw.Draw(fr, "RGBA")
        d.rectangle([0, 0, W, 64], fill=(10, 20, 55, 225))
        d.text((24, 17), "VARTHALU", font=fBrand, fill="white")
        d.text((24 + d.textlength("VARTHALU ", font=fBrand), 17), "TODAY", font=fBrand, fill=(255, 200, 40))
        d.rounded_rectangle([W - 300, 16, W - 214, 48], 6, fill=(220, 30, 40)); d.text((W - 288, 20), "LIVE", font=fK, fill="white")
        if int(tt * 2) % 2 == 0: d.ellipse([W - 232, 27, W - 222, 37], fill="white")
        d.text((W - 196, 20), slot_label, font=fK, fill=(200, 210, 240))
        p = ease((tt - s["start"] - .2) / .5)
        if p > 0:
            hw = max(d.textlength(s["head"], font=fHead) + 48, 360); x0 = int(-hw + hw * p)
            d.rectangle([x0, 420, x0 + d.textlength(s["cat"], font=fCat) + 36, 454], fill=(220, 30, 40, 255))
            d.text((x0 + 18, 425), s["cat"], font=fCat, fill="white")
            d.rectangle([x0, 454, x0 + hw, 506], fill=(255, 255, 255, 240))
            d.text((x0 + 24, 462), s["head"], font=fHead, fill=(15, 20, 45))
        for a_, b_, txt in cues:
            if a_ <= tt < b_:
                lines = [""]
                for w_ in txt.split():
                    tryl = (lines[-1] + " " + w_).strip()
                    if d.textlength(tryl, font=fSub) > W - 160: lines.append(w_)
                    else: lines[-1] = tryl
                y = 640 - 40 * len(lines)
                for ln in lines:
                    lw = d.textlength(ln, font=fSub)
                    d.rounded_rectangle([(W - lw) / 2 - 14, y - 4, (W + lw) / 2 + 14, y + 36], 8, fill=(0, 0, 0, 190))
                    d.text(((W - lw) / 2, y), ln, font=fSub, fill="white"); y += 40
        d.rectangle([0, H - 48, W, H], fill=(255, 200, 40, 255))
        tw = d.textlength(ticker, font=fTick); off = (tt * 140) % tw
        for r_ in range(3): d.text((170 + r_ * tw - off, H - 40), ticker, font=fTick, fill=(15, 20, 45))
        d.rectangle([0, H - 48, 170, H], fill=(220, 30, 40, 255)); d.text((18, H - 39), "HEADLINES", font=fK, fill="white")
        fade = min(1, tt / .5, (DUR - tt) / .7)
        if fade < 1: fr = Image.blend(Image.new("RGB", (W, H)), fr, max(0, fade))
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()
    if enc.returncode: sys.exit("ffmpeg encode failed")
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    band = f"{spec['slot']} NEWS  |  {spec['date_label']}"
    vf = ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.12[bg];"
          "[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v];"
          "[v]drawbox=x=0:y=330:w=1080:h=140:color=0x0A1437@0.92:t=fill,"
          f"drawtext=fontfile={bold}:text='VARTHALU':x=(w-tw)/2-130:y=362:fontsize=72:fontcolor=white,"
          f"drawtext=fontfile={bold}:text='TODAY':x=(w-tw)/2+215:y=362:fontsize=72:fontcolor=0xFFC828,"
          "drawbox=x=0:y=1450:w=1080:h=110:color=0xDC1E28@0.95:t=fill,"
          f"drawtext=fontfile={bold}:text='{band}':x=(w-tw)/2:y=1482:fontsize=50:fontcolor=white[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out_base + ".mp4", "-filter_complex", vf, "-map", "[o]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy",
                    "-movflags", "+faststart", out_base + "-reel.mp4"], check=True)
    os.remove(wav)
    print(f"OK {DUR:.1f}s -> {out_base}.mp4 and {out_base}-reel.mp4")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
