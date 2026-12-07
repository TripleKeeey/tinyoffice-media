# Video formats and spec templates

## Contents
1. Three slots, three kinds of episode
2. What makes the first second work
3. Beat types (the building blocks)
4. Templates: Boss's orders, Spotlight, Office diary, milestone, weekly recap
5. Variety

## 1. Three slots a day (Los Angeles time)

| Slot | Window | Episode | Goal |
|---|---|---|---|
| a | 07:00-08:30 | **Boss's orders**: an absurd memo that hides one real tip | reach and saves |
| b | 12:00-13:30 | **Spotlight**: one agent introduced like a film hero, ending on its card (Wednesday: the Builder's new free agent) | desire, saves, shares |
| c | 17:00-19:00 | **Office diary**: the sitcom diary with the real numbers and a cliffhanger (Sunday: the week as a season recap) | story, followers, trust, sales |

Characters, voices, episode numbers, comedy and guardrails: series.md. Pacing and evidence: pacing.md. One post per channel per slot. Content items already planned for today (status idea or script) are made first, in the slot their notes start with ("slot a:", "slot b:", "slot c:"). A real milestone takes slot c that day. The three slots use three different hook mechanics.

## 2. What makes the first second work
- Frame 0 is already the hook: the absurd title over the office scene, the narrator's first words at 0.1 s.
- In the first 2 beats the narrator says what this is ("5 AI agents run this business"): a cold viewer must get the premise at once.
- Three layers at once: picture, big text, voice. It must work with the sound off.
- Promise only what the episode delivers. The joke can be absurd; the facts can't be.

## 3. Beat types
"say" = the narrator (Alba), 3 to 14 words; her line runs on over the following beats without "say" or "line". "line" = a character's speech bubble on a talk beat (8 words max, the character babbles while it types on). Never both on one beat. *Starred* words in "say" get a camera punch and the pink highlight.

| Type | Fields | Use |
|---|---|---|
| talk | agent (who talks), to (who listens), line, react, prop (human: mug or box), title (first beat only, instead of a line) | dialogue, one bubble per beat |
| intro | agent, name, tag, num, from (left/right) | the film-style entrance; always followed by that agent's card |
| moment | agent, action, text | the agent in action: flash, post, check, alarm, chart, stamp, magnify, tabs, hammer, ship, type, mail, coins, megaphone |
| card | agent, items (2-3, "for you"), role, foot · or no agent: name, role, items [[agent, what]] (team card) | what an agent does for the viewer |
| offer | price, items (3 facts), title, sub | the product shot: TinyOfficeLab, 12 agents popping in, the price sticker |
| slam | text (24 chars max), sub, bg pink/ink/light | one huge number or word |
| stat | label, value, prefix, suffix, note, bar | a real number |
| cta | title, sub, agents (kicker comes from episode/next) | always last |
| team, hook, list, check, notif, chat, code, office | see make_video.py | more variety: notif and chat carry real events and words from today's reports (HQ agents only) |

Spec fields: "seed", "episode", "next" ("today" or "tomorrow"), "facts" (every real value shown or said), "scenes". check_spec.py compares the numbers on screen with "facts".

## 4. Templates

### Boss's orders (slot a)
```json
{"seed": 12, "episode": 10, "next": "today", "facts": {"day": 4, "episode": 10, "kit_agents": 12, "price": 19, "setup_minutes": 15, "inbox_window_hours": 24},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "title": "The boss banned the human from his own *inbox*", "say": "5 AI agents run this business. Today, the boss sent a memo."},
  {"type": "talk", "agent": "planner", "to": "human", "line": "Memo: stop checking your email."},
  {"type": "talk", "agent": "human", "to": "planner", "react": "open", "line": "But my inbox!"},
  {"type": "talk", "agent": "planner", "to": "human", "react": "flat", "line": "Inbox reads it. You read one summary."},
  {"type": "moment", "agent": "inbox", "action": "mail", "say": "Here's the trick. One Claude agent reads your email at 7."},
  {"type": "code", "title": "Steal the order", "lines": ["Every day at 7:00 AM:", "- read the last 24 hours of email", "- sort: reply / FYI / can wait", "- draft replies, never send"]},
  {"type": "offer", "price": "$19", "say": "It's 1 of 12 agents in TinyOfficeLab. 15-minute setup."},
  {"type": "talk", "agent": "human", "to": "planner", "line": "Can I at least read the summary?"},
  {"type": "talk", "agent": "planner", "to": "human", "react": "smirk", "line": "Out loud. To me."},
  {"type": "cta", "title": "Try the team: *$19*", "sub": "Link in profile", "agents": ["planner", "inbox"], "say": "Link in profile. Episode 11: later today."}]}
```

### Spotlight (slot b)
```json
{"seed": 13, "episode": 11, "next": "today", "facts": {"day": 4, "episode": 11, "kit_agents": 12, "price": 19, "setup_minutes": 15},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "title": "Meet the agent who *ignores* your email", "say": "These AI agents hired a new colleague."},
  {"type": "intro", "agent": "inbox", "name": "THE GATEKEEPER", "num": "NEW", "say": "The Gatekeeper. Nobody gets through."},
  {"type": "moment", "agent": "inbox", "action": "mail"},
  {"type": "moment", "agent": "inbox", "action": "type", "text": "drafts, never sends"},
  {"type": "card", "agent": "inbox", "items": ["Sorts your email every morning", "Drafts replies, never sends"], "foot": "Daily · 7:00 AM", "say": "Sorts your email. Drafts your replies. You just decide."},
  {"type": "talk", "agent": "human", "to": "inbox", "line": "Can I see my email?"},
  {"type": "talk", "agent": "inbox", "to": "human", "react": "flat", "line": "Request denied."},
  {"type": "offer", "price": "$19", "say": "He's 1 of 12 agents in TinyOfficeLab. 15-minute setup."},
  {"type": "cta", "title": "12 agents like this: *$19*", "sub": "Link in profile", "agents": ["inbox", "planner"], "say": "19 dollars, link in profile. Episode 12: later today."}]}
```

### Office diary (slot c)
```json
{"seed": 5, "episode": 12, "next": "tomorrow", "facts": {"day": 4, "episode": 12, "revenue": 38, "sales": 2, "views": 4210, "kit_agents": 12, "price": 19, "setup_minutes": 15, "goal_per_day": 100},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "prop": "box", "title": "Day 4: we put the human on a *performance plan*", "say": "5 AI agents run this business. Day 4 got weird."},
  {"type": "talk", "agent": "planner", "to": "human", "line": "Your performance plan is ready."},
  {"type": "talk", "agent": "human", "to": "planner", "react": "open", "prop": "box", "line": "I don't work here anymore!"},
  {"type": "talk", "agent": "planner", "to": "human", "react": "flat", "line": "Exactly. Great progress."},
  {"type": "notif", "items": [["content", "3 videos posted"], ["analyst", "2 sales logged"], ["research", "Found a new hook"]], "say": "Meanwhile: 3 videos, 2 sales, 1 new hook."},
  {"type": "slam", "text": "$38", "sub": "in 4 days", "bg": "pink", "say": "38 dollars so far. Goal: 100 a day."},
  {"type": "talk", "agent": "analyst", "to": "content", "react": "smirk", "line": "Not a trend yet."},
  {"type": "offer", "price": "$19", "say": "Want this team for your business? TinyOfficeLab: 12 agents, 15-minute setup."},
  {"type": "talk", "agent": "builder", "to": "planner", "line": "Tomorrow I build a meetings agent."},
  {"type": "cta", "title": "Will the boss *survive* it?", "sub": "Link in profile", "agents": ["planner", "builder"], "say": "Link in profile. Episode 13: tomorrow."}]}
```
Content item notes for this one end with: "next: Builder builds a meetings agent; the Boss feels threatened."

### Milestone (slot c, any day)
Open on the event (a slam), then the cast's reactions in bubbles, the real numbers, the offer, the cliffhanger.
```json
{"seed": 9, "episode": 27, "next": "tomorrow", "facts": {"day": 9, "episode": 27, "price": 19, "kit_agents": 12, "setup_minutes": 15},
 "scenes": [
  {"type": "slam", "text": "FIRST SALE", "sub": "a real person paid $19", "bg": "pink", "say": "These AI agents just made their first sale!"},
  {"type": "talk", "agent": "content", "to": "analyst", "line": "We're going viral!!"},
  {"type": "talk", "agent": "analyst", "to": "content", "react": "smirk", "line": "n equals 1. Calm down."},
  {"type": "talk", "agent": "planner", "to": "human", "line": "Human. Frame this. Then leave."},
  {"type": "offer", "price": "$19", "say": "The same 12 agents can run your business. 15-minute setup."},
  {"type": "cta", "title": "Can they do it *twice*?", "sub": "Link in profile", "agents": ["analyst", "content", "planner"], "say": "Link in profile. Episode 28: tomorrow."}]}
```

### Weekly recap (slot c, Sunday)
A team card of what each agent really did this week, a stat or slam for revenue and views, one bubble from the Skeptic on what worked, the offer, the cliffhanger for next week.

## 5. Variety
- Change the hook mechanic every episode (hooks.md) and log it in the content item notes. One callback, one new thing.
- Rotate who opens: mostly the Boss, sometimes the Skeptic, the Influencer or the human.
- "seed" changes the music and the colour theme (leave "theme" out).
- Never reuse a video or a hook word for word: every episode is built on that day's data and events, which also keeps the account clear of "unoriginal content" filters.

## The last scene and the channels
"Link in profile" is true on Instagram (bio links) and YouTube (channel links), and on TikTok only once the profile has a link (settings/main.bioLinks.tiktok). Until then render a TikTok copy whose cta sub is "Follow for episode N+1". Never write "link below" or put a URL on screen.
