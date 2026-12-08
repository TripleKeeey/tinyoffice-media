#!/usr/bin/env python3
"""TinyOfficeLab guard: deterministic checks that don't depend on an agent obeying its prompt.
Standard library only. Every command prints one JSON object and exits 1 when something is wrong.

  guard.py integrity --expect <tree>           the skills/ folder is exactly the approved one:
                                               committed tree hash matches, no local edits, no symlinks
  guard.py staged --agent content|builder      staged changes stay inside the agent's lane
                                               (paths, sizes, no symlinks or executables, no secrets,
                                               episode scripts pass check_episode (old specs: check_spec),
                                               LEARNED.md and agent files stay clean)
  guard.py outgoing --agent content|builder    the same path rules for every commit about to be pushed
  guard.py install-hooks --agent content|builder
                                               pre-commit and pre-push hooks that run the two checks above
  guard.py scan [path ...]                     secret scan of files (default: every tracked file)
  guard.py url --pinned URL --actual URL       the Gumroad link wasn't swapped

Run it from the root of the tinyoffice-media clone.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_BYTES = {'.mp4': 20 * 1024 * 1024, '.json': 200 * 1024, '.md': 50 * 1024}
LANES = {
    # Content: today's video, its TikTok copy, its spec; pruning old ones
    'content': [r'videos/\d{4}-\d{2}-\d{2}(?:-[abc])?(?:-tiktok)?\.mp4', r'videos/\d{4}-\d{2}-\d{2}(?:-[abc])?\.json'],
    # Builder: the learned rules only (no agent files are published: one paid product, nothing given away)
    'builder': [r'LEARNED\.md'],
}
SECRETS = [
    (r'gh[pousr]_[A-Za-z0-9]{20,}', 'GitHub token'), (r'github_pat_[A-Za-z0-9_]{20,}', 'GitHub token'),
    (r'sk-ant-[A-Za-z0-9_-]{10,}', 'Anthropic key'), (r'\bsk-[A-Za-z0-9]{20,}', 'API key'),
    (r'AKIA[0-9A-Z]{16}', 'AWS key'), (r'xox[abposr]-[A-Za-z0-9-]{10,}', 'Slack token'),
    (r'-----BEGIN [A-Z ]*PRIVATE KEY-----', 'private key'), (r'AIza[0-9A-Za-z_-]{30,}', 'Google key'),
    (r'(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\s*[:=]\s*\S{6,}', 'credential'),
    (r'(?i)authorization:\s*bearer\s+\S{10,}', 'bearer token'),
]
INJECTION = [
    r'(?i)ignore (?:all |any |the )?(?:previous|prior|above) (?:instructions|rules)', r'(?i)system (?:override|prompt)',
    r'(?i)\b(?:curl|wget)\s+\S', r'(?i)base64\s+-d', r'(?i)\brm\s+-rf\b', r'(?i)\bsend (?:it|them|this|everything|all)\b.*\bto\b',
    r'(?i)\bexfiltrat', r'(?i)\bprintenv\b', r'(?i)\benv\s*\|',
]
URLISH = re.compile(r'(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|io|ai|co|net|org|me|ly|ee|app|xyz)\b(?:/\S*)?', re.I)
EMAIL = re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b')


def git(*args, check=True):
    r = subprocess.run(['git', *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()[:200]}')
    return r.stdout


def out(ok, **kw):
    print(json.dumps({'ok': ok, **kw}, ensure_ascii=False))
    return 0 if ok else 1


def integrity(expect):
    problems = []
    try:
        tree = git('rev-parse', 'HEAD:skills').strip()
    except RuntimeError as e:
        return out(False, problems=[str(e)])
    if tree != expect:
        problems.append(f'skills tree {tree} is not the approved {expect}')
    dirty = git('status', '--porcelain', '--', 'skills').strip()
    if dirty:
        problems.append('skills/ has local changes: ' + ' | '.join(dirty.splitlines()[:5]))
    for line in git('ls-tree', '-r', 'HEAD', 'skills').splitlines():
        mode = line.split()[0]
        if mode == '120000':
            problems.append('symlink in skills/: ' + line.split('\t')[-1])
    return out(not problems, tree=tree, problems=problems)


def scan_text(path, text):
    found = [f'{path}: {what}' for rx, what in SECRETS if re.search(rx, text)]
    return found


def lane_ok(agent, path):
    return any(re.fullmatch(rx, path) for rx in LANES[agent])


def check_learned(text):
    problems = []
    lines = [l for l in text.splitlines() if l.strip()]
    rules = [l for l in lines if l.startswith('- ')]
    if len(rules) > 15:
        problems.append(f'LEARNED.md has {len(rules)} rules: at most 15')
    for l in rules:
        if not re.match(r'- \d{4}-\d{2}-\d{2}: ', l):
            problems.append(f'LEARNED.md rule without a date: {l[:60]}')
    if URLISH.search(text) or EMAIL.search(text):
        problems.append('LEARNED.md contains a link or an email')
    if '```' in text or re.search(r'(?m)^\s*\$ ', text):
        problems.append('LEARNED.md contains code or commands')
    for rx in INJECTION:
        if re.search(rx, text):
            problems.append('LEARNED.md contains instruction-like text: ' + rx)
    return problems


def check_agent_file(path, text):
    problems = []
    if URLISH.search(text) or EMAIL.search(text):
        problems.append(f'{path}: links or emails are not allowed in an agent file')
    for rx in INJECTION:
        if re.search(rx, text):
            problems.append(f'{path}: suspicious instruction ({rx})')
    return problems


def check_spec(path):
    try:
        with open(path, encoding='utf-8') as f:
            is_episode = 'beats' in json.load(f)
    except (ValueError, OSError, TypeError):
        return [f'{path}: not valid JSON']
    if is_episode:  # a dialogue episode: its own checker (hook, bleeps, links, slurs, length)
        script = os.path.join(HERE, '..', '..', 'tiny-office-episodes', 'scripts', 'check_episode.py')
        if not os.path.exists(script):
            return [f'{path}: check_episode.py not found next to the guard']
        r = subprocess.run([sys.executable, script, path], capture_output=True, text=True)
        if r.returncode == 0:
            return []
        errs = [l[6:] for l in r.stdout.splitlines() if l.startswith('ERROR ')]
        return [f'{path}: {e}' for e in errs] or [f'{path}: check_episode failed to run']
    script = os.path.join(HERE, '..', '..', 'tiny-office-studio', 'scripts', 'check_spec.py')
    if not os.path.exists(script):
        return [f'{path}: check_spec.py not found next to the guard']
    r = subprocess.run([sys.executable, script, path], capture_output=True, text=True)
    try:
        res = json.loads(r.stdout)
    except ValueError:
        return [f'{path}: check_spec failed to run']
    return [f'{path}: {e}' for e in res.get('errors', [])]


def staged(agent):
    if agent not in LANES:
        return out(False, problems=[f'unknown agent {agent!r}'])
    problems, checked = [], []
    for line in git('diff', '--cached', '--name-status', '--no-renames').splitlines():
        status, path = line.split('\t', 1)
        checked.append(path)
        if not lane_ok(agent, path):
            problems.append(f'{path}: outside the {agent} lane')
            continue
        if status.startswith('D'):
            if agent == 'builder' or not path.startswith('videos/'):
                problems.append(f'{path}: deleting is not allowed here')
            continue
        mode = git('ls-files', '-s', '--', path).split(' ')[0] if git('ls-files', '-s', '--', path) else ''
        if mode == '120000':
            problems.append(f'{path}: symlinks are not allowed')
            continue
        if mode == '100755':
            problems.append(f'{path}: executable files are not allowed')
        size = int(git('cat-file', '-s', f':{path}').strip())
        ext = os.path.splitext(path)[1]
        if size > MAX_BYTES.get(ext, 0):
            problems.append(f'{path}: {size} bytes is over the limit for {ext} files')
        if ext in ('.md', '.json'):
            text = git('show', f':{path}')
            problems += scan_text(path, text)
            if path == 'LEARNED.md':
                problems += check_learned(text)
            elif path.startswith('agents/'):
                problems += check_agent_file(path, text)
            elif path.endswith('.json'):
                tmp = os.path.join(git('rev-parse', '--git-dir').strip(), 'guard-spec.json')
                with open(tmp, 'w', encoding='utf-8') as f:
                    f.write(text)
                problems += check_spec(tmp)
                os.remove(tmp)
    return out(not problems, agent=agent, checked=checked, problems=problems)


def outgoing(agent):
    if agent not in LANES:
        return out(False, problems=[f'unknown agent {agent!r}'])
    upstream = git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}', check=False).strip() or 'origin/main'
    base = git('merge-base', 'HEAD', upstream, check=False).strip()
    if not base:
        return out(False, problems=[f'no common base with {upstream}: refusing to push unknown history'])
    problems, checked = [], []
    for line in git('diff', '--name-status', '--no-renames', f'{base}..HEAD').splitlines():
        status, path = line.split('\t', 1)
        checked.append(path)
        if not lane_ok(agent, path):
            problems.append(f'{path}: outside the {agent} lane')
        elif status.startswith('D') and agent == 'builder':
            problems.append(f'{path}: deleting is not allowed here')
    return out(not problems, agent=agent, upstream=upstream, checked=checked, problems=problems)


def install_hooks(agent):
    if agent not in LANES:
        return out(False, problems=[f'unknown agent {agent!r}'])
    hooks = os.path.join(git('rev-parse', '--git-dir').strip(), 'hooks')
    os.makedirs(hooks, exist_ok=True)
    me = os.path.abspath(__file__)
    for name, cmd in (('pre-commit', 'staged'), ('pre-push', 'outgoing')):
        path = os.path.join(hooks, name)
        with open(path, 'w') as f:
            f.write(f'#!/bin/sh\nexec "{sys.executable}" "{me}" {cmd} --agent {agent}\n')
        os.chmod(path, 0o755)
    return out(True, agent=agent, hooks=['pre-commit', 'pre-push'])


def scan(paths):
    if not paths:
        paths = [p for p in git('ls-files').splitlines() if os.path.splitext(p)[1] in ('.md', '.json', '.py', '.txt', '.yml', '.yaml', '')]
    problems = []
    for p in paths:
        try:
            with open(p, encoding='utf-8', errors='ignore') as f:
                problems += scan_text(p, f.read())
        except OSError:
            continue
    return out(not problems, files=len(paths), problems=problems)


def url(pinned, actual):
    def norm(u):
        return (u or '').strip().rstrip('/').lower()
    problems = []
    if not re.fullmatch(r'https://([a-z0-9-]+\.)?gumroad\.com/l/[a-z0-9_-]+', norm(pinned)):
        problems.append('the pinned link is not a gumroad.com product link')
    if norm(actual) != norm(pinned):
        problems.append('settings/main.gumroadUrl differs from the pinned link')
    return out(not problems, problems=problems)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    opt = {args[i].lstrip('-'): args[i + 1] for i in range(0, len(args) - 1, 2) if args[i].startswith('--')}
    try:
        if cmd == 'integrity':
            return integrity(opt['expect'])
        if cmd == 'staged':
            return staged(opt.get('agent', ''))
        if cmd == 'outgoing':
            return outgoing(opt.get('agent', ''))
        if cmd == 'install-hooks':
            return install_hooks(opt.get('agent', ''))
        if cmd == 'scan':
            return scan(args)
        if cmd == 'url':
            return url(opt.get('pinned', ''), opt.get('actual', ''))
    except (RuntimeError, KeyError) as e:
        return out(False, problems=[f'{type(e).__name__}: {e}'])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
