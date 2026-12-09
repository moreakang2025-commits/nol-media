"""Gemini TTS for Front Porch Stories: one voice per character, up to 2 speakers per request.
Lines are grouped into chunks (<= MAX_WORDS, <= 2 speakers). Each chunk is cached by content hash."""
import base64, hashlib, os, re, shutil, sys, time, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mongki"))
import tts as MT   # decode / trim / analyze helpers from the Mongki pipeline
sys.path.insert(0, os.path.dirname(__file__))
import fallback as FB

API = "https://generativelanguage.googleapis.com/v1beta"
RATE = 24000
MAX_WORDS = int(os.environ.get("FPS_CHUNK_WORDS", "230"))
CACHE = os.environ.get("FPS_TTS_CACHE", os.path.join(os.path.dirname(__file__), "..", "..", "fps", "cache", "tts"))
OFFLINE = os.environ.get("FPS_OFFLINE") == "1" or not os.environ.get("GEMINI_API_KEY")

def _write(path, a):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(np.clip(np.asarray(a, np.float32), -32767, 32767).astype(np.int16).tobytes())

def read(path):
    with wave.open(path) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)

def chunk_lines(lines, cast):
    """lines: [{'who','text','idx'}] -> chunks [{'lines': [...], 'speakers': [...]}]"""
    out, cur, spk, n = [], [], [], 0
    for ln in lines:
        w = len(ln["text"].split())
        new_spk = ln["who"] not in spk
        if cur and (n + w > MAX_WORDS or (new_spk and len(spk) == 2)):
            out.append({"lines": cur, "speakers": spk}); cur, spk, n = [], [], 0
        cur.append(ln); n += w
        if ln["who"] not in spk: spk.append(ln["who"])
    if cur: out.append({"lines": cur, "speakers": spk})
    return out

def _request(chunk, cast, style_intro):
    spk = chunk["speakers"]
    def name(k): return cast[k]["name"]
    if len(spk) == 1:
        c = cast[spk[0]]
        prompt = (f"{style_intro}\nRead this aloud as {name(spk[0])}: {c.get('style','')}. "
                  "Say exactly the words below, nothing else, no labels:\n\n" + " ".join(l["text"] for l in chunk["lines"]))
        sc = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": c["voice"]}}}
    else:
        desc = " ".join(f"{name(k)}: {cast[k].get('style','')}." for k in spk)
        body = "\n".join(f"{name(l['who'])}: {l['text']}" for l in chunk["lines"])
        prompt = (f"{style_intro}\nTTS the following conversation between {name(spk[0])} and {name(spk[1])}. "
                  f"{desc} Speak only the words after each name.\n\n{body}")
        sc = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": name(k), "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": cast[k]["voice"]}}} for k in spk]}}
    return prompt, sc

def synth_chunk(chunk, cast, style_intro, path):
    """Write wav for one chunk, return seconds. Gemini first; Edge voices if Gemini is unavailable."""
    if not OFFLINE:   # a Gemini take made earlier is always reused (rebuilds keep the same voices)
        p0, sc0 = _request(chunk, cast, style_intro)
        c0 = os.path.join(CACHE, hashlib.sha1(("v2|" + p0 + repr(sc0)).encode()).hexdigest()[:16] + ".wav")
        if os.path.exists(c0):
            shutil.copy(c0, path); return len(read(path)) / RATE
    if not OFFLINE and not FB.gemini_ok():
        return _edge_chunk(chunk, cast, path)
    try:
        return _gemini_chunk(chunk, cast, style_intro, path)
    except RuntimeError as e:
        if OFFLINE: raise
        print(f"[voice] Gemini failed ({e}); using backup voices for this chunk", flush=True)
        return _edge_chunk(chunk, cast, path)

def _edge_chunk(chunk, cast, path):
    os.makedirs(CACHE, exist_ok=True)
    key = "edge1|" + "|".join(f"{cast[l['who']].get('voice')}:{l['text']}" for l in chunk["lines"])
    cached = os.path.join(CACHE, "e_" + hashlib.sha1(key.encode()).hexdigest()[:16] + ".wav")
    if os.path.exists(cached):
        FB.USED["tts"] = "edge"; shutil.copy(cached, path); return len(read(path)) / RATE
    a = FB.tts(chunk, cast); _write(path, a); shutil.copy(path, cached)
    print(f"[voice] backup voices {len(a)/RATE:.1f}s", flush=True)
    return len(a) / RATE

def _gemini_chunk(chunk, cast, style_intro, path):
    words = sum(len(l["text"].split()) for l in chunk["lines"])
    if OFFLINE:
        secs = words / 2.45; _write(path, np.zeros(int(secs * RATE))); return secs
    prompt, sc = _request(chunk, cast, style_intro)
    os.makedirs(CACHE, exist_ok=True)
    h = hashlib.sha1(("v2|" + prompt + repr(sc)).encode()).hexdigest()[:16]
    cached = os.path.join(CACHE, h + ".wav")
    if os.path.exists(cached):
        shutil.copy(cached, path); d = len(read(path)) / RATE
        print(f"[voice] cached {h} {d:.1f}s", flush=True); return d
    import requests
    key = os.environ["GEMINI_API_KEY"]
    a, err = _call(key, prompt, sc, words, h)
    if a is None and len(chunk["speakers"]) > 1:
        # multi-speaker refused: say each run of one speaker separately and join with short pauses
        print(f"[voice] {h} multi-speaker failed ({err}); falling back to one voice per request", flush=True)
        parts, run = [], []
        for l in chunk["lines"]:
            if run and l["who"] != run[-1]["who"]: parts.append(run); run = []
            run.append(l)
        if run: parts.append(run)
        pieces = []
        for k, ls in enumerate(parts):
            sub = {"lines": ls, "speakers": [ls[0]["who"]]}
            p2, s2 = _request(sub, cast, style_intro)
            h2 = hashlib.sha1(("v2|" + p2 + repr(s2)).encode()).hexdigest()[:16]
            c2 = os.path.join(CACHE, h2 + ".wav")
            if os.path.exists(c2): x = read(c2)
            else:
                x, e2 = _call(key, p2, s2, sum(len(l["text"].split()) for l in ls), h2)
                if x is None: raise RuntimeError(f"TTS failed: {e2}")
                _write(c2, x)
            pieces += [x, np.zeros(int(0.35 * RATE), np.float32)]
        a = np.concatenate(pieces[:-1])
    if a is None: raise RuntimeError(f"TTS failed: {err}")
    _write(path, a); shutil.copy(path, cached)
    return len(a) / RATE

