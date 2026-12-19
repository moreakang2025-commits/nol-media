#!/usr/bin/env python3
"""Cozy ambience channel: generate 16:9 scene images with Gemini.

Run by .github/workflows/cozy-images.yml when cozy/run.txt changes.
cozy/run.txt lines: <job_id> <count>   (job prompt lives in cozy/jobs/<job_id>.txt)
Images -> cozy/img/<job_id>_<n>.png (existing files are kept, never overwritten).
"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dami"))
import gen_images as g  # reuse the Gemini call + model fallback

ROOT = Path(__file__).resolve().parents[2]
C = ROOT / "cozy"


def call16x9(prompt, aspect="16:9", ref=None):
    orig = g.json.dumps
    def dumps(obj, *a, **k):  # patch aspect ratio only for this request body
        try:
            obj["generationConfig"]["imageConfig"]["aspectRatio"] = aspect
        except Exception:
            pass
        return orig(obj, *a, **k)
    g.json.dumps = dumps
    try:
        return g.call(prompt, ref)
    finally:
        g.json.dumps = orig


def main():
    (C / "img").mkdir(parents=True, exist_ok=True)
    for line in (C / "run.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        job, count = line.split()[0], int(line.split()[1])
        raw = (C / "jobs" / f"{job}.txt").read_text().strip().splitlines()
        aspect, ref = "16:9", None   # optional header lines: "#aspect 1:1", "#ref cozy/img/x.png"
        while raw and raw[0].startswith("#"):
            k, v = raw.pop(0)[1:].split(None, 1)
            if k == "aspect": aspect = v.strip()
            if k == "ref": ref = (ROOT / v.strip()).read_bytes()
        prompt = "\n".join(raw).strip()
        for n in range(1, count + 1):
            out = C / "img" / f"{job}_{n}.png"
            if out.exists():
                continue
            print(f"{job} #{n}")
            out.write_bytes(call16x9(prompt, aspect, ref))
            time.sleep(2)


if __name__ == "__main__":
    main()
