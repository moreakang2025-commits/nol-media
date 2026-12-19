"""Rearrange one recording into a long master: cut at quiet moments, shuffle, equal-power crossfade."""
import numpy as np, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from sfx import filt, make_loop, save, SR
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
src, out, minutes, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
rng = np.random.default_rng(seed)
sr, x = wavfile.read(src); x = x.astype(float).T / 32768
x = filt(x, 'high', 80)
XF = int(1.5 * SR)
# loudness envelope (50 ms) -> candidate cut points = quiet moments (no crackle mid-cut)
env = uniform_filter1d(np.abs(x).max(0), int(0.05 * SR))
def cut_near(t):
    a, b = max(XF, t - SR), min(x.shape[1] - XF, t + SR)
    return a + int(np.argmin(env[a:b]))
cuts = [XF]; t = XF
while True:
    t += int(rng.uniform(12, 24) * SR)
    if t > x.shape[1] - 6 * SR: break
    cuts.append(cut_near(t))
cuts.append(x.shape[1] - XF)
segs = [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)]
target = int(minutes * 60 * SR) + 2 * XF
order, last = [], None
while sum(b - a for a, b in (segs[i] for i in order)) < target:
    perm = list(rng.permutation(len(segs)))
    if perm[0] == last: perm.append(perm.pop(0))
    order += perm; last = order[-1]
fade_in, fade_out = np.sin(np.linspace(0, np.pi/2, XF)), np.cos(np.linspace(0, np.pi/2, XF))
outb = x[:, segs[order[0]][0] - XF: segs[order[0]][1] + XF].copy()
for i in order[1:]:
    a, b = segs[i]
    nxt = x[:, a - XF: b + XF].copy()
    outb[:, -XF:] = outb[:, -XF:] * fade_out + nxt[:, :XF] * fade_in   # equal power (uncorrelated noise)
    outb = np.concatenate([outb, nxt[:, XF:]], axis=1)
    if outb.shape[1] >= target: break
outb = outb[:, :target]
st = make_loop(outb, 2.0)
st = st / np.abs(st).max() * 0.84
save(out, st)
print('segments', len(segs), 'used', len(order), 'len_s', st.shape[1] / SR)
