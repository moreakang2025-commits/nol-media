"""Real Story, Real Situation — build one call-recording Short from rsrs/scripts/<id>.txt.
Usage: python3 tools/rsrs/build.py rsrs/scripts/rs001_closet.txt out/rs001
Voices: Gemini TTS, one request per line (style per line), cached. Sound effects are synthesized (no outside audio).
Video: one PIL frame per line + live waveform (ffmpeg showwaves). Output: <out>/video.mp4, <out>/meta.json."""
import base64, hashlib, json, os, re, subprocess, sys, time, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "mongki"))
import render as R

RATE = 24000
API = "https://generativelanguage.googleapis.com/v1beta"
CACHE = os.path.join(HERE, "..", "..", "rsrs", "cache", "tts")
rng = np.random.default_rng(7)

# ---------------- script ----------------
def parse(path):
    meta, cast, items = {}, {}, []
    for raw in open(path, encoding="utf-8"):
        s = raw.strip()
        if not s: continue
        m = re.match(r"^(TITLE|MOOD|SOURCE):\s*(.*)$", s)
        if m: meta[m.group(1).lower()] = m.group(2); continue
        if s.startswith("CAST:"):
            k, label, av, voice, mic, style = [x.strip() for x in s[5:].split("|")]
            cast[k] = dict(label=label, avatar=av, voice=voice, mic=mic, style=style); continue
        m = re.match(r"^\[(SFX|CARD|BADGE)\s+(.*)\]$", s)
        if m: items.append({"t": m.group(1).lower(), "v": m.group(2).strip()}); continue
        m = re.match(r"^CAPTION:\s*(.*)$", s)
        if m: items.append({"t": "caption", "v": m.group(1)}); continue
        m = re.match(r"^([A-Z0-9_]+)\s*(?:\(([^)]*)\))?:\s*(.*)$", s)
        if m and m.group(1) in cast:
            items.append({"t": "line", "who": m.group(1), "dir": m.group(2) or "", "text": m.group(3)}); continue
        raise SystemExit(f"cannot parse: {s}")
    return meta, cast, items

# ---------------- voice ----------------
def tts(line, c):
    os.makedirs(CACHE, exist_ok=True)
    how = line["dir"] or "naturally, like someone on a real phone call"
    q = line["text"].replace('"', "'")
    prompts = [f'Say {how}:\n"{q}"', f'Say {how}:\n"{q}"', f'Say:\n"{q}"']
    h = hashlib.sha1((c["voice"] + "|v4|" + prompts[0]).encode()).hexdigest()[:16]
    path = os.path.join(CACHE, h + ".wav")
    if os.path.exists(path): return read(path), "cache"
    key = os.environ.get("GEMINI_API_KEY")
    if not key:   # offline dry run: silence sized to the words
        return np.zeros(int(RATE * (0.6 + len(line["text"].split()) / 2.6)), np.float32), "offline"
    import requests, tts as MT
    model = MT._pick_model(key); last = None; words = len(line["text"].split())
    for attempt in range(9):
        prompt = prompts[min(attempt // 3, 2)]
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": c["voice"]}}}}}
        try:
            r = requests.post(f"{API}/models/{model}:generateContent?key={key}", json=body, timeout=180)
            if r.status_code == 402 or "prepayment" in r.text.lower(): raise SystemExit(f"GEMINI BILLING: {r.text[:300]}")
            if r.status_code == 429:
                print("[voice] rate limit, waiting 45s", flush=True); time.sleep(45); continue
            if r.status_code >= 500: raise RuntimeError(f"HTTP {r.status_code} {r.text[:150]}")
            r.raise_for_status()
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            a = np.frombuffer(MT._trim(MT._decode(base64.b64decode(part["data"]), part.get("mimeType", ""))), np.int16).astype(np.float32)
            d = len(a) / RATE
            if d > 2.2 + words * 0.85:   # it read the instructions too -> retry with a plainer prompt
                last = f"too long {d:.1f}s for {words} words"; print("[voice]", last, "| prompt:", prompt[:60], flush=True); continue
            time.sleep(6)   # stay under the TTS per-minute limit
            write(path, a); print(f"[voice] OK {line['who']} {d:.1f}s ({words}w) {line['text'][:40]}", flush=True)
            return a, model
        except SystemExit: raise
        except Exception as e:
            last = e; print(f"[voice] attempt {attempt+1}: {e}", flush=True); time.sleep(6 * (attempt + 1))
    raise RuntimeError(f"TTS failed: {last}")

def write(path, a):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.clip(a, -32767, 32767).astype(np.int16).tobytes())

def read(path):
    with wave.open(path) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)

