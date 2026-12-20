"""Channel care for Nabi & Baekgu (runs in GitHub Actions).
- Shows which OAuth scopes the token has.
- Keeps themed playlists and adds every scheduled/published episode from cozy/queue.json to its playlists
  (episode field "playlists": [..]; default by keywords).
- Lists recent viewer comments so the daily session can reply (needs youtube.force-ssl scope).
Writes cozy/results/care_last.json."""
import json, os, requests
from upload import token

PLAYLISTS = {
    "Rain Sounds with Nabi & Baekgu": "Soft, light rain scenes with our cat Nabi and dog Baekgu. Gentle rain on roofs, porches and forests for sleep, relaxing and study. No music, no talking.",
    "Fireplace & Campfire with Nabi & Baekgu": "Warm crackling fire scenes: campfires and cabin fireplaces with Nabi and Baekgu by the flames. Calm, steady fire sounds for sleep and focus.",
    "Winter & Christmas Cozy Ambience": "Snowy windows, warm fireplaces and Christmas lights with Nabi and Baekgu. Cozy winter evenings for sleep, reading and the holidays.",
    "Korean & Asian Cozy Places": "Quiet traditional homes from Korea and Asia: hanok porches, tatami rooms and thatched roofs, with Nabi and Baekgu listening to the rain.",
}
def guess(e):
    s = (e.get("scene", "") + " " + e.get("audio", "")).lower(); out = []
    if "rain" in s: out.append("Rain Sounds with Nabi & Baekgu")
    if "fire" in s: out.append("Fireplace & Campfire with Nabi & Baekgu")
    if any(k in s for k in ("snow", "christmas", "winter")): out.append("Winter & Christmas Cozy Ambience")
    if any(k in s for k in ("hanok", "ryokan", "choga", "korean", "japanese", "tatami")): out.append("Korean & Asian Cozy Places")
    return out

def main():
    tok = token(); H = {"Authorization": f"Bearer {tok}"}; res = {}
    ti = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": tok}, timeout=30).json()
    res["scopes"] = ti.get("scope", "").split()
    API = "https://www.googleapis.com/youtube/v3/"
    have = {}
    r = requests.get(API + "playlists", params={"part": "snippet", "mine": "true", "maxResults": 50}, headers=H, timeout=30).json()
    for p in r.get("items", []): have[p["snippet"]["title"]] = p["id"]
    for title, desc in PLAYLISTS.items():
        if title not in have:
            c = requests.post(API + "playlists", params={"part": "snippet,status"}, headers=H, timeout=30,
                              json={"snippet": {"title": title, "description": desc, "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}})
            have[title] = c.json().get("id") if c.ok else None
            res.setdefault("created", []).append([title, c.status_code])
    q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../cozy/queue.json"))); added = []
    for e in q["episodes"]:
        vid = e.get("video_id")
        if not vid or e.get("status") not in ("scheduled", "published"): continue
        for title in e.get("playlists") or guess(e):
            pid = have.get(title)
            if not pid: continue
            items = requests.get(API + "playlistItems", params={"part": "contentDetails", "playlistId": pid, "maxResults": 50}, headers=H, timeout=30).json().get("items", [])
            if any(i["contentDetails"]["videoId"] == vid for i in items): continue
            a = requests.post(API + "playlistItems", params={"part": "snippet"}, headers=H, timeout=30,
                              json={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}})
            added.append([e["id"], title, a.status_code])
    res["playlists"] = have; res["added"] = added
    # our own first comment on each episode (text written per episode in queue.json "first_comment")
    posted = []
    for e in q["episodes"]:
        vid, txt = e.get("video_id"), e.get("first_comment")
        if not vid or not txt or e.get("first_comment_id") or e.get("status") != "published": continue
        pc = requests.post(API + "commentThreads", params={"part": "snippet"}, headers=H, timeout=30,
                           json={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": txt}}}})
        posted.append([e["id"], pc.status_code, pc.json().get("id") if pc.ok else pc.text[:200]])
        if pc.ok: e["first_comment_id"] = pc.json().get("id")
    res["first_comments"] = posted
    if posted: json.dump(q, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../cozy/queue.json"), "w"), indent=1, ensure_ascii=False)
    # replies queued by the daily session: cozy/replies.json [{"thread": id, "text": "..."}], each sent once
    rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../cozy/replies.json")
    if os.path.exists(rp):
        sent = []; _rl = json.load(open(rp))
        for r_ in _rl:
            if r_.get("sent"): continue
            a = requests.post(API + "comments", params={"part": "snippet"}, headers=H, timeout=30,
                              json={"snippet": {"parentId": r_["thread"], "textOriginal": r_["text"]}})
            r_["sent"] = a.ok; sent.append([r_["thread"], a.status_code])
        res["replies_sent"] = sent
        json.dump(_rl, open(rp, "w"), indent=1, ensure_ascii=False)
    c = requests.get(API + "commentThreads", params={"part": "snippet", "allThreadsRelatedToChannelId": "UCVuzq3H_ns0zGD0fWOAaIUg", "maxResults": 50, "order": "time"}, headers=H, timeout=30)
    if c.ok:
        res["comments"] = [{"thread": t["id"], "video": t["snippet"].get("videoId"), "text": t["snippet"]["topLevelComment"]["snippet"]["textOriginal"][:300],
                            "replies": t["snippet"]["totalReplyCount"]} for t in c.json().get("items", [])]
    else: res["comments_error"] = f"{c.status_code} {c.text[:200]}"
    print(json.dumps(res, indent=1, ensure_ascii=False)[:3000])
    R=os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../cozy/results"); os.makedirs(R, exist_ok=True); json.dump(res, open(os.path.join(R, "care_last.json"), "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__": main()
