#!/usr/bin/env python3
"""What works, with statistics that hold up on skewed video data.

Usage:
    python3 whatworks.py posts.json --by mechanic [--metric views] [--min-n 5]
posts.json: a list of objects, one per post, e.g.
    {"id": "...", "date": "2026-12-08", "slot": "a", "format": "tip", "mechanic": "number first",
     "channel": "tiktok", "views": 812, "sends": 3}
--by: the field to group by (slot, format, mechanic, channel, or any other field).

For each group: n, median, and a comparison with all other posts:
  - ratio of medians, with a 90% bootstrap interval (2,000 resamples, fixed seed);
  - Mann-Whitney U test (two-sided, normal approximation with tie correction): it compares
    ranks, so one viral video can't fake a win the way it does with averages.
Verdict per group:
  "правило"   n >= min-n in both, median ratio >= 1.5 (or <= 1/1.5) and p < 0.10;
  "гипотеза"  the gap is there but the data isn't enough yet;
  "нет разницы" otherwise.
Prints JSON. Exit 1 on bad input.
"""
import argparse, json, math, random, sys


def median(xs):
    s = sorted(xs); n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def mann_whitney(a, b):
    """Two-sided p-value, normal approximation with continuity and tie correction."""
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return None
    allv = sorted([(v, 0) for v in a] + [(v, 1) for v in b])
    ranks = [0.0] * len(allv); i = 0; ties = 0.0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1][0] == allv[i][0]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[k] = r
        t = j - i + 1; ties += t ** 3 - t; i = j + 1
    r1 = sum(r for r, (_, g) in zip(ranks, allv) if g == 0)
    u1 = r1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2
    n = n1 + n2
    var = n1 * n2 / 12 * ((n + 1) - ties / (n * (n - 1))) if n > 1 else 0
    if var <= 0:
        return 1.0
    z = (abs(u1 - mu) - 0.5) / math.sqrt(var)
    return max(0.0, min(1.0, math.erfc(max(z, 0) / math.sqrt(2))))


def boot_ratio(a, b, reps=2000, seed=7):
    rnd = random.Random(seed); out = []
    for _ in range(reps):
        ma = median([rnd.choice(a) for _ in a]); mb = median([rnd.choice(b) for _ in b])
        out.append((ma + 1) / (mb + 1))          # +1 keeps zero-view groups finite
    out.sort()
    return out[int(0.05 * reps)], out[int(0.95 * reps) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('posts'); ap.add_argument('--by', required=True)
    ap.add_argument('--metric', default='views'); ap.add_argument('--min-n', type=int, default=5)
    a = ap.parse_args()
    try:
        posts = json.load(open(a.posts))
        assert isinstance(posts, list)
    except Exception as e:
        print(json.dumps({'ok': False, 'error': f'posts must be a JSON list ({type(e).__name__})'})); return 1
    rows = []
    for p in posts[:5000]:
        v = p.get(a.metric) if isinstance(p, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0:
            rows.append((str(p.get(a.by, '?'))[:60], float(v)))
    if len(rows) < 2:
        print(json.dumps({'ok': False, 'error': f'need at least 2 posts with a numeric "{a.metric}"'})); return 1
    groups = {}
    for g, v in rows:
        groups.setdefault(g, []).append(v)
    result = []
    for g, vals in sorted(groups.items(), key=lambda kv: -median(kv[1])):
        rest = [v for h, v in rows if h != g]
        entry = {'group': g, 'n': len(vals), 'median': median(vals)}
        if rest:
            ratio = (median(vals) + 1) / (median(rest) + 1)
            lo, hi = boot_ratio(vals, rest)
            p = mann_whitney(vals, rest)
            enough = len(vals) >= a.min_n and len(rest) >= a.min_n
            gap = ratio >= 1.5 or ratio <= 1 / 1.5
            verdict = 'правило' if enough and gap and p is not None and p < 0.10 else ('гипотеза' if gap else 'нет разницы')
            entry.update({'direction': 'лучше' if ratio > 1 else 'хуже',
                          'vs_rest': {'n': len(rest), 'median': median(rest), 'ratio': round(ratio, 2),
                                      'ratio_90ci': [round(lo, 2), round(hi, 2)], 'p': round(p, 3) if p is not None else None},
                          'verdict': verdict})
        result.append(entry)
    print(json.dumps({'ok': True, 'by': a.by, 'metric': a.metric, 'posts': len(rows), 'groups': result}, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
