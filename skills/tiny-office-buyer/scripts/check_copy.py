#!/usr/bin/env python3
"""Check text that a TinyOfficeLab buyer will read, before it goes out. Standard library only.

  python3 check_copy.py FILE [--kind caption|hook|title|bio|page|message] [--channel tiktok|instagram|youtube|gumroad]
                        [--bio-link yes|no] [--facts facts.json] [--fact "12 agents" ...]
                        [--deadline YYYY-MM-DD] [--allow-guarantee]
  python3 check_copy.py --text "day 4. the agents made $57 ..." --kind caption --channel tiktok --fact '$57'

Prints one JSON object: ok, errors, warnings, stats. Exit code 1 when there are errors.
Errors are things that are dishonest, banned or broken (income promises, fake urgency, fake
social proof, engagement bait, "link in bio" where there is no link). Warnings need a look:
numbers missing from the facts, hard reading, too long, links that will not click.
The reasons behind each rule are in ../references/evidence.md.
"""
import argparse
import json
import re
import sys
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

ERR_PATTERNS = [
    # income promises: a buyer cannot be promised money
    (r"\byou(?:'ll| will| can| could| would)?\s+(?:make|earn)\b", 'income promise ("you can make/earn"): banned, show our real numbers instead'),
    (r"\b(?:make|earn|making|earning)\s+\$\s?\d", 'income promise ("make $..."): banned'),
    (r'\bpassive income\b', '"passive income" reads as an income promise: banned'),
    (r'\bget rich\b|\bfinancial freedom\b|\bfinancially free\b|\bquit your (?:job|9.?to.?5)\b', 'income promise: banned'),
    (r'\b(?:make|earn|making|earning) (?:money|cash|\$+) (?:while|in) (?:you|your) sleep', 'income promise ("money while you sleep"): banned'),
    (r'\b(?:six|seven|6|7)[- ]figures?\b', 'income promise ("six figures"): banned'),
    # engagement bait: the agents never answer comments or DMs, so it is also a broken promise
    (r'\b(?:comment|type|reply|write)\s+["\'“”]?\w+["\'“”]?\s+(?:and|for|to get|below|in the comments)\b', 'engagement bait ("comment X and..."): banned'),
    (r'\bdrop an?\s+\S+\s+(?:if|below|in the comments)\b', 'engagement bait ("drop a 🔥 if..."): banned'),
    (r'\bdm (?:me|us|you)\b|\b(?:will|i\'ll|we\'ll) dm\b|\bcheck (?:your|ur) dms?\b', 'promises a DM: the agents never send DMs'),
    (r'\b(?:tag|share with) (?:a|3|three|two) friends?\b.*\b(?:to|and) (?:get|win)\b', 'engagement bait: banned'),
]
URGENCY = [
    r'\bonly \d+ (?:left|spots?|copies|seats|places)\b',
    r'\blast chance\b', r'\bhurry\b', r'\bends (?:tonight|today|soon|in \d+)', r'\blimited (?:time|spots?|copies|offer|edition)\b',
    r'\bcountdown\b', r'\bprice (?:goes|is going|will go) up\b', r'\bselling out\b', r"\bbefore it'?s gone\b", r'\btoday only\b',
    r'\bonly (?:a )?few (?:left|spots?|copies)\b', r'\bspots? (?:are )?filling\b', r'\bselling fast\b', r"\bwon'?t last\b", r'\bclosing soon\b',
]
PROOF = [
    r'\b(?:thousands|hundreds|millions|tons|lots) of (?:happy |satisfied )?(?:users|customers|buyers|people|creators)\b',
    r'\bbest[- ]?sell(?:ing|er)\b', r'#1\b', r'\bnumber one\b', r'\btrusted by\b', r"\beveryone(?:'s| is)? (?:using|uses|loves)\b", r'\bas seen (?:on|in)\b',
    r'\btop[- ]rated\b',
]
OVERPROMISE = [
    r'\bautopilot\b', r'\beffortless(?:ly)?\b', r'\bzero effort\b', r'\bno work\b', r'\bruns your (?:entire |whole )?business\b',
    r'\breplaces? your (?:team|staff|employees)\b', r'\b100% automated\b', r'\bnever fails?\b', r'\bset (?:it )?and forget\b',
]
BUZZ = ['leverage', 'synergy', 'game-changer', 'game changer', 'revolutionary', 'revolutionize', 'supercharge', 'unlock',
        'results-driven', 'passionate', 'cutting-edge', 'seamless', 'next-level', 'empower']
