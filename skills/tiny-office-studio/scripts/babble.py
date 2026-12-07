"""Character "voices" for TinyOfficeLab: cute babble in the style of Animal Crossing, made from scratch.

The characters never speak with a synthetic human voice (it sounds fake and cheap). Their words appear in
a speech bubble while they babble in their own pitch, rhythm and colour, one blip per syllable of the text.
The only human-sounding voice in a video is the narrator (Alba, see voice.py).

make(text, who) -> (samples float32 mono at SR, syllable onset times in seconds)
"""
import hashlib, math, re
import numpy as np

SR = 44100
# f0 (Hz), pitch spread (share of f0), syllables a second, brightness (formant scale), glide inside a syllable, breath
PROFILES = {
    'planner':   (112, 0.16, 9.5, 0.86, -0.10, 0.00),   # THE BOSS: low, pompous, falling
    'analyst':   (152, 0.03, 11.0, 0.95, 0.00, 0.00),   # THE SKEPTIC: flat monotone
    'content':   (300, 0.30, 14.0, 1.25, 0.25, 0.00),   # THE INFLUENCER: high, bouncy
    'research':  (136, 0.10, 9.0, 0.86, -0.05, 0.25),   # THE DETECTIVE: low, breathy
    'builder':   (100, 0.20, 11.5, 0.80, 0.08, 0.10),   # THE ENGINEER: gruff
    'human':     (178, 0.22, 12.5, 1.00, 0.15, 0.05),   # THE HUMAN: anxious, rising
    'chief':     (124, 0.08, 9.0, 0.90, -0.05, 0.00),
    'inbox':     (212, 0.12, 12.0, 1.10, 0.00, 0.00),
    'sales':     (190, 0.25, 13.5, 1.10, 0.20, 0.00),
    'marketing': (262, 0.35, 14.5, 1.20, 0.30, 0.00),
    'finance':   (160, 0.05, 10.5, 0.95, 0.00, 0.00),
    'ops':       (140, 0.12, 11.0, 0.90, 0.00, 0.05),
    'coach':     (170, 0.25, 13.0, 1.05, 0.20, 0.05),
    'network':   (220, 0.20, 12.5, 1.10, 0.10, 0.00),
}
VOWELS = {'a': (800, 1250), 'e': (520, 1850), 'i': (330, 2250), 'o': (520, 920), 'u': (360, 820), 'y': (340, 2050)}
FRIC = set('sfhzcxjv'); PLOS = set('ptkbdgq')


def _rand(s, k=0):
    return int(hashlib.md5(f'{s}|{k}'.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def syllables(text):
    """[(onset consonants, vowel group, word end punctuation or '')] for the text."""
    out = []
    for w in re.findall(r"[A-Za-z']+[.,!?]*|\d+[.,!?]*", str(text))[:60]:
        punct = re.sub(r"[A-Za-z'\d]", '', w)[-1:] if re.search(r'[.,!?]$', w) else ''
        core = re.sub(r'[^A-Za-z\d]', '', w).lower()
        if core.isdigit():
            groups = [('', 'a')] * min(4, max(1, len(core)))
        else:
            groups = re.findall(r'([^aeiouy]*)([aeiouy]+)', core) or [(core, 'a')]
        for i, (on, v) in enumerate(groups):
            out.append((on, v, punct if i == len(groups) - 1 else ''))
    return out


def make(text, who='planner'):
    f0, spread, rate, bright, glide, breath = PROFILES.get(who, PROFILES['planner'])
    syl = syllables(text)
    if not syl:
        return np.zeros(0, np.float32), []
    rng = np.random.default_rng(int(_rand(text) * 1e6))
    pieces, onsets, t = [], [], 0.0
    loud = 1.25 if str(text).strip().endswith('!') else 1.0
    for i, (on, v, punct) in enumerate(syl):
        dur = (0.62 + 0.25 * _rand(on + v, i)) / rate
        last = i == len(syl) - 1
        p = f0 * (1 + spread * (2 * _rand(v + on, i + 7) - 1))
        g = glide
        if punct == '?' or (last and str(text).strip().endswith('?')):
            p *= 1.12; g = 0.35
        elif punct == '!':
            p *= 1.08
        elif punct in ('.',) or last:
            g = min(g, -0.12); dur *= 1.25
        n = int(dur * SR); tt = np.arange(n) / SR
        f = p * (1 + g * tt / max(dur, 1e-3))
        phase = np.cumsum(f) / SR
        F1, F2 = VOWELS.get(v[0], VOWELS['a'])
        F1 *= bright; F2 *= bright
        nh = int(min(28, 5200 / p))
        k = np.arange(1, nh + 1)[:, None]
        fk = k * p
        gain = (k.astype(float) ** -0.7) * (np.exp(-((fk - F1) / 140.0) ** 2) + 0.65 * np.exp(-((fk - F2) / 210.0) ** 2) + 0.05)
        s = (gain * np.sin(2 * np.pi * k * phase[None, :])).sum(axis=0)
        env = np.minimum(1, tt / 0.006) * np.clip((dur - tt) / 0.03, 0, 1)
        s = s * env
        if breath:
            nz = np.diff(rng.uniform(-1, 1, n + 1)).astype(np.float32)
            s += breath * float(np.abs(s).max() or 1) * nz * env * 0.5
        lead = np.zeros(0)
        if on and on[-1] in FRIC:
            m = int(0.028 * SR); nz = np.diff(rng.uniform(-1, 1, m + 1))
            lead = 0.25 * float(np.abs(s).max() or 1) * nz * np.linspace(0.3, 1, m) * np.exp(-np.arange(m) / SR / 0.02)
        elif on and on[-1] in PLOS:
            m = int(0.009 * SR); nz = rng.uniform(-1, 1, m)
            lead = 0.35 * float(np.abs(s).max() or 1) * nz * np.exp(-np.arange(m) / SR / 0.003)
        onsets.append(t)
        seg = np.concatenate([lead, s]) * loud
        pieces.append(seg); t += len(seg) / SR
        gap = (0.18 + 0.12 * _rand(v, i + 3)) / rate + (0.16 if punct in ('.', '!', '?') and not last else 0.06 if punct == ',' else 0)
        pieces.append(np.zeros(int(gap * SR))); t += gap
    out = np.concatenate(pieces).astype(np.float32)
    peak = float(np.abs(out).max()) or 1.0
    return (out * (0.5 / peak)).astype(np.float32), onsets


if __name__ == '__main__':
    import sys, wave
    a, _ = make(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'planner')
    with wave.open(sys.argv[3] if len(sys.argv) > 3 else 'babble.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
    print({'ok': True, 'seconds': round(len(a) / SR, 2)})
