#!/usr/bin/env python3
"""Check a TinyOfficeLab video spec before rendering.

Usage: python3 check_spec.py spec.json
Prints JSON: {"ok": bool, "seconds": float, "errors": [...], "warnings": [...]}
Exit code 1 when there are errors.

Why: a bad spec wastes a render and a bad video wastes a day of reach. The checks
mirror what makes short videos work (a hook that is on screen from frame 0, short beats,
one clear call to action last, 12-26 seconds) and what keeps the account safe (no
invented numbers, no income promises, no links). Rules: references/pacing.md, references/series.md.
"""
import json, re, sys
import unicodedata

# --- public-text safety: shared logic, kept identical in tiny-office-studio/scripts/check_spec.py ---
HIDDEN = re.compile('[\u00ad\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]')
NONLATIN = re.compile('[\u0370-\u03ff\u0400-\u04ff]')
CONFUSABLE = str.maketrans({'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'у': 'y', 'х': 'x', 'і': 'i', 'ј': 'j',
                            'ѕ': 's', 'ԁ': 'd', 'ӏ': 'l', 'ο': 'o', 'α': 'a', 'ε': 'e', 'ι': 'i', 'κ': 'k', 'ν': 'v',
                            'τ': 't', 'ρ': 'p', 'А': 'A', 'В': 'B', 'Е': 'E', 'К': 'K', 'М': 'M', 'Н': 'H', 'О': 'O',
                            'Р': 'P', 'С': 'C', 'Т': 'T', 'Х': 'X'})
TLD = r'(?:com|io|ai|co|net|org|gg|me|app|ly|ee|link|shop|store|xyz|info|biz|site|online|to|so|tv|us)'
SAFE_DOMAINS = {'claude.ai', 'claude.com', 'anthropic.com', 'support.claude.com'}
URL_RE = re.compile(r'(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.' + TLD + r'\b(?:/\S*)?', re.I)
OBF_RE = re.compile(r'\b[\w-]+\s*(?:\[\.\]|\(\.\)|\{\.\}|\(dot\)|\[dot\]|\s+dot\s+)\s*' + TLD + r'\b'
                    r'|\b[\w-]+\s+\.\s+(?:com|net|org|ly|io|ai|me|gg|app)\b', re.I)
SHORT_RE = re.compile(r'\b(?:bit\s*\.?\s*ly|t\s*\.\s*me|wa\s*\.\s*me|linktr\s*\.?\s*ee|tinyurl|goo\s*\.\s*gl|cutt\s*\.\s*ly|paypal\s*\.\s*me)\b', re.I)
EMAIL_RE = re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b')
PHONE_RE = re.compile(r'(?:\+?\d[\s().-]{0,3}){9,}\d')


def clean(text):
    """What a reader sees: compatibility forms folded, hidden characters dropped, look-alike letters mapped."""
    return HIDDEN.sub('', unicodedata.normalize('NFKC', text)).translate(CONFUSABLE)


def link_problems(raw):
    """Links, contacts and tricks that must never appear in short public text."""
    found = []
    if HIDDEN.search(raw):
        found.append('hidden characters (zero-width or direction marks): possible tampering')
    if NONLATIN.search(raw):
        found.append('Cyrillic or Greek letters in English text: look-alike letters can hide words and links')
    text = clean(raw)
    for m in URL_RE.finditer(text):
        dom = re.sub(r'^(?:https?://)?(?:www\.)?', '', m.group(0).lower()).split('/')[0].rstrip('.,;:!?)')
        if dom not in SAFE_DOMAINS or m.group(0).lower().startswith(('http', 'www')):
            found.append(f'a link "{m.group(0)[:40]}": banned in public text')
    for rx, what in ((OBF_RE, 'a disguised link'), (SHORT_RE, 'a link shortener'), (EMAIL_RE, 'an email address'),
                     (PHONE_RE, 'a phone number')):
        m = rx.search(text)
        if m:
            found.append(f'{what} "{m.group(0)[:40]}": banned in public text')
    return found
# --- end public-text safety ---

