#!/usr/bin/env python3
"""Lint a TinyOfficeLab episode script before rendering.

python3 check_episode.py EPISODE.json [--platform tiktok|youtube|instagram]

ERROR = fix before render. WARN = think, fix if it makes the episode better.
Timing is estimated from words (about 3.3 spoken words a second at speed 1.12, plus pauses).
"""
import argparse, json, re, sys

NUM_WORDS = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8,
             'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'fifteen': 15, 'nineteen': 19, 'twenty': 20,
             'fifty': 50, 'hundred': 100, 'thousand': 1000}
# words that are never bleeped jokes: slurs and attacks on protected groups. Keep the satire punching up.
NEVER = re.compile(r'\b(retard\w*|fag\w*|nigg\w*|tranny|spic|chink|kike|whore)\b', re.I)
CTA_LINK = re.compile(r'link in (the )?(profile|bio)', re.I)
URL = re.compile(r'(https?://|www\.|\.com\b|\.ai\b|gumroad)', re.I)


def est(b, speed):
    if b.get('endcard'):
        return b.get('hold', 2.2)
    say = b.get('say', '')
    words = len(re.sub(r'\{[^}]+\}', 'x', say).split())
    stops = len(re.findall(r'[.?!:]', say))
    return max(0.8, words / (3.3 * speed / 1.12) + 0.12 * stops + 0.14 + 0.45 * say.count('{'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script')
    ap.add_argument('--platform', default='youtube')
    a = ap.parse_args()
    S = json.load(open(a.script))
    B = S['beats']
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
    if not any(off <= 0.1 for off, _ in b0.get('fx', [])):
        E('beat 1 has no sound at 0.0-0.1 s: open on a hit, not on silence')
    if b0.get('stamp') and b0.get('stamp_at', 0.12) > 0.05:
        Wn('beat 1 stamp appears after the first frame: set "stamp_at": 0 so the cover frame shows it')
    if len(b0.get('say', '').split()) > 7:
        E('first line is longer than 7 words: the conflict must land in the first 2 seconds')
    if est(b0, speed) + est(B[1], speed) > 3.6 if len(B) > 1 else False:
        Wn('first two lines run past 3.5 s: the hook exchange should be done by then')

    # 2. length and pace
    if total > 48:
        E(f'estimated length {total:.0f} s: cut to 30-45 s (cut a whole joke, not words inside jokes)')
    elif total > 45:
        Wn(f'estimated length {total:.0f} s: aim for 30-45 s')
    elif total < 22:
        Wn(f'estimated length {total:.0f} s: under 22 s leaves no room for the offer')
    long = [b['say'] for b in lines if len(b['say'].split()) > 13]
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
    if not cards:
        E('no re-hook "card": add one turn of the story at 35-55% of the length ("Then they checked the bank")')
    elif not any(0.3 * total <= t0 <= 0.6 * total for t0, _ in cards):
        Wn(f're-hook card at {cards[0][0]:.0f} s: move it to {0.3 * total:.0f}-{0.6 * total:.0f} s')

    # 4. offer and CTA
    offer_t = [t0 for b, t0 in zip(B, times) if b.get('badge') and '$' in b['badge']]
    links = [b for b in lines if CTA_LINK.search(b['say'])]
    if a.platform == 'tiktok':
        if links:
            E('TikTok has no link in the profile yet: replace "link in profile" with "follow for day N"')
        if not re.search(r'follow', allsay + ' '.join(S.get('end_lines', [])), re.I):
            E('TikTok version has no "follow" call')
    else:
        if len(links) != 1:
            E(f'"link in profile" is said {len(links)} times: say it exactly once, near the end')
        elif times[B.index(links[0])] < 0.6 * total:
            Wn('the link call comes before 60% of the episode: give the story first, then the offer')
    if not offer_t:
        Wn('no price badge: show the price on screen once when it is said')
    if not any('?' in x for x in S.get('end_lines', [])):
        Wn('end card asks no question: a question people can answer in one word brings comments')

    # 5. swearing
    bleeps = re.findall(r'\{([^}]+)\}', allsay)
    if not bleeps:
        Wn('no bleeped swear: the channel style has 1-3 per episode')
    if len(bleeps) > 3:
        E(f'{len(bleeps)} bleeps: 3 at most, or they stop being funny and platforms limit reach')
    if re.search(r'\b(fuck|shit|bitch|dick|ass|damn)\w*', re.sub(r'\{[^}]+\}', '', allsay), re.I):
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
    if lines and not (kw(lines[0]['say']) & kw(lines[-1]['say'])):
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
