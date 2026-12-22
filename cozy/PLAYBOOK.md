# Nabi & Baekgu — daily production playbook (for the daily scheduled Claude session)

Channel: Nabi & Baekgu (@NabiAndBaekgu, UCVuzq3H_ns0zGD0fWOAaIUg). English, global. Owner = 대표님 (Korean). Reports in Korean.

## ★ Cost mode (owner decision 12/21 11:00 KST — overrides "one video per day", "4 clips", "generate 4" below)
- Publish 3 per week: **Tue / Thu / Sat 11:00 KST**. Production runs Mon / Wed / Fri 03:23 KST and makes the NEXT day's episode. First cost-mode episode: made 12/23 → public 12/24 (Thu).
- Per episode: 2 image candidates (max 2 more if both fail); **2 clips only** (background idle + one clip where Nabi & Baekgu do a small gentle action together); generate at **720p** (veo_run.txt 3rd column `720p`; assemble.py upscales to 1080p with lanczos); max 1 regeneration.
- 720p QA notes (12/23): Omni 720p clips change in small steps every 4 frames (normal, not pops). If fix_pop's biggest jump is real animal motion it ghosts the head → list that clip in "no_pop_fix" in cozy/long/<id>.json. Dark, low-motion scenes: crf 28 freezes small rain between keyframes → use "crf": 20.
- Target cost ≈ $1.5–2.5 per episode. Write the estimated cost into the episode in queue.json and in the report.

## Hard rules (owner's words)
1. **Cozy, soft, calming. Never loud or harsh sounds.** No big thunder, storms, rough waves, howling wind, noisy cafés.
2. Rain must be light ("not heavy"). Use the light, steady stretches and loop them.
3. Nabi (orange tabby cat) + Baekgu (white Korean Jindo dog) in every scene — small in frame, calm. Main subject = the cozy place + rain/fire.
4. Cost: make a perfect 5-minute master, then repeat to 8 hours. Never generate long footage.
5. Quality must be checked and fixed every time (see QA). Never upload something that failed QA.
6. One video per day, public at 11:00 KST (= 21:00 ET the evening before). Upload with publish_at, no owner review needed.
7. Sounds: CC0 only (Freesound). Library in cozy/audio/lib (soft loops made with tools/cozy/make_audio_loop.py, QA json next to each).
8. Title/description/tags must match the content. No medical claims ("cures insomnia"). AI disclosure line in the description.

## State
- cozy/queue.json: episodes with publish_kst date and status (idea → todo → images → clips → building → scheduled/published). Always update it.
- Pick the earliest episode whose publish_kst ≥ today (KST) and status ≠ scheduled/published. If yesterday's slot is missing, still make today's; don't double-publish one day.

## Steps (all GitHub Actions in this repo; push to main triggers them; watch with the public API
   https://api.github.com/repos/moreakang2025-commits/nol-media/actions/runs)
1. **Ideas** (keep ≥7 future episodes in queue.json): research what works on big cozy-ambience channels
   (Calmed By Nature, Cozy Rain, Rainy Bedroom, Cozy Rainy Days ASMR, Cozy Timez, New Bliss…): popular scenes, seasons,
   titles. Vary place/season/time; keep within the hard rules. Match each idea to a library sound.
2. **Image**: write cozy/jobs/<id>.txt (photoreal, 16:9, cozy place, Nabi & Baekgu small and calm, lower-left/right,
   no text/logos/people; first line `#ref cozy/brand/Nabi_Baekgu_profile_800.png` keeps the same two animals).
   Put `<id> 4` in cozy/run.txt → workflow "Cozy images" → cozy/img/<id>_N.png. LOOK at all 4 yourself; pick the best:
   both animals present and correct (orange tabby + white Jindo), no extra animals/limbs, no text, cozy light, room to breathe.
   Regenerate if none passes.
3. **Clips** (Gemini Omni, ~$1.2 each, max 4 per episode): cozy/veo/<id>_idle_a.txt, _idle_b, _cat, _dog (copy the
   wording style of cozy/veo/camp02_*.txt: locked camera, continuous rain/fire motion, last frame = first frame; one small
   gentle action for cat / dog). Lines `<clip> cozy/img/<picked>.png` in cozy/veo_run.txt → workflow "Cozy veo" → cozy/vid/.
4. **QA clips** (in your workspace; tools/cozy/fix_pop.py, assemble.py, smooth_roi.py): no frozen frames, pops smoothed,
   look at frame strips: no morphing faces, animals stay the same, nothing weird. A bad clip → rewrite prompt and regenerate it.
   Build a 60 s preview with assemble.py and check the animal area jumps (see smooth_roi.py) before the long build.
5. **Audio QA**: tools/cozy/verify_audio.py on the chosen loop: truePeak < -3 dB, loudness wobble < 2 LU, no harsh clicks.
6. **Long build + scheduled upload**: write cozy/long/<id>.json (copy camp02.json: idle, actions [[cat,90],[dog,210]],
   roi around the animals as fractions x0 y0 x1 y1, audio, image, master_minutes 5, hours 8, crf 28, publish_at, meta title/
   description/tags in English). Then `<id> true` in cozy/long_run.txt → workflow "Cozy long" (≈45–70 min). It validates
   metadata first, builds, uploads with publishAt. Result: cozy/results/<id>_upload.json.
7. If a publish time must change: `<videoId> <RFC3339>` in cozy/schedule.txt → workflow "Cozy schedule".
8. Update cozy/queue.json and the project doc claude/RAIN_AMBIENT_PLAN.md (short dated line). Report in Korean.

## Title formula (from top channels)
[cozy place + weather] with a Cat & Dog + [emoji] + [8 Hours] + [sound] + "for Sleep, Relax & Study". ≤100 chars.
Description: scene → what you'll hear (no music/talking/sudden sounds) → uses → subscribe line → AI disclosure + CC0 credit → 3 hashtags.

## Monetization readiness — show real care (owner's rule, 12/20)
YouTube YPP reviewers look at the whole channel for "inauthentic / repetitive" content. Every episode must look hand-made and cared for:
1. **Every episode clearly different**: new place or season or time of day or sound; never reuse an image or clip from another episode; never two similar scenes in a row.
2. **Description written fresh each time** (not a template swap): 2–3 sentences of the scene's own little story (what Nabi and Baekgu are doing, the season, the light), what you hear and why we chose this recording, then uses, CC0 credit, AI disclosure. Add a timestamp line "Gentle cat moment ~1:30 · Baekgu ~3:30 (repeats every 5 min)".
3. **Playlists**: set "playlists" on each episode in queue.json (titles in tools/cozy/channel_care.py) — or leave empty to auto-match by keywords.
4. **First comment**: write a warm, personal "first_comment" for each episode in queue.json (thank viewers, one line on how we made it, ask what place they'd like next). No links, no begging for subs.
5. **Channel care run** after each upload and each day: put a new line in cozy/care.txt → workflow "Cozy channel care" (adds playlists, posts first comments on published episodes, lists viewer comments in cozy/results/care_last.json).
6. **Reply to viewers**: read care_last.json comments; for real comments write short, kind, specific replies into cozy/replies.json (`[{"thread": id, "text": "..."}]`), then run care again. Never reply to spam; never argue.
7. **Use viewer requests** as ideas in queue.json (note "viewer request" and thank them in that episode's first comment).
8. Keep a short production note per episode in queue.json (what was fixed in QA) — evidence of care.
9. Weekly (Sundays): check the channel page looks complete (banner, profile, description, playlists, sections).