CTA = {
    'link': r'\blink (?:in|on) (?:the |our )?(?:bio|profile|channel)\b|\bget (?:yours|it|your own)\b|\bbuy\b|\bshop\b',
    'follow': r'\bfollow\b', 'comment': r'\bcomment\b', 'save': r'\bsave (?:this|it)\b', 'share': r'\bshare (?:this|it)\b',
}
LIMIT_WORDS = r"\b(?:does not|doesn't|do not|don't|never|won't|will not|not for|isn't|is not|needs|requires)\b"


def syllables(word):
    w = re.sub(r'[^a-z]', '', word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r'(?:[^laeiouy]es|ed|[^laeiouy]e)$', '', w)
    w = re.sub(r'^y', '', w)
    return max(1, len(re.findall(r'[aeiouy]{1,2}', w)))


def words_of(text):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", text)


def sentences_of(text):
    parts = []
    for line in text.splitlines():
        line = line.strip(' \t•-*·')
        if not line:
            continue
        parts += [s for s in re.split(r'(?<=[.!?])\s+', line) if words_of(s)]
    return parts


def fk_grade(text):
    ws = words_of(text)
    ss = sentences_of(text)
    if not ws or not ss:
        return None, len(ws), len(ss)
    syl = sum(syllables(w) for w in ws)
    return round(0.39 * len(ws) / len(ss) + 11.8 * syl / len(ws) - 15.59, 1), len(ws), len(ss)


def numbers_in(text):
    """$ amounts, percentages and numbers above 12; small counts and clock times are skipped."""
    text = re.sub(r'\b\d{1,2}:\d{2}\b', ' ', text)
    found = []
    for m in re.finditer(r'(\$\s?)?(\d[\d,]*(?:\.\d+)?)(\s?%|k\b)?', text):
        money, num, tail = m.group(1), m.group(2), (m.group(3) or '').strip()
        try:
            value = float(num.replace(',', ''))
        except ValueError:
            continue
        if money or tail or value > 12:
            found.append((money or '') + num + tail)
    return found


def norm_num(s):
    return re.sub(r'[\s$,%]', '', s).rstrip('k').lower()


def load_facts(path, extra):
    vals = []
    if path:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    vals.append(str(k)); walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
            else:
                vals.append(str(x))
        walk(data)
    vals += extra or []
    nums = set()
    for v in vals:
        for n in numbers_in(v) + re.findall(r'\d[\d,]*(?:\.\d+)?', v):
            nums.add(norm_num(n))
    return nums, ' '.join(vals).lower()


