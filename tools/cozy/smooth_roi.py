#!/usr/bin/env python3
"""Temporal smoothing inside a soft-edged region (where the animals sit).
AI clips flicker/pop in fine fur detail and the firelight on the animals jumps frame-to-frame;
a short weighted window (~0.3 s) makes their motion read as continuous. Rest of frame untouched.
Usage: smooth_roi.py in.mp4 out.mp4 x0 y0 x1 y1   (fractions of width/height)
"""
import sys, subprocess, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
probe = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', src]).decode().strip().split(',')
W, H = int(probe[0]), int(probe[1]); fps = probe[2]
mask = np.zeros((H, W), np.float32)
cx, cy, rx, ry = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) / 2 * W, (y1 - y0) / 2 * H
cv2.ellipse(mask, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
mask = cv2.GaussianBlur(mask, (0, 0), min(rx, ry) * 0.25)[..., None]
WEIGHTS = np.array([1, 2, 3, 4, 3, 2, 1], np.float32); WEIGHTS /= WEIGHTS.sum()
R = len(WEIGHTS) // 2
SIG = 30.0
BX0, BX1 = max(0, int((x0 - (x1 - x0) * 0.1) * W)), min(W, int((x1 + (x1 - x0) * 0.1) * W) + 1)
BY0, BY1 = max(0, int((y0 - (y1 - y0) * 0.1) * H)), min(H, int((y1 + (y1 - y0) * 0.1) * H) + 1)
dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                        '-r', fps, '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                        '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
n = W * H * 3
buf = []
def read():
    b = dec.stdout.read(n)
    return np.frombuffer(b, np.uint8).reshape(H, W, 3) if len(b) == n else None
def emit(i):
    frames = [buf[min(max(i + k, 0), len(buf) - 1)] for k in range(-R, R + 1)]
    # motion-aware: neighbours only count where they look like the current frame (fur flicker),
    # so real head/ear movement stays sharp instead of ghosting (12/21 fix)
    out = buf[i].copy()
    cur = buf[i][BY0:BY1, BX0:BX1].astype(np.float32)
    acc = np.zeros_like(cur); wsum = np.zeros(cur.shape[:2] + (1,), np.float32)
    for w, f in zip(WEIGHTS, frames):
        f = f[BY0:BY1, BX0:BX1].astype(np.float32)
        wk = w * np.exp(-(np.abs(f - cur).mean(2, keepdims=True) / SIG) ** 2)
        acc += wk * f; wsum += wk
    m = mask[BY0:BY1, BX0:BX1]
    out[BY0:BY1, BX0:BX1] = np.clip(cur * (1 - m) + acc / wsum * m, 0, 255).astype(np.uint8)
    enc.stdin.write(out.tobytes())
# sliding window: keep 2R+1 frames
idx = 0; done = False
while True:
    f = read() if not done else None
    if f is None: done = True
    else: buf.append(f)
    while len(buf) > R and (len(buf) - 1 - idx >= R or done) and idx < len(buf):
        emit(idx); idx += 1
        if idx > R:  # drop oldest
            buf.pop(0); idx -= 1
    if done and idx >= len(buf): break
enc.stdin.close(); enc.wait(); dec.wait()
print('smoothed', dst)
