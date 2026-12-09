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

# ---------- characters: white pen doodle on black, no background (owner 2026-12-07) ----------
# Each cast member gets a character with clear features: uniform for police, small body for kids, bun/glasses for grandma...
AV = dict(
    ken=dict(hair="receding", glasses=True, age="old"),                   # older homeowner
    grandpa=dict(hair="bald", glasses=True, mustache=True, age="old", cardigan=True),
    grandma=dict(hair="bun", glasses=True, age="old", cardigan=True, pearls=True),
    man=dict(hair="short"), woman=dict(hair="long"),
    boss=dict(hair="parted", tie=True), clerk=dict(hair="ponytail", visor=True, nametag=True),
    dispatch_f=dict(hair="bun"), dispatch_m=dict(hair="short"),   # no headsets: the ringing tone already says "phone call"
    officer=dict(hair="short", police=True), officer_f=dict(hair="bun", police=True),
    tasha=dict(hair="curly"), caller=dict(hair="long", hoodie=True, phone=False),
    girl=dict(hair="pigtails", child=True, bow=True), boy=dict(hair="spiky", child=True),
    teen=dict(hair="messy", hoodie=True), nurse=dict(hair="bun", nurse=True),
    manager_f=dict(hair="bun", glasses=True, nametag=True),
)
INK = (245, 245, 240)

def _wob(pts, amt, rnd):
    return [(x + rnd.uniform(-amt, amt), y + rnd.uniform(-amt, amt)) for x, y in pts]

