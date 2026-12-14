# Real Story, Real Situation — weekly retrospective

## Current rules (from the data; these override GUIDE.md; updated every Monday)
_Last update: 2026-12-14 (retro #1, 10 public videos, 6 with 48 h data). Sample is tiny: everything below is a HINT turned into a cheap rule, not a proven pattern. Re-check next Monday._
- **Length: aim 60–90 s, hard max 100 s.** No video so far held viewers past ~60 s (avg view duration 4–61 s). Videos ≤ 90 s: 17.5 views@48h avg (n=2); > 120 s: 6.5 (n=4). Cut set-up lines, keep only beats that move to the twist. build.py now prints `[lint] length` if > 90 s.
- **Open ON the call.** First sound = ring (or radio), first spoken line within ~1 s, the absurd/danger premise stated by line 2–3. No self-talk, no muttering set-up, max 1 SFX before the first line (rs001 opened with 2 mutter lines → avg view 4 s of 151, 3 %). build.py `[lint] opening` flags it.
- **Do more: funny "absurd 911 call" stories (kids, food, silly emergencies) with "911" in the title.** Titles with "911"/"Called 911": 13.8 views@48h avg (n=4) vs 3.0 without (n=3). Funny lane ≥ tense lane except rs003 pizza (tense but one-line premise).
- **Pause the scary/creepy lane** until a funny/tense video beats 30 views@48h. Only scary video (rs001 closet) = 2 views, 3 % viewed.
- **Tense lane: max 1 per day, only if the premise fits in one line** ("she ordered a pizza from 911"). Long, multi-step rescues (rs007 car 4 views, rs008 plane 2 views@28h, both > 120 s) underperform.
- **Title ≤ 60 chars, formula: `<Who> Called 911 <absurd reason>` or `<Who> Called 911... Then <twist>`.** Thumbnail = the caller's funniest/shocking line in quotes (e.g. "I CAN'T FIGURE OUT MY MATH").
- **2 voices only** (3–4 voice scripts were rs001/rs002; keep the screen to the two people on the call).
- Slot: no difference yet (12:30 ≈ 20:30 on views@48h). Keep GUIDE rule (stronger hook at 20:30) and alternate lanes.
- Two a day: keep. Per-video views did NOT drop vs the old one-a-day Shorts (10.2 vs 3.5 views@48h).
- Pacing (code, 2026-12-14): long pauses inside a line are cut to 0.4 s and the gap between lines is 0.18 s (was 0.32 s); `meta.json` now records `wpm` and `lint`. Target ≥ 110 wpm.

## Retros

### 2026-12-14 — retro #1 (first week: 2026-12-09 … 12-13)
Data: fps-stats run 2026-12-14 07:43 UTC (YouTube Data + Analytics API, scope OK). views@24h/@48h = first daily snapshot ≥ 20 h / ≥ 40 h after publish (hours shown). Avg view % and avg view seconds from Analytics (lifetime; blank = not yet reported).
Note: the fps-stats workflow had been failing since 12-13 (tools/fps/analyze.py crashed on kind "rsrs"; stats were still saved). Fixed today.

| id | slot ET | lane | source | sec | views@24h | views@48h | views now | views/day | likes | com | avg view % | avg view s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rs005_math_911 | Wed 12-09 12:30 | funny (news) | viral 911 clip, national TV | 124 | 5 (29h) | 6 (54h) | 6 | 1.3 | 0 | 0 | 34 % | 42 |
| rs003_pizza | Wed 12-09 20:30 | tense (news) | NBC/CNN | 89 | 12 (21h) | 15 (46h) | 15 | 3.5 | 0 | 0 | **68 %** | 61 |
| rs006_preschool_dad | Thu 12-10 12:30 | funny (news) | viral sheriff post | 72 | 13 (30h) | **20** (53h) | 20 | 5.6 | 0 | 0 | 30 % | 21 |
| rs001_closet | Thu 12-10 20:30 | scary (news) | AP/NBC/BBC | 150 | 1 (22h) | **2** (45h) | 2 | 0.6 | 0 | 0 | **3 %** | 4 |
| rs007_help_me_car | Fri 12-11 12:30 | tense (news) | viral worldwide | 124 | 1 (29h) | 4 (52h) | 4 | 1.5 | 0 | 0 | – | – |
| rs002_mcnuggets | Fri 12-11 20:30 | funny (news) | AP/NBC | 132 | 13 (21h) | 14 (44h) | 14 | 6.2 | 0 | 0 | 26 % | 34 |
| rs008_passenger_lands | Sat 12-12 12:30 | tense (news) | viral ATC audio | 147 | 2 (28h) | – | 3 | 1.9 | 0 | 0 | – | – |
| rs004_boss_9pm | Sat 12-12 20:30 | funny (통신보안) | 3.78M-view Short | 66 | 10 (30h) | – | 10 | 7.9 | 0 | 0 | – | – |
| rs009_taxi_code_call | Sun 12-13 12:30 | tense (통신보안) | 28.5M-view Short | 112 | – (14h: 0) | – | 0 | 0.0 | 0 | 0 | – | – |
| rs010_scammer_called_cop | Sun 12-13 20:30 | funny (통신보안) | 22.2M-view Short | 92 | – (6h: 1) | – | 1 | – | 0 | 0 | – | – |

Scheduled, not yet public (built before this retro, all 105–144 s): rs011 … rs016.

**Groups (views@48h avg; n in brackets — all HINTS, no group has 5 videos with 48 h data):**
- Lane: funny 13.3 (3: rs005, rs006, rs002; rs004 already 10 @30h) · tense 9.5 (2: rs003, rs007) · scary 2 (1).
- Source: news only so far for 48 h data. 통신보안 adaptations: rs004 10 @30h (best views/day 7.9), rs009 0 @14h — too early.
- Slot: 12:30 = 10.0 (3) · 20:30 = 10.3 (3). No difference.
- Length: 45–75 s = 20 (1; rs004 10 @30h) · 75–120 s = 15 (1) · > 120 s = 6.5 (4). Every view-duration figure is ≤ 61 s.
- Title: contains "911" 13.8 (4) vs not 3.0 (3, incl. rs008 @28h). Thumb quoted line 13.3 (3) vs statement 7.0 (3).
- Cast: 2 voices 11.3 (4) vs 3–4 voices 8.0 (2).
- Original reach: viral 911 clips/national TV (rs005 6, rs006 20, rs007 4) — reach of the original did not predict our views; the clarity of the premise did.
- Weekday: too few to read.
- Two-a-day vs old one-a-day "solo" Shorts (sh001–sh010, 18:30 ET, 62–68 s): solo 3.5 views@48h avg (n=10) vs rsrs 10.2 (n=6). Two a day does **not** hurt per-video views (different format, so the format change is likely the cause).
- Channel-level: 90 % of views come from the Shorts feed; channel audience is 65+ (old senior-drama content); US only. 0 likes / 0 comments on every rsrs video → nobody reaches the end.

**Finish quality (first 3 s):** best rs006 frame at 00:03 already shows "911, what's the address of your emergency?" with the kid avatar and waveform — clean. Worst rs001 frame at 00:06 is still the homeowner talking to himself ("There's nobody at home. I live alone."), dispatcher greyed out — the call has not started at 6 s; avg view 4 s. Layout/caption size are fine in both; the problem is script opening and pace (lines ran 57–94 wpm; e.g. rs004 58 words in 66 s).

**What changed and why**
1. Current rules rewritten (above): 60–90 s, open on the call, funny 911 lane up, scary paused, tense only with a one-line premise, title/thumb formula, 2 voices.
2. `tools/rsrs/build.py`: `squeeze()` caps pauses inside a line at 0.4 s; gap between lines 0.32 → 0.18 s; caption cards 2.2 s + 0.22 s/word → 1.6 s + 0.2 s/word; `lint()` warns on self-talk openings, > 1 leading SFX, title > 60 chars, length > 90 s; meta.json gains `wpm` and `lint`. Offline test: `python3 tools/rsrs/build.py rsrs/scripts/rs001_closet.txt /tmp/rs/rs001` → lint flags opening + length; rs006 passes clean (69 s). Why: retention dies in the first seconds and no one stays past ~60 s.
3. `tools/fps/analyze.py`: no longer crashes on kind "rsrs" (fps-stats workflow was failing).
