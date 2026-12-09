"""Reference channels for Real Story, Real Situation (owner 2026-12-09: borrow their top-viewed shorts).

  python3 tools/rsrs/ref.py list @handle [N]   -> rsrs/ref/<handle>_top.json : the channel's shorts sorted by views (YouTube Data API)
  python3 tools/rsrs/ref.py caps VIDEO_ID       -> rsrs/ref/<id>/sheet_NN.jpg : the short is watched in headless Chromium,
                                                   paused, stepped every 1.2 s and screenshotted so we can read its
                                                   burned-in captions (nothing is downloaded), 6 frames per sheet.
Reads rsrs/ref/want.txt (one command per line, without "python3 ...ref.py") when run with no arguments.
"""
import json, os, re, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(ROOT, "rsrs", "ref"); G = "https://www.googleapis.com/youtube/v3"
sys.path.insert(0, os.path.join(HERE, "..", "mongki"))


def _hdr():
    from upload import token
    return {"Authorization": f"Bearer {token()}"}


def _secs(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def list_top(handle, n=40):
    hdr = _hdr(); handle = handle if handle.startswith("@") else "@" + handle
    ch = requests.get(f"{G}/channels", params={"part": "contentDetails,statistics,snippet", "forHandle": handle}, headers=hdr, timeout=30).json()
    if not ch.get("items"): print(ch); raise SystemExit(f"channel not found: {handle}")
    c = ch["items"][0]; up = c["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    for _ in range(40):   # up to 2000 uploads
        p = {"part": "contentDetails", "playlistId": up, "maxResults": 50}
        if tok: p["pageToken"] = tok
        r = requests.get(f"{G}/playlistItems", params=p, headers=hdr, timeout=30).json()
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]; tok = r.get("nextPageToken")
        if not tok: break
    rows = []
    for k in range(0, len(ids), 50):
        r = requests.get(f"{G}/videos", params={"part": "snippet,statistics,contentDetails", "id": ",".join(ids[k:k + 50])}, headers=hdr, timeout=30).json()
        for v in r.get("items", []):
            s = _secs(v["contentDetails"]["duration"])
            if s <= 180:
                rows.append({"id": v["id"], "title": v["snippet"]["title"], "views": int(v["statistics"].get("viewCount", 0)),
                             "likes": int(v["statistics"].get("likeCount", 0)), "comments": int(v["statistics"].get("commentCount", 0)),
                             "seconds": s, "published": v["snippet"]["publishedAt"][:10],
                             "url": f"https://www.youtube.com/shorts/{v['id']}"})
    rows.sort(key=lambda x: -x["views"])
    os.makedirs(OUT, exist_ok=True)
    res = {"handle": handle, "channel": c["snippet"]["title"], "subscribers": c["statistics"].get("subscriberCount"),
           "uploads": len(ids), "shorts": len(rows), "checked": time.strftime("%Y-%m-%d"), "top": rows[:int(n)]}
    path = os.path.join(OUT, re.sub(r"\W", "_", handle.lstrip("@")) + "_top.json")
    json.dump(res, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"[ref] {handle}: {len(rows)} shorts -> {path}")
    for x in rows[:15]: print(f"  {x['views']:>10,}  {x['seconds']:>3}s  {x['id']}  {x['title']}")


def caps(vid, step=1.2):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    d = os.path.join(OUT, vid); os.makedirs(d, exist_ok=True)
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        pg = b.new_page(viewport={"width": 540, "height": 960}, locale="ko-KR")
        ok = False
        for url in (f"https://www.youtube.com/shorts/{vid}", f"https://www.youtube.com/embed/{vid}?autoplay=1&mute=1&controls=0"):
            try:
                pg.goto(url, wait_until="domcontentloaded", timeout=60000)
                for sel in ('button:has-text("Accept all")', 'button:has-text("모두 수락")', 'button:has-text("Reject all")'):
                    if pg.locator(sel).count(): pg.locator(sel).first.click(); break
                pg.wait_for_function("() => { const v = document.querySelector('video'); return v && v.readyState >= 2 && v.duration > 0 }", timeout=45000)
                ok = True; break
            except Exception as e:
                print(f"[ref] {vid} {url}: {e}"); pg.screenshot(path=os.path.join(d, "debug_" + str(len(os.listdir(d))) + ".jpg"))
        if not ok: b.close(); raise SystemExit(f"[ref] {vid}: the player did not load")
        dur = pg.evaluate("() => { const v = document.querySelector('video'); v.muted = true; v.pause(); return v.duration }")
        print(f"[ref] {vid}: {dur:.1f}s")
        pg.add_style_tag(content=".ytp-chrome-top,.ytp-chrome-bottom,.ytp-gradient-top,.ytp-gradient-bottom,.ytp-pause-overlay,"
                                 "#overlay,.ytp-overlay,ytd-reel-player-overlay-renderer,.ytp-large-play-button{display:none!important}")
        t = 0.3
        while t < dur:
            pg.evaluate("""(t) => new Promise(r => { const v = document.querySelector('video'); v.pause();
                           v.addEventListener('seeked', () => setTimeout(r, 150), {once: true}); v.currentTime = t; })""", t)
            f = os.path.join(d, f"f{len(shots):03d}.png")
            pg.locator("video").first.screenshot(path=f); shots.append((t, f)); t += step
        b.close()
    # contact sheets: 6 frames (3 x 2), each 360 px wide, time stamp on top
    from PIL import ImageDraw
    k = 0
    for i in range(0, len(shots), 6):
        tiles = [Image.open(f).convert("RGB") for _, f in shots[i:i + 6]]
        tiles = [im.resize((360, int(im.height * 360 / im.width))) for im in tiles]
        h = max(im.height for im in tiles); sheet = Image.new("RGB", (1080, 2 * h + 60), (40, 40, 40)); dr = ImageDraw.Draw(sheet)
        for j, im in enumerate(tiles):
            x, y = (j % 3) * 360, (j // 3) * (h + 30) + 30
            sheet.paste(im, (x, y)); dr.text((x + 6, y - 24), f"{shots[i + j][0]:.1f}s", fill=(255, 255, 0))
        sheet.save(os.path.join(d, f"sheet_{k:02d}.jpg"), quality=80); k += 1
    for _, f in shots: os.remove(f)
    print(f"[ref] {vid}: {len(shots)} frames -> {k} sheets in {d}")


def subs(vid):
    """The short's caption tracks (auto-generated or uploaded) as text, from the public watch page. Saves rsrs/ref/<id>/subs.txt."""
    d = os.path.join(OUT, vid); os.makedirs(d, exist_ok=True)
    s = requests.Session(); s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
                                              "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8"})
    s.cookies.set("CONSENT", "YES+1", domain=".youtube.com")
    html = s.get(f"https://www.youtube.com/watch?v={vid}", timeout=30).text
    i = html.find('"captionTracks":'); m = None
    if i >= 0: m = [json.JSONDecoder().raw_decode(html[i + len('"captionTracks":'):])[0]]
    out = []
    if not m:
        out.append("NO captionTracks on the watch page")
        st = re.search(r'"playabilityStatus":\{"status":"(\w+)"', html); out.append(f"playability: {st.group(1) if st else '?'}")
    else:
        tracks = m[0]
        for t in tracks:
            name = t.get("name", {}).get("simpleText") or "".join(r.get("text", "") for r in t.get("name", {}).get("runs", []))
            url = t["baseUrl"]
            out.append(f"## {t.get('languageCode')} {t.get('kind', '')} {name}")
            for fmt in ("json3", "srv1"):
                r = s.get(url + f"&fmt={fmt}", timeout=30)
                if r.ok and r.text.strip():
                    if fmt == "json3":
                        for ev in r.json().get("events", []):
                            line = "".join(x.get("utf8", "") for x in ev.get("segs", []) or []).strip()
                            if line: out.append(f"{ev.get('tStartMs', 0) / 1000:6.1f}  {line}")
                    else: out.append(re.sub(r"<[^>]+>", "\n", r.text))
                    break
                out.append(f"  {fmt}: HTTP {r.status_code} {len(r.text)} bytes")
    open(os.path.join(d, "subs.txt"), "w").write("\n".join(out) + "\n"); print(f"[ref] {vid} subs:", out[:3])


