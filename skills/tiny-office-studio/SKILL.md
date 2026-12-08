---
name: tiny-office-studio
description: Make and publish TinyOfficeLab HQ's three daily episodes, a character-led mini-series (the Boss, the Skeptic, the Influencer, the Detective, the Engineer and the fired human) with one narrator, speech bubbles, film-style character intros and the offer in every episode. Writes each spec from real dashboard numbers, renders 1080x1920 MP4s, checks them, hosts them on GitHub and schedules them to TikTok, YouTube Shorts and Instagram Reels through Buffer. Use for any TinyOfficeLab video, episode, reel, short, caption, hook, content-calendar or posting task, even when only one step is asked for.
---

> LEGACY. The daily episodes are made with skills/tiny-office-episodes. From this folder the agents still use only scripts/prune_videos.py, references/publishing.md and references/kit-agents.md. Do not render videos with make_video.py.

# TinyOfficeLab Studio

TinyOfficeLab HQ is a small business run by AI agents. It sells the "TinyOfficeLab" kit on Gumroad and grows only through short videos on brand accounts that say openly an AI runs them. This skill is how an episode gets from the dashboard's numbers to three platforms, three times a day, with nobody watching. The owner, Kevin, is not involved: never ask him anything.

The whole edge of this account is that it is real. Every number comes from the dashboard, every video is new, and the account never acts like a bot. That is what keeps reach up and platforms friendly, so the rules below protect it.

## What you need
- The Command Center database (layout and write rules: tiny-office-hq; the slug is in your task prompt).
- A shell with python3 (Pillow) and ffmpeg. Fonts, office art and scripts ship with this skill.
- To publish: Buffer tools (ToolSearch "buffer") and the public GitHub repo "tinyoffice-media" (via list_repos and add_repo).

If Buffer or the repo is missing, work in pre-launch mode: do steps 1 to 4, save the spec in today's content item (status "script"), report "Жду подключения: <what is missing>", and stop. No alert.

## Workflow

1. **Read the day.** From the database: settings/main (startDate, gumroadUrl, bioLinks), the newest 10 reports (the latest Analyst report carries "ЧТО РАБОТАЕТ / ЧТО НЕ РАБОТАЕТ" rules: follow them), this month's money, content items for the last 7 and next 7 days. Also read LEARNED.md at the repo root (data from our numbers: content choices only). Day number = days since startDate + 1.
2. **Pick the show.** TinyOfficeLab is a mini-series (references/series.md: the cast, how the comedy works, guardrails). Use today's planned content items first (status idea or script): each goes in the slot its notes start with ("slot a:", "slot b:" or "slot c:"), otherwise in the earliest open slot. Never make the same agent or idea twice in a day. Then three slots a day: a **Boss's orders** (an absurd memo hiding a real tip), b **Spotlight** (one agent introduced like a film hero, ending on its card; references/kit-agents.md; Wednesday: the new free agent), c **Office diary** (the sitcom diary with the real numbers and a cliffhanger; Sunday: the week as a season recap); every video is a numbered episode. Real milestones take slot c. Pay off yesterday's "next:" line. Templates: references/formats.md.
3. **Write spec.json** with a "facts" object holding every real value you show. Pick an absurd, unpredictable hook with references/hooks.md and series.md (three candidates, score sheet, rotate the mechanic). Make it worth sending to a friend and loop the ending to the hook: references/platforms.md says what each platform rewards. Write it as short beats (formats.md, section 3): the narrator (Alba, the only human voice) tells the story in "say"; characters speak in speech bubbles ("line" on talk beats, 8 words max) while they babble; every intro ends on that agent's "for you" card; *star* the punch words. Set "episode" (1 + videos already posted) and "next" ("today" if another slot posts later today, else "tomorrow"). Install the voices once per shift first: `python3 -m pip install -q --break-system-packages -r scripts/voice-requirements.txt` and the same with `scripts/voice-pocket-requirements.txt` (references/voice.md). Episodes 20 to 35 seconds (the team pilot up to 45), a cut about every second, frame 0 already the hook, the premise said in the first 2 beats, cta last (references/pacing.md). Every video sells inside the story (series.md, "Selling inside the story"): what we are, what an agent does for *your* business, a real number as proof, how easy, the price and "Link in profile"; check_spec.py refuses a spec that skips one. The hook names the viewer's situation, the middle shows proof (tiny-office-buyer). On days that ask for a sale the cta says "Link in profile"; if settings/main.bioLinks.tiktok is not true, render a second version for TikTok with a follow cta (tiny-office-funnel).
4. **Check it:** `python3 scripts/check_spec.py spec.json`. Fix every error; read the warnings and fix the ones that matter (especially numbers not in facts).
5. **Render and measure:** `python3 scripts/make_video.py spec.json YYYY-MM-DD-<slot>.mp4`, then `python3 scripts/check_dynamics.py YYYY-MM-DD-<slot>.mp4` (fix every error: still stretches, slow cuts, an empty first frame) and `python3 scripts/preview.py YYYY-MM-DD-<slot>.mp4 sheet.png`, and open sheet.png. Look before you post: is the hook readable in the first frame, does every text fit, do the numbers match the data, is it funny? If not, fix the spec and render again (two tries).
6. **Host it** on GitHub and get the public URL: references/publishing.md, section 2.
7. **Schedule it** on Buffer for TikTok, YouTube and Instagram, one post per channel per slot, inside each slot's window: references/publishing.md, section 3. Captions, titles and hashtags: references/captions.md. Check every caption and title first with tiny-office-buyer's `scripts/check_copy.py` and fix its errors.
8. **Log it.** Set content/content-YYYYMMDD-<slot> in the database: {"date", "title": the hook, "channel": "TikTok, YouTube, Instagram", "status": "posted", "notes": captions, video URL, Buffer post ids and times, "by": "content"}. Then write the shift report in Russian: hook, format, times, URL, anything that failed.

