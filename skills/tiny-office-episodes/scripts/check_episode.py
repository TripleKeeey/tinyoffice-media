#!/usr/bin/env python3
"""Lint a TinyOfficeLab episode script before rendering.

python3 check_episode.py EPISODE.json [--platform tiktok|youtube|instagram] [--kind episode|short]

A short (12 to 20 seconds, one joke and one fact) has "kind": "short" in its JSON, or pass --kind short.

ERROR = fix before render. WARN = think, fix if it makes the episode better.
Timing is estimated from words (about 2.6 spoken words a second at natural speed, plus pauses).
"""
import argparse, json, os, re, sys

NUM_WORDS = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8,
             'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'fifteen': 15, 'nineteen': 19, 'twenty': 20,
             'fifty': 50, 'hundred': 100, 'thousand': 1000}
# words that are never bleeped jokes: slurs and attacks on protected groups. Keep the satire punching up.
NEVER = re.compile(r'\b(retard\w*|fag\w*|nigg\w*|tranny|spic|chink|kike|whore)\b', re.I)
CTA_LINK = re.compile(r'(link|shop)( is)? in (the |our )?(profile|bio)', re.I)
URL = re.compile(r'(https?://|www\.|\.com\b|\.ai\b|gumroad)', re.I)
# Kevin's rule: content never says how much we sold or earned, and never shows a sales counter or a revenue goal
OUR_SALES = [re.compile(x, re.I) for x in (
    r'\b(units?|copies)\s+sold\b', r'\bsales?\s*(so far|today|this (week|month)|on day|:)', r'\bsales?\b[^.?!]{0,12}\$',
    r"\bnobody(\'s| has)?\s+(bought|buys|purchased)\b", r'\b(first|only)\s+(customer|buyer|sale)\b', r'\bcustomer number\b',
    r'\$\s*0\b', r'\bzero\s+(dollars|sales|customers|buyers)\b', r'\$\s*\d+\s+a\s+day\b', r'\bgoal\b[^.?!]{0,24}\$',
    r'\b(we|our|us)\b[^.?!]{0,30}\b(sold|earned|revenue|profit)\b', r'\b(sold out|best.?sell)')]

# the audit of 8 December 2026: no promise nobody measured, no absolute promise about an AI, nothing given away,
# and the kit is never shown doing what only our own custom robots do
UNPROVEN = [(re.compile(x, re.I), why) for x, why in (
    (r'\b(set ?-?up|install\w*)\b[^.?!]{0,60}\b(\d+|one|two|three|five|ten|fifteen|twenty|thirty)\s*-?\s*min', 'a setup time in minutes: say "one prompt" or "one sitting"'),
    (r'\b\d+\s*MIN\b', 'a setup time in minutes on screen: say "1 PROMPT"'),
    (r'\bnever\s+(forgets?|invents?|makes?\s+up|lies?|hallucinates?|gets?\s+it\s+wrong)\b', 'an absolute promise about an AI: the agents can be wrong, and the kit says so'),
    (r'\b(always|100\s*%)\s+(right|accurate|correct)\b', 'an absolute promise about an AI'),
    (r'\blearns?\s+(your\s+taste|from\s+you\w*|on\s+its\s+own|by\s+itself|by\s+themselves)\b', '"learns": an agent suggests a rule and the owner accepts it'),
    (r'\bfree\s+(agent|trial|tier|version|sample)\b', 'a free agent or trial: there is one paid product'),
    (r'\b(runs?|running)\s+your\s+(whole\s+)?(business|shop)\s+for\s+you\b', '"runs your business for you": the kit prepares the work, the owner presses the button'),
    (r'\bguarantee[sd]?\b', 'a guarantee: we promise no result'),
    (r'\b(the\s+kit|these\s+agents|your\s+agents)\b[^.?!]{0,40}\b(posts?|publish\w*|uploads?)\b[^.?!]{0,30}\b(for\s+you|by\s+(itself|themselves)|automatically)', 'the kit posting by itself: kit agents draft, they never post'))]


# acting tags the voice model knows (scripts/voice.py). Anything else in [brackets] would be read aloud.
TAGS = ['angry', 'fear', 'surprised', 'whispering', 'advertisement', 'dramatic', 'narration', 'crying', 'happy', 'sarcastic',
        'clear throat', 'sigh', 'shush', 'cough', 'groan', 'sniff', 'gasp', 'chuckle', 'laugh']