def comments(vid, n=40):
    """Description + top comments (by relevance) via the Data API: viewers quote the lines and the punchline.
    Saves rsrs/ref/<id>/comments.txt."""
    hdr = _hdr(); d = os.path.join(OUT, vid); os.makedirs(d, exist_ok=True)
    v = requests.get(f"{G}/videos", params={"part": "snippet,statistics", "id": vid}, headers=hdr, timeout=30).json()["items"][0]
    out = [f"TITLE: {v['snippet']['title']}", f"VIEWS: {v['statistics'].get('viewCount')}", "DESCRIPTION:", v["snippet"].get("description", ""), "", "TOP COMMENTS:"]
    r = requests.get(f"{G}/commentThreads", params={"part": "snippet", "videoId": vid, "order": "relevance", "maxResults": int(n), "textFormat": "plainText"},
                     headers=hdr, timeout=30).json()
    for it in r.get("items", []):
        c = it["snippet"]["topLevelComment"]["snippet"]
        out.append(f"[{c.get('likeCount', 0)}] " + c["textDisplay"].replace("\n", " / ")[:400])
    if "error" in r: out.append(str(r["error"])[:300])
    open(os.path.join(d, "comments.txt"), "w").write("\n".join(out) + "\n"); print(f"[ref] {vid}: {len(out) - 6} comments")


def run(cmd):
    a = cmd.split()
    if not a or a[0].startswith("#"): return
    if a[0] == "list": list_top(a[1], *(a[2:3]))
    elif a[0] == "caps": caps(a[1])
    elif a[0] == "subs": subs(a[1])
    elif a[0] == "comments": comments(a[1], *(a[2:3]))
    else: print("[ref] unknown:", cmd)


if __name__ == "__main__":
    if len(sys.argv) > 1: run(" ".join(sys.argv[1:]))
    else:
        for line in open(os.path.join(OUT, "want.txt")):
            try: run(line.strip())
            except SystemExit as e: print(e)
            except Exception as e: print(f"[ref] {line.strip()}: {e}")
