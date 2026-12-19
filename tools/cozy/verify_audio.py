"""Objective QA for ambience loops. Usage: python3 verify.py file.wav [...]"""
import sys, subprocess, re, json
import numpy as np
from scipy.io import wavfile
from scipy.signal import welch, medfilt, butter, sosfilt

def lufs(path):
    out = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])
    tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1])
    st = [float(v) for v in re.findall(r'S:\s*(-?[\d.]+)', out)]
    st = np.array(st[30:])  # skip first 3 s (meter warm-up)
    return I, tp, float(np.std(st[st > -70]))

def analyze(path):
    sr, x = wavfile.read(path)
    x = x.astype(np.float64) / 32768
    if x.ndim == 1: x = np.stack([x, x], 1)
    m = x.mean(1)
    r = {}
    r['LUFS'], r['truePeak_dB'], r['loudness_wobble_LU'] = lufs(path)
    f, P = welch(m, sr, nperseg=8192)
    tot = P.sum()
    r['hiss_%>8k'] = round(100 * P[f > 8000].sum() / tot, 2)
    r['centroid_Hz'] = int((f * P).sum() / tot)
    # tonal artifacts: narrow peaks > 12 dB above local median (50 Hz - 10 kHz)
    band = (f > 50) & (f < 10000)
    db = 10 * np.log10(P + 1e-20)
    base = medfilt(db, 41)
    r['tonal_peaks'] = int(((db - base) > 12)[band].sum())
    # harsh clicks: high-passed sample exceeds 8x local RMS (50 ms)
    hp = sosfilt(butter(2, 4000, 'high', fs=sr, output='sos'), m)
    w = int(0.05 * sr)
    rms = np.sqrt(np.convolve(hp ** 2, np.ones(w) / w, 'same')) + 1e-9
    clicks = np.sum((np.abs(hp) > 8 * rms) & (np.abs(hp) > 0.01))
    r['harsh_clicks_per_min'] = round(clicks / (len(m) / sr / 60), 1)
    r['clipped_samples'] = int((np.abs(x) > 0.999).sum())
    r['dc_offset'] = round(float(np.abs(x.mean(0)).max()), 5)
    r['stereo_corr'] = round(float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]), 2)
    # loop seam test: play loop twice, compare jump at the seam with normal jumps
    t2 = np.concatenate([m, m])
    seam = len(m)
    d = np.abs(np.diff(t2))
    r['seam_sample_jump_pctile'] = round(float((d < d[seam - 1]).mean() * 100), 1)
    e = np.sqrt(np.convolve(t2 ** 2, np.ones(960) / 960, 'valid'))[::960]
    de = np.abs(np.diff(e)); si = seam // 960 - 1
    from numpy.lib.stride_tricks import sliding_window_view as swv
    roll = swv(de, 4).max(1)  # same 4-window max everywhere -> fair comparison
    r['seam_env_jump_pctile'] = round(float((roll < roll[si - 2]).mean() * 100), 1)
    return r

LIMITS = {  # pass rules for sleep ambience
    'truePeak_dB': lambda v: v <= -1.0,
    'loudness_wobble_LU': lambda v: v <= 2.5,
    'tonal_peaks': lambda v: v == 0,
    'clipped_samples': lambda v: v == 0,
    'dc_offset': lambda v: v < 0.002,
    'seam_sample_jump_pctile': lambda v: v < 99.5,
    'seam_env_jump_pctile': lambda v: v < 99.0,
}

if __name__ == '__main__':
    allr = {}
    for p in sys.argv[1:]:
        r = analyze(p)
        fails = [k for k, ok in LIMITS.items() if k in r and not ok(r[k])]
        r['FAIL'] = fails
        allr[p] = r
        print(p, json.dumps(r, ensure_ascii=False))
    json.dump(allr, open('qa_report.json', 'w'), indent=1, ensure_ascii=False)
