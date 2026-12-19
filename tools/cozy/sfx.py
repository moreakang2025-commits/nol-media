"""Shared synthesis helpers: physically-inspired grains, reverb, loop crossfade."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000

def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=-1)

def colored(rng, n, alpha):
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    y = np.fft.irfft(X / f ** (alpha / 2), n)
    return y / np.abs(y).max()

def smooth_mod(rng, n, period_s, depth):
    """Slow random amplitude modulation (smoothed random walk), mean 1."""
    k = max(4, int(n / (period_s * SR)) + 4)
    pts = rng.standard_normal(k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    x = filt(x, 'low', 1.0 / period_s, 1)
    x = x / (np.abs(x).max() + 1e-9)
    return 1 + depth * x

def impulses(rng, n, rate, alpha=2.2, rate_env=None):
    """Poisson impulse train with Pareto (power-law) amplitudes -> many small, few big drops."""
    m = rng.poisson(rate * n / SR)
    pos = rng.integers(0, n, m)
    amp = np.minimum(rng.pareto(alpha, m) + 1, 12) / 12  # mostly small, few big
    amp *= rng.choice([-1, 1], m)
    if rate_env is not None:
        keep = rng.random(m) < rate_env[pos] / rate_env.max()
        pos, amp = pos[keep], amp[keep]
    x = np.zeros(n)
    np.add.at(x, pos, amp)
    return x

def bank(rng, n_imp, kernels, splits):
    """Distribute an impulse train across several kernels and convolve (fast, varied)."""
    out = np.zeros(len(n_imp) + max(len(k) for k in kernels))
    idx = rng.integers(0, len(kernels), len(n_imp))
    nz = np.nonzero(n_imp)[0]
    sel = rng.integers(0, len(kernels), len(nz))
    for i, k in enumerate(kernels):
        part = np.zeros(len(n_imp))
        p = nz[sel == i]
        part[p] = n_imp[p]
        y = fftconvolve(part, k)
        out[:len(y)] += y
    return out[:len(n_imp)]

def tap_kernel(rng, dur_ms, lo, hi, attack=3000):
    L = int(SR * dur_ms / 1000 * 2) + 64
    t = np.arange(L) / SR
    env = np.exp(-t / (dur_ms / 1000 / 4)) * (1 - np.exp(-t * attack))
    k = rng.standard_normal(L) * env
    k = filt(k, 'band', [lo, hi])
    return k / np.abs(k).max()

def bubble_kernel(rng, f0, dur_ms, rise):
    """Minnaert-like bubble: decaying sine with upward chirp (drop on water)."""
    L = int(SR * dur_ms / 1000) + 8
    t = np.arange(L) / SR
    tau = dur_ms / 1000 / 5
    f = f0 * (1 + rise * t / (dur_ms / 1000))
    ph = 2 * np.pi * np.cumsum(f) / SR
    k = np.sin(ph) * np.exp(-t / tau) * (1 - np.exp(-t * 3000))
    return k / np.abs(k).max()

def reverb_ir(rng, t60, early=((0.011, .5), (0.023, .35), (0.037, .25)), damp_hz=3500):
    L = int(SR * t60)
    t = np.arange(L) / SR
    tail = rng.standard_normal(L) * np.exp(-6.9 * t / t60)
    tail = filt(tail, 'low', damp_hz)
    tail *= 1 - np.exp(-t * 200)
    ir = tail * 0.25
    ir[0] += 1.0
    for d, g in early:
        ir[int(d * SR)] += g * rng.choice([-1, 1])
    return ir / np.sqrt((ir ** 2).sum())

def apply_reverb(x, ir, wet):
    y = fftconvolve(x, ir)[:len(x)]
    return (1 - wet) * x + wet * y * (np.std(x) / (np.std(y) + 1e-12))

def make_loop(st, xf_s):
    """st: (2, n). Equal-power crossfade tail into head -> seamless loop of n - xf."""
    xf = int(xf_s * SR)
    head, body, tail = st[:, :xf], st[:, xf:-xf], st[:, -xf:]
    a = np.sin(np.linspace(0, np.pi / 2, xf)) ** 1
    a_in, a_out = np.sin(np.linspace(0, np.pi / 2, xf)), np.cos(np.linspace(0, np.pi / 2, xf))
    joined = tail * a_out + head * a_in
    return np.concatenate([body, joined], axis=1)

def finish(st, peak=0.84):
    st = st - st.mean(axis=1, keepdims=True)
    return st / np.abs(st).max() * peak

def save(path, st):
    from scipy.io import wavfile
    wavfile.write(path, SR, (st.T * 32767).astype(np.int16))

def kmix(*pairs):
    """Sum kernels of different lengths: kmix((k1, g1), (k2, g2))."""
    L = max(len(k) for k, _ in pairs)
    out = np.zeros(L)
    for k, g in pairs:
        out[:len(k)] += k * g
    return out
