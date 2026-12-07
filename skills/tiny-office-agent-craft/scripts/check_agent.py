#!/usr/bin/env python3
"""Lint a TinyOfficeLab agent file before it ships (the Builder's free agent of the week, or a kit agent).
Usage: python3 check_agent.py agents/free-02-<key>.md
Prints JSON {"ok", "errors", "warnings", "words"}; exit 1 on errors.
Checks the shift anatomy, the safety rules every unattended agent needs, the buyer's placeholders,
and the public-file rules (no links, contacts, secrets or instruction-like text).
"""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
_gs = importlib.util.spec_from_file_location('guard', os.path.join(HERE, '..', '..', 'tiny-office-hq', 'scripts', 'guard.py'))
guard = importlib.util.module_from_spec(_gs); _gs.loader.exec_module(guard)

SECTIONS = ['YOUR OFFICE', 'START OF SHIFT', 'YOUR JOB', 'END OF SHIFT', 'RULES']
PLACEHOLDERS = ['{{SLUG}}', '{{BUSINESS}}', '{{OWNER}}', '{{LANG}}', '{{TZ}}']
NEEDS = [
    (r'(?i)nobody is watching|do not ask questions|never ask', 'say the run is unattended and the agent must not ask questions'),
    (r'(?i)never send[^.\n]*post[^.\n]*buy[^.\n]*delete', 'ban outward actions: "Never send ..., post, buy, pay, or delete anything outside the office database"'),
    (r'(?i)never invent', 'ban invented numbers, names and links'),
    (r'"status"\s*:\s*"working"', 'set status "working" at the start (dashboard heartbeat)'),
    (r'"status"\s*:\s*"idle"', 'set status "idle" and lastRun at the end'),
    (r'(?i)always, even on a quiet day', 'write one report every shift, even on a quiet day'),
]


def main(path):
    errors, warnings = [], []
    try:
        text = open(path, encoding='utf-8').read()
    except Exception as e:
        print(json.dumps({'ok': False, 'errors': [f'cannot read: {type(e).__name__}'], 'warnings': []})); return 1
    lines = text.splitlines()
    if not lines or not re.match(r'# TinyOfficeLab agent: \S', lines[0]):
        errors.append('first line must be "# TinyOfficeLab agent: <Name>"')
    key = re.search(r'(?m)^Key: ([a-z0-9-]{2,40})$', text)
    if not key:
        errors.append('header needs "Key: <lowercase-key>"')
    for field in ('Role (for the Command Center): ', 'Color: #', 'Default shift: ', 'Report kind: '):
        if not re.search(r'(?m)^' + re.escape(field), text):
            errors.append(f'header needs "{field.strip()}"')
    if not re.search(r'(?m)^Color: #[0-9a-fA-F]{6}$', text):
        errors.append('Color must be a #rrggbb hex value')
    if '---- copy everything below into the scheduled task ----' not in text:
        errors.append('missing the separator line "---- copy everything below into the scheduled task ----"')
    pos = []
    for s in SECTIONS:
        m = re.search(r'(?m)^' + re.escape(s) + r'\b', text)
        if not m:
            errors.append(f'missing section {s}')
        else:
            pos.append(m.start())
    if len(pos) == len(SECTIONS) and pos != sorted(pos):
        errors.append('sections must come in this order: ' + ', '.join(SECTIONS))
    for p in PLACEHOLDERS:
        if p not in text:
            errors.append(f'missing placeholder {p} (the buyer\'s setup fills it in)')
    for rx, why in NEEDS:
        if not re.search(rx, text):
            errors.append('safety: ' + why)
    if key and not re.search(r'reports/' + re.escape(key.group(1)) + r'-YYYYMMDD-HHMM', text):
        errors.append(f'the report id must be reports/{key.group(1)}-YYYYMMDD-HHMM (unique per shift, never overwritten)')
    body = text.replace('{{', '').replace('}}', '')
    if guard.URLISH.search(body):
        errors.append(f'link "{guard.URLISH.search(body).group(0)[:40]}": public agent files carry no links')
    if guard.EMAIL.search(body):
        errors.append('an email address: public agent files carry no contacts')
    for rx, what in guard.SECRETS:
        if re.search(rx, text):
            errors.append(f'looks like a secret ({what})')
    for rx in guard.INJECTION:
        if re.search(rx, text):
            errors.append('instruction-like text that could be abused: ' + rx)
    words = len(re.findall(r'\S+', text))
    if not 250 <= words <= 1200:
        errors.append(f'{words} words; keep an agent between 300 and 900 words')
    elif not 300 <= words <= 900:
        warnings.append(f'{words} words; 300 to 900 reads best')
    if re.search(r'(?i)at most \d+', text) is None:
        warnings.append('no "at most N" limit anywhere: bound tasks, items or tries so a shift can\'t run away')
    if re.search(r'(?i)two (?:failed )?tries|never loop', text) is None:
        warnings.append('say what to do after failures ("two tries, then report; never loop")')
    print(json.dumps({'ok': not errors, 'errors': errors, 'warnings': warnings, 'words': words}, ensure_ascii=False, indent=1))
    return 1 if errors else 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
