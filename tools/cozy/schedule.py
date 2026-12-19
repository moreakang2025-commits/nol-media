#!/usr/bin/env python3
"""Set (or clear) the scheduled public time of an uploaded video.
cozy/schedule.txt lines: <videoId> <RFC3339 UTC publishAt | public | private>
env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN"""
import json, os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from upload import token
tok = token(); hdr = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
out = []
for line in open("cozy/schedule.txt"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    vid, when = line.split()[:2]
    g = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status,processingDetails", "id": vid},
                     headers=hdr, timeout=30).json()
    items = g.get("items", [])
    print("lookup:", json.dumps(items[0] if items else g)[:600])
    cur = items[0]["status"] if items else {}
    st = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
          "containsSyntheticMedia": cur.get("containsSyntheticMedia", True), "embeddable": True}
    if when == "public": st["privacyStatus"] = "public"
    elif when != "private": st["publishAt"] = when
    r = requests.put("https://www.googleapis.com/youtube/v3/videos?part=status", headers=hdr,
                     data=json.dumps({"id": vid, "status": st}), timeout=30)
    res = {"video": vid, "request": when, "ok": r.ok,
           "status": r.json().get("status") if r.ok else r.text[:400]}
    print(res); out.append(res)
os.makedirs("cozy/results", exist_ok=True)
json.dump(out, open("cozy/results/schedule_last.json", "w"), indent=1)
