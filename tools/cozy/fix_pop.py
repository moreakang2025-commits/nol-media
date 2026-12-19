#!/usr/bin/env python3
"""Hide the small detail 'pop' that AI video clips can have at an internal chunk boundary.
Finds the biggest frame-to-frame jump (if clearly above normal) and blends +-4 frames around it."""
import sys, subprocess, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]
cap = cv2.VideoCapture(src); fps = cap.get(5); fr = []
while True:
    ok, im = cap.read()
    if not ok: break
    fr.append(im)
d = np.array([np.abs(fr[i].astype(np.int16) - fr[i - 1]).mean() for i in range(1, len(fr))])
k = int(np.argmax(d)) + 1
out = list(fr)
if d.max() > 3 * np.median(d) and 6 < k < len(fr) - 6:
    R = 4
    a, b = fr[k - R - 1].astype(np.float32), fr[k + R].astype(np.float32)
    for j, i in enumerate(range(k - R, k + R)):
        w = (j + 1) / (2 * R + 1)
        # blend own frame with a smooth bridge between the frames outside the pop
        bridge = a * (1 - w) + b * w
        out[i] = cv2.addWeighted(fr[i], 0.4, bridge.astype(np.uint8), 0.6, 0)
    print(f'{src}: smoothed pop at frame {k} ({k / fps:.2f}s), jump {d.max():.1f} vs median {np.median(d):.1f}')
h, w = fr[0].shape[:2]
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}',
                      '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16',
                      '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
for im in out: p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
