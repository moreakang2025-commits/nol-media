#!/usr/bin/env python3
"""YouTube channel art 2560x1440 with everything important inside the all-device safe area (1546x423, centred).
The scene is placed sharp inside a centred window; the rest of the canvas is the same scene enlarged,
blurred and darkened so TV/desktop crops still look full. Title + tagline go in the misty middle.
usage: make_banner.py scene.png out.png "Title" "Tagline" fonts_dir [band_top_frac]"""
import sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, out, title, tagline, fonts = sys.argv[1:6]
band_top = float(sys.argv[6]) if len(sys.argv) > 6 else 0.47
W, H = 2560, 1440
SAFE = (507, 508, 2053, 931)
im = Image.open(src).convert("RGB")
# background: cover the canvas, blur, darken
bw = W; bh = int(im.height * W / im.width)
if bh < H: bh = H; bw = int(im.width * H / im.height)
bg = im.resize((bw, bh), Image.LANCZOS).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
bg = bg.filter(ImageFilter.GaussianBlur(28))
bg = Image.eval(bg, lambda v: int(v * 0.55))
# sharp scene: width 1700 centred; its band_top lands on the safe area's top edge
sw = 1700; sh = int(im.height * sw / im.width)
scene = im.resize((sw, sh), Image.LANCZOS)
x0 = (W - sw) // 2; y0 = int(SAFE[1] - band_top * sh)
mask = np.ones((sh, sw), np.float32)
f = 140
ramp = np.linspace(0, 1, f)
mask[:, :f] *= ramp; mask[:, -f:] *= ramp[::-1]; mask[:f, :] *= ramp[:, None]; mask[-f:, :] *= ramp[::-1][:, None]
canvas = bg.copy()
canvas.paste(scene, (x0, y0), Image.fromarray((mask * 255).astype(np.uint8)))
# soft dark glow behind the text so it stays readable over the mist
d = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(d)
cx, cy = W // 2, (SAFE[1] + SAFE[3]) // 2 - 45
dd.ellipse((cx - 560, cy - 150, cx + 560, cy + 150), fill=150)
d = d.filter(ImageFilter.GaussianBlur(70))
canvas = Image.composite(Image.new("RGB", (W, H), (8, 10, 18)), canvas, d)
draw = ImageDraw.Draw(canvas)
tf = ImageFont.truetype(f"{fonts}/PlayfairDisplay.ttf", 150)
try: tf.set_variation_by_name("SemiBold")
except Exception: pass
gf = ImageFont.truetype(f"{fonts}/Quicksand.ttf", 54)
try: gf.set_variation_by_name("Medium")
except Exception: pass
def centred(text, font, y, fill, shadow=True):
    w = draw.textlength(text, font=font)
    if shadow:
        sh_img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh_img)
        sd.text(((W - w) / 2, y + 4), text, font=font, fill=(0, 0, 0, 200))
        canvas.paste(sh_img.filter(ImageFilter.GaussianBlur(8)), (0, 0), sh_img.filter(ImageFilter.GaussianBlur(8)))
    draw.text(((W - w) / 2, y), text, font=font, fill=fill)
centred(title, tf, cy - 135, (255, 236, 205))
centred(tagline, gf, cy + 55, (232, 226, 214))
canvas.save(out, optimize=False)
# previews of what each device shows
prev = []
for name, box in [("tv", (0, 0, W, H)), ("desktop", (0, 508, W, 931)), ("mobile", SAFE)]:
    c = canvas.crop(box); c.thumbnail((1280, 720)); prev.append((name, c))
pw = 1280; ph = sum(p.height for _, p in prev) + 20 * len(prev)
sheet = Image.new("RGB", (pw, ph), (40, 40, 40)); y = 0
for name, p in prev:
    sheet.paste(p, (0, y)); ImageDraw.Draw(sheet).text((8, y + 4), name, fill=(255, 255, 0)); y += p.height + 20
sheet.save(out.replace(".png", "_devices.jpg"))
print("saved", out)