SOUNDING = ('chuckle', 'laugh', 'sigh', 'cough', 'groan', 'gasp', 'sniff', 'clear throat', 'shush')   # these take time


def spoken(say):
    """the line without acting tags: what is counted as words"""
    return re.sub(r'\[[^\]]*\]', ' ', say)


def fx_off(off):
    """an effect's start: seconds from the start of the beat, or "end", "end+0.2", "end-0.3" (after the line is said)"""
    if isinstance(off, str):
        if not re.fullmatch(r'end([+-]\d*\.?\d+)?', off.strip()):
            raise ValueError(off)
        return 99.0
    return float(off)


def est(b, speed):
    if b.get('endcard'):
        return max(b.get('hold', 2.2), 4.6)     # the Boss says the slogan on the end card
    say = b.get('say', '')
    words = len(re.sub(r'\{[^}]+\}', 'x', spoken(say)).split())
    stops = len(re.findall(r'[.?!:]', say))
    acts = sum(say.count('[' + t + ']') for t in SOUNDING)
    # natural speech (about 2.6 words a second), the pause after the line, and a censor sound that is never rushed
    return max(0.8, words / 2.6 + 0.12 * stops + 0.35 + 0.6 * say.count('{') + 0.45 * acts + b.get('pad', 0.3) - 0.3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script')
    ap.add_argument('--platform', default='youtube')
    ap.add_argument('--kind', choices=['episode', 'short'])
    a = ap.parse_args()
    S = json.load(open(a.script))
    B = S['beats']
    short = (a.kind or S.get('kind', 'episode')) == 'short'
    err, warn = [], []
    E = err.append
    Wn = warn.append
    speed = S.get('speed', 1.0)
    t, times = 0.0, []
    for b in B:
        times.append(t)
        t += est(b, speed)
    total = t
    lines = [b for b in B if b.get('say')]
    allsay = ' '.join(b['say'] for b in lines)

    # 0. Kevin's standing rules
    if S.get('speed', 1.0) > 1.0:
        E('"speed" is above 1.0: speech stays at natural speed, cut words instead')
    elif 'speed' in S and S['speed'] != 1.0:
        Wn('"speed" is not used any more: the voices speak at their own natural pace')
    for b in lines:
        bad = [t for t in re.findall(r'\[([^\]]*)\]', b['say']) if t not in TAGS]
        if bad:
            E(f'unknown acting tag [{bad[0]}] in "{b["say"][:50]}": it would be read aloud. Allowed: {", ".join(TAGS)}')
    for b in B:
        for off, key in b.get('fx', []):
            try:
                fx_off(off)
            except ValueError:
                E(f'effect time "{off}" for "{key}": use seconds, or "end", "end+0.2", "end-0.3"')
    here = os.path.dirname(os.path.abspath(__file__))
    mj = os.path.join(here, '..', 'assets', 'music', 'music.json')
    if S.get('music', 'corporate') and os.path.exists(mj) and S.get('music', 'corporate') not in json.load(open(mj)):
        E(f'music "{S["music"]}" is not in assets/music/music.json: use one of {sorted(json.load(open(mj)))} or false')
    if not short and not any('[' in b['say'] for b in lines):
        Wn('no acting tag in the whole script: give 2-4 lines a direction such as [sarcastic], [dramatic], [chuckle], [sigh]')
    # nobody appears for one line and vanishes: a guest stays for the next line too, or the scene ends with them
    on, cur_set2, cur_cast2, spans = {}, None, [], []
    for i, b in enumerate(B):
        if b.get('set') and b['set'] != cur_set2:
            cur_set2 = b['set']
            for w, a0 in on.items():
                spans.append((w, a0, i - 1, True))
            on = {}
        if b.get('cast'):
            now = [c[0] for c in b['cast']]
            for w in list(on):
                if w not in now:
                    spans.append((w, on.pop(w), i - 1, bool(b.get('card'))))     # an act card is a scene break
            for w in now:
                on.setdefault(w, i)
        if b.get('endcard'):
            for w, a0 in on.items():
                spans.append((w, a0, i - 1, True))
            on = {}
    # what a character holds must not pop in and out: after talking in pose 2/3, listen in pose 2
    lastpose, flagged = {}, set()
    for i, b in enumerate(B):
        if b.get('set') or b.get('endcard') or b.get('card'):
            lastpose = {}
        for c in b.get('cast') or []:
            w, pz = c[0], c[1]
            if lastpose.get(w) in (2, 3) and pz in (1, 6) and w not in flagged:
                flagged.add(w)
                Wn(f'{w} switches from the talking pose to pose {pz} in beat {i + 1}: what they hold pops out of the picture. Keep pose 2 while they listen')
            lastpose[w] = pz
    for w, a0, a1, scene_end in spans:
        if a0 == a1 and not scene_end and not short:
            Wn(f'{w} is on stage for one line only (beat {a0 + 1}) and walks off mid-scene: keep them for the next line too, or end the scene there')
    if S.get('counter'):
        E('"counter" is not used any more: no sales numbers or revenue goals in any video')
    everything = ' '.join([S.get('hook', ''), S.get('header', ''), ' '.join(S.get('end_lines', []))] +
                          [str(b.get(k, '')) for b in B for k in ('say', 'badge', 'card', 'stamp')] +
                          [' '.join(str(v) for v in (b.get('slide') or {}).values()) for b in B])
    hit = [rx.search(everything).group(0) for rx in OUR_SALES if rx.search(everything)]
    if hit:
        E(f'the script talks about our sales, revenue or goals ("{hit[0]}"): never mention them, sell with what the kit does')
    for rx, why in UNPROVEN:
        m = rx.search(everything)
        if m:
            E(f'unproven or misleading claim ("{m.group(0)}"): {why}')
    # one thing at a time in the middle of the screen: text never lies on text
    cur_set, hu = '', S.get('hook_until', 2.6)
    for i, (b, t0) in enumerate(zip(B, times)):
        cur_set = b.get('set') or cur_set
        mid = [k for k in ('card', 'badge', 'stamp', 'slide') if b.get(k)]
        if len(mid) > 1:
            E(f'beat {i + 1}: {" and ".join(mid)} would overlap: one of them per beat')
        if t0 < hu and [k for k in mid if k != 'stamp']:
            E(f'beat {i + 1}: {mid[0]} appears while the hook text is still on screen (first {hu} s)')
        if b.get('slide'):
            if 'stage' not in cur_set:
                E(f'beat {i + 1}: a slide needs a stage set (40_set_stage): slides are drawn on its screen')
            sl = b['slide']
            if len(str(sl.get('big', ''))) > 12 or len(str(sl.get('title', ''))) > 26 or len(str(sl.get('sub', ''))) > 34:
                Wn(f'beat {i + 1}: slide text is long and will be small: big 12 characters, title 26, sub 34 at most')
    if len(hook.split('\n')) > 2 if (hook := S.get('hook', '')) else False:
        Wn('hook text has more than 2 lines: it will crowd the picture')

    # 1. hook
    hook = S.get('hook', '')
    hw = len(hook.replace('*', '').split())
    if not hook:
        E('no "hook" text')
    elif hw > 9:
        E(f'hook text has {hw} words: keep it to 9 or fewer, it must be read in under 2 seconds')
    b0 = B[0]
    if not (b0.get('stamp') or b0.get('zoom') in ('slam', 'punch') or b0.get('shake') or b0.get('flash')):
        E('beat 1 has no visual hit (stamp, zoom slam/punch, shake or flash): the first frame must move')
    if not any(isinstance(off, (int, float)) and off <= 0.1 for off, _ in b0.get('fx', [])):
        E('beat 1 has no sound at 0.0-0.1 s: open on a hit, not on silence')
    if b0.get('stamp') and b0.get('stamp_at', 0.12) > 0.05:
        Wn('beat 1 stamp appears after the first frame: set "stamp_at": 0 so the cover frame shows it')
    if len(spoken(b0.get('say', '')).split()) > 7:
        E('first line is longer than 7 words: the conflict must land in the first 2 seconds')
    if est(b0, speed) + est(B[1], speed) > 5.4 if len(B) > 1 else False:
        Wn('first two lines run past 5 s: the hook exchange should be done by then')

    # 2. length and pace
    if short:
        if total > 24:
            E(f'estimated length {total:.0f} s: a short runs 12-20 s, cut a line')
        elif total < 9:
            Wn(f'estimated length {total:.0f} s: under 9 s there is no room for the joke and the fact')
    elif total > 50:
        E(f'estimated length {total:.0f} s: cut to 30-45 s (cut a whole joke, not words inside jokes)')
    elif total > 48:
        Wn(f'estimated length {total:.0f} s: aim for 30-45 s')
    elif total < 22:
        Wn(f'estimated length {total:.0f} s: under 22 s leaves no room for the offer')
    long = [b['say'] for b in lines if len(spoken(b['say']).split()) > 13]
    for s in long:
        Wn(f'line over 13 words, split it between two characters: "{s[:60]}"')
    # a new set or cast at least every ~8 s keeps the picture changing
    last = 0.0
    for b, t0 in zip(B, times):
        if b.get('set') or b.get('cast'):
            if t0 - last > 9:
                Wn(f'no scene change between {last:.0f} s and {t0:.0f} s')
            last = t0

    # 3. re-hook
    cards = [(t0, b) for b, t0 in zip(B, times) if b.get('card')]
    if short:
        pass
    elif not cards:
        E('no re-hook "card": add one turn of the story at 35-55% of the length ("Then they checked the bank")')
    elif not any(0.3 * total <= t0 <= 0.6 * total for t0, _ in cards):
        Wn(f're-hook card at {cards[0][0]:.0f} s: move it to {0.3 * total:.0f}-{0.6 * total:.0f} s')

    # 4. offer and CTA
    offer_t = [t0 for b, t0 in zip(B, times) if '$' in str(b.get('badge', '')) + ' '.join(str(v) for v in (b.get('slide') or {}).values())]
    links = [b for b in lines if CTA_LINK.search(b['say'])]
    # one version for every channel: the shop is in the profile on all three (a link on YouTube, the address in the bio elsewhere)
    if len(links) != 1:
        E(f'the call to action ("The shop is in our profile" or "Link in profile") is said {len(links)} times: say it exactly once, near the end')
    elif not short and times[B.index(links[0])] < 0.6 * total:
        Wn('the call to action comes before 60% of the episode: give the story first, then the offer')
    if not offer_t and not short:
        Wn('the price is never on screen: show it once (a badge, or a slide on the stage) when it is said')
    if not any('?' in x for x in S.get('end_lines', [])):
        Wn('end card asks no question: a question people can answer in one word brings comments')

    # 5. swearing
    bleeps = re.findall(r'\{([^}]+)\}', allsay)
    lo, hi = (1, 2) if short else (2, 4)
    if len(bleeps) < lo:
        Wn(f'{len(bleeps)} bleeped swears: the channel style has {lo}-{hi} per {"short" if short else "episode"}')
    if len(bleeps) > hi:
        E(f'{len(bleeps)} bleeps: {hi} at most, or they stop being funny and platforms limit reach')
    if re.search(r'\b(fuck\w*|motherfuck\w*|shit\w*|bullshit\w*|bitch\w*|dick(?:head|s)?|ass(?:hole|holes|es)?|damn\w*)\b',
                 re.sub(r'\{[^}]+\}', '', allsay), re.I):
        E('a swear word is not in {braces}: every swear must be bleeped')
    if NEVER.search(allsay):
        E('slur found: satire punches at the boss, hype and the agents themselves, never at groups of people')
    if b0.get('say') and '{' in b0['say']:
        Wn('bleep in the very first line: first frames get muted autoplay, a censor beep there is wasted')

    # 6. facts: every number said or shown must be a real one
    facts = set(S.get('facts', {}).values())
    shown = allsay + ' ' + ' '.join(str(b.get(k, '')) for b in B for k in ('badge', 'card', 'stamp')) + ' ' + \
        ' '.join(S.get('end_lines', [])) + ' ' + S.get('counter', '') + ' ' + hook
    nums = {int(x) for x in re.findall(r'\$?(\d+)', shown)}
    nums |= {v for w, v in NUM_WORDS.items() if re.search(r'\b' + w + r'\b', shown, re.I) and w not in ('one',)}
    for n in sorted(nums):
        if n not in facts:
            Wn(f'number {n} is not in "facts": check it is real (prices, sales, counts), or reword')
    if URL.search(shown):
        E('a web address is in the video: only "link in profile", never a URL')
    if 'sales' in S.get('facts', {}) and S['facts']['sales'] == 0 and re.search(r'(best.?sell|sold out|everyone|thousands)', shown, re.I):
        E('the episode claims popularity while real sales are 0')

    # 7. loop
    def kw(s):
        return {w for w in re.findall(r'[a-z]{4,}', s.lower())}
    if lines and not short and not (kw(lines[0]['say']) & kw(lines[-1]['say'])):
        Wn('last line does not echo the first: a callback to the opening makes the replay loop')

    print(f'estimated length: {total:.1f} s, beats: {len(B)}, lines: {len(lines)}, bleeps: {len(bleeps)}')
    for x in err:
        print('ERROR', x)
    for x in warn:
        print('WARN ', x)
    print('OK' if not err else f'{len(err)} error(s)')
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
