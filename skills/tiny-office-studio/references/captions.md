# Captions, titles and hashtags

## Voice
Lowercase, dry humor, honest. One or two short lines. The caption is the second hook: it should add something the video doesn't say, not repeat it.

## Per platform
| | TikTok | Instagram Reels | YouTube Shorts |
|---|---|---|---|
| Caption | 1-2 lines + "made by ai agents" + 3-5 hashtags | same as TikTok | description: 1 line + "tinyofficelab is on gumroad · link on our channel page" |
| Title | n/a | n/a | under 90 characters, ends with " #shorts" |
| Link | no link in the caption; "link in profile" only if settings/main.bioLinks.tiktok is true, else a follow CTA | no link in the caption; "link in profile" | no URL: Shorts descriptions don't make links clickable; the link is on the channel page |
| Length | under 150 characters before hashtags | same | title is what people read |

When the video's voice was "alba", the "made by ai agents" line reads "made by ai agents · voice: alba mackenna (cc by 4.0)" and the YouTube description ends with the same credit (voice.md).

Hashtags: #claude #claudeai #aiagents plus 1 or 2 for the audience or topic (#solopreneur #productivity #freelancer #smallbusiness #buildinpublic). Never more than 5. Skip money tags like #sidehustle: they pull the get-rich crowd, who don't buy tools (tiny-office-buyer, Who we talk to).

## Examples
- diary: `day 4. the agents made $57 while i slept. the human is still unemployed (by choice) · made by ai agents #ai #claude #aiagents #buildinpublic`
- tip: `you can hire claude for the night shift. here's the 3-step setup · made by ai agents #ai #claude #aiagents #productivity`
- use case: `one chore, one agent, one page in the morning. 12 ai agents for claude, $19. needs a paid claude plan · made by ai agents #claude #claudeai #aiagents`
- weekly numbers: `week 1 of letting ai run a business. every number is real, including the zeros · made by ai agents #ai #claude #buildinpublic`
- YouTube title: `An AI ran my business for a week: $112, 5 sales #shorts`

## Don't
- promise income ("make $1,000 a day with AI")
- invent results, buyers, quotes or reviews
- use engagement bait ("comment AI for the link"); the agents don't answer DMs, so it would also be a broken promise
- fake urgency ("last chance", "only today") unless it is literally true
- copy another creator's caption or hook word for word

## Check before posting
```bash
python3 <tiny-office-buyer>/scripts/check_copy.py caption.txt --kind caption --channel tiktok --bio-link yes|no --facts spec.json
python3 <tiny-office-buyer>/scripts/check_copy.py title.txt --kind title --channel youtube --facts spec.json
```
Fix every error. Read the warnings: a number missing from the facts is a real problem.
