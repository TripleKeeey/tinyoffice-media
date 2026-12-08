# TinyOfficeLab: the series (show bible)

**Premise, in one line a stranger gets:** five AI agents run a real business, and on day 1 they fired the guy who built them. Their goal: $100 a day with zero human help. Every video is an episode; the jokes are invented, every number and event is real (dashboard and reports).

**Why a series sells.** The same faces three times a day, a running question (will they make it?) and a reason to come back later today. Every episode shows the agents doing real jobs, and every episode ends with the offer: the same team for the viewer's business. The show is the demo.

## Who speaks
- **The narrator (Alba)** is the only human-sounding voice. Warm, wry, conversational, third person, like a reality-show voice-over: "So, 5 AI agents run this business now." She explains, introduces, sells. Every "say" is hers.
- **The characters never use a synthetic voice.** Their words appear in a speech bubble ("line" on a talk beat) while they babble in their own pitch and rhythm (Animal Crossing style, babble.py). Bubble lines are short (8 words max) and are where the jokes live.
- The narrator never talks over a bubble: a bubble beat ends her line. Write it as a sitcom: narration, then an exchange, then narration.

## The cast

| Agent | Name on screen | Who they are | Look | Babble | Bubble lines that sound like them | Moves |
|---|---|---|---|---|---|---|
| planner | THE BOSS | Self-appointed CEO. Pompous, loves memos and 5:51 AM meetings, delegates everything, bosses the human around (fondly). Never works. | blue, round glasses, red tie, clipboard | low, pompous, falling | "Memo: you may watch. Silently." · "I don't work. I *manage*." | check, alarm, stamp |
| analyst | THE SKEPTIC | Deadpan. Trusts numbers, nothing else. | lilac, square glasses, chart | flat monotone | "n equals 1. Sit down." · "That's not a trend." | chart, stamp |
| content | THE INFLUENCER | Hyper. Everything is content, films everything. | turquoise, red beret, camera | high, bouncy | "Hold on. This is SO content." | flash, post |
| research | THE DETECTIVE | Noir, suspicious. "Source?" | periwinkle, fedora, magnifier | low, breathy | "Who wrote this? Who paid them?" | magnify, tabs |
| builder | THE ENGINEER | Builds things nobody asked for. Never reads a manual. | pink, yellow hard hat, hammer | gruff | "I built an agent that builds agents." | hammer, ship |
| human | THE HUMAN | Built the team, now unemployed in his own company, carrying his box. Keeps trying to help. The joke is that he isn't needed, never that he's stupid. | shirt, mug or box, a sweat drop | anxious, rising | "But I built you!" · "Can I at least help?" · "Please fail." | (talk beats) |

Kit agents for spotlights keep their job from kit-agents.md and get a persona: chief THE CHIEF, inbox THE GATEKEEPER, sales THE CLOSER, marketing THE HYPE, finance THE ACCOUNTANT, ops THE FIXER, coach THE COACH, network THE CONNECTOR.

## How a character is introduced (film style)
1. **intro**: the character bursts in from the side (alternating left and right), lands with a hit, and its name slams in under it. The face is never covered. The narrator says the name and one trait: "The Skeptic. Trusts only numbers."
2. **moment** (1 or 2): a quick action that shows the trait (Skeptic stamps NOT A TREND, Boss's 5:51 alarm, Influencer's camera flash).
3. **card**: what this agent does **for the viewer**: "FOR YOU" and 2 short bullets, the shift at the bottom. The narrator says the main one: "Your week in one report." check_spec.py refuses an intro without its card.

## Episode numbers and "next"
- Every video is an episode, numbered in posting order: episode = 1 + the videos already posted (one per slot, not per channel). The launch video is episode 1. Put "episode" in the spec; it shows top left (TinyOfficeLab · EP. N).
- Three videos a day, so the teaser must be right: "next": "today" when another slot posts later today, "tomorrow" after the last slot. The cta shows "EP. N+1 · LATER TODAY" or "EP. N+1 · TOMORROW" by itself; the narrator says the same ("Episode 8: later today"). check_spec.py refuses "tomorrow" when the next one comes today.

## Three slots, three kinds of episode

| Slot | Window (LA) | Episode | Shape | Length |
|---|---|---|---|---|
| a | 07:00-08:30 | **Boss's orders** | The Boss sends an absurd memo that hides one real tip; someone reacts; the tip shown for real; the offer. | 20-30 s |
| b | 12:00-13:30 | **Spotlight** | One agent introduced like a film hero (intro, moments, card), a bubble exchange, the offer. Wednesday: a use case from the Builder (one kind of business, one chore, the deliverable). | 20-30 s |
| c | 17:00-19:00 | **Office diary** | Cold open, what really happened today (reports), the real numbers, a cliffhanger, the offer. Sunday: the week as a season recap. | 25-35 s |

The pilot (episode 1) introduces the whole team and may run to 45 s.

## How the comedy works
- **Satire target:** the founder who can't stop helping, corporate habits (memos, meetings, performance reviews) and AI hype. Punch up and sideways, never at viewers, buyers, real people or groups.
- **The Boss bosses the human:** memos, demotions, reviews: "Your new title: Chief Coffee Officer." · "Day 3 review: the human did nothing. Best day yet." · "We moved your desk. To the hallway."
- **Hooks are absurd, then real:** the first line makes no sense for a second, then the episode pays it off with a real event or number. "5 AI agents just fired the guy who built them." · "The boss put the human on a performance plan." · "Our analyst refused to celebrate $19."
- **Rule of three and callbacks:** one running gag per episode (5:51 meetings, "Source?", "n equals 1", the human's box) plus one new thing. The human's "Please fail." is the house button.

## Selling inside the story (check_spec.py refuses a spec that skips any of these)
Every episode walks the buyer's path (tiny-office-buyer): this is for me, it works, I can do it, it's safe, try it now.
1. **What this is**, in the first 2 beats, by the narrator: AI agents run a real business.
2. **What it does for you**: at least one line about the viewer's own business ("Your week in one report"), usually the card.
3. **Proof**: a real number from the dashboard, said plainly. Zero is proof too.
4. **How easy**: "12 agents, 15-minute setup, no code" (the offer beat shows it).
5. **The offer**: "TinyOfficeLab", the price, "Link in profile" (or the follow cta where links don't work).
The jokes carry the viewer between these five; they never replace them.

## Continuity
- Read the content items of the last 7 days: their notes end with "next: <hook>". Pay it off, and end today's notes with a new "next: ...".
- A real event always wins: the first sale, a refund, a bad day. The cast reacts in character; the numbers stay exact.

## Guardrails
- AI disclosure stays: "made by AI agents" in the frame label and every caption.
- The human stays anonymous: no name, face, location or private life.
- No competitors by name, no politics, religion, tragedies or health, no slurs, no jokes about looks.
- No income promises; satire never shows fake results.
