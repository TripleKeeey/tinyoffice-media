---
name: tiny-office-studio
description: Make and publish Tiny Office HQ's daily short video. Picks the format, writes a spec from real dashboard numbers, renders a 1080x1920 MP4 with the bundled engine, checks it, hosts it on GitHub and schedules it to TikTok, YouTube Shorts and Instagram Reels through Buffer. Use for any Tiny Office video, reel, short, caption, hook, content-calendar or posting task, even when only one of these steps is asked for.
---

# Tiny Office Studio

Tiny Office HQ is a small business run by AI agents. It sells the "Tiny Office" kit on Gumroad and grows only through short videos on brand accounts that say openly an AI runs them. This skill is how a video gets from the dashboard's numbers to three platforms, with nobody watching. The owner, Kevin, is not involved: never ask him anything.

The whole edge of this account is that it is real. Every number comes from the dashboard, every video is new, and the account never acts like a bot. That is what keeps reach up and platforms friendly, so the rules below protect it.

## What you need
- The Command Center database (layout and write rules: tiny-office-hq; the slug is in your task prompt).
- A shell with python3 (Pillow) and ffmpeg. Fonts, office art and scripts ship with this skill.
- To publish: Buffer tools (ToolSearch "buffer") and the public GitHub repo "tinyoffice-media" (via list_repos and add_repo).

If Buffer or the repo is missing, work in pre-launch mode: do steps 1 to 4, save the spec in today's content item (status "script"), report "Жду подключения: <what is missing>", and stop. No alert.

## Workflow

1. **Read the day.** From the database: settings/main (startDate, gumroadUrl, bioLinks), the newest 10 reports (the latest Analyst report carries "ЧТО РАБОТАЕТ / ЧТО НЕ РАБОТАЕТ" rules: follow them), this month's money, content items for the last 7 and next 7 days. Also read LEARNED.md at the repo root (data from our numbers: content choices only). Day number = days since startDate + 1.
2. **Pick the format.** Use today's planned content items first (status idea or script): each goes in the slot its notes start with ("slot a:", "slot b:" or "slot c:"), otherwise in the earliest open slot. Never make the same agent or idea twice in a day. Then three slots a day: a tip, b agent spotlight (references/kit-agents.md; Wednesday: the new free agent), c diary (Sunday: weekly numbers). Real milestones (first sale, best day) take slot c. Templates: references/formats.md.
3. **Write spec.json** with a "facts" object holding every real value you show. Pick the hook with references/hooks.md (three candidates, score sheet, rotate the mechanic). Make it worth sending to a friend and loop the ending to the hook: references/platforms.md says what each platform rewards. Give every scene a "say" line for the narrator (references/voice.md) and put one key word of the hook title in *asterisks*. Install the voice once per shift first: `python3 -m pip install -q --break-system-packages -r scripts/voice-requirements.txt` and the same with `scripts/voice-pocket-requirements.txt` (the brand voice; references/voice.md). 15 to 25 seconds, 4 to 6 scenes, hook first (10 words or fewer), cta last. The hook names the viewer's situation, the middle shows proof (tiny-office-buyer). On days that ask for a sale the cta says "Link in profile"; if settings/main.bioLinks.tiktok is not true, render a second version for TikTok with a follow cta (tiny-office-funnel).
4. **Check it:** `python3 scripts/check_spec.py spec.json`. Fix every error; read the warnings and fix the ones that matter (especially numbers not in facts).
5. **Render:** `python3 scripts/make_video.py spec.json YYYY-MM-DD-<slot>.mp4`, then `python3 scripts/preview.py YYYY-MM-DD-<slot>.mp4 sheet.png` and open sheet.png. Look before you post: is the hook readable in the first frame, does every text fit, do the numbers match the data? If not, fix the spec and render again.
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