def check(text, kind='caption', channel=None, bio_link=None, facts=None, fact=None, deadline=None, allow_guarantee=False):
    errors, warnings = [], []
    raw = text
    text = clean(raw)
    low = text.lower()
    fact_nums, fact_text = load_facts(facts, fact)

    for pat, msg in ERR_PATTERNS:
        if re.search(pat, low):
            errors.append(msg)
    if re.search(r'\bguarantee(?:d|s)?\b|\brisk[- ]free\b', low) and not allow_guarantee:
        errors.append('"guarantee"/"risk-free": we promise no outcome and have no money-back promise to point to')
    for pat in URGENCY:
        m = re.search(pat, low)
        if m:
            if deadline:
                warnings.append(f'urgency "{m.group(0)}": allowed only because a real deadline ({deadline}) was given; it must really end then')
            else:
                errors.append(f'fake urgency or scarcity "{m.group(0)}": a digital kit never runs out; banned without a real dated deadline')
    for pat in PROOF:
        m = re.search(pat, low)
        if m and m.group(0) not in fact_text:
            errors.append(f'social proof "{m.group(0)}" with no fact behind it: banned (FTC rule on fake reviews and testimonials)')
    if re.search(r'["“][^"”]{12,}["”]\s*[-–—]\s*@?[A-Z]', text):
        warnings.append('a quote with a name: only a real buyer\'s words, unedited, with their permission')
    for pat in OVERPROMISE:
        m = re.search(pat, low)
        if m:
            warnings.append(f'overpromise "{m.group(0)}": the agents read, draft and report; say what they really do')
    for b in BUZZ:
        if re.search(r'\b' + re.escape(b) + r'\b', low):
            warnings.append(f'buzzword "{b}": use a plain word')
    if '—' in text or re.search(r'\s–\s', text):
        warnings.append('long dash: use a period, comma or colon (house style)')

    for n in numbers_in(text):
        if norm_num(n) not in fact_nums:
            warnings.append(f'number "{n}" is not in the facts: show only real numbers, or add the fact')

    urls = [m.group(0) for m in URL_RE.finditer(text)]
    problems = link_problems(raw)
    if kind in ('caption', 'hook', 'title', 'bio'):
        errors += [p + ' (only the profile link Kevin set is ours; say "link in profile")' for p in problems]
    else:
        warnings += problems
    says_bio = re.search(r'\blink (?:in|on) (?:the |our )?(?:bio|profile)\b', low)
    if says_bio and channel == 'tiktok' and bio_link == 'no':
        errors.append('"link in bio" on TikTok, but the TikTok profile has no link yet: use a follow CTA')
    if says_bio and channel == 'youtube':
        warnings.append('on YouTube say "link on our channel page"')

    ctas = [k for k, pat in CTA.items() if re.search(pat, low)]
    if kind in ('caption', 'hook') and len(ctas) > 1:
        warnings.append(f'{len(ctas)} different calls to action ({", ".join(ctas)}): keep one')

    body = re.sub(r'#\w+', '', text).strip()
    hashtags = re.findall(r'#\w+', text)
    nwords = len(words_of(body))
    if kind == 'hook':
        if nwords > 12:
            errors.append(f'hook has {nwords} words: at most 10')
        elif nwords > 10:
            warnings.append(f'hook has {nwords} words: aim for 10 or fewer')
    if kind == 'caption':
        lines = [l for l in body.splitlines() if l.strip()]
        if len(lines) > 2:
            warnings.append(f'caption has {len(lines)} lines before the hashtags: keep 1 or 2')
        if not 3 <= len(hashtags) <= 5 and channel in ('tiktok', 'instagram'):
            warnings.append(f'{len(hashtags)} hashtags: use 3 to 5')
        if 'ai' not in re.findall(r'\b\w+\b', low):
            warnings.append('no AI disclosure: add "made by ai agents"')
    if kind == 'bio' and channel == 'tiktok' and len(text) > 80:
        errors.append(f'TikTok bio is {len(text)} characters: the limit is 80')
    if kind == 'title' and channel == 'youtube':
        if len(text) > 100:
            errors.append(f'YouTube title is {len(text)} characters: the limit is 100')
        elif len(text) > 90:
            warnings.append(f'YouTube title is {len(text)} characters: keep it under 90 so " #shorts" fits')
    if kind == 'page':
        if not re.search(r'paid claude plan|claude (?:pro|max|team)', low):
            errors.append('the page must say it needs a paid Claude plan (prevents regret and refunds)')
        if 'not affiliated with anthropic' not in low:
            warnings.append('add "Not affiliated with Anthropic."')
        if not re.search(LIMIT_WORDS, low):
            warnings.append('say plainly what it does not do or needs: it makes the page more credible')

    grade, nw, ns = fk_grade(body)
    limit = 9 if kind == 'page' else 8
    if grade is not None and nw >= 25 and grade > limit:
        warnings.append(f'reading grade {grade}: aim for {limit} or lower (shorter sentences, shorter words)')
    elif nw < 25:
        long_words = [w for w in words_of(body) if syllables(w) >= 4]
        if len(long_words) > 1:
            warnings.append(f'long words in a short text: {", ".join(long_words[:5])}')

    return {'ok': not errors, 'kind': kind, 'channel': channel, 'errors': errors, 'warnings': warnings,
            'stats': {'words': nw, 'sentences': ns, 'grade': grade, 'hashtags': len(hashtags), 'urls': len(urls),
                      'calls_to_action': ctas}}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('file', nargs='?', help='text file, or - for stdin')
    p.add_argument('--text')
    p.add_argument('--kind', choices=['caption', 'hook', 'title', 'bio', 'page', 'message'], default='caption')
    p.add_argument('--channel', choices=['tiktok', 'instagram', 'youtube', 'gumroad'])
    p.add_argument('--bio-link', choices=['yes', 'no'])
    p.add_argument('--facts', help='JSON file with the real values (any shape)')
    p.add_argument('--fact', action='append', help='a real value, e.g. "$57" or "12 agents"; repeatable')
    p.add_argument('--deadline', help='a real, dated deadline (YYYY-MM-DD) that makes urgency words true')
    p.add_argument('--allow-guarantee', action='store_true', help='only if a real refund promise is on the page')
    a = p.parse_args(argv)
    if a.text is not None:
        text = a.text
    elif a.file and a.file != '-':
        with open(a.file, encoding='utf-8') as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    out = check(text, a.kind, a.channel, a.bio_link, a.facts, a.fact, a.deadline, a.allow_guarantee)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
