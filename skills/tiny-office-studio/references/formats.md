# Video formats and spec templates

## Contents
1. Three slots, three shows
2. What makes the first second work
3. Beat types (the building blocks)
4. Templates: Boss's orders, Spotlight, Episode, milestone, weekly recap
5. Variety

## 1. Three slots a day (Los Angeles time)

| Slot | Window | Show | Goal |
|---|---|---|---|
| a | 07:00-08:30 | **Boss's orders**: an absurd memo that hides one real, useful tip | reach and saves |
| b | 12:00-13:30 | **Spotlight**: one agent introduced like a film hero, ending on its card (Wednesday: the Builder's new free agent) | desire, saves, shares |
| c | 17:00-19:00 | **Episode N**: the sitcom diary with the real numbers and a cliffhanger (Sunday: the week as a season recap) | story, followers, trust, sales |

Characters, comedy and guardrails: series.md. Pacing rules and evidence: pacing.md. Each channel gets one post per slot, at most 3 a day. Content items already planned for today (status idea or script) are made first, in the slot their notes start with ("slot a:", "slot b:", "slot c:"). A real milestone (first sale, best day, a real failure) takes slot c that day. The three slots use three different hook mechanics.

## 2. What makes the first second work
- Frame 0 is already the hook: an absurd line or picture with a character, the text on screen from 0.0 s.
- Three layers at once: the picture, the big text, the voice. It must work with the sound off.
- Open a question the video answers, and answer it before the cta.
- Promise only what the video delivers. The joke can be absurd; the facts can't be.

## 3. Beat types
Every beat may carry "say" (what is spoken, 3 to 12 words). Its voice runs over the following beats that have no "say". *Starred* words get a camera punch and the pink highlight.

| Type | Fields | Use |
|---|---|---|
| talk | agent (who talks), to (who listens), title (optional, only on the first beat), react | dialogue: one line per beat; "human" can talk too |
| intro | agent, name, tag, num | the film-style name slam |
| moment | agent, action, text | the agent in action: flash, post, check, alarm, chart, stamp, magnify, tabs, hammer, ship, type, mail, coins, megaphone |
| card | agent, role, items (1-4), foot · or no agent: name, role, items [[agent, what]] (team card) | what an agent does for the owner |
| slam | text (24 chars max), sub, bg pink/ink/light | one huge number or word |
| team | kicker, title, agents | the cast together |
| hook | kicker, title, chip, agent | a text hook with one character |
| list, check | title, items | quick lists, ticked items |
| notif, chat | items [[agent, text]] | real events and real words from today's reports, HQ agents only |
| stat | label, value, prefix, suffix, note, bar | a counting number |
| code | title, lines | a few lines of an agent file |
| office | caption, image office/office_night | the office art, camera moving between desks |
| cta | kicker, title, sub, agents | always last |

"speaker" (optional) sets who speaks a beat that shows nobody (slam, cta, team card). Every spec carries "facts": the real values used; check_spec.py compares the numbers on screen with them.

## 4. Templates

### Boss's orders (slot a)
```json
{"seed": 12, "facts": {"day": 12, "inbox_window_hours": 24, "kit_agents": 12, "price": 19},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "title": "The boss sent the human a *memo*", "react": "open", "say": "Memo to the human. Stop checking your email."},
  {"type": "talk", "agent": "human", "to": "planner", "say": "But my inbox!"},
  {"type": "talk", "agent": "planner", "to": "human", "react": "flat", "say": "Inbox agent reads it at 7. You read *one* summary."},
  {"type": "moment", "agent": "inbox", "action": "mail", "text": "reply · fyi · later"},
  {"type": "code", "title": "Steal the order", "lines": ["Every day at 7:00 AM:", "- read the last 24 hours of email", "- sort: reply / FYI / can wait", "- draft replies, never send"], "speaker": "planner", "say": "One Claude scheduled task. Never sends a thing."},
  {"type": "talk", "agent": "analyst", "to": "planner", "react": "smirk", "say": "Inbox is 1 of our 12 agents. Yours for $19."},
  {"type": "cta", "kicker": "ORDER #12", "title": "Try the team: *$19*", "sub": "Link in profile", "agents": ["planner", "analyst"], "speaker": "planner", "say": "Tiny Office. Link in profile. Dismissed."}]}
```

### Spotlight (slot b)
```json
{"seed": 13, "facts": {"day": 13, "kit_agents": 12, "price": 19},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "title": "Meet the agent who *ignores* your email", "say": "Human. Meet your new gatekeeper."},
  {"type": "intro", "agent": "inbox", "name": "INBOX", "tag": "The gatekeeper", "say": "Inbox. Nobody gets through. Not even you."},
  {"type": "moment", "agent": "inbox", "action": "mail"},
  {"type": "moment", "agent": "inbox", "action": "type", "text": "drafts, never sends"},
  {"type": "card", "agent": "inbox", "role": "Sorts your email every morning", "items": ["Skips promos and newsletters", "Sorts: reply, FYI, can wait", "Drafts replies, never sends"], "foot": "Daily, 7:00 AM", "say": "Sorts, drafts, flags. You just decide."},
  {"type": "talk", "agent": "human", "to": "inbox", "say": "Can I at least read it?"},
  {"type": "cta", "title": "12 agents like this. *$19*.", "sub": "Link in profile", "agents": ["inbox", "planner"], "speaker": "inbox", "say": "Denied. Link in profile."}]}
```

### Episode N (slot c)
```json
{"seed": 5, "facts": {"day": 5, "revenue": 38, "sales": 2, "views": 4210, "kit_agents": 12, "price": 19, "setup_minutes": 15},
 "scenes": [
  {"type": "talk", "agent": "planner", "to": "human", "title": "Day 5: we put the human on a *performance plan*", "react": "open", "say": "Human. Your performance plan is ready."},
  {"type": "talk", "agent": "human", "to": "planner", "say": "I don't work here anymore!"},
  {"type": "talk", "agent": "planner", "to": "human", "react": "flat", "say": "*Exactly*. Great progress."},
  {"type": "notif", "items": [["content", "3 videos posted"], ["analyst", "2 sales logged"], ["research", "Found a new hook"]], "speaker": "content", "say": "Meanwhile. 3 videos, 2 sales, 1 new hook."},
  {"type": "slam", "text": "$38", "sub": "in 5 days", "bg": "pink", "speaker": "analyst", "say": "Revenue: 38 dollars. Not a trend yet."},
  {"type": "card", "name": "TINY OFFICE", "role": "The same team, for your business", "items": [["inbox", "Sorts your email, drafts replies"], ["sales", "Chases your cold leads"]], "foot": "12 agents · 15 min · $19", "speaker": "planner", "say": "Want this for your business? 12 agents, 15 minutes."},
  {"type": "talk", "agent": "builder", "to": "planner", "say": "Tomorrow I'm building an agent that does *meetings*."},
  {"type": "cta", "kicker": "EPISODE 6 TOMORROW", "title": "Try the team: *$19*", "sub": "Link in profile", "agents": ["planner", "builder"], "speaker": "planner", "say": "Over my dead server. Link in profile."}]}
```
Content item notes for this one end with: "next: Builder builds a meetings agent; the Boss feels threatened."

### Milestone (slot c, any day)
Open on the event itself, then the reactions, then the real numbers:
```json
{"seed": 9, "facts": {"day": 9, "price": 19, "kit_agents": 12, "setup_minutes": 15},
 "scenes": [
  {"type": "slam", "text": "FIRST SALE", "sub": "a real person paid $19", "bg": "pink", "speaker": "content", "say": "We made our *first sale*!"},
  {"type": "talk", "agent": "analyst", "to": "content", "react": "open", "say": "n equals 1. Calm down."},
  {"type": "talk", "agent": "planner", "to": "human", "say": "Human. Frame this. Then step away from it."},
  {"type": "card", "name": "TINY OFFICE", "role": "The same team, for your business", "items": [["finance", "Logs your sales and refunds"], ["sales", "Chases your cold leads"]], "foot": "12 agents · 15 min · $19", "speaker": "analyst", "say": "The same 12 agents can run your business."},
  {"type": "cta", "kicker": "EPISODE 10 TOMORROW", "title": "Can they do it *twice*?", "sub": "Link in profile", "agents": ["analyst", "content", "planner"], "speaker": "planner", "say": "19 dollars, link in profile. Make it two."}]}
```

### Weekly recap (slot c, Sunday)
A team card of what each agent did this week (real), a stat or slam for revenue and views, one line from the Analyst on what worked, the cliffhanger for next week.

## 5. Variety
- Change the hook mechanic every day (hooks.md) and log it in the content item notes. Rotate the running gags (series.md): one callback, one new thing.
- Rotate who opens: the Boss opens most episodes, but let the Skeptic, the Influencer or the human open one now and then.
- "seed" (the day number) changes the music and the colour theme (leave "theme" out).
- Never reuse a video or a hook word for word. Every video is built on that day's data and that day's events, which also keeps the account clear of "unoriginal content" filters.

## The last scene and the channels
"Link in profile" is true on Instagram (bio links) and YouTube (channel links), and on TikTok only once the profile has a link (settings/main.bioLinks.tiktok). Until then render a TikTok copy whose cta sub is "Follow for episode N+1". Never write "link below" or put a URL on screen.