def bandpass(a, lo, hi):
    if len(a) < 64: return a
    F = np.fft.rfft(a); f = np.fft.rfftfreq(len(a), 1 / RATE)
    g = np.clip((f - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    return np.fft.irfft(F * g, len(a))

def mic(a, kind):
    if kind == "phone":   # far end of a call: narrow band, slight crunch, line hiss
        b = bandpass(a, 320, 3300); b = np.tanh(b / 14000) * 14000 * 1.05
        return b + rng.normal(0, 90, len(b))
    if kind == "near": return bandpass(a, 110, 7500) + rng.normal(0, 50, len(a))
    return bandpass(a, 90, 9000) + rng.normal(0, 40, len(a))   # room

# ---------------- sound effects (synthesized) ----------------
def t(sec): return np.arange(int(sec * RATE)) / RATE
def env(n, a=0.01, r=0.05):
    e = np.ones(n); na, nr = int(a * RATE), int(r * RATE)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] = np.linspace(1, 0, nr)
    return e
def sil(sec): return np.zeros(int(sec * RATE))
def tone(freqs, sec, amp):
    x = t(sec); y = sum(np.sin(2 * np.pi * f * x) for f in freqs) / len(freqs)
    return y * amp * env(len(x))
def thump(amp=9000, sec=0.25, f=70):
    x = t(sec); return np.sin(2 * np.pi * f * x) * np.exp(-x * 18) * amp + rng.normal(0, 1, len(x)) * np.exp(-x * 40) * amp * 0.3

def sfx(name):
    n = name.lower()
    if "buzz" in n:
        b = np.sign(np.sin(2 * np.pi * 150 * t(0.38))) * 2500 * env(int(0.38 * RATE))
        return np.concatenate([b, sil(0.2), b, sil(0.2), tone([1320, 1760], 0.18, 3000), sil(0.4)])
    if "ring" in n:
        return np.concatenate([tone([440, 480], 1.4, 3500), sil(0.5), tone([440, 480], 0.9, 3500), sil(0.15),
                               rng.normal(0, 1, int(0.03 * RATE)) * 5000, sil(0.3)])
    if "hangup" in n or "drop" in n:
        return np.concatenate([rng.normal(0, 1, int(0.03 * RATE)) * 5000, sil(0.25)] +
                              [np.concatenate([tone([480, 620], 0.25, 3200), sil(0.25)]) for _ in range(3)] + [sil(0.3)])
    if "cardoor" in n:
        steps = [np.concatenate([thump(2500, 0.12, 120), sil(0.33)]) for _ in range(4)]
        return np.concatenate([thump(10000, 0.3, 60), sil(0.5)] + steps + [sil(0.2)])
    if "creak" in n:
        x = t(0.9); f = 260 + 140 * x / 0.9
        y = np.sign(np.sin(2 * np.pi * np.cumsum(f) / RATE)) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * x)) * 1600
        return np.concatenate([sil(0.6), y * env(len(x), 0.1, 0.3), sil(0.4)])
    if "sliding" in n:
        x = rng.normal(0, 1, int(1.3 * RATE)); y = bandpass(x, 300, 1400) * 2200
        return np.concatenate([y * np.sin(np.linspace(0, np.pi, len(y))), sil(1.0)])
    if "restaurant" in n:
        x = bandpass(rng.normal(0, 1, int(1.6 * RATE)), 150, 2500) * 1500
        return np.concatenate([thump(8000, 0.3, 60), x * env(len(x), 0.2, 0.4)])
    if "radio" in n:
        return np.concatenate([bandpass(rng.normal(0, 1, int(0.22 * RATE)), 800, 4000) * 5000, sil(0.15)])
    if "knock" in n:
        return np.concatenate([sil(0.3)] + [np.concatenate([thump(9000, 0.15, 110), sil(0.18)]) for _ in range(3)] + [sil(0.6)])
    if "silence" in n: return sil(1.6)
    if "drone" in n: return sil(0.3)
    return sil(0.4)

