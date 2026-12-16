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
        m = re.match(r"^(TITLE|MOOD|SOURCE|THUMB|HOOK|FACT|TAGS|YEAR):\s*(.*)$", s)
        if m: meta[m.group(1).lower()] = m.group(2); continue
        if s.startswith("CAST:"):
            k, label, av, voice, mic, style = [x.strip() for x in s[5:].split("|")]
            cast[k] = dict(label=label, avatar=av, voice=voice, mic=mic, style=style); continue
        if re.match(r"^\[(CARD|BADGE)\b", s): continue   # owner 12/7: only people, captions and the waveform on screen
        m = re.match(r"^\[(SFX)\s+(.*)\]$", s)
        if m: items.append({"t": m.group(1).lower(), "v": m.group(2).strip()}); continue
        m = re.match(r"^CAPTION:\s*(.*)$", s)
        if m: items.append({"t": "caption", "v": m.group(1)}); continue
        m = re.match(r"^([A-Z0-9_]+)\s*(?:\(([^)]*)\))?:\s*(.*)$", s)
        if m and m.group(1) in cast:
            items.append({"t": "line", "who": m.group(1), "dir": m.group(2) or "", "text": m.group(3)}); continue
        raise SystemExit(f"cannot parse: {s}")
    return meta, cast, items

# ---------------- voice ----------------
def _name(k): return k.title().replace("_", "")

def _gemini(prompt, sc, label):
    key = os.environ["GEMINI_API_KEY"]
    import requests, tts as MT
    model = MT._pick_model(key); last = None
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": sc}}
    for attempt in range(8):
        try:
            r = requests.post(f"{API}/models/{model}:generateContent?key={key}", json=body, timeout=300)
            if r.status_code == 402 or "prepayment" in r.text.lower(): raise SystemExit(f"GEMINI BILLING: {r.text[:300]}")
            if r.status_code == 429:
                last = r.text[:300]; print(f"[voice] {label} 429: {r.text[:200]}", flush=True); time.sleep(40 + 20 * attempt); continue
            if r.status_code >= 500: raise RuntimeError(f"HTTP {r.status_code} {r.text[:150]}")
            r.raise_for_status()
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            return np.frombuffer(MT._trim(MT._decode(base64.b64decode(part["data"]), part.get("mimeType", ""))), np.int16).astype(np.float32)
        except SystemExit: raise
        except Exception as e:
            last = e; print(f"[voice] {label} attempt {attempt+1}: {e}", flush=True); time.sleep(8 * (attempt + 1))
    raise RuntimeError(f"TTS failed: {last}")

def chunks(lines):
    """One line per request (2026-12-08): newer Gemini TTS models reject our multi-speaker prompt format
    ("must specify speech_metadata.speaker"), and a single line gives exact caption timing and lets the
    line's own delivery direction steer the acting."""
    return [[l] for l in lines]

def synth_chunk(ch, cast, scene):
    spk = list(dict.fromkeys(l["who"] for l in ch)); words = sum(len(l["text"].split()) for l in ch)
    if len(spk) == 1:
        c = cast[spk[0]]
        d = "; ".join(x["dir"] for x in ch if x.get("dir"))
        prompt = (f"Read this aloud as {c['style']}" + (f", {d}" if d else "") + f". {scene} Say only these words, nothing else:\n\n"
                  + "\n".join(l["text"] for l in ch))
        sc = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": c["voice"]}}}
    else:
        desc = " ".join(f"{_name(k)} is {cast[k]['style']}." for k in spk)
        body = "\n".join(f"{_name(l['who'])}: {l['text']}" for l in ch)
        prompt = (f"TTS the following real phone call between {_name(spk[0])} and {_name(spk[1])}. {desc} {scene} "
                  f"Make it sound like a real recorded call, natural and human, with real pauses between turns. "
                  f"Speak only the words after each name.\n\n{body}")
        sc = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": _name(k), "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": cast[k]["voice"]}}} for k in spk]}}
    os.makedirs(CACHE, exist_ok=True)
    h = hashlib.sha1(("v5|" + prompt + repr(sc)).encode()).hexdigest()[:16]
    path = os.path.join(CACHE, h + ".wav")
    if os.path.exists(path): return read(path), "cache"
    if not os.environ.get("GEMINI_API_KEY"):
        return np.concatenate([np.concatenate([np.ones(int(RATE * (0.4 + len(l["text"].split()) / 2.6))) * 1000, np.zeros(int(0.5 * RATE))]) for l in ch]), "offline"
    sys.path.insert(0, os.path.join(HERE, "..", "fps"))
    import voice as V   # proven FPS caller: tries every TTS model the key has, handles 429 and runaway takes
    a, err = V._call(os.environ["GEMINI_API_KEY"], prompt, sc, words, h, wpm_lo=50 if words >= 4 else 25, wpm_hi=230)
    if a is None: raise RuntimeError(f"TTS failed: {err}")
    write(path, a); time.sleep(5)
    return a, "gemini"

