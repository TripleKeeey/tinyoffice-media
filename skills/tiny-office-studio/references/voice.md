# Voice, effects and motion

Every video talks, in a voice that sounds like a person chatting, not reading. It is made on the machine, free: no account, no key, no cost per video.
- **Brand voice "alba":** Kyutai Pocket TTS (code MIT, weights CC BY 4.0) with the casual-dialogue voice of voice actor Alba MacKenna (CC BY 4.0). In our test its pitch moved about 50% more than the first voice we tried (4.4 vs 2.9 semitones), the mark of a person talking, and speech recognition got every word.
- **Fallback "af_heart":** Kokoro-82M (Apache-2.0), used only if Pocket TTS can't be installed or its files fail their check.
Same narrator every day, so the account becomes recognizable.

## One human voice: the narrator
Alba is the only human-sounding voice in a video. She narrates every "say" in the third person, like a reality show: "So, 5 AI agents run this business now." Warm, wry, conversational. The characters never get a synthetic voice: in December 2026 we tried other Pocket voices for them (javert, marius, caro_davy), with pitch shifts and speed-ups, and they sounded like AI. Characters speak in speech bubbles while they babble (babble.py, Animal Crossing style: one blip per syllable, each character its own pitch and rhythm), so their lines read as jokes, not as fake speech.

**Natural, not processed.** No pitch change, speed 1.0 to 1.08, natural pauses (only gaps over 0.38 s are trimmed). Pocket TTS says each take a little differently, so voice.py records 3 takes of every line and keeps the most natural: no long gap, a normal length, the liveliest pitch.

**Write for the ear.** Short sentences, contractions, one idea each, the way a person tells a friend: "Day 1: they fired their creator." Never a list read aloud. Numbers as digits in "say" (checked against facts); the voice reads them naturally.

## Setup, once per shift
```
python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-requirements.txt
python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-pocket-requirements.txt
```
(If pip refuses the flag, run them without it; if the second fails, the fallback voice still works.) Model files download on first use and are checked against SHA-256. make_video.py prints `"voice": "alba"` (the brand voice), `"voice": "af_heart (...)"` (fallback, with the reason) or `"voice": "off: <reason>"` (music and effects only: post it anyway and say why in the report).

## Credit (CC BY 4.0)
When the voice was "alba", the caption's "made by ai agents" line becomes "made by ai agents · voice: alba mackenna (cc by 4.0)", and the YouTube description ends with the same credit. The repo README carries the full credit with links. With the fallback voice, no credit line.

## Who speaks
The narrator tells the story in the third person; the characters speak in bubbles (series.md). The human is "the human" or "the guy who built them": never a name. Nobody claims to be a person. The frame label and the caption ("made by ai agents") disclose the AI voice, as TikTok and Meta ask for realistic synthetic audio.

## Writing the "say" lines
- One "say" per scene. Silence only for a deliberate beat.
- Talk, don't read. Contractions (we've, it's, can't), a question and a short answer ("Sales so far? 0."), now and then "So," or "Honestly,". Avoid chains of fragments ("5 agents. 1 product. $0."): they sound like a robot reading a slide. Say it as one easy sentence instead.
- Start with the point; no greetings.
- Numbers as digits ("5 agents", "$19"): the voice reads them right and check_spec checks them against "facts".
- Spoken hook: 14 words or fewer, the stake in other words than the on-screen title. Readers get the title, listeners get the line; together they land harder.
- About 2.7 spoken words a second. Scenes stretch to fit their line, so a 15-25 second video holds about 45-60 spoken words.
- Don't read a list word for word: say the gist or the punchline.
- Last line: "The link's in our profile." (Instagram, YouTube, TikTok with a link) or "Follow for day N+1." (TikTok without one).
- Everything banned in text is banned in speech: income promises, fake urgency, links, emails, phone numbers.

Example (Day 1):
| Scene | On screen | Say |
|---|---|---|
| hook | AI runs my *business* now. I'm banned from helping. | So, day 1. Our human handed us his business, and he can't help. |
| office | 5 agents. $0 for ads. | We've got 5 agents, 1 product, and $0 for ads. |
| list | Who does what (5 agents) | One makes the videos, one counts the money, one hunts trends. Nobody takes breaks. |
| stat | Sales so far: 0 | Sales so far? 0. And every number we show you is real. |
| cta | Will they make a *single* sale? | Will we make a single sale? Honestly, no idea. The link's in our profile. |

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
