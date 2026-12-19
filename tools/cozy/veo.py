#!/usr/bin/env python3
"""Veo image-to-video for the cozy channel (first frame = last frame -> clips join seamlessly).

cozy/veo_run.txt lines: <job_id> <image_path>   (prompt in cozy/veo/<job_id>.txt)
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


def generate(prompt, img_b64):
    avail = list_veo()
    order = [m for m in MODELS if m in avail] + [m for m in avail if m not in MODELS] if avail else MODELS
    last = None
    for model in order:
        for with_last in (True, False):
            inst = {"prompt": prompt, "image": {"bytesBase64Encoded": img_b64, "mimeType": "image/png"}}
            if with_last:
                inst["lastFrame"] = {"bytesBase64Encoded": img_b64, "mimeType": "image/png"}
            body = {"instances": [inst], "parameters": {"aspectRatio": "16:9", "durationSeconds": 8,
                                                         "resolution": "1080p", "negativePrompt": NEG}}
            try:
                op = req(f"{BASE}/models/{model}:predictLongRunning", body)
            except urllib.error.HTTPError as e:
                last = f"{model} lastFrame={with_last}: HTTP {e.code} {e.read().decode(errors='ignore')[:300]}"
                print(last)
                if e.code == 400 and with_last:
                    continue  # retry same model without lastFrame
                break
            name = op["name"]; print(model, "lastFrame", with_last, "op", name)
            for _ in range(90):
                time.sleep(10)
                op = req(f"{BASE}/{name}")
                if op.get("done"):
                    break
            if "error" in op:
                last = f"{model}: {op['error']}"; print(last); break
            samples = op.get("response", {}).get("generateVideoResponse", {}).get("generatedSamples", [])
            if not samples:
                last = f"{model}: no samples {json.dumps(op)[:400]}"; print(last); break
            uri = samples[0]["video"]["uri"]
            r = urllib.request.Request(uri, headers={"x-goog-api-key": KEY})
            with urllib.request.urlopen(r, timeout=300) as f:
                data = f.read()
            print(f"ok {model} lastFrame={with_last} bytes={len(data)}")
            return data, model, with_last
    raise RuntimeError(last)


def main():
    (C / "vid").mkdir(parents=True, exist_ok=True)
    log = []
    for line in (C / "veo_run.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        job, img = line.split()[:2]
        out = C / "vid" / f"{job}.mp4"
        if out.exists():
            continue
        prompt = (C / "veo" / f"{job}.txt").read_text().strip()
        data, model, lf = generate(prompt, crop169(ROOT / img))
        out.write_bytes(data)
        log.append({"job": job, "model": model, "lastFrame": lf})
    if log:
        (C / "vid" / "log.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
