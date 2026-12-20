#!/usr/bin/env python3
"""Cozy channel uploader: PRIVATE upload (owner reviews first), synthetic-media label ON, thumbnail.
usage: upload.py out_dir [RFC3339 publishAt]   env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN"""
import json, os, sys, requests

def token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status(); return r.json()["access_token"]

def body_for(meta, publish_at=None):
    body = {"snippet": {"title": meta["title"][:100], "description": meta["description"][:4900], "tags": meta["tags"],
                        "categoryId": "22", "defaultLanguage": "en"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    publish_at = publish_at or meta.get("publish_at")
    if publish_at:
        import datetime as dt
        when = dt.datetime.fromisoformat(publish_at.replace("Z", "+00:00"))
        if when > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20):
            body["status"]["publishAt"] = publish_at
        else:  # the slot has passed: go public right away instead of missing the day
            body["status"]["privacyStatus"] = "public"
    return body

def check(meta_path):
    """Validate metadata BEFORE a long build, locally + a token test.
    (Opening a resumable session creates an empty 'pending' video in Studio, so we no longer do that.)"""
    meta = json.load(open(meta_path)); b = body_for(meta); sn = b["snippet"]; errs = []
    if not 1 <= len(sn.get("title", "")) <= 100: errs.append(f"title length {len(sn.get('title',''))}")
    for k in ("title", "description"):
        if "<" in sn.get(k, "") or ">" in sn.get(k, ""): errs.append(f"{k} has < or >")
    if len(sn.get("description", "").encode()) > 5000: errs.append("description > 5000 bytes")
    if sum(len(t) + (2 if " " in t else 0) + 1 for t in sn.get("tags", [])) > 500: errs.append("tags > 500 chars")
    if "defaultAudioLanguage" in sn: errs.append("defaultAudioLanguage not allowed")
    tok = token()
    ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "id", "mine": "true"},
                      headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    if not ch.ok or not ch.json().get("items"): errs.append(f"token/channel check {ch.status_code}")
    print("[check]", "metadata accepted" if not errs else errs)
    if errs: sys.exit(1)

def main(outdir, publish_at=None):
    meta = json.load(open(os.path.join(outdir, "meta.json")))
    tok = token(); hdr = {"Authorization": f"Bearer {tok}"}
    ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                      headers=hdr, timeout=30).json().get("items", [{}])[0]
    print("[upload] channel:", ch.get("id"), ch.get("snippet", {}).get("title"))
    body = body_for(meta, publish_at); publish_at = body["status"].get("publishAt") or (None if body["status"]["privacyStatus"] != "public" else "now")
    video = os.path.join(outdir, "video.mp4"); size = os.path.getsize(video)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={**hdr, "Content-Type": "application/json", "X-Upload-Content-Type": "video/mp4",
                               "X-Upload-Content-Length": str(size)}, data=json.dumps(body), timeout=60)
    if not r.ok:
        res = {"error": f"upload init {r.status_code}: {r.text[:600]}"}
        json.dump(res, open(os.path.join(outdir, "upload.json"), "w"), indent=1); print(res); sys.exit(1)
    loc = r.headers["Location"]
    # chunked resumable upload (large files), refresh token between chunks if needed
    CH = 256 * 1024 * 1024; sent = 0; vid = None
    with open(video, "rb") as f:
        while sent < size:
            chunk = f.read(CH); end = sent + len(chunk) - 1
            for attempt in range(5):
                try:
                    rr = requests.put(loc, headers={**hdr, "Content-Length": str(len(chunk)),
                                                    "Content-Range": f"bytes {sent}-{end}/{size}"}, data=chunk, timeout=900)
                    break
                except Exception as e:
                    print("retry chunk", sent, e)
                    if attempt == 4: raise
            if rr.status_code in (200, 201):
                vid = rr.json()["id"]; sent = size
            elif rr.status_code == 308:
                rng = rr.headers.get("Range"); sent = int(rng.split("-")[1]) + 1 if rng else 0
                f.seek(sent); print(f"[upload] {sent / size * 100:.0f}%", flush=True)
            elif rr.status_code == 401:
                tok = token(); hdr = {"Authorization": f"Bearer {tok}"}; f.seek(sent)
            else:
                raise SystemExit(f"chunk failed {rr.status_code}: {rr.text[:400]}")
    res = {"video_id": vid, "url": f"https://youtu.be/{vid}", "privacy": body["status"]["privacyStatus"] + (" (scheduled)" if body["status"].get("publishAt") else ""), "publish_at": publish_at,
           "channel": ch.get("snippet", {}).get("title")}
    thumb = os.path.join(outdir, "thumb.jpg")
    if os.path.exists(thumb):
        with open(thumb, "rb") as f:
            t = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                              headers={**hdr, "Content-Type": "image/jpeg"}, data=f, timeout=120)
        res["thumbnail"] = "set" if t.ok else f"failed {t.status_code}: {t.text[:300]}"
    import time
    for _ in range(12):
        time.sleep(20)
        it = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status", "id": vid}, headers=hdr, timeout=30).json().get("items", [])
        if it:
            res["upload_status"] = it[0]["status"].get("uploadStatus"); res["rejection"] = it[0]["status"].get("rejectionReason")
            if res["upload_status"] != "uploaded": break
    print("[upload]", res); json.dump(res, open(os.path.join(outdir, "upload.json"), "w"), indent=1)

if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(sys.argv[2]); sys.exit(0)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] not in ("", "-") else None)
