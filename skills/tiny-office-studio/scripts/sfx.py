"""Sound effects for TinyOfficeLab videos, synthesized from scratch: no samples, no licences, no downloads.

Each sound has a visible cause on screen (the montage rule): a whoosh on a moving cut, a pop when a
title, card or item lands, a click for each list item or chat bubble, typing ticks for code, counting
ticks and a bell for a number, a hit when something slams in, a thump under a camera punch, a ping for
a notification, a shutter for a camera flash, a stamp thud, metal sparks for the hammer.
Levels sit well under the voice; the renderer mixes them after the music is ducked.
"""
import math, random, wave
import numpy as np

SR = 44100


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _noise(rnd, n):
    return np.array([rnd.random() * 2 - 1 for _ in range(n)], dtype=np.float32) if n < 2000 else \
        np.random.default_rng(rnd.randrange(1 << 30)).uniform(-1, 1, n).astype(np.float32)


def whoosh(rnd=None, dur=0.32):
    rnd = rnd or random.Random(1)
    n = int(dur * SR); x = np.arange(n) / n
    nz = _noise(rnd, n)
    out = np.zeros(n, np.float32); lp = 0.0
    cut = 0.02 + 0.35 * np.sin(np.pi * x)            # filter opens then closes: air rushing past
    for i in range(n):                                # one-pole low-pass with a moving cutoff
        lp += cut[i] * (nz[i] - lp); out[i] = lp
    hp = np.diff(out, prepend=0.0)                    # take the low rumble out
    return (0.9 * hp * np.sin(np.pi * x) ** 1.5 * 6).astype(np.float32)


def pop(rnd=None):
    t = _t(0.09)
    f = 320 + 700 * np.exp(-t / 0.012)
    ph = np.cumsum(2 * np.pi * f / SR)
    env = np.minimum(1, t / 0.002) * np.exp(-t / 0.025)
    return (0.55 * np.sin(ph) * env).astype(np.float32)


def click(rnd=None):
    rnd = rnd or random.Random(2)
    t = _t(0.025); nz = _noise(rnd, len(t))
    return (0.35 * np.diff(nz, prepend=0.0) * np.minimum(1, t / 0.0005) * np.exp(-t / 0.004)).astype(np.float32)


def tick(rnd=None):
    t = _t(0.018)
    return (0.22 * np.sin(2 * np.pi * 2400 * t) * np.minimum(1, t / 0.0005) * np.exp(-t / 0.004)).astype(np.float32)


def ding(rnd=None):
    t = _t(0.9)
    v = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1318.5, 0.5, 4), (1975.5, 0.25, 6), (2637, 0.12, 9)))
    return (0.45 * v * np.minimum(1, t / 0.003)).astype(np.float32)


def hit(rnd=None):
    rnd = rnd or random.Random(3)
    t = _t(0.45); nz = _noise(rnd, len(t))
    f = 45 + 90 * np.exp(-t * 25)
    ph = np.cumsum(2 * np.pi * f / SR)
    return (0.8 * np.sin(ph) * np.exp(-t * 7) + 0.15 * nz * np.exp(-t * 40)).astype(np.float32)


def thump(rnd=None):
    """A short sub hit under a camera punch-in: felt more than heard."""
    t = _t(0.2)
    f = 50 + 40 * np.exp(-t * 40)
    return (0.9 * np.sin(np.cumsum(2 * np.pi * f / SR)) * np.minimum(1, t / 0.003) * np.exp(-t * 18)).astype(np.float32)


def ping(rnd=None):
    """Notification: two bright tones."""
    t = _t(0.42)
    a = np.sin(2 * np.pi * 1568 * t) * np.exp(-t * 14) * (t < 0.12)
    b = np.sin(2 * np.pi * 2093 * t) * np.exp(-np.maximum(0, t - 0.09) * 9) * (t >= 0.09)
    return (0.4 * (a + b) * np.minimum(1, t / 0.002)).astype(np.float32)


def shutter(rnd=None):
    """Camera shutter: two quick mechanical clicks."""
    rnd = rnd or random.Random(5)
    out = np.zeros(int(0.16 * SR), np.float32)
    for at, g in ((0.0, 1.0), (0.07, 0.7)):
        t = _t(0.03); nz = _noise(rnd, len(t))
        c = g * np.diff(nz, prepend=0.0) * np.exp(-t / 0.006) + 0.3 * g * np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.004)
        i = int(at * SR); out[i:i + len(c)] += c[:len(out) - i]
    return (0.8 * out).astype(np.float32)


def stamp(rnd=None):
    """A heavy rubber stamp hitting paper."""
    rnd = rnd or random.Random(6)
    t = _t(0.25); nz = _noise(rnd, len(t))
    f = 70 + 120 * np.exp(-t * 60)
    return (0.9 * np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 22) + 0.35 * nz * np.exp(-t * 70)).astype(np.float32)


def spark(rnd=None):
    """Hammer on metal: a bright clank and a short ring."""
    rnd = rnd or random.Random(7)
    t = _t(0.5); nz = _noise(rnd, len(t))
    ring = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((2310, 0.5), (3720, 0.3), (5140, 0.2))) * np.exp(-t * 11)
    return (0.5 * ring + 0.5 * np.diff(nz, prepend=0.0) * np.exp(-t * 60)).astype(np.float32)


SOUNDS = {'whoosh': whoosh, 'pop': pop, 'click': click, 'tick': tick, 'ding': ding, 'hit': hit,
          'thump': thump, 'ping': ping, 'shutter': shutter, 'stamp': stamp, 'spark': spark}
LEVEL = {'whoosh': 0.30, 'pop': 0.30, 'click': 0.45, 'tick': 0.28, 'ding': 0.20, 'hit': 0.42,
         'thump': 0.40, 'ping': 0.26, 'shutter': 0.45, 'stamp': 0.45, 'spark': 0.22}


def track(path, seconds, events, seed=0, extra=()):
    """events: [(time_s, name, pan -1..1)]; extra: [(time_s, samples at 44.1 kHz, pan)] mixed in as they are
    (the characters' babble). Writes a stereo 16-bit wav of the given length."""
    rnd = random.Random(seed)
    n = int(seconds * SR) + 1
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    cache = {}
    for t, name, pan in list(events)[:600]:
        if name not in SOUNDS or not (0 <= t < seconds):
            continue
        if name not in cache or name in ('whoosh', 'spark'):
            cache[name] = np.asarray(SOUNDS[name](rnd), np.float32)
        s = cache[name] * LEVEL[name]; i0 = int(t * SR); i1 = min(n, i0 + len(s))
        seg = s[:i1 - i0]; pan = max(-1.0, min(1.0, float(pan)))
        L[i0:i1] += seg * (1 - 0.6 * pan); R[i0:i1] += seg * (1 + 0.6 * pan)
    for t0, samp, pan in list(extra)[:40]:
        samp = np.asarray(samp, np.float32) * 0.9
        i0 = int(max(0.0, t0) * SR); i1 = min(n, i0 + len(samp))
        if i1 > i0:
            pan = max(-1.0, min(1.0, float(pan)))
            L[i0:i1] += samp[:i1 - i0] * (1 - 0.4 * pan); R[i0:i1] += samp[:i1 - i0] * (1 + 0.4 * pan)
    pcm = np.clip(np.stack([L, R], 1), -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((pcm * 32767).astype('<i2').tobytes())
