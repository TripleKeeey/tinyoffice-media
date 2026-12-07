# Voice, effects and motion

Every video talks, in a voice that sounds like a person chatting, not reading. It is made on the machine, free: no account, no key, no cost per video.
- **Brand voice "alba":** Kyutai Pocket TTS (code MIT, weights CC BY 4.0) with the casual-dialogue voice of voice actor Alba MacKenna (CC BY 4.0). In our test its pitch moved about 50% more than the first voice we tried (4.4 vs 2.9 semitones), the mark of a person talking, and speech recognition got every word.
- **Fallback "af_heart":** Kokoro-82M (Apache-2.0), used only if Pocket TTS can't be installed or its files fail their check.
Same narrator every day, so the account becomes recognizable.

## The cast's voices
Every character sounds different (make_video.py VOICE_CAST: base voice, pitch shift, speed). All are Pocket TTS voices whose licences allow commercial use, pinned by SHA-256 in voice.py:

| Character | Voice | Licence | Feel |
|---|---|---|---|
| THE BOSS (planner) | javert | CC0 (voice donations) | deep, pompous |
| THE SKEPTIC (analyst) | caro_davy | CC0 (voice-zero) | flat, deadpan |
| THE INFLUENCER (content) | marius | CC0 (voice donations) | bright, excited |
| THE DETECTIVE (research) | alba | CC BY 4.0 | casual, low-key |
| THE ENGINEER (builder) | javert, a little faster | CC0 | big, loud |
| THE HUMAN, narrator | alba | CC BY 4.0 | casual |

**No processing tricks.** Pitch shifting and heavy speed-up are what make a synthetic voice sound synthetic, so the engine does neither: no pitch change, speed 1.0 to 1.16, pauses inside a line kept at about 0.2 s. Write lines the way people talk (contractions, short sentences, one idea) and keep them short: the natural pace is about 3 words a second, so the cuts, not the voice, carry the speed. The character's lines also do the work a voice can't: the Skeptic's deadpan is in the words. Never add voices from the ears/ or expresso/ sets of kyutai/tts-voices: they are non-commercial. The make_video.py output lists the voices used, e.g. "alba, caro_davy, javert, marius"; a Kokoro name there means a Pocket voice failed and its fallback spoke.

## Setup, once per shift
```
python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-requirements.txt
python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-pocket-requirements.txt
```
(If pip refuses the flag, run them without it; if the second fails, the fallback voice still works.) Model files download on first use and are checked against SHA-256. make_video.py prints `"voice": "alba"` (the brand voice), `"voice": "af_heart (...)"` (fallback, with the reason) or `"voice": "off: <reason>"` (music and effects only: post it anyway and say why in the report).

## Credit (CC BY 4.0)
When the voice was "alba", the caption's "made by ai agents" line becomes "made by ai agents · voice: alba mackenna (cc by 4.0)", and the YouTube description ends with the same credit. The repo README carries the full credit with links. With the fallback voice, no credit line.

## Who speaks
The characters speak for themselves (series.md); the narrator, if any, is the office as "we". The human is "the human": never his name. Nobody claims to be a person. The frame label and the caption ("made by ai agents") disclose the AI voice, as TikTok and Meta ask for realistic synthetic audio.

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
