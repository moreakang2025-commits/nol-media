# Real Story, Real Situation — writing and publishing guide

Channel: Front Porch Stories (@thefrontporchstoriestv), playlist "Real Story, Real Situation".
**Two vertical Shorts per day** (owner 2026-12-08), English only, at 12:30 ET and 20:30 ET.
No fixed lane per slot: both slots get the most hooking stories available, mixed (proven 통신보안 adaptations, viral posts,
real news stories). Put the stronger hook at 20:30 unless rsrs/RETRO.md says otherwise. Avoid the same lane twice in a row.
Keep 3 days (6 slots) scheduled ahead. Build at most 4 videos per run (Gemini quota).
**rsrs/RETRO.md "Current rules" override this guide** — the weekly retrospective updates them from the data.

## Owner rules (2026-12-07)
- Screen shows ONLY the two people of the call, the captions and the waveform. No pictures, cards, badges or screens.
- No on-screen "AI voices" label. (Uploads still set YouTube's altered/synthetic flag; the description says voices are re-enacted.)
- Length up to 3 minutes (aim 60–120 s).
- Stories are REAL: events reported by reputable news (AP, Reuters, NBC, CNN, BBC, local papers) or public 911/police recordings.
  Three lanes, rotate them: **funny** (absurd real 911/customer-service calls), **scary/creepy** (real incidents that give chills),
  **moving/tense** (someone in danger signals for help in code; a dispatcher catches it; rescues).
- Retell in our own words. Never copy another channel's script/narration or use anyone's original audio.
- Private people: change names (or no names). Do not name victims or minors. Public officials named in the reports may be named.
- Every fact on screen and in the description must be in at least one reputable source; keep the source list in SOURCE.
- No gore, no sexual content, no mocking victims. Sensitive topics (abuse, kidnapping) are told with respect; add a hotline line in FACT when it fits (US DV hotline 1-800-799-7233).

## Where ideas come from (owner 2026-12-07)
- Pick stories that ALREADY proved they work with real audiences: high-view YouTube Shorts/videos about real calls and incidents,
  viral posts on Reddit (r/TalesFromTheFrontDesk, r/TalesFromRetail, r/TalesFromTechSupport, r/IDontWorkHereLady, r/LetsNotMeet,
  r/Unexpected, r/MaliciousCompliance, r/911dispatchers, r/AskReddit threads such as "dispatchers, what call stuck with you"),
  Threads and X posts with big likes/reposts, and the news coverage behind them.
- Note the proof in SOURCE (e.g. "YouTube 4.2M views", "Reddit r/... 38k upvotes", "X 120k likes") plus the original link. SOURCE is internal only: never put sources or outlet names in the title, description or captions (owner 2026-12-07).
- Keep what made people react: the exact punchline or turning-point phrase people quote in comments (one short phrase, under ~10 words),
  the same beats and the twist. Write everything else as natural, everyday spoken English, the way people in the comments talk.
  Do not copy a post, caption or script word for word, and never use anyone's original audio or video.
- Labels (owner 2026-12-07): say "True story" (last caption, thumbnail stamp, FACT) only when reputable news reported it.
  For a story that news did not confirm, add NO label at all: leave YEAR empty, end on the story's own last line, and write FACT
  without "true story". Never claim "true story" for something unconfirmed.

## Script format (rsrs/scripts/rsNNN_slug.txt)
```
TITLE: <max ~70 chars, hook formula, Title Case>
MOOD: funny | scary | tense
SOURCE: <what/where/when — outlets>
THUMB: <3–7 words, ALL CAPS or a quoted line>
HOOK: <1–2 sentences for the description>
FACT: True story: <place, date>. <Name changed; voices are re-enacted.> [hotline if relevant]   (no outlet names; drop "True story" if not news-confirmed)
TAGS: <8–12 comma tags, include "real story real situation">
YEAR: <Place, YYYY>   (shown on the thumbnail stamp)
CAST: KEY | On-screen label | avatar | GeminiVoice | near|phone|room | <one-line voice/acting description>
...
[SFX buzz|ring|hangup|cardoor|creak|sliding|restaurant|knock|silence|drone]
KEY (delivery direction): line
CAPTION: <ending text cards, 2–4 of them; the last one "True story. <Place>, <YYYY>.">
```
- The first CAST is the person whose side we hear (top of screen); the other speaker appears at the bottom.
- Characters (owner 2026-12-07: white pen doodles on black, no background, each with clear features): officer, officer_f (cap, star badge, uniform), grandpa (bald, glasses, mustache, cardigan), grandma (bun, glasses, pearls), girl (pigtails, bow), boy (spiky hair), teen (messy hair, hoodie), caller (long hair, phone), woman, man, tasha (curly hair), boss (tie), clerk (visor, name tag), nurse, dispatch_f, dispatch_m (no headsets or phones: the ringing tone already tells it's a call), ken (older man, glasses). Pick the one that matches the real person; add a new one in tools/rsrs/render.py AV (features as flags) when a story needs it.
- Voices (Gemini prebuilt): women Kore, Zephyr, Leda, Sulafat, Aoede, Laomedeia; men Charon, Enceladus, Alnilam, Algenib, Achird, Orus, Puck.
- 15–30 dialogue lines. First line must hook in 3 seconds. Short lines sound natural; use "...", interruptions, deadpan.
- The last line of dialogue is the punch (twist / reveal / relief); then CAPTION cards deliver the real-world outcome.

## Hooks and thumbnail copy (owner 2026-12-07)
Borrow freely the hook / title / thumbnail-copy patterns that work on the reference channels (통신보안, 인생 녹음 중, 받아볼까)
and on viral posts, Americanized: e.g. "한밤중에 직원에게 걸려온 전화" -> "My Boss Called Me At 2 AM", "~하는 이유" -> "Why My Husband ___".
The dialogue itself is always our own: take the situation type and the beat structure, write new lines and a new punchline.
Lane "K-call adaptation" (owner 2026-12-07): about every third video, take a top-viewed short from 통신보안
(youtube.com/@통신보안유튜브/shorts, sort by popular) as the premise: same situation, same relationship, same twist idea and the
title/thumbnail hook Americanized — but American characters and setting and entirely new English lines and a new last line.
These are not news stories: no "True story" label.
UPDATE 2026-12-07: the owner reports permission from 통신보안 ("영어 콘텐츠 제작에 써도됩니다." — use for English content).
So for 통신보안 shorts a close English adaptation is allowed: keep the original conversation line by line, translated into natural
American English (American names, places, money, workplaces), and keep their title/thumbnail hook Americanized.
How to get their lines without downloading anything: open the short in the built-in browser, pause the <video> with JS, step
currentTime every ~1.2 s and zoom-screenshot the caption area (their captions are burned into the video), read the Korean lines.
Note the original URL and view count in SOURCE.

## Title formulas that work (reference channels)
"She Called 911 To ___", "He Thought He Lived Alone", "What The Police Found In ___", "The Dispatcher Realized ___",
"<a shocking quoted line>", "Why ___ Called 911 Three Times".

## Pipeline
- Build + upload: put lines `rsNNN_slug true YYYY-MM-DD 20:30` in rsrs/run.txt and push → workflow rsrs-build
  (tools/rsrs/build.py voices/video/thumbnail/metadata → tools/rsrs/publish.py private upload with publishAt, captions, playlist).
- Results: rsrs/results/<id>.mp4, _thumb.jpg, _meta.json, _upload.json (video_id, status_now.publishAt, playlist); errors in rsrs/results/errors.txt.
- Record every scheduled slot ("YYYY-MM-DD HH:MM") in rsrs/schedule.json and a row in rsrs/LOG.md (id, US date, lane, story, place/year, sources).
- Gemini 429 "exceeded your current quota" = out of quota/credits → tell the owner to check https://ai.studio/projects.
- 2026-12-09: build failures were not billing. (1) ffmpeg fps filter on the stills grew memory with video length until the runner was killed ("shutdown signal") -> two-pass ffmpeg; (2) ffmpeg swallowed the rest of run.txt so only the first line ever ran -> </dev/null; (3) a per-day 429 of one TTS model was treated as billing -> now switches to the next model (2.5-pro-preview-tts) and waits on per-minute 429s.

## Reference channels — top-viewed shorts (owner 2026-12-09: "참고채널의 조회수 높은 영상 차용도 진행하자")
- Use the adaptation lane actively: about one slot per day goes to a top-viewed 통신보안 short (biggest views first, skip ones
  that only work in Korean: dialect jokes, Korean army, Korean politicians). rsrs/ref/통신보안유튜브_top.json = the ranking.
- Workflow rsrs-ref (push rsrs/ref/want.txt): `list @handle N` (top shorts by views via the Data API),
  `comments VIDEO_ID` (description + top comments: viewers quote the exact lines and the punchline), `caps`/`subs` (blocked
  on GitHub runners: the player shows error 153 and caption tracks come back empty — read the burned-in captions in the
  built-in browser when a session is linked to the owner's computer).
- Without the captions, write from the premise + the lines quoted in the top comments (same beats, same twist, same punchline
  idea), Americanized. Note the views and the most-liked comment in SOURCE. No "True story" label.
- Used: PUtOMpkXF0c (rs004), MKS-_3Mwiss (rs009), bWATlUOQoqc (rs010), ZCCPXVGvkCE (rs013), 5evcpGAXYYE (rs015), ePsk16mSkms (rs017), VGHfVhNcZUg (rs019), oHAVuXzt4Co (rs021). Next candidates (comments already in rsrs/ref/):
  VGHfVhNcZUg grandpa scratched a car and called the owner 20.7M,
  loRkpOJDbIA quick-thinking cop 15.1M, uOMb1DJdVC0 legendary scam call 14.9M, QZgcTb9F93U scammer picked the wrong person 12.1M,
  ePsk16mSkms son saves his dad 13.8M, oHAVuXzt4Co firefighter catches it 12.3M, 5evcpGAXYYE husband's one line 24.2M.

## 일단 스피커폰 (@일단스피커폰26tv) — idea source (owner added 2026-12-10; read from the Data API 2026-12-10)
- What it does: 10–60 s call/voice-clip shorts about small everyday moments: ordering food, kids with parents, couples, friends,
  call-center mix-ups. Small channel: 158 subscribers, 103 shorts. One breakout (389k); every other short is at 25k or less,
  so for pure reach 통신보안 (top shorts 15–28M) is much stronger proof. Full ranking: rsrs/ref/일단스피커폰26tv_top.json.
- **Premise only.** No permission reported. Many of its descriptions also credit other creators ("음성 출처: ..."), so the clips are
  often not this channel's own; permission from it alone would not cover them. Write all dialogue fresh; never use its audio.
  Log as lane "일단스피커폰 idea" with the views. No "True story" label.
- Top 10 shorts (views on 2026-12-10). Premises come from titles, descriptions and comments; the videos were not watched:
  1. 389k UZCJ1zvcwOg — customer calls a raw-fish place to change an order, keeps mangling the word for "fin"; the owner cracks up too
  2. 25k DJrER3zN-JY — dad sent for strawberry jam; daughter adds a cake, "because mom is sick"
  3. 21k E5w2wTDOVVQ — boy mishears a song lyric as a person's name (Korean-only pun)
  4. 20k -i8gPcCl6YY — niece is baffled that her aunt calls grandma "mom"
  5. 19k bNsb8bFdz2Q — orders ten gimbap rolls, hesitates at the 30-minute wait, owner adds one more line
  6. 16k FYohe-ceoNc — scared of surgery, tells two friends; they joke about the funeral food
  7. 14k cePh_jYhPkI — husband says he'll do anything; wife makes an offer
  8. 13k CTEiEVBQUIo — son asks dad when he last kissed mom; dad: "I'm saving her" (comment: "saving her for life")
  9. 12k YKxmCrzG62s — Busan friend tries a Seoul accent (Korean-only)
  10. 12k RnFkoKC5F6U — "a rich heir slaps you and pays 30 million won": husband wants to bring his wife along too
- Patterns that look useful (small sample, only #1 is a real hit): an embarrassed, polite caller who keeps getting one word wrong while
  the other side loses it laughing; a title that states the situation and holds back the line ("~하고 들은 사장님의 답" ->
  "She Ordered Ten Pizzas. Then The Owner Said This"); warm humor where nobody is the villain; one joke, under 40 s.
- Best candidates to Americanize: #1 (a word an American would really trip over on a food order), #6 (best friends "comforting"
  someone before surgery), #10 (the slap-for-money math), ZPdbbrMfBwY (grandma mishears the call-center greeting as a fire, 10k).
