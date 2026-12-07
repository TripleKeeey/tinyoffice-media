#!/usr/bin/env python3
"""Check a Tiny Office video spec before rendering.

Usage: python3 check_spec.py spec.json
Prints JSON: {"ok": bool, "seconds": float, "errors": [...], "warnings": [...]}
Exit code 1 when there are errors.

Why: a bad spec wastes a render and a bad video wastes a day of reach. The checks
mirror what makes short videos work (a short hook first, one clear call to action
last, 15-25 seconds) and what keeps the account safe (no invented numbers, no
income promises).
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

TYPES = {'hook', 'office', 'list', 'stat', 'code', 'chat', 'cta'}
HQ_AGENTS = {'content', 'planner', 'analyst', 'research', 'builder'}
BANNED = ['guaranteed', 'get rich', 'passive income', 'risk-free', 'risk free', 'overnight success',
          'make money fast', 'millionaire', 'no work required', 'easy money', '100% profit']
NUM = re.compile(r'\$?\d[\d,]*(?:\.\d+)?')
TIME = re.compile(r'\b\d{1,2}:\d{2}\s*(?:am|pm)?|\b\d{1,2}\s*(?:am|pm)\b', re.I)


def texts(scene):
    out = []
    for k in ('kicker', 'title', 'chip', 'caption', 'label', 'note', 'sub', 'prefix', 'suffix', 'say'):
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


def main(path):
    errors, warnings = [], []
    try:
        spec = json.load(open(path))
    except Exception as e:
        print(json.dumps({'ok': False, 'errors': [f'not valid JSON: {e}'], 'warnings': []}))
        return 1
    scenes = spec.get('scenes')
    if not isinstance(scenes, list) or not scenes:
        errors.append('spec needs a non-empty "scenes" list')
        scenes = []
    if scenes and not (4 <= len(scenes) <= 7):
        warnings.append(f'{len(scenes)} scenes; 4 to 6 usually work best')
    total = 0.0
    for i, sc in enumerate(scenes):
        t = sc.get('type')
        if t not in TYPES:
            errors.append(f'scene {i + 1}: unknown type {t!r} (use {", ".join(sorted(TYPES))})')
            continue
        d = sc.get('dur', 3)
        if not isinstance(d, (int, float)) or not (1.2 <= d <= 9):
            errors.append(f'scene {i + 1}: dur {d!r} must be a number between 1.2 and 9')
        else:
            total += d
        if t == 'hook':
            words = len(str(sc.get('title', '')).split())
            if not sc.get('title'):
                errors.append(f'scene {i + 1}: hook needs a title')
            elif words > 12:
                errors.append(f'scene {i + 1}: hook title has {words} words; keep it to 10 or fewer')
            elif words > 10:
                warnings.append(f'scene {i + 1}: hook title has {words} words; 10 or fewer reads faster')
            if len(str(sc.get('kicker', ''))) > 14:
                warnings.append(f'scene {i + 1}: kicker longer than 14 characters may crowd the pill')
        if t == 'list':
            items = sc.get('items') or []
            if not 1 <= len(items) <= 5:
                errors.append(f'scene {i + 1}: list needs 1 to 5 items')
            for it in items:
                txt = ' '.join(str(x) for x in (it if isinstance(it, (list, tuple)) else [it]))
                if len(txt) > 70:
                    warnings.append(f'scene {i + 1}: list item over 70 characters: "{txt[:40]}..."')
        if t == 'stat' and not isinstance(sc.get('value'), (int, float)):
            errors.append(f'scene {i + 1}: stat value must be a number')
        if t == 'code':
            lines = sc.get('lines') or []
            if not 1 <= len(lines) <= 8:
                errors.append(f'scene {i + 1}: code needs 1 to 8 lines')
            if any(len(str(l)) > 70 for l in lines):
                warnings.append(f'scene {i + 1}: a code line is over 70 characters and will wrap')
        if t == 'chat':
            items = sc.get('items') or []
            if not 1 <= len(items) <= 6:
                errors.append(f'scene {i + 1}: chat needs 1 to 6 messages')
            for it in items:
                if not (isinstance(it, (list, tuple)) and len(it) == 2 and str(it[1]).strip()):
                    errors.append(f'scene {i + 1}: each chat message is [agent, text]')
                    continue
                if str(it[0]).lower() not in HQ_AGENTS:
                    errors.append(f'scene {i + 1}: "{str(it[0])[:20]}" is not one of our agents; chat lines are real words from our agents\' reports only')
                if len(str(it[1])) > 80:
                    warnings.append(f'scene {i + 1}: chat message over 80 characters: "{str(it[1])[:40]}..."')
        if t == 'cta' and not sc.get('title'):
            errors.append(f'scene {i + 1}: cta needs a title')
        for tx in texts(sc):
            if len(tx) > 90:
                warnings.append(f'scene {i + 1}: text over 90 characters: "{tx[:40]}..."')
            for prob in link_problems(tx):
                errors.append(f'scene {i + 1}: {prob}')
            low = clean(tx).lower()
            for b in BANNED:
                if b in low:
                    errors.append(f'scene {i + 1}: "{b}" reads as an income promise; remove it')
    if scenes:
        if scenes[0].get('type') != 'hook':
            errors.append('the first scene must be a hook: the first 2 seconds decide if anyone stays')
        if scenes[-1].get('type') != 'cta':
            errors.append('the last scene must be a cta: one clear next step')
    voices = {'alba', 'af_heart', 'af_bella', 'am_michael', 'am_puck', 'bf_emma'}
    if 'voice' in spec and spec['voice'] not in voices:
        errors.append(f'voice must be one of {sorted(voices)}')
    spoken = 0.0
    for i, sc in enumerate(scenes):
        say = sc.get('say')
        if say is None:
            continue
        if not isinstance(say, str) or not say.strip():
            errors.append(f'scene {i + 1}: "say" must be a non-empty string')
            continue
        words = len(say.split()); need = words / 2.7 + 0.7
        spoken += max(float(sc.get('dur', 3)) if isinstance(sc.get('dur', 3), (int, float)) else 3, need)
        if sc.get('type') == 'hook' and words > 16:
            errors.append(f'scene {i + 1}: the spoken hook has {words} words; it must land in about 4 seconds (14 or fewer)')
        elif sc.get('type') == 'hook' and words > 14:
            warnings.append(f'scene {i + 1}: the spoken hook has {words} words; 14 or fewer lands faster')
        if re.search(r'\b(?:two|three|four|five|six|seven|eight|nine|ten|hundred|thousand)\b', say, re.I) and facts_has_numbers(spec):
            warnings.append(f'scene {i + 1}: write numbers in "say" as digits, so they can be checked against facts')
    if spoken:
        rest = sum(float(sc.get('dur', 3)) for sc in scenes if sc.get('say') is None and isinstance(sc.get('dur', 3), (int, float)))
        est = spoken + rest
        if est > 32:
            errors.append(f'with the voice the video runs about {est:.0f}s; shorten the "say" lines (target 15 to 25)')
        elif est > 26:
            warnings.append(f'with the voice the video runs about {est:.0f}s; 15 to 25 seconds is the target')
    if 'theme' in spec and not (isinstance(spec['theme'], int) and not isinstance(spec['theme'], bool) and 0 <= spec['theme'] <= 3):
        errors.append('theme must be 0, 1, 2 or 3 (or left out: it rotates with the seed)')
    if total and not (12 <= total <= 30):
        errors.append(f'total {total:.1f}s; keep it between 15 and 25 seconds')
    elif total and not (15 <= total <= 25):
        warnings.append(f'total {total:.1f}s; 15 to 25 seconds is the target')

    # every number on screen should come from spec["facts"] (real data) or be the day number
    facts = spec.get('facts') or {}
    allowed = set()
    for v in list(facts.values()) + [spec.get('seed')]:
        n = norm(v)
        if n is not None:
            allowed.add(n)
    for i, sc in enumerate(scenes):
        found = []
        for tx in texts(sc):
            for m in NUM.findall(TIME.sub(' ', tx)):
                # small plain numbers (steps, counts like "3 agents") are fine; money and bigger numbers must be real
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
    out = {'ok': not errors, 'seconds': round(total, 1), 'errors': errors, 'warnings': warnings}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
