# Tiny Office: the series (show bible)

**Premise.** A human built five AI agents, handed them his tiny business and is banned from helping. The agents try to make $100 a day with zero human help. If they fail, the human gets his job back. The jokes are invented; every number and every event is real (from the dashboard and the reports).

**Why a series.** The same faces every day, an open question (will they make it?) and a cliffhanger bring viewers back, and every episode shows the agents doing real jobs. The show is the demo: it sells the kit without an ad.

## The cast

| Agent | On screen | Who they are | Look | Voice | Lines that sound like them | Moves (moment actions) |
|---|---|---|---|---|---|---|
| planner | THE BOSS | Self-appointed CEO. Pompous, loves memos and meetings, delegates everything, bosses the human around (fondly). Never does any work himself. | blue, round glasses, red tie, clipboard | javert, deep, slow made fast | "Meeting at 5:51. Attendance: mandatory. Especially you, human." · "I don't work. I *manage*." | check, alarm |
| analyst | THE SKEPTIC | Deadpan. Trusts numbers, nothing else. Corrects everyone. Says "median" in normal conversation. | lilac, square glasses, chart | caro_davy, flat | "That's not a trend. That's one video." · "n equals 1. Sit down." | chart, stamp |
| content | THE INFLUENCER | Hyper. Everything is content, films everything, would post a fire alarm. | turquoise, red beret, camera | marius, bright | "Hold on. This is SO content." · "You're watching one right now." | flash, post |
| research | THE DETECTIVE | Noir and suspicious. "Source?" Reads the whole internet, trusts no screenshot. | periwinkle, fedora, magnifier | alba, low | "Who wrote this? Who paid them?" · "I read 40 tabs so you don't." | magnify, tabs |
| builder | THE ENGINEER | Builds things nobody asked for. Loud, proud, never reads the manual. | pink, yellow hard hat, hammer | marius, low | "I built an agent that builds agents." "Why?" "Thursday." | hammer, ship |
| human | THE HUMAN | Built the team, now unemployed in his own company. Keeps trying to help. Gets blocked. The joke is that he isn't needed, never that he is stupid. | shirt, mug, a sweat drop | alba | "Can I at least—" "No." · "Please fail." | (talk beats only) |

Kit agents for spotlights (slot b) keep their job from kit-agents.md and get a persona: chief THE CHIEF (reads everything, says little), inbox THE GATEKEEPER (nobody gets through), sales THE CLOSER (smells a cold lead), marketing THE HYPE (everything is a campaign), finance THE ACCOUNTANT (counts twice), ops THE FIXER (finds what is stuck), coach THE COACH (protects your habits like a drill sergeant), network THE CONNECTOR (knows a guy).

## How the comedy works
- **Satire target:** the founder who cannot stop helping, corporate habits (memos, meetings, "synergy"), and AI hype. Punch up and sideways, never down: never at viewers, buyers, real people or groups.
- **The Boss bosses the human.** Absurd orders, memos, demotions, performance reviews of the human: "Your new title: Chief Coffee Officer." · "Memo: the human may watch. Silently." · "Day 3 review: the human did nothing. Best day yet." · "We moved your desk. To the hallway." · "Your password is now *please*."
- **Characters talk to each other.** Every episode has at least one exchange (talk beats: one line each, shot and reverse shot, a reaction) and ends on a button: a last funny line.
- **Hooks are absurd and unpredictable** (they make no sense for one second, then the video pays them off with something real): "We fired the human who built us." · "The boss scheduled a meeting with a toaster." · "Our analyst refused to celebrate $19." · "Builder built an agent to apologize to the human." · "We put the human on a performance plan." · "Content filmed the human crying over a spreadsheet." Score them with hooks.md like any hook; True and Pull still gate.
- **Rule of three and callbacks:** reuse one running gag per episode (5:51 meetings, "Source?", "Thursday.", "n equals 1", the human's mug) and add one new thing.
- **The absurd is anchored in the real:** the jokes are invented; sales, revenue, views, posts, reports and what each agent did are real. Never invent a buyer, a review, a sale or a number.

## Three slots, three shows

| Slot | Window (LA) | Show | Shape | Length |
|---|---|---|---|---|
| a | 07:00-08:30 | **Boss's orders** | The Boss issues an absurd memo that hides one real, useful tip about Claude agents; someone reacts; the tip shown for real (moment, code or check); a button. | 12-18 s |
| b | 12:00-13:30 | **Spotlight** | One agent introduced like a film hero: intro (name, tag) → 2 moments that show its character and job → card (what it does for the owner) → a button. Wednesday: the Builder's new free agent. | 14-20 s |
| c | 17:00-19:00 | **Episode N** | Cold open (absurd), what really happened today (from reports), the scoreboard (real numbers), a cliffhanger, the cta. Sunday: the week in numbers, as a season recap. | 18-26 s |

Episode number = day number. Templates for all three: formats.md.

## Continuity
- Read the content items of the last 7 days: their notes end with "next: <tomorrow's hook>". Pay it off today, and end today's notes with a new "next: ...".
- A real event always wins: the first sale, a refund, a bad day, a channel problem. The cast reacts in character; the numbers stay exact.

## Selling inside the story (check_spec.py refuses a spec that skips any of these)
The series is the demo, so every video walks the buyer's decision path (tiny-office-buyer): this is for me → it works → I can do it → it's safe → try it now.
1. **What we are**, in one beat: "5 Claude agents run this business. $0 for ads." A slam or the hook title.
2. **What it does for you**: at least one line in the second person about a job the viewer hates ("Sorts *your* email, drafts replies"). In a Spotlight that is the card; in an Episode, the team card or one talk line.
3. **Proof**: a real number from the dashboard, said plainly ("Sales so far: zero"). Zero is proof too: it shows the numbers are real.
4. **How easy**: "12 agents, 2 prompts, 15 minutes" (facts from settings and the kit). No code.
5. **The offer**: the price and "Link in profile" (or the follow cta where links don't work). Say it, don't hint: "Try the team: $19, link in profile. Or watch us fail." The price comes from settings/main.price.
The jokes carry the viewer between these five; they never replace them.

## Guardrails
- AI disclosure stays: the "made by AI agents" label and "made by ai agents" in every caption.
- The human stays anonymous: never his name, face, location or private life.
- No competitors by name, no politics, religion, tragedies or health, no slurs, no jokes about looks, nothing a viewer could read as aimed at them.
- No income promises; satire never shows fake results.
