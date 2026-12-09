"""Real Story, Real Situation — upload one built Short (private, scheduled) and add it to the category playlist.
usage: publish.py out/<id> <US date YYYY-MM-DD> [ET time HH:MM, default 20:30]
Uses tools/fps/upload.py (title/description/tags from meta.json, thumb.jpg, transcript.txt captions,
containsSyntheticMedia=True), then puts the video in the playlist 'Real Story, Real Situation' (created if missing)."""
import time, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import requests
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
sys.path.insert(0, os.path.join(HERE, "..", "mongki"))   # fps/upload.py imports token/captions from mongki/upload.py
_spec = importlib.util.spec_from_file_location("fps_upload", os.path.join(HERE, "..", "fps", "upload.py"))
FU = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FU)
token = FU.token

PLAYLIST = "Real Story, Real Situation"
PL_DESC = "Real calls and real events, retold. Funny, scary and moving true stories in under three minutes."
API = "https://www.googleapis.com/youtube/v3"

def publish_at(date, hhmm="20:30"):
    h, m = map(int, hhmm.split(":"))
    t = dt.datetime(*map(int, date.split("-")), h, m, tzinfo=ZoneInfo("America/New_York"))
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def playlist_id(hdr):
    page = None
    while True:
        p = {"part": "snippet", "mine": "true", "maxResults": 50}
        if page: p["pageToken"] = page
        r = requests.get(f"{API}/playlists", params=p, headers=hdr, timeout=30); r.raise_for_status(); j = r.json()
        for it in j.get("items", []):
            if it["snippet"]["title"] == PLAYLIST: return it["id"]
        page = j.get("nextPageToken")
        if not page: break
    r = requests.post(f"{API}/playlists?part=snippet,status", headers=hdr, timeout=30,
                      json={"snippet": {"title": PLAYLIST, "description": PL_DESC, "defaultLanguage": "en"},
                            "status": {"privacyStatus": "public"}})
    r.raise_for_status(); return r.json()["id"]

def add_to_playlist(vid, tries=4):
    """YouTube sometimes answers 409 ABORTED / 5xx right after an upload: retry."""
    last = ""
    for i in range(tries):
        try:
            hdr = {"Authorization": f"Bearer {token()}"}; pl = playlist_id(hdr)
            r = requests.post(f"{API}/playlistItems?part=snippet", headers=hdr, timeout=30,
                              json={"snippet": {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}})
            if r.ok: return pl
            last = f"failed {r.status_code}: {r.text[:300]}"
            if r.status_code not in (409, 429) and r.status_code < 500: break
        except Exception as e:
            last = f"failed: {e}"
        time.sleep(15 * (i + 1))
    return last

def playlist_only(upload_json):
    """Add an already uploaded video to the playlist (run.txt line '<id> playlist')."""
    res = json.load(open(upload_json))
    if res.get("video_id") and not str(res.get("playlist", "")).startswith("PL"):
        res["playlist"] = add_to_playlist(res["video_id"])
        json.dump(res, open(upload_json, "w"), indent=1)
    print("[playlist]", res.get("video_id"), res.get("playlist"))

def main(outdir, date, hhmm="20:30"):
    at = publish_at(date, hhmm)
    FU.main(outdir, at)
    res = json.load(open(os.path.join(outdir, "upload.json")))
    vid = res.get("video_id")
    if vid: res["playlist"] = add_to_playlist(vid)
    res["us_date"] = date; res["et_time"] = hhmm
    json.dump(res, open(os.path.join(outdir, "upload.json"), "w"), indent=1); print("[publish]", res)

if __name__ == "__main__":
    if sys.argv[1] == "--playlist": playlist_only(sys.argv[2])
    else: main(*sys.argv[1:4])
