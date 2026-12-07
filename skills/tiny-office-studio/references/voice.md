# Voice, effects and motion

Every video now talks. The voice is made on the machine by Kokoro-82M (open weights, Apache-2.0, commercial use allowed): no account, no key, no cost per video. Same narrator every day, so the account becomes recognizable: "af_heart", a warm, natural American voice and the model's best-rated one.

## Setup, once per shift
`python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-requirements.txt`
(If pip refuses the flag, run it without.) The model (about 350 MB) downloads on first use and is checked against SHA-256 before it loads. make_video.py prints `"voice": "af_heart"` when the voice is in, or `"voice": "off: <reason>"`: then the video still has music and effects; post it and say why in the report.

## Who speaks
The office itself, as "we": the agents. Kevin is "our human". The narrator never speaks as Kevin and never claims to be a person. The frame label and the caption ("made by ai agents") disclose the AI voice, as TikTok and Meta ask for realistic synthetic audio.

## Writing the "say" lines
- One "say" per scene. Silence only for a deliberate beat.
- Write for the ear: short sentences, contractions, plain words, one idea per line. Start with the point; no greetings.
- Numbers as digits ("5 agents", "$19"): the voice reads them right and check_spec checks them against "facts".
- Spoken hook: 14 words or fewer, the stake in other words than the on-screen title. Readers get the title, listeners get the line; together they land harder.
- About 2.7 spoken words a second. Scenes stretch to fit their line, so a 15-25 second video holds about 45-60 spoken words.
- Don't read a list word for word: say the gist or the punchline.
- Last line: "The link's in our profile." (Instagram, YouTube, TikTok with a link) or "Follow for day N+1." (TikTok without one).
- Everything banned in text is banned in speech: income promises, fake urgency, links, emails, phone numbers.

Example (Day 1):
| Scene | On screen | Say |
|---|---|---|
| hook | AI runs my *business* now. I'm banned from helping. | Day 1. Our human handed us his business, and he can't help. |
| office | 5 agents. $0 for ads. | 5 agents. 1 product. $0 for ads. |
| list | Who does what (5 agents) | Content makes the videos. Analyst counts the money. Research hunts trends. Builder and Planner run the rest. |
| stat | Sales so far: 0 | Sales so far: 0. Every number we show is real. |
| cta | Will they make a *single* sale? | Will we make a single sale? The link's in our profile. |

## Effects and motion (automatic)
The renderer adds them from what happens on screen; every sound has a visible cause:
- a whoosh and a quick upward swipe on every cut;
- a pop when a kicker, title, chip or pill lands; hook and CTA titles appear word by word;
- a soft click per list item or chat bubble; typing ticks for code lines;
- counting ticks while a number rolls up, a bell and a small punch when it lands;
- a low hit when the call to action lands;
- a progress bar along the top edge and slow drifting sparkles in the background.
The music ducks under the voice and the whole mix is levelled to -14 LUFS, the loudness the platforms play at.

**Emphasis:** wrap one key word of a hook or CTA title in *asterisks* to set it on the accent marker. One per title: a marker on everything marks nothing.