def _ell(cx, cy, rx, ry, a0=0, a1=360, n=36):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def avatar(kind, size, mood="smile"):
    k = AV.get(kind, AV["man"]); S = size * 3
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rnd = random.Random(sum(map(ord, kind))); w = max(4, int(S * 0.016))
    def pen(pts, width=w, close=False):
        p = _wob(pts, S * 0.003, rnd)
        if close: p = p + [p[0]]
        d.line(p, fill=INK, width=width, joint="curve")
        for x, y in (p[0], p[-1]): d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=INK)
    def dot(x, y, r): d.ellipse([x - r, y - r, x + r, y + r], fill=INK)
    cx = S / 2; child = k.get("child"); old = k.get("age") == "old"
    hr, hy = (0.21 * S, 0.47 * S) if child else (0.17 * S, 0.40 * S)
    vr = hr * 1.08
    top, bot = hy - vr, hy + vr
    # body
    sh = 0.26 * S if child else 0.34 * S; neck = bot + 0.03 * S
    pen([(cx - sh, S * 0.99), (cx - sh * 0.93, neck + 0.12 * S), (cx - sh * 0.55, neck + 0.02 * S), (cx - 0.06 * S, neck)])
    pen([(cx + sh, S * 0.99), (cx + sh * 0.93, neck + 0.12 * S), (cx + sh * 0.55, neck + 0.02 * S), (cx + 0.06 * S, neck)])
    pen([(cx - 0.05 * S, bot - 0.01 * S), (cx - 0.055 * S, neck)]); pen([(cx + 0.05 * S, bot - 0.01 * S), (cx + 0.055 * S, neck)])
    if k.get("police"):
        pen([(cx - 0.06 * S, neck), (cx - 0.02 * S, neck + 0.09 * S), (cx, neck + 0.03 * S), (cx + 0.02 * S, neck + 0.09 * S), (cx + 0.06 * S, neck)])
        pen([(cx, neck + 0.03 * S), (cx, S * 0.99)], width=max(3, w // 2))
        bx, by = cx + 0.15 * S, neck + 0.15 * S          # star badge on the chest
        star = [(bx + (0.045 if i % 2 == 0 else 0.019) * S * math.cos(math.radians(-90 + 36 * i)),
                 by + (0.045 if i % 2 == 0 else 0.019) * S * math.sin(math.radians(-90 + 36 * i))) for i in range(10)]
        pen(star, close=True)
        pen([(cx - sh * 0.93, neck + 0.12 * S), (cx - sh * 0.55, neck + 0.09 * S)])   # shoulder strap
        pen([(cx + sh * 0.93, neck + 0.12 * S), (cx + sh * 0.55, neck + 0.09 * S)])
    if k.get("tie"):
        pen([(cx - 0.05 * S, neck), (cx, neck + 0.05 * S), (cx + 0.05 * S, neck)])
        pen([(cx, neck + 0.05 * S), (cx - 0.035 * S, neck + 0.22 * S), (cx, neck + 0.27 * S), (cx + 0.035 * S, neck + 0.22 * S), (cx, neck + 0.05 * S)])
    if k.get("hoodie"):
        pen([(cx - 0.20 * S, neck + 0.02 * S), (cx - 0.08 * S, neck + 0.07 * S), (cx + 0.08 * S, neck + 0.07 * S), (cx + 0.20 * S, neck + 0.02 * S)])
        pen([(cx - 0.05 * S, neck + 0.07 * S), (cx - 0.055 * S, neck + 0.2 * S)]); pen([(cx + 0.05 * S, neck + 0.07 * S), (cx + 0.055 * S, neck + 0.2 * S)])
    if k.get("cardigan"):
        pen([(cx - 0.05 * S, neck), (cx - 0.02 * S, S * 0.99)]); pen([(cx + 0.05 * S, neck), (cx + 0.02 * S, S * 0.99)])
        for i in range(3): dot(cx + 0.045 * S, neck + (0.10 + 0.08 * i) * S, w * 0.9)
    if k.get("pearls"):
        for i in range(9): a = math.radians(20 + 140 * i / 8); dot(cx + 0.09 * S * math.cos(a), neck - 0.01 * S + 0.05 * S * math.sin(a), w * 0.8)
    if k.get("nametag"): pen([(cx + 0.11 * S, neck + 0.12 * S), (cx + 0.22 * S, neck + 0.12 * S), (cx + 0.22 * S, neck + 0.17 * S), (cx + 0.11 * S, neck + 0.17 * S)], close=True)
    if k.get("nurse"):
        pen([(cx - 0.06 * S, neck), (cx, neck + 0.08 * S), (cx + 0.06 * S, neck)])
        bx, by = cx - 0.16 * S, neck + 0.16 * S
        pen([(bx - 0.03 * S, by), (bx + 0.03 * S, by)]); pen([(bx, by - 0.03 * S), (bx, by + 0.03 * S)])
    # hair behind / around the head
    hs = k["hair"]
    if hs == "long":
        pen([(cx - hr * 0.95, hy - vr * 0.2), (cx - hr * 1.15, hy + vr * 0.9), (cx - hr * 1.3, bot + 0.10 * S)])
        pen([(cx + hr * 0.95, hy - vr * 0.2), (cx + hr * 1.15, hy + vr * 0.9), (cx + hr * 1.3, bot + 0.10 * S)])
    if hs == "pigtails":
        for sx in (-1, 1):
            pen(_ell(cx + sx * hr * 1.25, hy - vr * 0.05, hr * 0.28, vr * 0.38), close=True)
        if k.get("bow"):
            bx, by = cx + hr * 0.55, top + vr * 0.15
            pen([(bx, by), (bx - 0.05 * S, by - 0.035 * S), (bx - 0.05 * S, by + 0.035 * S), (bx, by), (bx + 0.05 * S, by - 0.035 * S), (bx + 0.05 * S, by + 0.035 * S), (bx, by)])
    if hs == "ponytail": pen([(cx + hr * 0.9, hy - vr * 0.5), (cx + hr * 1.35, hy - vr * 0.1), (cx + hr * 1.3, hy + vr * 0.5)])
    # head
    pen(_ell(cx, hy, hr, vr), close=True)
    # hair on top
    if hs in ("short", "parted", "ponytail", "long", "bun", "pigtails"):
        pen(_ell(cx, hy, hr * 1.02, vr * 1.04, 190, 350, 20))
        if hs == "parted": pen([(cx - hr * 0.35, top + 0.01 * S), (cx - hr * 0.6, hy - vr * 0.45), (cx + hr * 0.9, hy - vr * 0.55)])
        elif hs in ("long", "ponytail", "pigtails", "bun"): pen([(cx - hr * 0.85, hy - vr * 0.35), (cx, top + vr * 0.25), (cx + hr * 0.85, hy - vr * 0.35)])
        else: pen([(cx - hr * 0.9, hy - vr * 0.38), (cx - hr * 0.3, hy - vr * 0.6), (cx + hr * 0.2, hy - vr * 0.52), (cx + hr * 0.9, hy - vr * 0.4)])
    if hs == "bun": pen(_ell(cx, top - vr * 0.12, hr * 0.33, vr * 0.22), close=True)
    if hs == "curly":
        for i in range(11):
            a = 180 + 180 * i / 10
            pen(_ell(cx + hr * 1.02 * math.cos(math.radians(a)), hy + vr * 1.02 * math.sin(math.radians(a)), hr * 0.17, vr * 0.15), close=True)
    if hs == "spiky":
        pts = []
        for i in range(9):
            a = math.radians(195 + 150 * i / 8); r = 1.0 if i % 2 == 0 else 1.28
            pts.append((cx + hr * r * math.cos(a), hy + vr * r * math.sin(a)))
        pen(pts)
    if hs == "messy":
        for i in range(6):
            a = math.radians(200 + 140 * i / 5)
            x0, y0 = cx + hr * math.cos(a), hy + vr * math.sin(a)
            pen([(x0, y0), (x0 + 0.04 * S * math.cos(a + 0.6), y0 + 0.05 * S * math.sin(a + 0.6) - 0.02 * S)])
    if hs == "receding":
        pen(_ell(cx, hy, hr * 1.02, vr * 1.03, 160, 215, 8)); pen(_ell(cx, hy, hr * 1.02, vr * 1.03, 325, 380, 8))
        pen([(cx - hr * 0.3, top + vr * 0.12), (cx + hr * 0.3, top + vr * 0.12)], width=max(3, w // 2))
    if hs == "bald":
        for sx in (-1, 1):
            for j in range(3): pen([(cx + sx * hr * 0.98, hy - vr * (0.25 - 0.18 * j)), (cx + sx * hr * 1.13, hy - vr * (0.3 - 0.18 * j))])
        pen(_ell(cx - hr * 0.35, top + vr * 0.35, hr * 0.12, vr * 0.08, 200, 340, 8))   # shine
    if k.get("police") or k.get("visor"):
        cy0 = hy - vr * 0.55
        if k.get("police"):
            pen([(cx - hr * 1.05, cy0), (cx - hr * 0.95, cy0 - vr * 0.55), (cx, cy0 - vr * 0.75), (cx + hr * 0.95, cy0 - vr * 0.55), (cx + hr * 1.05, cy0)])
            pen([(cx - hr * 1.05, cy0), (cx + hr * 1.05, cy0)])
            pen([(cx - hr * 0.9, cy0), (cx - hr * 0.2, cy0 + vr * 0.22), (cx + hr * 0.6, cy0 + vr * 0.2), (cx + hr * 1.05, cy0)])
            bx, by = cx, cy0 - vr * 0.38
            pen([(bx, by - 0.028 * S), (bx + 0.022 * S, by), (bx, by + 0.028 * S), (bx - 0.022 * S, by)], close=True)
        else:
            pen([(cx - hr * 1.02, cy0), (cx + hr * 1.02, cy0)]); pen([(cx - hr * 0.3, cy0), (cx + hr * 0.4, cy0 + vr * 0.25), (cx + hr * 1.3, cy0 + vr * 0.12)])
    # face
    ey = hy - vr * 0.02; ex = hr * 0.40; er = w * (1.5 if child else 1.15)
    for sx in (-1, 1):
        dot(cx + sx * ex, ey, er)
        if mood == "scared": pen([(cx + sx * ex * 0.6, ey - vr * 0.26), (cx + sx * ex * 1.35, ey - vr * 0.20)])
        elif mood != "smile": pen([(cx + sx * ex * 0.6, ey - vr * 0.24), (cx + sx * ex * 1.35, ey - vr * 0.24)])
    if k.get("glasses"):
        for sx in (-1, 1): pen(_ell(cx + sx * ex, ey, hr * 0.24, vr * 0.20), close=True)
        pen([(cx - ex + hr * 0.24, ey), (cx + ex - hr * 0.24, ey)])
    my = hy + vr * 0.42
    if k.get("mustache"):
        pen([(cx - hr * 0.35, my - vr * 0.06), (cx - hr * 0.1, my - vr * 0.16), (cx, my - vr * 0.1), (cx + hr * 0.1, my - vr * 0.16), (cx + hr * 0.35, my - vr * 0.06)])
    if mood == "smile": pen(_ell(cx, my - vr * 0.12, hr * 0.22, vr * 0.14, 20, 160, 12))
    elif mood == "scared": pen(_ell(cx, my, hr * 0.08, vr * 0.08), close=True)
    else: pen([(cx - hr * 0.16, my), (cx + hr * 0.16, my)])
    if old:
        for sx in (-1, 1): pen([(cx + sx * hr * 0.62, ey + vr * 0.32), (cx + sx * hr * 0.7, ey + vr * 0.48)], width=max(3, w // 2))
        pen([(cx - hr * 0.3, top + vr * 0.42), (cx + hr * 0.3, top + vr * 0.42)], width=max(3, w // 2))
    if k.get("headset"):
        pen(_ell(cx, hy, hr * 1.12, vr * 1.12, 185, 355, 20))
        pen(_ell(cx - hr * 1.12, hy, hr * 0.1, vr * 0.16), close=True)
        pen([(cx - hr * 1.05, hy + vr * 0.12), (cx - hr * 0.55, my + vr * 0.06)]); dot(cx - hr * 0.5, my + vr * 0.06, w * 1.3)
    if k.get("phone"):   # phone at the ear (off by default, owner 2026-12-07)
        pen([(cx + hr * 1.0, hy - vr * 0.35), (cx + hr * 1.25, hy - vr * 0.35), (cx + hr * 1.25, hy + vr * 0.45), (cx + hr * 1.0, hy + vr * 0.45)], close=True)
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
        text_block(d, 100, min(780 - hh / 2, 975 - hh), caption, f, WHITE, W - 200, align="center", spacing=14)   # stay above the waveform (y 1005-1155)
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