def pauses(a, min_ms=90):
    fr = 240; m = len(a) // fr
    if m < 3: return []
    e = np.sqrt((a[: m * fr].reshape(m, fr) ** 2).mean(1))
    thr = max(120.0, 0.05 * float(np.percentile(e, 95))); quiet = e < thr; out = []; i = 0
    while i < m:
        if quiet[i]:
            j = i
            while j < m and quiet[j]: j += 1
            if j - i >= min_ms // 10 and i > 0 and j < m: out.append((i * fr / RATE, j * fr / RATE))
            i = j
        else: i += 1
    return out

def squeeze(a, keep=0.40):
    """Retro 2026-12-14: lines ran ~60 wpm (rs004: 58 words in 66 s); first-week Shorts lost viewers early.
    Shorten every silence inside a line to at most `keep` seconds (a dramatic pause still reads as a pause)."""
    out, last = [], 0
    for s0, e0 in pauses(a, min_ms=int(keep * 1000) + 60):
        if e0 - s0 <= keep: continue
        a0 = int((s0 + keep / 2) * RATE); a1 = int((e0 - keep / 2) * RATE)
        out.append(a[last:a0]); last = a1
    out.append(a[last:])
    return np.concatenate(out)

GAP = 0.18      # silence after each line (was 0.32 until the 2026-12-14 retro)

def lint(meta, items):
    """Offline checks from rsrs/RETRO.md current rules; printed and stored in meta.json, never blocking."""
    w = []; lines = [it for it in items if it["t"] == "line"]
    head = lines[:3]
    if any(re.search(r"to (him|her)self|mutter|thinking", l["dir"]) for l in head[:2]):
        w.append("opening: self-talk before the call; start ON the call (first 2 s must be the call itself)")
    lead = 0
    for it in items:
        if it["t"] == "line": break
        lead += 1
    if lead > 1: w.append(f"opening: {lead} sound effects before the first spoken line (max 1)")
    if len(meta.get("title", "")) > 60: w.append(f"title {len(meta['title'])} chars (max 60)")
    return w

def split(a, texts):
    if len(texts) == 1: return [a]
    total = len(a) / RATE; w0, w1 = len(texts[0].split()), len(texts[1].split())
    target = total * (w0 + 1) / (w0 + w1 + 2)
    c = [p for p in pauses(a) if 0.12 * total < (p[0] + p[1]) / 2 < 0.92 * total]
    if c:   # the turn change is normally the longest pause; nearness to the word-count estimate breaks ties
        best = max(c, key=lambda p: (p[1] - p[0]) - 0.15 * abs((p[0] + p[1]) / 2 - target))
        cut = int((best[0] + best[1]) / 2 * RATE)
    else: cut = int(target * RATE)
    return [a[:cut], a[cut:]]

