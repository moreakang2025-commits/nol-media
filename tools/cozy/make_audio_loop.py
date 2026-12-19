#!/usr/bin/env python3
"""Make a SOFT, seamless ambience loop from a field recording (Nabi & Baekgu rule: cozy, gentle, no loud/harsh sounds).
Picks the steadiest, gentlest window (low loudness variation, low peak-to-average), removes rumble,
softens the very top end, caps sudden peaks, crossfades the loop, sets -24 LUFS. Output FLAC + QA json.
usage: make_audio_loop.py in.wav out.flac minutes"""
import sys, json, subprocess, re, os, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
src, dst, minutes = sys.argv[1], sys.argv[2], float(sys.argv[3])
tmp = dst + '.tmp.wav'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-ac', '2', '-ar', '48000', '-sample_fmt', 's16', tmp], check=True)
sr, x = wavfile.read(tmp); x = x.astype(np.float64).T / 32768
L = int(minutes * 60 * sr); XF = 2 * sr
if x.shape[1] < L + XF:
    raise SystemExit(f'recording too short for {minutes} min')
m = x.mean(0); blk = sr; n = len(m) // blk
rms = np.array([np.sqrt(np.mean(m[i * blk:(i + 1) * blk] ** 2)) + 1e-9 for i in range(n)])
pk = np.array([np.abs(m[i * blk:(i + 1) * blk]).max() + 1e-9 for i in range(n)])
db = 20 * np.log10(rms); crest = 20 * np.log10(pk / rms)
w = int((L + XF) / sr) + 1
best, bs = None, 1e9
for s in range(3, max(4, n - w - 3)):
    seg = db[s:s + w]
    if len(seg) < w: break
    score = seg.std() * 2 + np.percentile(crest[s:s + w], 95) * 0.5 + max(0, seg.max() - np.median(seg) - 4) * 3
    if score < bs: bs, best = score, s
a = best * sr
y = x[:, a:a + L + XF]
sos = lambda kind, f, o=2: butter(o, f, kind, fs=sr, output='sos')
y = sosfilt(sos('high', 70), y, axis=1)
y = y - 0.35 * sosfilt(sos('high', 9000), y, axis=1)     # soften harsh top end
env = maximum_filter1d(np.abs(y).max(0), int(0.006 * sr)); env = uniform_filter1d(env, int(0.004 * sr))
loc = np.sqrt(uniform_filter1d(y.mean(0) ** 2, 3 * sr)) + 1e-9
g = np.minimum(1, loc * 10 ** (14 / 20) / np.maximum(env, 1e-9))   # no sudden pops > 14 dB over local level
g = uniform_filter1d(g, int(0.01 * sr)); y = y * g
# slow, gentle leveling: evens out swells (sleep-friendly), at most +-6 dB, 4 s time constant
srms = np.sqrt(uniform_filter1d(y.mean(0) ** 2, 4 * sr)) + 1e-9
tgt = np.median(srms)
lev = np.clip((tgt / srms) ** 0.7, 10 ** (-6 / 20), 10 ** (6 / 20))
lev = uniform_filter1d(lev, 2 * sr); y = y * lev
head, body, tail = y[:, :XF], y[:, XF:L], y[:, L:L + XF]
fi, fo = np.sin(np.linspace(0, np.pi / 2, XF)), np.cos(np.linspace(0, np.pi / 2, XF))
y = np.concatenate([body, tail * fo + head * fi], axis=1)
y = y / np.abs(y).max() * 0.7
wavfile.write(tmp, sr, (y.T * 32767).astype(np.int16))
lu = lambda p: subprocess.run(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', lu(tmp))[-1])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={-24 - I:.2f}dB', '-c:a', 'flac', '-compression_level', '8', dst], check=True)
out = lu(dst)
I2 = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1])
st = np.array([float(v) for v in re.findall(r'S:\s*(-?[\d.]+)', out)][30:])
qa = {'source': os.path.basename(src), 'start_s': int(best), 'minutes': minutes, 'LUFS': I2, 'truePeak': tp,
      'loudness_wobble_LU': round(float(st[st > -70].std()), 2), 'crest_p99_db': round(float(np.percentile(crest[best:best + w], 99)), 1)}
qa['pass'] = qa['truePeak'] < -3 and qa['loudness_wobble_LU'] < 2.0
json.dump(qa, open(dst.replace('.flac', '.qa.json'), 'w'), indent=1)
os.remove(tmp)
print(json.dumps(qa))
