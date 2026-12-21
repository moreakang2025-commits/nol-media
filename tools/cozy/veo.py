#!/usr/bin/env python3
"""Veo image-to-video for the cozy channel (first frame = last frame -> clips join seamlessly).

cozy/veo_run.txt lines: <job_id> <image_path> [720p|1080p]   (prompt in cozy/veo/<job_id>.txt)
Output: cozy/vid/<job_id>.mp4 (skips existing). Env: GEMINI_API_KEY, VEO_MODELS (optional).
"""
import base64, io, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
C = ROOT / "cozy"
KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELS = [m for m in os.environ.get("VEO_MODELS", "").split(",") if m] or [
    "veo-3.1-fast-generate-preview", "veo-3.1-fast-generate-001",
    "veo-3.1-generate-preview", "veo-3.0-fast-generate-001"]
NEG = "camera movement, zoom, pan, new animals, people, text, watermark, morphing, distortion, extra limbs"


def req(url, body=None):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                               headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(r, timeout=300) as f:
        return json.load(f)


def crop169(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    tw = min(w, round(h * 16 / 9)); th = round(tw * 9 / 16)
    im = im.crop(((w - tw) // 2, (h - th) // 2, (w - tw) // 2 + tw, (h - th) // 2 + th))
    b = io.BytesIO(); im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def list_veo():
    names, plr, token = [], [], ""
    try:
        while True:
            d = req(f"{BASE}/models?pageSize=1000" + (f"&pageToken={token}" if token else ""))
            for m in d.get("models", []):
                n = m["name"].split("/")[-1]; names.append(n)
                if "predictLongRunning" in m.get("supportedGenerationMethods", []):
                    plr.append(n)
            token = d.get("nextPageToken", "")
            if not token:
                break
    except Exception as e:
        print("list models failed:", e)
    print("ALL MODELS:", names)
    print("LONG-RUNNING (video) MODELS:", plr)
    return plr


OMNI = [m for m in os.environ.get("OMNI_MODELS", "").split(",") if m] or [
    "gemini-omni-1.2-flash", "gemini-omni-1.1-flash"]


def find_video(obj):
    """Walk the interaction response and return (bytes|None, uri|None)."""
    if isinstance(obj, dict):
        if obj.get("type") == "video" or str(obj.get("mime_type", obj.get("mimeType", ""))).startswith("video"):
            if obj.get("data"):
                return base64.b64decode(obj["data"]), None
            if obj.get("uri"):
                return None, obj["uri"]
        for v in obj.values():
            r = find_video(v)
            if r != (None, None):
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_video(v)
            if r != (None, None):
                return r
    return None, None


def generate(prompt, img_b64, res="1080p"):
    last = None
    for model in OMNI:
        for with_last in (True, False):
            inp = [{"type": "image", "data": img_b64, "mime_type": "image/png"}]
            if with_last:
                inp.append({"type": "image", "data": img_b64, "mime_type": "image/png"})
                text = ("Use the first image as the FIRST frame and the second image as the LAST frame. "
                        "10-second video. " + prompt)
            else:
                text = "Animate this image. 10-second video. " + prompt
            inp.append({"type": "text", "text": text})
            body = {"model": model, "input": inp, "store": False, "background": False, "stream": False,
                    "response_format": {"type": "video", "aspect_ratio": "16:9", "resolution": res}}
            try:
                r = urllib.request.Request(f"{BASE}/interactions", data=json.dumps(body).encode(),
                                           headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
                with urllib.request.urlopen(r, timeout=900) as f:
                    resp = json.load(f)
            except urllib.error.HTTPError as e:
                last = f"{model} two-frame={with_last}: HTTP {e.code} {e.read().decode(errors='ignore')[:500]}"
                print(last)
                continue
            data, uri = find_video(resp)
            if uri and not data:
                rq = urllib.request.Request(uri, headers={"x-goog-api-key": KEY})
                with urllib.request.urlopen(rq, timeout=300) as f:
                    data = f.read()
            if not data:
                last = f"{model}: no video in response {json.dumps(resp)[:600]}"; print(last); continue
            print(f"ok {model} two-frame={with_last} bytes={len(data)} usage={json.dumps(resp.get('usage', {}))[:300]}")
            return data, model, with_last
    raise RuntimeError(last)


def main():
    (C / "vid").mkdir(parents=True, exist_ok=True)
    log = []
    for line in (C / "veo_run.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(); job, img = parts[:2]
        res = parts[2] if len(parts) > 2 else "1080p"   # optional 3rd column: 720p (cost mode)
        out = C / "vid" / f"{job}.mp4"
        if out.exists():
            continue
        prompt = (C / "veo" / f"{job}.txt").read_text().strip()
        data, model, lf = generate(prompt, crop169(ROOT / img), res)
        out.write_bytes(data)
        log.append({"job": job, "model": model, "lastFrame": lf, "resolution": res})
    if log:
        (C / "vid" / "log.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
