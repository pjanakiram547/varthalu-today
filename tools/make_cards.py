"""Build Instagram slides (1080x1350) from news.json: a cover slide plus one
slide per section lead, each with its photo and news on the same image.
Run: python tools/make_cards.py  -> writes cards/*.jpg and cards/index.json
"""
import io, json, os, re, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "cards") if os.environ.get("CARD_LANG", "en") == "en" else os.path.join(ROOT, "cards", os.environ["CARD_LANG"])
W, H = 1080, 1350
RED, NAVY, MUT, RULE = "#d0152e", "#12213f", "#5b6168", "#d9dde0"
LANG = os.environ.get("CARD_LANG", "en")
SECTIONS = [("world", "WORLD", "ప్రపంచం"), ("india", "INDIA", "భారతదేశం"), ("local", "AP & TELANGANA", "AP & తెలంగాణ"),
            ("tech", "TECH & AI", "టెక్ & AI"), ("business", "MARKETS", "మార్కెట్లు")]

_cache = {}
def font(weight, size, telugu=False):
    key = (weight, size, telugu)
    if key not in _cache:
        name = f"noto-sans-telugu-telugu-{weight}-normal.woff" if telugu else f"noto-sans-latin-{weight}-normal.woff"
        kw = {"layout_engine": ImageFont.Layout.RAQM} if telugu else {}
        _cache[key] = ImageFont.truetype(os.path.join(FONTS, name), size, **kw)
    return _cache[key]

TEL = re.compile(r"[ఀ-౿‌‍]+(?:\s+[ఀ-౿‌‍]+)*|[^ఀ-౿]+")
def runs(t):
    t = t.replace("\u20b9", "Rs ").replace("\u2013", "-").replace("\u2014", "-")
    return [(m.group(0), bool(re.match(r"[ఀ-౿]", m.group(0)))) for m in TEL.finditer(t)]
def tlen(d, t, w, s):
    return sum(d.textlength(r, font=font(w, s, tel)) for r, tel in runs(t))
def text(d, x, y, t, w, s, fill):
    for r, tel in runs(t):
        d.text((x, y), r, font=font(w, s, tel), fill=fill)
        x += d.textlength(r, font=font(w, s, tel))
def wrap(d, t, w, s, maxw):
    lines, line = [], ""
    for word in t.split():
        trial = (line + " " + word).strip()
        if tlen(d, trial, w, s) <= maxw:
            line = trial
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def fetch_photo(url):
    if not url or not url.startswith("https://images.unsplash.com/"):
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "varthalu-today-cards"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    except Exception as e:
        print("photo failed:", url, e, file=sys.stderr)
        return None

def pick(item):
    return item.get(LANG) or item.get("en") or item.get("te") or {}

def header(d, im, sub):
    d.rectangle([0, 0, W, 150], fill=NAVY)
    logo = Image.open(os.path.join(ROOT, "tools", "logo.png")).convert("RGB")
    vt = logo.crop((190, 350, 910, 750)).resize((162, 90))
    box = Image.new("RGB", (190, 114), "white"); box.paste(vt, (14, 12)); im.paste(box, (48, 18))
    text(d, 268, 26, "Varthalu Today" if LANG == "en" else "వార్తలు టుడే", 800, 48, "white")
    text(d, 270, 92, sub, 400, 26, "#c9d3e6")

def footer(d, left):
    d.rectangle([0, H - 84, W, H], fill=RED)
    text(d, 48, H - 66, left, 700, 30, "white")
    h = "@varthalu.today"
    text(d, W - 48 - tlen(d, h, 700, 30), H - 66, h, 700, 30, "white")

def hires(url):
    """Ask Unsplash for a large uncropped version so a full-slide photo stays sharp."""
    if not url: return url
    base = url.split("?")[0]
    return base + "?fm=jpg&q=80&w=1600&fit=max"