def drone(n):
    x = np.arange(n) / RATE
    y = (np.sin(2 * np.pi * 55 * x) + 0.6 * np.sin(2 * np.pi * 82.4 * x) + 0.3 * np.sin(2 * np.pi * 110.7 * x))
    y *= (0.65 + 0.35 * np.sin(2 * np.pi * 0.15 * x)) * 700
    tick = np.zeros(n); step = RATE
    for i in range(0, n, step): tick[i:i + 300] = rng.normal(0, 1, min(300, n - i)) * 900 * np.exp(-np.arange(min(300, n - i)) / 60)
    return y + tick

# ---------------- build ----------------
def mmss(sec): return f"{int(sec)//60:02d}:{int(sec)%60:02d}"

def build(script, out):
    os.makedirs(out, exist_ok=True); fr = os.path.join(out, "frames"); os.makedirs(fr, exist_ok=True)
    meta, cast, items = parse(script)
    mood = "neutral" if meta.get("mood") in ("scary", "tense") else "smile"
    keys = list(cast); top = keys[0]
    def slot(k): return (k, (cast[k]["label"], cast[k]["avatar"]))
    bottom = keys[1]
    card = badge = None; drone_on = None
    audio, segs, pos = [], [], 0.0
    engine = set()
    nlines = sum(1 for it in items if it["t"] == "line")
    done = 0
    for i, it in enumerate(items):
        if it["t"] == "card": card = None if it["v"] == "off" else it["v"]; continue
        if it["t"] == "badge": badge = None if it["v"] == "off" else it["v"]; continue
        dim = 0.22 * done / max(1, nlines) if meta.get("mood") == "scary" else 0.0
        if it["t"] == "sfx":
            if "drone" in it["v"] and drone_on is None: drone_on = pos
            a = sfx(it["v"]); spk = None; line = None
        elif it["t"] == "line":
            c = cast[it["who"]]; raw, eng = tts(it, c); engine.add(eng)
            if it["who"] != top: bottom = it["who"]
            a = np.concatenate([mic(raw, c["mic"]), sil(0.32)]); spk = (it["who"],); line = it["text"]; done += 1
        else:   # caption
            a = sil(2.2 + 0.22 * len(it["v"].split())); spk = None; line = None
        dur = len(a) / RATE
        img = os.path.join(fr, f"{len(segs):03d}.png")
        if it["t"] == "caption":
            R.frame(meta["title"], slot(top), slot(bottom), None, None, mmss(pos), img, mood, None, None, dim, caption=it["v"])
        else:
            R.frame(meta["title"], slot(top), slot(bottom), spk, line, mmss(pos), img, mood, card, badge, dim)
        segs.append((img, dur)); audio.append(a); pos += dur
    mix = np.concatenate(audio)
    if drone_on is not None:
        s0 = int(drone_on * RATE); mix[s0:] += drone(len(mix) - s0) * np.linspace(0.2, 1, len(mix) - s0)
    peak = np.abs(mix).max() or 1; mix = mix / peak * 26000
    wav = os.path.join(out, "audio.wav"); write(wav, mix)
    lst = os.path.join(out, "list.txt")
    with open(lst, "w") as f:
        for img, d in segs: f.write(f"file '{os.path.abspath(img)}'\nduration {d:.3f}\n")
        f.write(f"file '{os.path.abspath(segs[-1][0])}'\n")
    mp4 = os.path.join(out, "video.mp4")
    fc = ("[1:a]showwaves=s=720x150:mode=cline:colors=white:rate=30:scale=sqrt,format=rgba,colorkey=black:0.05[w];"
          "[0:v]fps=30,format=yuv420p[b];[b][w]overlay=180:1005:format=auto,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "24", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    info = dict(title=meta["title"], mood=meta.get("mood"), source=meta.get("source"), seconds=round(pos, 1),
                lines=nlines, engine=sorted(engine))
    json.dump(info, open(os.path.join(out, "meta.json"), "w"), indent=1)
    print(json.dumps(info), flush=True)
    return info

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
