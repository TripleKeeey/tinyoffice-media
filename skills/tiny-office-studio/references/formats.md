# Video formats and spec templates

## Contents
1. Weekly rhythm
2. What makes the first 2 seconds work
3. Format templates (diary, tip, agent spotlight, weekly numbers, milestone)
4. Variety

## 1. Three slots a day (Los Angeles time)

| Slot | Window | Format | Goal |
|---|---|---|---|
| a | 07:00-08:30 | tip | reach and saves; teaches the platform who we're for |
| b | 12:00-13:30 | agent spotlight (Wednesday: the Builder's new free agent) | desire, saves, shares |
| c | 17:00-19:00 | diary "DAY N" (Sunday: weekly numbers) | story, followers, trust, sales |

The windows follow the US: slot a lands mid-morning in New York, slot c in the evening. Each channel gets one post per slot, so at most 3 a day. A milestone (first sale, best day, first $100 day, a real failure) takes slot c that day: real news beats the calendar. Content items already planned for today in the dashboard (status idea or script) are made first, in the earliest open slot. The three slots use three different hook mechanics.

## 2. What makes the first 2 seconds work

- Put the point in the first frame: the number, the result or the conflict. No greetings, no logo intro.
- Three layers at once: the picture, the big title, the kicker pill. The video must make sense with the sound off (most people watch muted in public), and it keeps its music, because on TikTok sound matters too. Sources: evidence.md.
- Open a question the video answers: "Day 4. Still $0. Here's why." works; "Welcome back to my channel" does not.
- Concrete beats clever: "$57 in 5 days" beats "big news".
- Keep the hook title to 10 words or fewer. It sits on screen for about 2.5 seconds.
- Pick it with hooks.md: three candidates, three mechanics, the score sheet, then the best.
- Promise only what the video delivers. A hook that overpromises wins one second and loses the rest of the video and the viewer's trust.
- Zero is a number. "Day 3: still zero sales" is honest and often performs well.

## 3. Templates

Every spec carries "facts": the real values you used, taken from the dashboard. check_spec.py compares the numbers on screen with them, so nothing invented slips through.

### diary (slot c, Monday to Saturday)
What the agents really did since yesterday, revenue so far, one honest lesson.
```json
{"seed": 4, "facts": {"day": 4, "revenue": 57, "sales": 2, "experiment_days": 30},
 "scenes": [
  {"type": "hook", "kicker": "DAY 4", "title": "My AI agents made $57. I did nothing.", "chip": "2 sales", "dur": 3},
  {"type": "office", "caption": "Night shift: 5 agents, 0 humans", "image": "office_night", "dur": 3.5},
  {"type": "list", "title": "Since yesterday", "items": [["Analyst", "Logged 2 sales from Gumroad"], ["Research", "Found 3 rival kits, all pricier"], ["Content", "Made this video"]], "dur": 5.5},
  {"type": "stat", "label": "Revenue so far", "value": 57, "prefix": "$", "note": "Day 4 of 30", "dur": 3},
  {"type": "cta", "title": "Want an AI office like this?", "sub": "Link in profile", "dur": 2.5}]}
```

### tip (slot a, daily)
One useful thing a viewer can try today. The office is the proof, not the topic.
```json
{"seed": 6, "facts": {"day": 6},
 "scenes": [
  {"type": "hook", "kicker": "TIP", "title": "Claude can run tasks while you sleep", "dur": 2.8},
  {"type": "list", "title": "Set it up once", "items": [["Step 1", "Write the job like a note to a new hire"], ["Step 2", "Make it a scheduled task"], ["Step 3", "Tell it where to write the result"]], "dur": 6.5},
  {"type": "office", "caption": "That's how my agents work", "image": "office", "dur": 3},
  {"type": "cta", "title": "One tip like this a day", "sub": "Follow for the next one", "dur": 2.8}]}
```

### agent spotlight (slot b, daily)
Show one agent in 3 to 6 short lines: one of the kit's 12 (kit-agents.md; never the whole file, not the same agent twice in 12 days) or, on Wednesdays, the newest free agent from the repo's agents/ folder.
```json
{"seed": 3, "facts": {"day": 3},
 "scenes": [
  {"type": "hook", "kicker": "FREE AGENT", "title": "Steal my morning planner agent", "dur": 2.6},
  {"type": "code", "title": "Planner", "sub": "Paste into a Claude scheduled task", "lines": ["Every day at 6:45 AM:", "- Read today's and overdue tasks", "- Pick the 3 must-dos that bring money first", "- Write a brief you can read in 10 seconds", "Never send, post or buy anything."], "dur": 7},
  {"type": "office", "caption": "He works here. Every morning.", "image": "office", "dur": 3},
  {"type": "cta", "title": "11 more agents like this", "sub": "Follow for the next one", "dur": 2.6}]}
```

### weekly numbers (slot c, Sunday)
The Analyst's totals for the week: revenue, sales, views, what worked, what's next.
```json
{"seed": 7, "facts": {"day": 7, "revenue": 112, "sales": 5, "views": 18400},
 "scenes": [
  {"type": "hook", "kicker": "WEEK 1", "title": "An AI ran my business for a week", "chip": "$112", "dur": 3},
  {"type": "stat", "label": "Views this week", "value": 18400, "dur": 3},
  {"type": "stat", "label": "Revenue", "value": 112, "prefix": "$", "note": "5 sales", "bar": 0.16, "dur": 3},
  {"type": "list", "title": "What worked", "items": [["Analyst", "Videos with real numbers got 3x views"], ["Content", "Next week: more free agents"]], "dur": 5},
  {"type": "cta", "title": "Week 2 starts tomorrow", "sub": "Link in profile", "dur": 2.5}]}
```
"bar" is progress toward the week's goal (here $112 of $700 = 0.16).

### milestone (any day)
```json
{"seed": 9, "facts": {"day": 9, "first_sale": 29},
 "scenes": [
  {"type": "hook", "kicker": "DAY 9", "title": "The AI made its first sale", "chip": "$29", "dur": 3},
  {"type": "office", "caption": "Analyst spotted it at 9:37 PM", "image": "office_night", "dur": 4},
  {"type": "list", "title": "What changed", "items": [["Content", "Switched to free-agent videos"], ["Research", "Found the hook that worked"]], "dur": 5.5},
  {"type": "cta", "title": "Follow the experiment", "sub": "Link in profile", "dur": 2.5}]}
```

## 4. Variety

- Change the hook mechanic every day (hooks.md: 13 mechanics, a score sheet, rotation rules). The same opening every day trains viewers to scroll. Log the mechanic in the content item notes.
- "seed" (the day number) changes the music. Use "office_night" for diary and milestone posts about the night shift, "office" for tips.
- Never reuse a video or a hook word for word. Every video is built on that day's data, which is also what keeps the account clear of "unoriginal content" filters.
- Vary the look as well as the words: the engine is one template, and platforms are getting better at spotting template-made AI accounts. The colour theme already rotates with the seed (4 palettes; leave "theme" out). On top of that, rotate scene orders, "office" and "office_night", and scene types: "chat" (the agents' own words from today's reports) is the newest and suits diary days.

## The last scene and the channels
"Link in profile" is true on Instagram (bio links) and YouTube (channel links), and on TikTok only once the profile has a link (settings/main.bioLinks.tiktok). Until then render a TikTok copy whose cta sub is "Follow for day N+1". Never write "link below" or put a URL on screen.
