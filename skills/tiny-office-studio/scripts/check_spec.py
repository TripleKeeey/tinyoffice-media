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

TYPES = {'hook', 'office', 'list', 'stat', 'code', 'cta'}
BANNED = ['guaranteed', 'get rich', 'passive income', 'risk-free', 'risk free', 'overnight success',
          'make money fast', 'millionaire', 'no work required', 'easy money', '100% profit']
NUM = re.compile(r'\$?\d[\d,]*(?:\.\d+)?')
TIME = re.compile(r'\b\d{1,2}:\d{2}\s*(?:am|pm)?|\b\d{1,2}\s*(?:am|pm)\b', re.I)


def texts(scene):
    out = []
    for k in ('kicker', 'title', 'chip', 'caption', 'label', 'note', 'sub', 'prefix', 'suffix'):
        if isinstance(scene.get(k), str):
            out.append(scene[k])
    for it in scene.get('items', []) or []:
        out += [str(x) for x in (it if isinstance(it, (list, tuple)) else [it])]
    out += [str(x) for x in scene.get('lines', []) or []]
    return out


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
        if t == 'cta' and not sc.get('title'):
            errors.append(f'scene {i + 1}: cta needs a title')
        for tx in texts(sc):
            if len(tx) > 90:
                warnings.append(f'scene {i + 1}: text over 90 characters: "{tx[:40]}..."')
            low = tx.lower()
            for b in BANNED:
                if b in low:
                    errors.append(f'scene {i + 1}: "{b}" reads as an income promise; remove it')
    if scenes:
        if scenes[0].get('type') != 'hook':
            errors.append('the first scene must be a hook: the first 2 seconds decide if anyone stays')
        if scenes[-1].get('type') != 'cta':
            errors.append('the last scene must be a cta: one clear next step')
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