def story_slide(sec_label, item, edition, n, total):
    """Cinematic slide: the photo fills the slide, news on a dark fade at the bottom."""
    photo = fetch_photo(hires((item.get("img") or {}).get("url")))
    im = ImageOps.fit(photo, (W, H), Image.LANCZOS) if photo else Image.new("RGB", (W, H), NAVY)
    black = Image.new("RGB", (W, H), "#05080f")
    fade = Image.new("L", (1, H))
    for y in range(H):
        t = max(0.0, (y - H * 0.30) / (H * 0.70))
        fade.putpixel((0, y), int(250 * t ** 1.1))
    im = Image.composite(black, im, fade.resize((W, H)))
    top = Image.new("L", (1, 230))
    for y in range(230): top.putpixel((0, y), int(160 * (1 - y / 230)))
    im.paste(black.crop((0, 0, W, 230)), (0, 0), top.resize((W, 230)))
    d = ImageDraw.Draw(im)
    logo = Image.open(os.path.join(ROOT, "tools", "logo.png")).convert("RGB")
    vt = logo.crop((190, 350, 910, 750)).resize((126, 70))
    box = Image.new("RGB", (150, 90), "white"); box.paste(vt, (12, 10)); im.paste(box, (48, 44))
    text(d, 216, 52, "Varthalu Today" if LANG == "en" else "వార్తలు టుడే", 800, 40, "white")
    text(d, 218, 104, edition, 400, 24, "#dfe6f2")
    x = pick(item)
    heads = wrap(d, x.get("h", ""), 800, 54, W - 96)[:3]
    subs = wrap(d, x.get("s", ""), 400, 30, W - 96)[:3]
    y = H - 150 - len(subs) * 42 - 8 - len(heads) * 68 - 70
    tw = tlen(d, sec_label, 700, 26)
    d.rectangle([48, y, 48 + tw + 32, y + 46], fill=RED)
    text(d, 64, y + 6, sec_label, 700, 26, "white"); y += 70
    for ln in heads:
        text(d, 50, y + 3, ln, 800, 54, "#05080f"); text(d, 48, y, ln, 800, 54, "white"); y += 68
    y += 8
    for ln in subs:
        text(d, 48, y, ln, 400, 30, "#e6ebf2"); y += 42
    cred = (item.get("img") or {}).get("credit")
    meta = (f"మూలం: {item.get('src','')}" + (f"  ·  చిత్రం (ప్రతీకాత్మకం): {cred}" if cred else "")) if LANG == "te" else (f"Source: {item.get('src','')}" + (f"  ·  Photo (illustrative): {cred}" if cred else ""))
    text(d, 48, H - 104, meta[:92], 400, 22, "#b9c3d3")
    step = (f"{n}/{total}  ·  మరిన్ని వార్తలకు స్వైప్ చేయండి" if n < total else f"{n}/{total}  ·  పూర్తి వార్తలు: బయో లింక్‌లో") if LANG == "te" else (f"{n}/{total}  ·  Swipe for more" if n < total else f"{n}/{total}  ·  Full stories: link in bio")
    text(d, 48, H - 66, step, 700, 26, "white")
    h = "@varthalu.today"
    text(d, W - 48 - tlen(d, h, 700, 26), H - 66, h, 700, 26, "white")
    return im

def cover_slide(news, edition, total):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    header(d, im, edition)
    text(d, 48, 196, "Today's top news" if LANG == "en" else "నేటి ముఖ్య వార్తలు", 800, 64, NAVY)
    d.rectangle([48, 290, 168, 298], fill=RED)
    y = 340
    for key, en_label, te_label in SECTIONS:
        items = (news["sections"].get(key) or {}).get("items") or []
        if not items: continue
        label = en_label if LANG == "en" else te_label
        tw = tlen(d, label, 700, 24)
        d.rectangle([48, y, 48 + tw + 28, y + 40], fill=RED)
        text(d, 62, y + 5, label, 700, 24, "white"); y += 54
        for ln in wrap(d, pick(items[0]).get("h", ""), 700, 40, W - 96)[:2]:
            text(d, 48, y, ln, 700, 40, NAVY); y += 54
        y += 26
        d.line([48, y - 14, W - 48, y - 14], fill=RULE, width=2)
    footer(d, f"1/{total}  ·  ఫోటోలు, వివరాల కోసం స్వైప్ చేయండి" if LANG == "te" else f"1/{total}  ·  Swipe for photos & details")
    return im

