"""Real Story, Real Situation — frame renderer (layout A: call-recording style). Pure PIL, no image API.
Avatars and evidence cards are drawn in code, so every video keeps the same faces and costs $0 in pictures."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, random

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "..", "rsrs", "assets", "fonts")
FB = os.path.join(FONTS, "Inter-Bold.otf"); FM = os.path.join(FONTS, "Inter-Medium.otf")
_fc = {}
def font(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]

CYAN = (79, 209, 232); YEL = (250, 199, 117); WHITE = (245, 245, 245); RED = (226, 75, 74); GRAY = (120, 120, 120)

AV = dict(
    ken=dict(skin=(238, 200, 168), hair=(150, 150, 150), shirt=(86, 110, 140), hairstyle="short", glasses=True),
    dispatch_f=dict(skin=(214, 166, 128), hair=(60, 40, 30), shirt=(40, 60, 90), hairstyle="bun", headset=True),
    dispatch_m=dict(skin=(238, 200, 168), hair=(120, 80, 50), shirt=(40, 60, 90), hairstyle="short", headset=True),
    officer=dict(skin=(205, 150, 110), hair=(30, 30, 30), shirt=(28, 40, 70), hairstyle="short", cap=True),
    tasha=dict(skin=(150, 100, 70), hair=(25, 20, 20), shirt=(220, 80, 90), hairstyle="curly"),
    caller=dict(skin=(236, 196, 160), hair=(95, 60, 35), shirt=(120, 120, 130), hairstyle="long"),
)

def avatar(kind, size, mood="smile"):
    S = 4 * size; k = AV[kind]
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx = S // 2
    hx0, hy0, hx1, hy1 = cx - 0.19 * S, 0.24 * S, cx + 0.19 * S, 0.66 * S
    hs = k["hairstyle"]
    if hs == "long":
        d.rounded_rectangle([hx0 - 0.05 * S, hy0 + 0.02 * S, hx1 + 0.05 * S, 0.80 * S], radius=int(0.12 * S), fill=k["hair"])
    d.rounded_rectangle([cx - 0.40 * S, 0.70 * S, cx + 0.40 * S, 1.2 * S], radius=int(0.18 * S), fill=k["shirt"])
    if kind == "caller":
        d.line([cx - 0.10 * S, 0.74 * S, cx - 0.10 * S, 0.92 * S], fill=(230, 230, 230), width=int(0.012 * S))
        d.line([cx + 0.10 * S, 0.74 * S, cx + 0.10 * S, 0.92 * S], fill=(230, 230, 230), width=int(0.012 * S))
    d.rectangle([cx - 0.07 * S, 0.58 * S, cx + 0.07 * S, 0.74 * S], fill=k["skin"])
    d.polygon([(cx - 0.09 * S, 0.70 * S), (cx, 0.80 * S), (cx + 0.09 * S, 0.70 * S)], fill=tuple(max(0, c - 25) for c in k["skin"]))
    if kind == "officer":
        d.polygon([(cx - 0.05 * S, 0.80 * S), (cx + 0.05 * S, 0.80 * S), (cx + 0.025 * S, 0.95 * S), (cx - 0.025 * S, 0.95 * S)], fill=(15, 20, 35))
        d.ellipse([cx + 0.18 * S, 0.84 * S, cx + 0.26 * S, 0.92 * S], fill=(230, 190, 80))
    if hs == "curly":
        for i in range(26):
            a = i / 26 * 2 * math.pi; r = 0.23 * S
            x, y = cx + math.cos(a) * r, 0.43 * S + math.sin(a) * r * 0.95
            if y < 0.60 * S: d.ellipse([x - 0.075 * S, y - 0.075 * S, x + 0.075 * S, y + 0.075 * S], fill=k["hair"])
    if hs == "bun": d.ellipse([cx - 0.08 * S, 0.12 * S, cx + 0.08 * S, 0.28 * S], fill=k["hair"])
    d.ellipse([hx0 - 0.035 * S, 0.42 * S, hx0 + 0.04 * S, 0.50 * S], fill=k["skin"])
    d.ellipse([hx1 - 0.04 * S, 0.42 * S, hx1 + 0.035 * S, 0.50 * S], fill=k["skin"])
    d.ellipse([hx0, hy0, hx1, hy1], fill=k["skin"])
    if hs in ("short", "bun", "long"):
        d.chord([hx0 - 0.01 * S, hy0 - 0.03 * S, hx1 + 0.01 * S, hy0 + 0.28 * S], 180, 360, fill=k["hair"])
        if hs in ("bun", "long"):
            d.rectangle([hx0 - 0.01 * S, hy0 + 0.11 * S, hx0 + 0.03 * S, hy0 + 0.22 * S], fill=k["hair"])
            d.rectangle([hx1 - 0.03 * S, hy0 + 0.11 * S, hx1 + 0.01 * S, hy0 + 0.22 * S], fill=k["hair"])
    if hs == "curly": d.chord([hx0, hy0 - 0.02 * S, hx1, hy0 + 0.20 * S], 180, 360, fill=k["hair"])
    if k.get("cap"):
        d.chord([hx0 - 0.03 * S, hy0 - 0.08 * S, hx1 + 0.03 * S, hy0 + 0.22 * S], 180, 360, fill=(20, 28, 55))
        d.rectangle([hx0 - 0.03 * S, hy0 + 0.06 * S, hx1 + 0.03 * S, hy0 + 0.10 * S], fill=(20, 28, 55))
        d.ellipse([hx0 - 0.02 * S, hy0 + 0.08 * S, hx1 + 0.10 * S, hy0 + 0.13 * S], fill=(10, 14, 30))
        d.ellipse([cx - 0.035 * S, hy0 - 0.03 * S, cx + 0.035 * S, hy0 + 0.04 * S], fill=(230, 190, 80))
    ey = 0.46 * S
    for sx in (-1, 1):
        ex = cx + sx * 0.075 * S
        d.ellipse([ex - 0.018 * S, ey - 0.022 * S, ex + 0.018 * S, ey + 0.022 * S], fill=(35, 30, 30))
        tilt = 0
        d.line([ex - 0.035 * S, ey - 0.055 * S - sx * tilt * -1, ex + 0.03 * S, ey - 0.06 * S + sx * tilt * -1],
               fill=tuple(max(0, c - 40) for c in k["hair"]), width=int(0.012 * S))
    if k.get("glasses"):
        for sx in (-1, 1):
            ex = cx + sx * 0.075 * S
            d.rounded_rectangle([ex - 0.055 * S, ey - 0.04 * S, ex + 0.055 * S, ey + 0.04 * S], radius=int(0.02 * S), outline=(40, 40, 40), width=int(0.01 * S))
        d.line([cx - 0.02 * S, ey, cx + 0.02 * S, ey], fill=(40, 40, 40), width=int(0.01 * S))
    if mood == "smile":
        d.arc([cx - 0.06 * S, 0.50 * S, cx + 0.06 * S, 0.59 * S], 20, 160, fill=(120, 60, 60), width=int(0.012 * S))
    else:
        d.line([cx - 0.045 * S, 0.565 * S, cx + 0.045 * S, 0.565 * S], fill=(120, 60, 60), width=int(0.012 * S))
    d.ellipse([cx - 0.13 * S, 0.52 * S, cx - 0.08 * S, 0.55 * S], fill=(235, 150, 140, 90))
    d.ellipse([cx + 0.08 * S, 0.52 * S, cx + 0.13 * S, 0.55 * S], fill=(235, 150, 140, 90))
    if k.get("headset"):
        d.arc([hx0 - 0.03 * S, hy0 - 0.03 * S, hx1 + 0.03 * S, hy1], 180, 360, fill=(30, 30, 30), width=int(0.02 * S))
        d.rounded_rectangle([hx0 - 0.05 * S, 0.40 * S, hx0 + 0.01 * S, 0.52 * S], radius=int(0.02 * S), fill=(30, 30, 30))
        d.line([hx0 - 0.02 * S, 0.50 * S, cx - 0.06 * S, 0.57 * S], fill=(30, 30, 30), width=int(0.012 * S))
        d.ellipse([cx - 0.08 * S, 0.555 * S, cx - 0.05 * S, 0.585 * S], fill=(30, 30, 30))
    if kind == "caller":   # phone held to the ear
        d.rounded_rectangle([hx1 + 0.015 * S, 0.37 * S, hx1 + 0.085 * S, 0.57 * S], radius=int(0.02 * S), fill=(25, 25, 25))
    return im.resize((size, size), Image.LANCZOS)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def balanced(d, text, f, maxw):
    n = len(wrap(d, text, f, maxw)); w = maxw
    while w > 200 and len(wrap(d, text, f, w - 20)) == n: w -= 20
    return w

def text_block(d, x, y, text, f, fill, maxw, align="left", spacing=10, balance=False):
    lines = wrap(d, text, f, balanced(d, text, f, maxw) if balance else maxw)
    for ln in lines:
        lw = d.textlength(ln, font=f)
        xx = x if align == "left" else (x + maxw - lw if align == "right" else x + (maxw - lw) / 2)
        d.text((xx, y), ln, font=f, fill=fill, stroke_width=4, stroke_fill=(0, 0, 0)); y += f.size + spacing
    return y

def fit_font(d, text, maxw, maxlines, sizes=(54, 48, 42, 38)):
    for s in sizes:
        if len(wrap(d, text, font(FB, s), maxw)) <= maxlines: return font(FB, s)
    return font(FB, sizes[-1])

# ---------- evidence cards (drawn in code) ----------
def _noise(img, n=6000, amt=30, seed=1):
    rnd = random.Random(seed); w, h = img.size; px = img.load()
    for _ in range(n):
        x, y = rnd.randrange(w), rnd.randrange(h); v = rnd.randint(-amt, amt); r, g, b = px[x, y]
        px[x, y] = (max(0, min(255, r + v)), max(0, min(255, g + v)), max(0, min(255, b + v)))
    return img

def card(kind, w=470, h=330):
    c = Image.new("RGB", (w, h), (20, 20, 20)); d = ImageDraw.Draw(c)
    if kind == "cam":
        c.paste((70, 74, 70), (0, 0, w, h))
        d.rectangle([20, 140, 130, h], fill=(150, 155, 150)); d.rectangle([30, 150, 120, 215], outline=(90, 95, 90), width=4)
        d.rectangle([150, 220, w, h], fill=(105, 108, 100))
        d.ellipse([205, 60, 265, 125], fill=(25, 25, 25)); d.rounded_rectangle([190, 115, 285, 260], radius=30, fill=(25, 25, 25))
        d.polygon([(200, 85), (185, 180), (215, 150)], fill=(20, 20, 20))
        c = _noise(c).filter(ImageFilter.GaussianBlur(1.2)); d = ImageDraw.Draw(c)
        d.text((14, 10), "CAM 1 · KITCHEN", font=font(FB, 24), fill=WHITE); d.text((w - 130, 10), "14:32:07", font=font(FM, 24), fill=WHITE)
        d.ellipse([w - 34, h - 34, w - 14, h - 14], fill=RED)
    elif kind == "closet":
        c.paste((28, 26, 24), (0, 0, w, h))
        d.rectangle([30, 20, w - 30, h], fill=(52, 46, 40)); d.line([w // 2, 20, w // 2, h], fill=(20, 18, 16), width=6)
        d.rectangle([w // 2, 20, w - 30, h], fill=(12, 12, 12))
        d.line([w // 2, 120, w - 30, 120], fill=(70, 62, 54), width=10)
        d.rounded_rectangle([w // 2 + 20, 70, w - 50, 116], radius=18, fill=(40, 40, 46))
        d.ellipse([w - 120, 74, w - 80, 110], fill=(30, 26, 24))
        d.rounded_rectangle([w // 2 + 40, 96, w // 2 + 90, 112], radius=8, fill=(200, 180, 160))
        c = _noise(c, amt=18).filter(ImageFilter.GaussianBlur(0.8)); d = ImageDraw.Draw(c)
        d.text((14, h - 36), "CLOSET · TOP SHELF", font=font(FB, 24), fill=(200, 200, 200))
    elif kind == "receipt":
        c.paste((12, 12, 12), (0, 0, w, h))
        d.rectangle([80, 16, w - 80, h - 16], fill=(244, 242, 236))
        f, fb = font(FM, 24), font(FB, 26); y = 34
        for t, ff in [("FAST FOOD #0427", fb), ("-------------------------", f), ("10 PC McNUGGETS     1", f),
                      ("PAID              CASH", f), ("-------------------------", f), ("ALL SALES FINAL", fb)]:
            d.text((100, y), t, font=ff, fill=(30, 30, 30)); y += 34
        d.text((100, y + 6), "OUT OF STOCK", font=font(FB, 30), fill=RED)
    elif kind == "dial":
        c.paste((12, 12, 12), (0, 0, w, h))
        d.rounded_rectangle([130, 10, w - 130, h - 10], radius=30, fill=(28, 28, 30), outline=(90, 90, 90), width=3)
        d.text((w // 2 - 38, 60), "911", font=font(FB, 54), fill=WHITE)
        d.text((w // 2 - 50, 130), "calling...", font=font(FM, 26), fill=(170, 170, 170))
        d.ellipse([w // 2 - 36, h - 100, w // 2 + 36, h - 28], fill=RED)
    return c

# ---------- frames ----------
def frame(title, top, bottom, speaker, line, timer, out, mood="smile", card_kind=None, badge=None, dim=0.0, caption=None):
    im = Image.new("RGB", (W, H), (8, 8, 8)); d = ImageDraw.Draw(im)
    m, L = 56, 110
    for (x, y, dx, dy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([x, y, x + dx * L, y], fill=WHITE, width=6); d.line([x, y, x, y + dy * L], fill=WHITE, width=6)
    d.ellipse([m + 40, m + 42, m + 66, m + 68], fill=RED); d.text((m + 78, m + 34), "REC", font=font(FB, 36), fill=WHITE)
    d.text((W - m - 250, m + 34), timer, font=font(FM, 36), fill=WHITE)
    bx = W - m - 100; d.rectangle([bx, m + 40, bx + 60, m + 68], outline=WHITE, width=4); d.rectangle([bx + 6, m + 46, bx + 44, m + 62], fill=WHITE); d.rectangle([bx + 62, m + 48, bx + 68, m + 60], fill=WHITE)
    tag = font(FM, 30); t = "REAL STORY · REAL SITUATION"
    d.text(((W - d.textlength(t, font=tag)) / 2, 205), t, font=tag, fill=YEL)
    text_block(d, 90, 255, title, font(FB, 72), CYAN, W - 180, align="center", spacing=12, balance=True)
    if badge:
        bf = font(FB, 40); bw = d.textlength(badge, font=bf)
        d.rounded_rectangle([(W - bw) / 2 - 24, 470, (W + bw) / 2 + 24, 530], radius=14, fill=YEL)
        d.text(((W - bw) / 2, 476), badge, font=bf, fill=(20, 20, 20))
    if caption:
        f = fit_font(d, caption, W - 200, 5, (66, 58, 50))
        lines = wrap(d, caption, f, W - 200); hh = len(lines) * (f.size + 14)
        text_block(d, 100, 1010 - hh / 2, caption, f, WHITE, W - 200, align="center", spacing=14)
    else:
        pos = {"top": (110, 560), "bottom": (W - 110 - 380, 1180)}
        for slot, (key, name) in (("top", top), ("bottom", bottom)):
            act = key == speaker[0] if speaker else False
            sz = 380 if act else 330
            av = avatar(name[1], sz, mood)
            if not act: av = Image.blend(Image.new("RGBA", av.size, (0, 0, 0, 0)), av, 0.5)
            x, y = pos[slot]
            if not act: x += 25; y += 25
            im.paste(av, (int(x), int(y)), av)
            nf = font(FB, 44); nw = d.textlength(name[0], font=nf)
            d.text((pos[slot][0] + 190 - nw / 2, pos[slot][1] + 395), name[0], font=nf, fill=YEL if act else GRAY)
        top_talks = speaker and speaker[0] == top[0]
        if card_kind:
            cimg = card(card_kind); cx, cy = (70, 1200) if top_talks or not speaker else (540, 560)
            im.paste(cimg, (cx, cy)); d.rectangle([cx, cy, cx + cimg.width, cy + cimg.height], outline=WHITE, width=4)
        if speaker and line:
            if top_talks:
                f = fit_font(d, line, W - 530 - 80, 6); text_block(d, 530, 600, line, f, WHITE, W - 530 - 80)
            else:
                f = fit_font(d, line, W - 80 - 520, 6)
                lines = wrap(d, line, f, W - 600); hh = len(lines) * (f.size + 10)
                y0 = 1250
                text_block(d, 80, y0, line, f, YEL, W - 80 - 520, align="right")
    if dim > 0: im = Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), dim)
    im.save(out)
    return out

def thumb(hook, top, bottom, year, out, mood="smile"):
    """Vertical thumbnail: REC frame, big hook text, the two people of the call, 'TRUE STORY' stamp."""
    im = Image.new("RGB", (W, H), (8, 8, 8)); d = ImageDraw.Draw(im)
    m, L = 56, 140
    for (x, y, dx, dy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([x, y, x + dx * L, y], fill=WHITE, width=8); d.line([x, y, x, y + dy * L], fill=WHITE, width=8)
    d.ellipse([m + 44, m + 46, m + 76, m + 78], fill=RED); d.text((m + 90, m + 36), "REC", font=font(FB, 44), fill=WHITE)
    tag = font(FB, 40); t = "REAL STORY · REAL SITUATION"
    d.text(((W - d.textlength(t, font=tag)) / 2, 230), t, font=tag, fill=YEL)
    f = fit_font(d, hook, W - 160, 4, (120, 108, 96, 86, 76))
    y = text_block(d, 80, 320, hook, f, WHITE, W - 160, align="center", spacing=16, balance=True)
    a1 = avatar(top[1], 520, mood); a2 = avatar(bottom[1], 520, mood)
    yy = max(y + 60, 900)
    im.paste(a1, (40, yy), a1); im.paste(a2, (W - 560, yy + 160), a2)
    for i in range(40):
        x = 300 + i * 12; amp = abs(math.sin(i * 0.7)) * 60 + 8
        d.line([x, yy + 560 - amp, x, yy + 560 + amp], fill=CYAN, width=6)
    if year.strip():   # only news-confirmed stories carry the TRUE STORY stamp
        sf = font(FB, 58); st = f"TRUE STORY · {year.upper()}"
        sw = d.textlength(st, font=sf)
        d.rounded_rectangle([(W - sw) / 2 - 30, H - 260, (W + sw) / 2 + 30, H - 170], radius=16, fill=RED)
        d.text(((W - sw) / 2, H - 252), st, font=sf, fill=WHITE)
    im.save(out, quality=90)
    return out
