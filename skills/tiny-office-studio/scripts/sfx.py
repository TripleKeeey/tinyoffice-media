"""Sound effects for Tiny Office videos, synthesized from scratch: no samples, no licences, no downloads.

Each sound has a visible cause on screen (the montage rule): a whoosh on every cut, a pop when a
title or pill lands, a soft click for each list item or chat bubble, typing ticks for code,
counting ticks and a bell for a number, a low hit when the call to action lands.
Levels sit well under the voice; the renderer mixes them after the music is ducked.
"""
import math, random, struct, wave

SR = 44100


def _env(i, n, attack=0.005, release=None):
    t = i / SR
    a = min(1.0, t / attack) if attack else 1.0
    return a * (math.exp(-t / release) if release else 1.0)


def whoosh(rnd=None, dur=0.32):
    rnd = rnd or random.Random(1)
    n = int(dur * SR); out = []; lp = 0.0; prev = 0.0
    for i in range(n):
        x = i / n
        cut = 0.02 + 0.35 * math.sin(math.pi * x)          # filter opens then closes: air rushing past
        noise = rnd.random() * 2 - 1
        lp += cut * (noise - lp)
        hp = lp - prev; prev = lp                           # take the low rumble out
        out.append(0.9 * hp * math.sin(math.pi * x) ** 1.5)
    return out


def pop(rnd=None):
    n = int(0.09 * SR); out = []; ph = 0.0
    for i in range(n):
        f = 320 + 700 * math.exp(-i / (0.012 * SR))
        ph += 2 * math.pi * f / SR
        out.append(0.55 * math.sin(ph) * _env(i, n, 0.002, 0.025))
    return out


def click(rnd=None):
    rnd = rnd or random.Random(2)
    n = int(0.025 * SR); out = []; prev = 0.0
    for i in range(n):
        x = rnd.random() * 2 - 1
        out.append(0.35 * (x - prev) * _env(i, n, 0.0005, 0.004)); prev = x
    return out


def tick(rnd=None):
    n = int(0.018 * SR)
    return [0.22 * math.sin(2 * math.pi * 2400 * i / SR) * _env(i, n, 0.0005, 0.004) for i in range(n)]


def ding(rnd=None):
    n = int(0.9 * SR); out = []
    for i in range(n):
        t = i / SR
        v = sum(a * math.sin(2 * math.pi * f * t) * math.exp(-t * d) for f, a, d in ((1318.5, 0.5, 4), (1975.5, 0.25, 6), (2637, 0.12, 9)))
        out.append(0.45 * v * min(1, t / 0.003))
    return out


def hit(rnd=None):
    rnd = rnd or random.Random(3)
    n = int(0.45 * SR); out = []; ph = 0.0
    for i in range(n):
        t = i / SR
        f = 45 + 90 * math.exp(-t * 25)
        ph += 2 * math.pi * f / SR
        out.append(0.8 * math.sin(ph) * math.exp(-t * 7) + 0.15 * (rnd.random() * 2 - 1) * math.exp(-t * 40))
    return out


SOUNDS = {'whoosh': whoosh, 'pop': pop, 'click': click, 'tick': tick, 'ding': ding, 'hit': hit}
LEVEL = {'whoosh': 0.32, 'pop': 0.30, 'click': 0.45, 'tick': 0.30, 'ding': 0.22, 'hit': 0.40}


def track(path, seconds, events, seed=0):
    """events: [(time_s, name, pan -1..1)]. Writes a stereo 16-bit wav of the given length."""
    rnd = random.Random(seed)
    n = int(seconds * SR) + 1
    L = [0.0] * n; R = [0.0] * n
    cache = {}
    for t, name, pan in events[:400]:
        if name not in SOUNDS or not (0 <= t < seconds):
            continue
        if name not in cache or name == 'whoosh':
            cache[name] = SOUNDS[name](rnd)
        s = cache[name]; g = LEVEL[name]; s0 = int(t * SR)
        for i, v in enumerate(s):
            j = s0 + i
            if j >= n:
                break
            L[j] += v * g * (1 - 0.6 * pan); R[j] += v * g * (1 + 0.6 * pan)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<hh', max(-32767, min(32767, int(a * 32767))), max(-32767, min(32767, int(b * 32767)))) for a, b in zip(L, R)))
