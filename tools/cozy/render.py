"""Animate a still cozy scene into a seamless looping clip.
Effects: firelight flicker (warm-region glow), falling rain streaks only in cool/dark areas,
very slow breathing zoom. Everything periodic in LOOP seconds -> perfect loop.
Usage: python3 render.py image.png audio.wav out.mp4 [seconds]
"""
import sys, subprocess, numpy as np, cv2

img_p, aud_p, out_p = sys.argv[1:4]
LOOP = float(sys.argv[4]) if len(sys.argv) > 4 else 60.0
W, H, FPS = 1920, 1080, 30
NF = int(LOOP * FPS)
rng = np.random.default_rng(3)

base = cv2.imread(img_p)
base = cv2.resize(base, (W, H), interpolation=cv2.INTER_AREA)
hsv = cv2.cvtColor(base, cv2.COLOR_BGR2HSV).astype(np.float32)
h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
# warm & bright -> fire/lantern light; blurred big so it lights surroundings
warm = ((h < 25) | (h > 170)).astype(np.float32) * s * np.clip((v - 0.45) / 0.55, 0, 1)
small = cv2.resize(warm, (W // 4, H // 4))
glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 25), (W, H))
glow = glow / (glow.max() + 1e-6)
core = cv2.GaussianBlur(warm, (0, 0), 4); core /= core.max() + 1e-6
# where rain is visible: blue-grey forest/sky only; brown tarp, tent, ground and firelight excluded
hue_cool = np.clip(1 - np.abs(h - 105) / 25, 0, 1)            # blue/cyan hues
grey = np.clip(1 - s / 0.18, 0, 1) * 0.5                       # neutral grey mist
brown = ((h < 30) | (h > 160)).astype(np.float32) * np.clip(s / 0.15, 0, 1)
cool = np.maximum(hue_cool, grey) * (1 - brown) * np.clip(1 - glow * 2.5, 0, 1)
cool = cv2.resize(cv2.GaussianBlur(cv2.resize(cool, (W // 8, H // 8)), (0, 0), 2), (W, H))
cool = np.clip((cool - 0.15) / 0.6, 0, 1)
cv2.imwrite('rain_mask.png', (cool * 255).astype(np.uint8))

def periodic_noise(n_terms, base_hz, frames):
    t = np.arange(frames) / FPS
    out = np.zeros(frames)
    for k in range(n_terms):
        cyc = max(1, int(round(base_hz * (1.7 ** k) * LOOP)))  # integer cycles -> loops
        out += rng.uniform(0.5, 1) / (k + 1) * np.sin(2 * np.pi * cyc * t / LOOP + rng.uniform(0, 6.28))
    return out / np.abs(out).max()

flick = 0.55 * periodic_noise(6, 0.7, NF) + 0.45 * periodic_noise(5, 3.0, NF)
zoom = 1.0 + 0.012 * (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(NF) / NF))

# rain particles: each drop falls an integer number of screen-heights per loop
def make_layer(n, speed_screens, length, thick, alpha, slant):
    return dict(x=rng.uniform(0, W, n), y=rng.uniform(0, H, n), sp=speed_screens,
                L=length, t=thick, a=alpha, sl=slant)
layers = [make_layer(700, 30, 26, 1, 0.22, 0.10),   # far, fine
          make_layer(260, 45, 46, 1, 0.30, 0.12),   # mid
          make_layer(70, 60, 80, 2, 0.28, 0.14)]    # near, blurred bigger

base_f = base.astype(np.float32)
cool3 = cool[..., None]
glow3 = glow[..., None]; core3 = core[..., None]
warm_tint = np.array([40, 120, 255], np.float32)  # BGR orange

ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                       '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', aud_p,
                       '-t', str(LOOP), '-map', '0:v', '-map', '1:a',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '256k', out_p], stdin=subprocess.PIPE)
for i in range(NF):
    f = base_f * (1 + 0.10 * flick[i] * glow3 + 0.10 * flick[i] * core3)
    f += warm_tint * (0.035 * (flick[i] + 1) * glow3)
    rain = np.zeros((H, W), np.float32)
    ph = i / NF
    for Ly in layers:
        y = (Ly['y'] + ph * Ly['sp'] * H) % (H + Ly['L']) - Ly['L']
        x = (Ly['x'] + y * Ly['sl']) % W
        p0 = np.stack([x, y], 1); p1 = p0 + [Ly['L'] * Ly['sl'], Ly['L']]
        pts = np.stack([p0, p1], 1).astype(np.int32)
        cv2.polylines(rain, list(pts), False, Ly['a'], Ly['t'], cv2.LINE_AA)
    rain = cv2.GaussianBlur(rain, (0, 0), 0.8)
    f += (rain[..., None] * cool3) * 255 * 0.9
    f = np.clip(f, 0, 255).astype(np.uint8)
    z = zoom[i]
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
    f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ff.stdin.write(f.tobytes())
ff.stdin.close(); ff.wait()
print('done', out_p)