TYPES = {'offer', 'team', 'hook', 'talk', 'intro', 'moment', 'card', 'slam', 'list', 'check', 'notif', 'stat', 'code', 'chat', 'office', 'cta'}
FIRST = {'team', 'hook', 'talk', 'slam', 'intro'}
HQ_AGENTS = {'content', 'planner', 'analyst', 'research', 'builder'}
KIT_AGENTS = {'chief', 'inbox', 'sales', 'marketing', 'finance', 'ops', 'coach', 'network'}
CAST = HQ_AGENTS | KIT_AGENTS
WHO = CAST | {'human'}
ACTIONS = {'flash', 'post', 'check', 'alarm', 'chart', 'stamp', 'magnify', 'tabs', 'hammer', 'ship', 'type', 'mail', 'coins', 'megaphone'}
VOICES = {'alba', 'af_heart'}
BASE = {'offer': 3.0, 'team': 1.9, 'hook': 1.8, 'talk': 1.2, 'intro': 1.15, 'moment': 0.9, 'card': 1.5, 'slam': 0.9, 'list': 2.0, 'check': 1.8,
        'notif': 1.8, 'stat': 1.6, 'code': 2.2, 'chat': 2.0, 'office': 1.3, 'cta': 1.9}
BANNED = ['guaranteed', 'get rich', 'passive income', 'risk-free', 'risk free', 'overnight success',
          'make money fast', 'millionaire', 'no work required', 'easy money', '100% profit']
NUM = re.compile(r'\$?\d[\d,]*(?:\.\d+)?')
TIME = re.compile(r'\b\d{1,2}:\d{2}\s*(?:am|pm)?|\b\d{1,2}\s*(?:am|pm)\b', re.I)


def texts(scene):
    out = []
    for k in ('kicker', 'title', 'chip', 'caption', 'label', 'note', 'sub', 'prefix', 'suffix', 'say', 'name', 'tag',
              'text', 'role', 'foot', 'nick', 'line', 'price'):
        if isinstance(scene.get(k), str):
            out.append(scene[k])
    for it in scene.get('items', []) or []:
        out += [str(x) for x in (it if isinstance(it, (list, tuple)) else [it])]
    out += [str(x) for x in scene.get('lines', []) or []]
    return out


def facts_has_numbers(spec):
    return any(isinstance(v, (int, float)) for v in (spec.get('facts') or {}).values())


def norm(n):
    try:
        return float(str(n).replace('$', '').replace(',', ''))
    except ValueError:
        return None


def spoken(sc):
    say = sc.get('say')
    return say if isinstance(say, str) and say.strip() else ''