def main():
    news = json.load(open(os.path.join(ROOT, "news.json"), encoding="utf8"))
    from datetime import datetime, timezone, timedelta
    ist = datetime.fromtimestamp(news["updatedAt"] / 1000, timezone(timedelta(hours=5, minutes=30)))
    TE_M = ["జనవరి","ఫిబ్రవరి","మార్చి","ఏప్రిల్","మే","జూన్","జులై","ఆగస్టు","సెప్టెంబర్","అక్టోబర్","నవంబర్","డిసెంబర్"]
    edition = (f"{ist.day} {TE_M[ist.month-1]} {ist.year} · {ist.strftime('%-I:%M')} {('రాత్రి' if ist.hour < 5 else 'ఉదయం' if ist.hour < 12 else 'మధ్యాహ్నం' if ist.hour < 17 else 'సాయంత్రం' if ist.hour < 20 else 'రాత్రి')}") if LANG == "te" else ist.strftime("%-d %B %Y · %-I:%M %p IST")
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".jpg"): os.remove(os.path.join(OUT, f))
    leads = [(en if LANG == "en" else te, (news["sections"].get(k) or {}).get("items", [None])[0], k)
             for k, en, te in SECTIONS]
    leads = [(l, it, k) for l, it, k in leads if it]
    total = 1 + len(leads)
    files = []
    cover_slide(news, edition, total).save(os.path.join(OUT, "01-cover.jpg"), quality=90); files.append("01-cover.jpg")
    for i, (label, item, key) in enumerate(leads, start=2):
        name = f"{i:02d}-{key}.jpg"
        story_slide(label, item, edition, i, total).save(os.path.join(OUT, name), quality=90); files.append(name)
    caption = make_caption(news, ist, leads)
    open(os.path.join(OUT, "caption.txt"), "w", encoding="utf8").write(caption)
    json.dump({"updatedAt": news["updatedAt"], "lang": LANG, "files": files, "caption": caption},
              open(os.path.join(OUT, "index.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    write_feed(news)
    print("built", files)

EMOJI = {"world": "🌍", "india": "🇮🇳", "local": "📍", "tech": "💻", "business": "📈"}
SITE = "https://pjanakiram547.github.io/varthalu-today/"

def make_caption(news, ist, leads):
    """Ready-to-paste Instagram caption: headlines, sources, photo credits, hashtags."""
    te = LANG == "te"
    TE_M = ["జనవరి","ఫిబ్రవరి","మార్చి","ఏప్రిల్","మే","జూన్","జులై","ఆగస్టు","సెప్టెంబర్","అక్టోబర్","నవంబర్","డిసెంబర్"]
    date = f"{ist.day} {TE_M[ist.month-1]} {ist.year}" if te else ist.strftime("%-d %b %Y")
    lines = [f"{'నేటి ముఖ్య వార్తలు' if te else 'Top news'} | {date} 🗞️ {'స్వైప్ చేయండి' if te else 'Swipe'} ➡️", ""]
    srcs, creds = [], []
    for label, item, key in leads:
        lines.append(f"{EMOJI.get(key, '•')} {label}: {pick(item).get('h', '')}")
        if item.get("src") and item["src"] not in srcs: srcs.append(item["src"])
        c = (item.get("img") or {}).get("credit", "").replace(" / Unsplash", "")
        if c and c not in creds: creds.append(c)
    lines += ["", "పూర్తి వార్తలు తెలుగు & ఇంగ్లీష్‌లో — బయో లింక్‌లో 🔗" if te else "Full stories in English & Telugu — link in bio 🔗",
              "Follow @varthalu.today", "",
              f"{'మూలాలు' if te else 'Sources'}: {', '.join(srcs)}"]
    if creds:
        lines.append(f"{'చిత్రాలు (ప్రతీకాత్మకం), Unsplash' if te else 'Photos (illustrative, Unsplash)'}: {', '.join(creds)}")
    lines += ["", "#తెలుగువార్తలు #TeluguNews #News #IndiaNews #Telangana #AndhraPradesh #Hyderabad #Sensex #VarthaluToday"]
    return "\n".join(lines)

def write_feed(news):
    """RSS feed of the latest English and Telugu slide sets, for scheduling tools (Zapier, Make, etc.)."""
    from email.utils import formatdate
    from xml.sax.saxutils import escape
    items = []
    for lang, sub in (("en", "cards/"), ("te", "cards/te/")):
        path = os.path.join(ROOT, sub, "index.json")
        if not os.path.exists(path): continue
        idx = json.load(open(path, encoding="utf8"))
        if idx.get("updatedAt") != news["updatedAt"]: continue
        imgs = [SITE + sub + f for f in idx["files"]]
        guid = f"varthalu-{lang}-{idx['updatedAt']}"
        enc = "".join(f'<media:content url="{escape(u)}" type="image/jpeg" medium="image"/>' for u in imgs)
        items.append(f"<item><title>{'Telugu' if lang == 'te' else 'English'} news slides</title>"
                     f"<link>{SITE}</link><guid isPermaLink=\"false\">{guid}</guid>"
                     f"<pubDate>{formatdate(idx['updatedAt'] / 1000)}</pubDate>"
                     f"<description>{escape(idx.get('caption', ''))}</description>"
                     f'<enclosure url="{escape(imgs[0])}" type="image/jpeg" length="0"/>{enc}</item>')
    rss = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
           f"<title>Varthalu Today — Instagram posts</title><link>{SITE}</link>"
           "<description>Latest ready-to-post slide sets with captions</description>" + "".join(items) + "</channel></rss>\n")
    open(os.path.join(ROOT, "posts.xml"), "w", encoding="utf8").write(rss)

if __name__ == "__main__":
    main()