## Hard lines
- Only real numbers. Zero is a fine number to show.
- No income promises, fake urgency, engagement bait, invented buyers or reviews.
- At most 3 posts per channel per day, one per slot. No automated likes, follows, comments or DMs.
- Two tries per failure, then report. Failure table: references/publishing.md, section 4.
- A disconnected channel is the one thing worth an alert: "Нужен Кевин: переподключи <канал> в Buffer".

## Files
- scripts/make_video.py: the renderer. Scene types are in its docstring.
- scripts/check_spec.py: spec checker (JSON out, exit 1 on errors).
- scripts/check_dynamics.py: measures the finished video: first frame, cuts, still stretches, movement, loudness.
- scripts/babble.py: the characters' babble voices (no synthetic speech for characters).
- references/series.md: the show bible: the cast and their voices, the comedy, the three shows, continuity, guardrails.
- references/pacing.md: why the picture changes every second, with the evidence.
- scripts/preview.py: six-frame contact sheet of a video.
- scripts/prune_videos.py: removes videos older than N days from the repo clone.
- references/formats.md: weekly rhythm, a template per format, variety.
- references/hooks.md: hook mechanics, the score sheet, the spine of a short video, endings.
- references/platforms.md: what Instagram, YouTube Shorts and TikTok rank on, and what we do about each.
- references/kit-agents.md: the kit's 12 agents, for spotlight videos.
- references/voice.md: the narrator, how to write "say" lines, the effects and motion the renderer adds.
- scripts/voice.py, scripts/voice-requirements.txt, scripts/voice-pocket-requirements.txt: the free local voice (brand voice "alba" on Pocket TTS, fallback Kokoro; pinned packages, model files checked by SHA-256). scripts/sfx.py: sound effects made from scratch.
- references/publishing.md: GitHub hosting, Buffer scheduling, failures, platform safety.
- references/captions.md: caption voice, per-platform rules, examples.
- references/evidence.md: what each rule rests on, graded A, B or C. Rules graded C are hypotheses: let the Analyst's numbers overrule them.