def main(path):
    errors, warnings = [], []
    try:
        spec = json.load(open(path))
        assert isinstance(spec, dict)
    except Exception as e:
        print(json.dumps({'ok': False, 'errors': [f'not a valid JSON object: {type(e).__name__}'], 'warnings': []}))
        return 1
    scenes = spec.get('scenes')
    if not isinstance(scenes, list) or not scenes:
        errors.append('spec needs a non-empty "scenes" list')
        scenes = []
    scenes = [sc if isinstance(sc, dict) else {} for sc in scenes]
    if scenes and len(scenes) < 6:
        warnings.append(f'{len(scenes)} beats; 8 to 18 short beats keep the picture changing')
    if len(scenes) > 26:
        errors.append(f'{len(scenes)} beats; 26 at most')
    for i, sc in enumerate(scenes):
        t = sc.get('type'); n = i + 1
        if t not in TYPES:
            errors.append(f'scene {n}: unknown type {t!r} (use {", ".join(sorted(TYPES))})')
            continue
        d = sc.get('dur')
        if d is not None and (not isinstance(d, (int, float)) or isinstance(d, bool) or not (0.4 <= d <= 4)):
            errors.append(f'scene {n}: dur {d!r} must be a number from 0.4 to 4 (short beats; the voice stretches them when needed)')
        elif isinstance(d, (int, float)) and d > 3:
            warnings.append(f'scene {n}: dur {d}s; beats over 3 seconds feel slow')
        ag = sc.get('agent')
        if t in ('intro', 'moment') and ag not in CAST:
            errors.append(f'scene {n}: {t} needs "agent", one of {", ".join(sorted(CAST))}')
        if t == 'talk':
            if ag not in WHO:
                errors.append(f'scene {n}: talk needs "agent" (who talks): one of our agents or "human"')
            if sc.get('to') is not None and sc.get('to') not in WHO:
                errors.append(f'scene {n}: "to" must be one of our agents or "human"')
            if not (sc.get('line') or sc.get('title') or spoken(sc)):
                errors.append(f'scene {n}: a talk beat needs the character\'s "line" (its speech bubble), or the frame-0 "title" with the narrator\'s "say"')
        if sc.get('line') is not None:
            line = str(sc.get('line', ''))
            wl = len(line.split())
            if t != 'talk':
                errors.append(f'scene {n}: "line" (a speech bubble) belongs on a talk beat')
            if sc.get('title'):
                errors.append(f'scene {n}: a beat has the title or a bubble line, not both: put the line on the next beat')
            if spoken(sc):
                errors.append(f'scene {n}: a beat has the narrator ("say") or a character\'s bubble ("line"), not both: they would talk over each other')
            if wl > 10 or len(line) > 56:
                errors.append(f'scene {n}: bubble line has {wl} words; 8 or fewer (people read it in about a second)')
            elif wl > 8:
                warnings.append(f'scene {n}: bubble line has {wl} words; 8 or fewer reads faster')
        if t == 'intro':
            if len(str(sc.get('name', ''))) > 16:
                errors.append(f'scene {n}: intro name longer than 16 characters')
            if len(str(sc.get('tag', ''))) > 40:
                warnings.append(f'scene {n}: intro tag over 40 characters will crowd the pill')
        if t == 'moment' and sc.get('action') is not None and sc.get('action') not in ACTIONS:
            errors.append(f'scene {n}: action must be one of {", ".join(sorted(ACTIONS))}')
        if t == 'card':
            items = sc.get('items') or []
            if ag is None:
                rows = [it for it in items if isinstance(it, (list, tuple)) and len(it) == 2]
                if not 1 <= len(rows) <= 5 or len(rows) != len(items):
                    errors.append(f'scene {n}: a team card needs 1 to 5 items, each [agent, what it does]')
                for it in rows:
                    if str(it[0]).lower() not in CAST:
                        errors.append(f'scene {n}: "{str(it[0])[:20]}" is not one of our agents')
            elif ag not in CAST:
                errors.append(f'scene {n}: card "agent" must be one of {", ".join(sorted(CAST))} (or leave it out for a team card)')
            elif not 1 <= len(items) <= 4:
                errors.append(f'scene {n}: an agent card needs 1 to 4 items: what it does for the owner')
            for it in items:
                txt = ' '.join(str(x) for x in (it if isinstance(it, (list, tuple)) else [it]))
                if len(txt) > 46:
                    warnings.append(f'scene {n}: card item over 46 characters: "{txt[:40]}..."')
        if t == 'slam' and not (1 <= len(str(sc.get('text', ''))) <= 24):
            errors.append(f'scene {n}: slam needs "text" of 1 to 24 characters')
        if t in ('team', 'cta') and sc.get('agents') is not None:
            if not isinstance(sc['agents'], list) or any(a not in CAST for a in sc['agents']):
                errors.append(f'scene {n}: "agents" lists our agents only')
        if t == 'hook':
            words = len(str(sc.get('title', '')).split())
            if not sc.get('title'):
                errors.append(f'scene {n}: hook needs a title')
            elif words > 12:
                errors.append(f'scene {n}: hook title has {words} words; keep it to 10 or fewer')
        if t in ('team', 'talk') and i == 0 and sc.get('title') and len(str(sc['title']).split()) > 10:
            warnings.append(f'scene {n}: the opening title has {len(str(sc["title"]).split())} words; 10 or fewer reads in a second')
        if t in ('list', 'check'):
            items = sc.get('items') or []
            if not 1 <= len(items) <= 5:
                errors.append(f'scene {n}: {t} needs 1 to 5 items')
        if t == 'stat' and not isinstance(sc.get('value'), (int, float)):
            errors.append(f'scene {n}: stat value must be a number')
        if t == 'code':
            lines = sc.get('lines') or []
            if not 1 <= len(lines) <= 8:
                errors.append(f'scene {n}: code needs 1 to 8 lines')
        if t in ('chat', 'notif'):
            items = sc.get('items') or []
            if not 1 <= len(items) <= 4:
                errors.append(f'scene {n}: {t} needs 1 to 4 messages')
            for it in items:
                if not (isinstance(it, (list, tuple)) and len(it) == 2 and str(it[1]).strip()):
                    errors.append(f'scene {n}: each {t} message is [agent, text]')
                    continue
                if str(it[0]).lower() not in HQ_AGENTS:
                    errors.append(f'scene {n}: "{str(it[0])[:20]}" is not one of our agents; {t} lines are real words or events from our agents\' reports only')
        if t == 'cta' and not sc.get('title'):
            errors.append(f'scene {n}: cta needs a title')
        if sc.get('speaker') is not None:
            warnings.append(f'scene {n}: "speaker" is ignored: the narrator speaks every "say"; characters speak in bubbles ("line" on a talk beat)')
        for tx in texts(sc):
            if len(tx) > 90:
                warnings.append(f'scene {n}: text over 90 characters: "{tx[:40]}..."')
            for prob in link_problems(tx):
                errors.append(f'scene {n}: {prob}')
            low = clean(tx).lower()
            for b in BANNED:
                if b in low:
                    errors.append(f'scene {n}: "{b}" reads as an income promise; remove it')
    for i, sc in enumerate(scenes):
        if sc.get('type') == 'intro' and not any(x.get('type') == 'card' and x.get('agent') == sc.get('agent') for x in scenes[i + 1:i + 5]):
            errors.append(f'scene {i + 1}: an intro ends on that agent\'s card (what it does for the viewer) within the next 4 beats')
    ep, nxt = spec.get('episode'), spec.get('next')
    if not (isinstance(ep, int) and not isinstance(ep, bool) and ep >= 1):
        errors.append('spec needs "episode": this video\'s number in the series (1 + the videos posted before it, one per slot)')
    if nxt not in ('today', 'tomorrow'):
        errors.append('spec needs "next": "today" if another slot posts later today, else "tomorrow" (3 videos a day: never promise "tomorrow" when one comes today)')
    for i, sc in enumerate(scenes):
        kick = str(sc.get('kicker', '')).lower() if sc.get('type') == 'cta' else ''
        allsay = (kick + ' ' + (spoken(sc).lower() if sc.get('type') == 'cta' else ''))
        if nxt == 'today' and re.search(r'tomorrow', allsay):
            errors.append(f'scene {i + 1}: says "tomorrow" but the next episode comes later today ("next": "today")')
        if nxt == 'tomorrow' and re.search(r'later today|tonight|in a few hours', allsay):
            errors.append(f'scene {i + 1}: promises an episode today but "next" is "tomorrow"')
    first_says = [spoken(sc) for sc in scenes[:2] if spoken(sc)]
    if scenes and not any(re.search(r'\bai\b|agent', x, re.I) for x in first_says):
        errors.append('the narrator must say what this is in the first 2 beats: a "say" that mentions the AI agents (a cold viewer needs the premise at once)')

    # the offer: every video says what TinyOfficeLab is, one thing it does for the viewer, and how to try it
    alltext = ' '.join(tx for sc in scenes for tx in texts(sc)).lower()
    if scenes and not re.search(r'tinyofficelab|tiny office|12 agents|your (own )?(ai )?(office|team)|the (same )?team', alltext):
        errors.append('no beat says what we sell: name TinyOfficeLab, "12 agents" or "the same team for your business" at least once')
    if scenes and not re.search(r'\byour\b|\bfor you\b', alltext):
        errors.append('no beat speaks to the viewer: one line must say what an agent does for *your* business')
    if scenes and not re.search(r'link in profile|follow for|try (it|the team)|\$\d', alltext):
        errors.append('no invitation to try: the cta needs "Link in profile" (or a follow cta) and the price')
    if scenes:
        if scenes[0].get('type') not in FIRST:
            errors.append('the first beat must show the hook from frame 0: team, hook, talk, slam or intro')
        if scenes[-1].get('type') != 'cta':
            errors.append('the last beat must be a cta: one clear next step')
    if 'voice' in spec and spec['voice'] not in VOICES:
        errors.append(f'voice must be one of {sorted(VOICES)}')
    if 'theme' in spec and not (isinstance(spec['theme'], int) and not isinstance(spec['theme'], bool) and 0 <= spec['theme'] <= 3):
        errors.append('theme must be 0, 1, 2 or 3 (or left out: it rotates with the seed)')
    # estimated length: beats, stretched by the voice of each span (a "say" covers the beats after it without one)
    est, i = 0.0, 0
    while i < len(scenes):
        j = i + 1
        while j < len(scenes) and not spoken(scenes[j]) and not scenes[j].get('line'):
            j += 1
        beats = sum(float(sc['dur']) if isinstance(sc.get('dur'), (int, float)) and not isinstance(sc.get('dur'), bool)
                    else BASE.get(sc.get('type'), 1.5) for sc in scenes[i:j])
        say = spoken(scenes[i])
        voice = len(say.split()) / 2.7 + 0.35 if say else 0.0
        if scenes[i].get('line') and scenes[i].get('type') == 'talk':
            beats = max(beats, 0.8 + 0.22 * len(str(scenes[i]['line']).split()))
        est += max(beats, voice); i = j
    for i, sc in enumerate(scenes):
        say = spoken(sc)
        if not say:
            continue
        words = len(say.split())
        if i == 0 and words > 16:
            errors.append(f'scene 1: the narrator\'s first line has {words} words; it must land in about 3 seconds (12 or fewer)')
        elif i == 0 and words > 12:
            warnings.append(f'scene 1: the narrator\'s first line has {words} words; 12 or fewer lands faster')
        elif words > 18:
            errors.append(f'scene {i + 1}: "say" has {words} words; one beat says one short thing (14 or fewer)')
        elif words > 14:
            warnings.append(f'scene {i + 1}: "say" has {words} words; 14 or fewer keeps the cuts fast')
        if re.search(r'\b(?:two|three|four|five|six|seven|eight|nine|ten|hundred|thousand)\b', say, re.I) and facts_has_numbers(spec):
            warnings.append(f'scene {i + 1}: write numbers in "say" as digits, so they can be checked against facts')
    if scenes and est > 60:
        errors.append(f'the video runs about {est:.0f}s; cut lines or beats (episodes 20 to 35 s; a team pilot up to 45 s)')
    elif scenes and est > 45:
        warnings.append(f'the video runs about {est:.0f}s; episodes run 20 to 35 s, a team pilot up to 45 s')
    elif scenes and est < 9:
        warnings.append(f'the video runs about {est:.0f}s; under 10 seconds rarely tells a story')

    # every number on screen should come from spec["facts"] (real data) or be the day number
    facts = spec.get('facts') or {}
    allowed = set()
    ep = spec.get('episode') if isinstance(spec.get('episode'), int) and not isinstance(spec.get('episode'), bool) else None
    for v in list(facts.values()) + [spec.get('seed')] + ([ep, ep + 1] if ep else []):
        n = norm(v)
        if n is not None:
            allowed.add(n)
    for i, sc in enumerate(scenes):
        found = []
        for tx in texts(sc):
            for m in NUM.findall(TIME.sub(' ', tx)):
                if m.startswith('$') or (norm(m) or 0) > 12:
                    found.append(norm(m))
        if sc.get('type') == 'stat' and isinstance(sc.get('value'), (int, float)):
            found.append(float(sc['value']))
        for n in found:
            if n is None or n in allowed:
                continue
            if not facts:
                warnings.append(f'scene {i + 1}: the number {n:g} is on screen but the spec has no "facts"; add the real values you used')
            else:
                warnings.append(f'scene {i + 1}: the number {n:g} is not in "facts"; check that it is real')
    out = {'ok': not errors, 'seconds': round(est, 1), 'errors': errors, 'warnings': warnings}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