def _quota_info(text):
    """quotaId and retryDelay (s) from a Gemini 429 body."""
    import json as _j
    qid, delay = "", 60.0
    try:
        for d in _j.loads(text).get("error", {}).get("details", []):
            for v in d.get("violations", []) or []:
                qid = qid or v.get("quotaId", "") or v.get("quotaMetric", "")
            if d.get("retryDelay"): delay = float(str(d["retryDelay"]).rstrip("s") or 60)
    except Exception: pass
    if not qid and "per day" in text.lower(): qid = "PerDay"
    return {"id": qid or "unknown", "delay": delay}

MAX_TAKES = int(os.environ.get("TTS_MAX_TAKES", "5"))   # takes per line before keeping the best one
_bad_models = set()
def _models(key):
    """Preferred TTS model first, then every other TTS model the key can use."""
    import requests
    first = MT._pick_model(key); out = [first]
    try:
        r = requests.get(f"{API}/models?key={key}&pageSize=200", timeout=30)
        out += sorted([m["name"].split("/")[-1] for m in r.json().get("models", []) if "tts" in m["name"]
                       and "generateContent" in m.get("supportedGenerationMethods", [])], reverse=True)
    except Exception: pass
    seen = []; skip = {x.strip() for x in os.environ.get("TTS_SKIP_MODELS", "").split(",") if x.strip()}
    for m in out:
        if m not in seen and m not in _bad_models and m not in skip: seen.append(m)
    return seen

def _call(key, prompt, sc, words, h, wpm_lo=95, wpm_hi=205):
    """Returns (audio float32 array or None, last error text). wpm_lo/wpm_hi: accepted speaking rate."""
    import requests
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": sc}}
    last = None; rate_hits = [0]
    for model in _models(key):
        best = None; takes = errs = 0
        for attempt in range(MAX_TAKES + 12):
            try:
                t0 = time.time(); print(f"[voice] {h} {model} request", flush=True)
                r = requests.post(f"{API}/models/{model}:generateContent?key={key}", json=body, timeout=150)
                print(f"[voice] {h} {model} HTTP {r.status_code} in {time.time() - t0:.0f}s", flush=True)
                if r.status_code == 429:
                    # 2026-12-09: a 429 "exceeded your current quota" is usually a per-minute or per-day limit of ONE model,
                    # not billing. Old code marked Gemini dead on the first 429 and every later line/video failed at once.
                    q = _quota_info(r.text); print(f"[voice] {h} {model} 429 {q}", flush=True)
                    if "perday" in q["id"].lower():
                        last = f"{model} daily quota ({q['id']})"; _bad_models.add(model); break   # try the next TTS model
                    rate_hits[0] += 1
                    if rate_hits[0] > 12: return None, f"{model} 429 rate limit persists: {q}"
                    time.sleep(max(q["delay"], 30) + 5); continue
                if FB.is_billing_error(r.status_code, r.text):
                    FB.mark_dead(f"{model} HTTP {r.status_code}: {r.text[:600]}"); return None, f"billing {r.status_code}"
                if r.status_code == 400:
                    last = f"{model} 400: {r.text[:400]}"; print(f"[voice] {h} {last}", flush=True); _bad_models.add(model); break
                if r.status_code == 429 or r.status_code >= 500:
                    raise RuntimeError(f"{model} HTTP {r.status_code}: {r.text[:200]}")
                r.raise_for_status()
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                pcm = MT._trim(MT._decode(base64.b64decode(part["data"]), part.get("mimeType", "")))
                a = np.frombuffer(pcm, np.int16).astype(np.float32); d = len(a) / RATE
                wpm = words / max(d, 1) * 60; ok = wpm_lo <= wpm <= wpm_hi   # catches truncated or runaway takes
                takes += 1
                print(f"[voice] {h} {model} take {takes}: {d:.1f}s {wpm:.0f} wpm {'ok' if ok else 'REJECT'}", flush=True)
                if best is None or abs(wpm - 150) < abs(best[1] - 150): best = (a, wpm)
                if ok: break
                if takes >= MAX_TAKES: break
                if wpm < wpm_lo * 0.5 and takes >= 2:   # far too slow twice: this model is reading the instructions aloud
                    print(f"[voice] {h} {model} reads the prompt aloud, next model", flush=True); _bad_models.add(model); best = None; break
                time.sleep(4)
            except Exception as e:
                errs += 1; last = str(e); print(f"[voice] {h} attempt {attempt+1}: {e}", flush=True)
                if errs >= 5: break
                time.sleep(min(60, 10 * errs))
        if best is not None: return best[0], None
    return None, last