def voices(items, cast, meta):
    lines = [it for it in items if it["t"] == "line"]
    scene = {"scary": "The mood is tense and frightening; speak quietly, with real fear.",
             "tense": "The mood is tense; someone is in danger and every word is careful.",
             "funny": "The mood is funny but everyone is dead serious, which makes it funnier."}.get(meta.get("mood"), "")
    eng = set()
    for ch in chunks(lines):
        a, e = synth_chunk(ch, cast, scene); eng.add(e)
        for ln, piece in zip(ch, split(a, [l["text"] for l in ch])):
            ln["audio"] = piece
    return eng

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
    if kind == "phone": return bandpass(a, 260, 3600) * 1.1   # far end of the call: clean narrow band, no hiss
    if kind == "near": return bandpass(a, 100, 8000)
    return bandpass(a, 80, 9500)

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
        return np.concatenate([tone([440, 480], 1.4, 3500), sil(0.5), tone([440, 480], 0.9, 3500), sil(0.4)])
    if "hangup" in n or "drop" in n:
        return np.concatenate([sil(0.25)] +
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
    if "radio" in n: return sil(0.35)
    if n.startswith("tap"):   # "[SFX tap 2]" = N light taps on the phone mic; "tap sos" = ... --- ...
        if "sos" in n: pat = [0.12] * 3 + [0.36] * 3 + [0.12] * 3
        else:
            m = re.search(r"\d+", n); pat = [0.16] * (int(m.group()) if m else 1)
        return np.concatenate([sil(0.3)] + [np.concatenate([thump(6000, 0.08, 320), sil(g)]) for g in pat] + [sil(0.45)])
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
    warn = lint(meta, items)
    engine = voices(items, cast, meta)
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
            c = cast[it["who"]]; raw = it["audio"]
            if it["who"] != top: bottom = it["who"]
            a = np.concatenate([mic(squeeze(raw), c["mic"]), sil(GAP)]); spk = (it["who"],); line = it["text"]; done += 1
        else:   # caption
            a = sil(1.6 + 0.2 * len(it["v"].split())); spk = None; line = None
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
    # 2026-12-09: the old single pass ("[0:v]fps=30" on the concat of stills, then overlay) used memory in proportion to
    # the video length (1.6 GB per 72 s here, >15 GB on the GitHub runner, which then killed the job with
    # "runner has received a shutdown signal"). Two passes keep it flat: stills -> 30 fps CFR video, then the waveform.
    bg = os.path.join(out, "bg.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-fps_mode", "cfr", "-r", "30",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", bg], check=True)
    fc = ("[1:a]showwaves=s=720x150:mode=cline:colors=white:rate=30:scale=sqrt,format=rgba,colorkey=black:0.05[w];"
          "[0:v][w]overlay=180:1005:format=auto,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", bg, "-i", wav,
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "24", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    os.remove(bg)
    # upload metadata (tools/fps/upload.py reads title/description/tags), captions transcript, thumbnail
    # YEAR is set only for news-confirmed stories (GUIDE labels): never claim "true story" in the description of the others.
    tail = ("Real Story, Real Situation: real calls and real events, retold. Subscribe for a new true story every day."
            "\n\n#shorts #truestory #realstory") if meta.get("year") else "Subscribe for a new call every day.\n\n#shorts #phonecall #storytime"
    desc = meta.get("hook", "") + "\n\n" + meta.get("fact", "") + "\n\n" + tail
    tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    lines_txt = "\n".join(it.get("text") or it["v"] for it in items if it["t"] in ("line", "caption"))
    open(os.path.join(out, "transcript.txt"), "w").write(lines_txt + "\n")
    R.thumb(meta.get("thumb", meta["title"]), slot(keys[0])[1], slot(keys[1])[1], meta.get("year", ""), os.path.join(out, "thumb.jpg"), mood)
    info = dict(title=meta["title"], description=desc, tags=tags, mood=meta.get("mood"), source=meta.get("source"), seconds=round(pos, 1),
                lines=nlines, engine=sorted(engine))
    words = sum(len(it["text"].split()) for it in items if it["t"] == "line")
    info["wpm"] = round(words / max(pos, 1) * 60)
    if pos > 90: warn.append(f"length {pos:.0f} s > 90 s target (rsrs/RETRO.md); cut lines")
    info["lint"] = warn
    for x in warn: print("[lint] " + x, flush=True)
    json.dump(info, open(os.path.join(out, "meta.json"), "w"), indent=1)
    print(json.dumps(info), flush=True)
    return info

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
