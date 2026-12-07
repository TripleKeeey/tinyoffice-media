#!/usr/bin/env python3
"""TinyOfficeLab video engine v2: fast, character-led vertical videos (1080x1920, 30 fps) from a JSON spec.

Usage: python3 make_video.py spec.json out.mp4

Built for retention (rules and evidence: references/pacing.md): the picture changes at least every
second, cuts land on the music grid, the voice runs without dead air, captions follow it word by word,
the camera pushes, punches and shakes, and every agent is a character with its own look, prop and moves.

Spec:
{
  "seed": 3, "theme": 0, "voice": "alba", "voice_speed": 1.1,
  "facts": {...the real values shown...},
  "scenes": [                      # short beats: one idea each, about 0.6 to 2.5 seconds
    {"type": "team",   "kicker": "DAY 1", "title": "5 AI agents. *0* humans.", "agents": ["content", "planner"], "say": "..."},
    {"type": "intro",  "agent": "analyst", "name": "ANALYST", "tag": "Counts every dollar", "num": "03/05", "say": "Meet Analyst."},
    {"type": "moment", "agent": "analyst", "action": "chart", "text": "Real numbers only"},
    {"type": "card",   "agent": "analyst", "role": "Counts the money every night", "items": ["Logs every sale", "Finds what works"], "foot": "Daily, 9:37 PM", "say": "..."},
    {"type": "slam",   "text": "$0", "sub": "for ads", "bg": "pink", "say": "..."},
    {"type": "hook",   "kicker": "TIP", "title": "Your AI can work while you *sleep*", "chip": "2 minutes", "say": "..."},
    {"type": "list" | "check" | "notif" | "chat", "title": "...", "items": [...], "say": "..."},
    {"type": "stat",   "label": "Revenue so far", "value": 57, "prefix": "$", "note": "Goal: $100 a day", "bar": 0.57},
    {"type": "code",   "title": "Steal this agent", "lines": ["..."]},
    {"type": "office", "caption": "Night shift", "image": "office_night"},
    {"type": "cta",    "title": "Get the whole team", "sub": "Link in profile", "agents": [...], "say": "..."}
  ]
}
"say": what the narrator says (3 to 9 words). Its voice keeps running over the following beats that have no
"say", so one line can cover a name, two moments and a card. *Starred* words get a camera punch and the
highlight. Captions come from "say" (hidden on intro and slam beats, where the words are already huge).
"dur" (seconds) is optional: the default per type is used, stretched when the voice needs longer.
Moment actions: flash, post, check, alarm, chart, stamp, magnify, tabs, hammer, ship, type, mail, coins, megaphone.
Agents: content, planner, analyst, research, builder (HQ) and the kit's chief, inbox, sales, marketing, finance,
ops, coach, network. Safe zone: nothing in the top 220 px, the bottom 420 px or the right 140 px.
"""
import functools, json, math, os, random, re, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _find(*cands):
    for c in cands:
        p = os.path.normpath(os.path.join(HERE, c))
        if os.path.isdir(p):
            return p
    return os.path.join(HERE, cands[0])

FONT_DIR = _find('fonts', '../assets/fonts')
ART_DIR = _find('assets', '../assets/art')
W, H, FPS = 1080, 1920, 30
INK = (30, 26, 36); MUTE = (108, 96, 118); WHITE = (255, 255, 255)
ACC = (255, 45, 138); BLUE = (221, 233, 255); PINK = (255, 214, 231)
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 80, W - 140, 220, H - 420
CAP_Y = 1238                       # captions band (centre); scene content stays above about 1160
THEMES = [((221, 233, 255), (255, 214, 231), (255, 45, 138)),   # 0 blush, the brand look
          ((214, 245, 236), (226, 232, 255), (0, 128, 110)),     # 1 mint
          ((255, 236, 214), (255, 214, 231), (226, 84, 30)),     # 2 sunset
          ((234, 226, 255), (214, 236, 255), (110, 72, 230))]    # 3 lilac
HQ_AGENTS = ('content', 'planner', 'analyst', 'research', 'builder')
BRAND = 'TinyOfficeLab'          # written as one word, never in capitals (TINYOFFICELAB is unreadable)
CAST = {   # every agent is a character: colour, hat, eyewear, prop, brows, signature move
    'content':   dict(col=(92, 208, 230),  hat='beret',    eyes=None,    prop='camera',    brow='happy',      move='flash'),
    'planner':   dict(col=(120, 176, 255), hat=None,       eyes='round', prop='clipboard', brow='calm',       move='check'),
    'analyst':   dict(col=(178, 146, 255), hat=None,       eyes='rect',  prop='chart',     brow='skeptic',    move='chart'),
    'research':  dict(col=(132, 150, 255), hat='fedora',   eyes=None,    prop='magnifier', brow='narrow',     move='magnify'),
    'builder':   dict(col=(255, 140, 184), hat='hardhat',  eyes=None,    prop='hammer',    brow='determined', move='hammer'),
    'chief':     dict(col=(255, 120, 170), hat='crown',    eyes=None,    prop='clipboard', brow='calm',       move='check'),
    'inbox':     dict(col=(110, 210, 172), hat=None,       eyes='round', prop='envelope',  brow='happy',      move='mail'),
    'sales':     dict(col=(255, 170, 120), hat='headset',  eyes=None,    prop='phone',     brow='happy',      move='type'),
    'marketing': dict(col=(255, 196, 80),  hat=None,       eyes=None,    prop='megaphone', brow='happy',      move='megaphone'),
    'finance':   dict(col=(112, 204, 132), hat='visor',    eyes='round', prop='coin',      brow='skeptic',    move='coins'),
    'ops':       dict(col=(164, 178, 200), hat='cap',      eyes=None,    prop='box',       brow='determined', move='ship'),
    'coach':     dict(col=(255, 150, 92),  hat='headband', eyes=None,    prop='stopwatch', brow='determined', move='alarm'),
    'network':   dict(col=(182, 208, 100), hat=None,       eyes=None,    prop='phone',     brow='happy',      move='type'),
}
NICK = {'planner': 'THE BOSS', 'analyst': 'THE SKEPTIC', 'content': 'THE INFLUENCER', 'research': 'THE DETECTIVE',
        'builder': 'THE ENGINEER', 'human': 'THE HUMAN', 'chief': 'THE CHIEF', 'inbox': 'THE GATEKEEPER', 'sales': 'THE CLOSER',
        'marketing': 'THE HYPE', 'finance': 'THE ACCOUNTANT', 'ops': 'THE FIXER', 'coach': 'THE COACH', 'network': 'THE CONNECTOR'}
VOICE_CAST = {   # (pocket voice, semitones, tempo): every character sounds different
    'planner': ('javert', 0.0, 1.1), 'analyst': ('caro_davy', 0.0, 1.08), 'content': ('marius', 0.0, 1.08),
    'research': ('alba', 0.0, 1.0), 'builder': ('javert', 0.0, 1.16), 'human': ('alba', 0.0, 1.05),
    'narrator': ('alba', 0.0, 1.05), 'chief': ('javert', 0.0, 1.08), 'inbox': ('caro_davy', 0.0, 1.08),
    'sales': ('marius', 0.0, 1.08), 'marketing': ('marius', 0.0, 1.12), 'finance': ('caro_davy', 0.0, 1.06),
    'ops': ('javert', 0.0, 1.12), 'coach': ('javert', 0.0, 1.14), 'network': ('alba', 0.0, 1.05)}
ACTION_PROP = {'flash': 'camera', 'post': 'phone', 'check': 'clipboard', 'alarm': 'stopwatch', 'chart': 'chart',
               'stamp': None, 'magnify': 'magnifier', 'tabs': 'magnifier', 'hammer': 'hammer', 'ship': 'box',
               'type': 'phone', 'mail': 'envelope', 'coins': 'coin', 'megaphone': 'megaphone'}
TYPES = ('offer', 'team', 'hook', 'talk', 'intro', 'moment', 'card', 'slam', 'list', 'check', 'notif', 'stat', 'code', 'chat', 'office', 'cta')
BASE_DUR = {'offer': 3.0, 'team': 1.9, 'hook': 1.8, 'talk': 1.2, 'intro': 1.15, 'moment': 0.9, 'card': 1.5, 'slam': 0.9, 'list': 2.0, 'check': 1.8,
            'notif': 1.8, 'stat': 1.6, 'code': 2.2, 'chat': 2.0, 'office': 1.3, 'cta': 1.9}
NO_CAPTIONS = ('intro', 'slam', 'offer')


# ---------------- basics ----------------

@functools.lru_cache(maxsize=256)
def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), max(8, int(size)))

F_BLACK = lambda s: font('FiraSans-Black.ttf', s)
F_XB = lambda s: font('FiraSans-ExtraBold.ttf', s)
F_BOLD = lambda s: font('NunitoSans-ExtraBold.ttf', s)
F_TEXT = lambda s: font('NunitoSans-Regular.ttf', s)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def ease(t):            # ease-out cubic
    t = clamp(t); return 1 - (1 - t) ** 3

def ease_io(t):
    t = clamp(t); return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2

def back(t, s=1.7):     # spring with overshoot
    t = clamp(t); return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2

def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))

def S(v, n=200):
    return str(v if isinstance(v, (str, int, float)) else '')[:n]


_T = 0.0                  # seconds since the video started; set by render() for every frame
_SPARKS = []
_BG = {}


def set_theme(i):
    global BLUE, PINK, ACC
    BLUE, PINK, ACC = THEMES[int(i) % len(THEMES)]
    _BG.clear()


def bg_light():
    if 'light' not in _BG:
        y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
        k = (x * 0.55 + y * 0.45)[..., None]
        arr = np.array(BLUE)[None, None, :] * (1 - k) + np.array(PINK)[None, None, :] * k
        _BG['light'] = Image.fromarray(arr.astype('uint8'), 'RGB')
    im = _BG['light'].copy()
    if _SPARKS:
        dr = ImageDraw.Draw(im, 'RGBA')
        for x0, y0, r, sp, ph in _SPARKS:
            yy = (y0 - sp * _T) % (H + 80) - 40
            xx = x0 + 14 * math.sin(_T * 0.7 + ph)
            a = int(80 + 60 * math.sin(_T * 1.3 + ph))
            dr.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, a))
    return im


def bg_pattern(col, kind='stripes', t=0.0, speed=260):
    """Bold colour with a moving pattern: stripes (speed lines), dots (halftone) or rays (sunburst)."""
    key = (col, kind)
    if key not in _BG:
        big = Image.new('RGB', (W + 400, H + 400), col)
        d = ImageDraw.Draw(big, 'RGBA')
        light = mix(col, WHITE, 0.22)
        if kind == 'stripes':
            for x in range(-H, W + 800, 130):
                d.polygon([(x, 0), (x + 60, 0), (x + 60 + H + 400, H + 400), (x + H + 400, H + 400)], fill=light + (255,))
        elif kind == 'dots':
            for yy in range(0, H + 400, 44):
                for xx in range(0, W + 400, 44):
                    r = 4 + 7 * (yy / (H + 400))
                    o = 22 if (yy // 44) % 2 else 0
                    d.ellipse((xx + o - r, yy - r, xx + o + r, yy + r), fill=light + (255,))
        else:  # rays
            cx, cy = (W + 400) / 2, (H + 400) / 2 - 300
            for k in range(24):
                a0 = 2 * math.pi * k / 24; a1 = a0 + math.pi / 24
                d.polygon([(cx, cy), (cx + 3000 * math.cos(a0), cy + 3000 * math.sin(a0)),
                           (cx + 3000 * math.cos(a1), cy + 3000 * math.sin(a1))], fill=light + (255,))
        _BG[key] = big
    off = int((t * speed) % 130) if kind == 'stripes' else 0
    return _BG[key].crop((200 - off, 200 - off // 2, 200 - off + W, 200 - off // 2 + H))


def wrap(draw, text, fnt, width):
    words, lines, cur = str(text).split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if draw.textlength(test, font=fnt) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            while draw.textlength(w, font=fnt) > width and len(w) > 4:   # one very long word: hard break
                k = max(1, int(len(w) * width / max(1, draw.textlength(w, font=fnt))) - 1)
                lines.append(w[:k]); w = w[k:]
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, fn, width, max_lines, start, smallest):
    size = start
    while True:
        f = fn(size); lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines or size <= smallest:
            return f, lines[:max_lines]
        size -= 6


def outlined(dr, xy, text, f, fill, stroke=8, sfill=INK, anchor='la', shadow=0):
    if shadow:
        dr.text((xy[0] + shadow, xy[1] + shadow), text, font=f, fill=sfill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
    dr.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)


def pill(draw, x, y, text, fnt, fill, fg, padx=34, h=None, outline=None):
    h = h or int(fnt.size * 1.85)
    w = draw.textlength(text, font=fnt) + padx * 2
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=fill, outline=outline, width=5 if outline else 0)
    draw.text((x + padx, y + h / 2), text, font=fnt, fill=fg, anchor='lm')
    return w, h


def marked_title(dr, text, f, x, y, width, t=1.0, lh=1.04, align='left', color=INK):
    """Title with *starred* words on an accent marker that sweeps in (frame 0 already shows every word)."""
    words, marks, span = [], [], False
    for w in str(text).split():
        opens = w.startswith('*'); closes = w.rstrip('.,!?;:').endswith('*') and len(w.strip('*.,!?;:')) > 0
        clean = w.replace('*', '')
        if not clean:
            continue
        words.append(clean); marks.append(span or opens)
        if opens and not closes:
            span = True
        if closes:
            span = False
    space = dr.textlength(' ', font=f)
    lines, cur, curw = [], [], 0.0
    for i, w in enumerate(words):
        ww = dr.textlength(w, font=f)
        if cur and curw + space + ww > width:
            lines.append((cur, curw)); cur, curw = [], 0.0
        cur.append((i, w, ww)); curw += (space if len(cur) > 1 else 0) + ww
    if cur:
        lines.append((cur, curw))
    asc = f.size * lh
    sweep = ease((t - 0.05) / 0.25)
    for li, (line, lw) in enumerate(lines[:4]):
        xx = x + ((width - lw) / 2 if align == 'center' else 0)
        yy = y + li * asc
        for i, w, ww in line:
            if marks[i]:
                pad = f.size * 0.1
                dr.rounded_rectangle((xx - pad, yy + f.size * 0.06, xx - pad + (ww + 2 * pad) * max(0.12, sweep), yy + f.size * 1.08),
                                     radius=int(f.size * 0.16), fill=ACC)
                dr.text((xx, yy), w, font=f, fill=WHITE if sweep > 0.5 else color)
            else:
                dr.text((xx, yy), w, font=f, fill=color)
            xx += ww + space
    return y + min(4, len(lines)) * asc


# ---------------- characters ----------------

def _limb(d, a, b, w, col, ol):
    for (px, py) in (a, b):
        d.ellipse((px - w / 2 - ol, py - w / 2 - ol, px + w / 2 + ol, py + w / 2 + ol), fill=INK)
    d.line([a, b], fill=INK, width=int(w + 2 * ol))
    d.line([a, b], fill=col, width=int(w))
    for (px, py) in (a, b):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=col)


def _rot(pts, ang, o):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(o[0] + (x - o[0]) * c - (y - o[1]) * s, o[1] + (x - o[0]) * s + (y - o[1]) * c) for x, y in pts]


def _hat(d, kind, cx, top, bw, u, ol):
    if kind == 'beret':
        d.ellipse((cx - 0.52 * bw - ol, top - 12 * u - ol, cx + 0.36 * bw + ol, top + 16 * u + ol), fill=INK)
        d.ellipse((cx - 0.52 * bw, top - 12 * u, cx + 0.36 * bw, top + 16 * u), fill=(232, 52, 96))
        d.ellipse((cx - 4 * u, top - 20 * u, cx + 4 * u, top - 10 * u), fill=INK)
    elif kind == 'fedora':
        brown, band = (140, 98, 66), (64, 46, 38)
        d.ellipse((cx - 0.66 * bw - ol, top + 2 * u - ol, cx + 0.66 * bw + ol, top + 22 * u + ol), fill=INK)
        d.ellipse((cx - 0.66 * bw, top + 2 * u, cx + 0.66 * bw, top + 22 * u), fill=brown)
        crown = [(cx - 0.36 * bw, top + 12 * u), (cx - 0.31 * bw, top - 26 * u), (cx, top - 20 * u), (cx + 0.31 * bw, top - 26 * u), (cx + 0.36 * bw, top + 12 * u)]
        d.polygon(crown, fill=brown, outline=INK, width=int(ol))
        d.rectangle((cx - 0.35 * bw, top + 1 * u, cx + 0.35 * bw, top + 9 * u), fill=band)
    elif kind == 'hardhat':
        y0 = (255, 196, 36)
        d.pieslice((cx - 0.52 * bw - ol, top - 22 * u - ol, cx + 0.52 * bw + ol, top + 38 * u + ol), 180, 360, fill=INK)
        d.pieslice((cx - 0.52 * bw, top - 22 * u, cx + 0.52 * bw, top + 38 * u), 180, 360, fill=y0)
        d.rounded_rectangle((cx - 0.62 * bw, top + 4 * u, cx + 0.62 * bw, top + 14 * u), radius=int(4 * u), fill=y0, outline=INK, width=int(ol))
        d.rectangle((cx - 4 * u, top - 21 * u, cx + 4 * u, top + 6 * u), fill=(236, 168, 20))
    elif kind == 'crown':
        g = (255, 205, 60)
        pts = [(cx - 0.36 * bw, top + 8 * u), (cx - 0.36 * bw, top - 20 * u), (cx - 0.18 * bw, top - 6 * u), (cx, top - 26 * u),
               (cx + 0.18 * bw, top - 6 * u), (cx + 0.36 * bw, top - 20 * u), (cx + 0.36 * bw, top + 8 * u)]
        d.polygon(pts, fill=g, outline=INK, width=int(ol))
        for gx in (-0.18, 0, 0.18):
            d.ellipse((cx + gx * bw - 4 * u, top - 2 * u, cx + gx * bw + 4 * u, top + 6 * u), fill=ACC)
    elif kind == 'headset':
        d.arc((cx - 0.5 * bw, top - 12 * u, cx + 0.5 * bw, top + 0.7 * bw), 190, 350, fill=INK, width=int(6 * u))
        d.rounded_rectangle((cx - 0.56 * bw, top + 18 * u, cx - 0.4 * bw, top + 40 * u), radius=int(5 * u), fill=INK)
        d.line([(cx - 0.47 * bw, top + 38 * u), (cx - 0.2 * bw, top + 62 * u)], fill=INK, width=int(4 * u))
        d.ellipse((cx - 0.23 * bw, top + 58 * u, cx - 0.15 * bw, top + 66 * u), fill=INK)
    elif kind == 'visor':
        d.chord((cx - 0.55 * bw, top + 4 * u, cx + 0.55 * bw, top + 30 * u), 180, 360, fill=(70, 200, 120), outline=INK, width=int(ol))
        d.rectangle((cx - 0.46 * bw, top + 15 * u, cx + 0.46 * bw, top + 21 * u), fill=(40, 150, 90))
    elif kind == 'cap':
        c = (90, 110, 150)
        d.pieslice((cx - 0.48 * bw - ol, top - 16 * u - ol, cx + 0.48 * bw + ol, top + 30 * u + ol), 180, 360, fill=INK)
        d.pieslice((cx - 0.48 * bw, top - 16 * u, cx + 0.48 * bw, top + 30 * u), 180, 360, fill=c)
        d.rounded_rectangle((cx, top + 3 * u, cx + 0.78 * bw, top + 12 * u), radius=int(4 * u), fill=c, outline=INK, width=int(ol))
    elif kind == 'headband':
        d.rectangle((cx - 0.5 * bw, top + 12 * u, cx + 0.5 * bw, top + 21 * u), fill=(232, 52, 70))
        d.polygon([(cx + 0.48 * bw, top + 14 * u), (cx + 0.7 * bw, top + 8 * u), (cx + 0.66 * bw, top + 22 * u)], fill=(232, 52, 70), outline=INK)


def _prop(d, kind, hx, hy, u, ol, ps=0.0, swing=0.0):
    """Draw the agent's prop at its hand. ps animates it (checks ticked, bars grown, stopwatch hand)."""
    o = int(ol)
    if kind == 'camera':
        d.rounded_rectangle((hx - 10 * u, hy - 40 * u, hx + 46 * u, hy - 4 * u), radius=int(7 * u), fill=(64, 58, 76), outline=INK, width=o)
        d.rectangle((hx + 4 * u, hy - 47 * u, hx + 20 * u, hy - 40 * u), fill=(64, 58, 76))
        d.ellipse((hx + 6 * u, hy - 35 * u, hx + 32 * u, hy - 9 * u), fill=(130, 205, 255), outline=WHITE, width=int(3 * u))
        d.ellipse((hx + 14 * u, hy - 27 * u, hx + 20 * u, hy - 21 * u), fill=WHITE)
        d.rectangle((hx - 6 * u, hy - 37 * u, hx + 2 * u, hy - 32 * u), fill=(255, 230, 120))
    elif kind == 'clipboard':
        d.rounded_rectangle((hx - 8 * u, hy - 58 * u, hx + 42 * u, hy + 6 * u), radius=int(5 * u), fill=(198, 142, 92), outline=INK, width=o)
        d.rectangle((hx - 3 * u, hy - 50 * u, hx + 37 * u, hy + 1 * u), fill=WHITE)
        d.rounded_rectangle((hx + 7 * u, hy - 62 * u, hx + 27 * u, hy - 53 * u), radius=int(3 * u), fill=(150, 156, 170), outline=INK, width=max(1, o // 2))
        done = int(ps * 3 + 0.001)
        for k in range(3):
            yy = hy - 42 * u + k * 14 * u
            d.rectangle((hx + 1 * u, yy, hx + 9 * u, yy + 8 * u), outline=INK, width=max(1, int(1.6 * u)))
            d.line([(hx + 13 * u, yy + 4 * u), (hx + 33 * u, yy + 4 * u)], fill=(170, 160, 180), width=max(2, int(2.5 * u)))
            if k < done:
                d.line([(hx + 1 * u, yy + 3 * u), (hx + 5 * u, yy + 8 * u), (hx + 12 * u, yy - 3 * u)], fill=ACC, width=max(2, int(3 * u)))
    elif kind == 'chart':
        d.rounded_rectangle((hx - 4 * u, hy - 52 * u, hx + 56 * u, hy + 2 * u), radius=int(5 * u), fill=WHITE, outline=INK, width=o)
        for k, hgt in enumerate((0.38, 0.62, 0.95)):
            bh = 38 * u * hgt * clamp(ps * 1.25 - k * 0.12)
            d.rectangle((hx + (6 + k * 16) * u, hy - 4 * u - bh, hx + (16 + k * 16) * u, hy - 4 * u), fill=ACC if k == 2 else (178, 146, 255))
    elif kind == 'magnifier':
        lx, ly = hx + 26 * u, hy - 28 * u
        d.line([(hx, hy), (lx - 10 * u, ly + 10 * u)], fill=INK, width=int(7 * u))
        d.ellipse((lx - 18 * u, ly - 18 * u, lx + 18 * u, ly + 18 * u), fill=(205, 235, 255), outline=INK, width=int(5 * u))
        d.arc((lx - 11 * u, ly - 11 * u, lx + 7 * u, ly + 7 * u), 200, 260, fill=WHITE, width=max(2, int(3 * u)))
    elif kind == 'hammer':
        end = _rot([(hx, hy - 48 * u)], swing, (hx, hy))[0]
        d.line([(hx, hy + 6 * u), end], fill=(150, 104, 70), width=int(8 * u))
        head = _rot([(hx - 15 * u, hy - 58 * u), (hx + 15 * u, hy - 58 * u), (hx + 15 * u, hy - 44 * u), (hx - 15 * u, hy - 44 * u)], swing, (hx, hy))
        d.polygon(head, fill=(150, 156, 172), outline=INK, width=o)
    elif kind == 'envelope':
        d.rectangle((hx - 4 * u, hy - 36 * u, hx + 46 * u, hy - 2 * u), fill=WHITE, outline=INK, width=o)
        d.line([(hx - 4 * u, hy - 36 * u), (hx + 21 * u, hy - 16 * u), (hx + 46 * u, hy - 36 * u)], fill=INK, width=max(2, int(2.5 * u)))
    elif kind == 'phone':
        d.rounded_rectangle((hx - 4 * u, hy - 50 * u, hx + 26 * u, hy + 4 * u), radius=int(6 * u), fill=INK)
        d.rounded_rectangle((hx - 1 * u, hy - 45 * u, hx + 23 * u, hy - 1 * u), radius=int(4 * u), fill=(120, 220, 255))
    elif kind == 'megaphone':
        d.polygon([(hx, hy - 14 * u), (hx + 44 * u, hy - 34 * u), (hx + 44 * u, hy + 10 * u), (hx, hy - 4 * u)], fill=(255, 120, 90), outline=INK, width=o)
        d.ellipse((hx + 38 * u, hy - 34 * u, hx + 50 * u, hy + 10 * u), fill=WHITE, outline=INK, width=o)
    elif kind == 'coin':
        d.ellipse((hx - 4 * u, hy - 38 * u, hx + 30 * u, hy - 4 * u), fill=(255, 205, 60), outline=INK, width=o)
        d.text((hx + 13 * u, hy - 21 * u), '$', font=F_BLACK(int(24 * u)), fill=(200, 140, 20), anchor='mm')
    elif kind == 'box':
        d.rectangle((hx - 6 * u, hy - 42 * u, hx + 42 * u, hy), fill=(206, 162, 112), outline=INK, width=o)
        d.rectangle((hx + 13 * u, hy - 42 * u, hx + 23 * u, hy), fill=(236, 214, 170))
    elif kind == 'stopwatch':
        cx, cy = hx + 16 * u, hy - 22 * u
        d.rectangle((cx - 4 * u, cy - 26 * u, cx + 4 * u, cy - 18 * u), fill=INK)
        d.ellipse((cx - 19 * u, cy - 19 * u, cx + 19 * u, cy + 19 * u), fill=WHITE, outline=INK, width=int(4 * u))
        a = math.radians(ps * 360 - 90)
        d.line([(cx, cy), (cx + 13 * u * math.cos(a), cy + 13 * u * math.sin(a))], fill=ACC, width=max(2, int(3 * u)))


def _face(d, c, cx, top, bw, bh, u, ol, look, blink, mouth):
    ey = top + 0.36 * bh
    for side in (-1, 1):
        ex = cx + side * 0.2 * bw
        if blink:
            d.line([(ex - 10 * u, ey), (ex + 10 * u, ey)], fill=INK, width=max(2, int(3.5 * u)))
        else:
            d.ellipse((ex - 11 * u, ey - 13 * u, ex + 11 * u, ey + 13 * u), fill=WHITE, outline=INK, width=max(2, int(2.6 * u)))
            px = ex + look * 4.5 * u
            d.ellipse((px - 6 * u, ey - 5 * u, px + 6 * u, ey + 7 * u), fill=INK)
            d.ellipse((px - 3.5 * u, ey - 3 * u, px - 0.5 * u, ey), fill=WHITE)
    by = ey - 19 * u; lw = max(2, int(4 * u)); br = c['brow']
    for side in (-1, 1):
        ex = cx + side * 0.2 * bw
        if br == 'happy':
            d.arc((ex - 10 * u, by - 4 * u, ex + 10 * u, by + 8 * u), 200, 340, fill=INK, width=lw)
        elif br == 'calm':
            d.line([(ex - 9 * u, by), (ex + 9 * u, by)], fill=INK, width=lw)
        elif br == 'skeptic':
            dy = -6 * u if side < 0 else 2 * u
            d.line([(ex - 9 * u, by + dy), (ex + 9 * u, by + dy - side * 2 * u)], fill=INK, width=lw)
        else:  # narrow / determined: inner ends down
            k = 5 if br == 'narrow' else 8
            d.line([(ex - side * 10 * u, by - 3 * u), (ex + side * -1 * u + side * 10 * u * 0, by + k * u * 0.6)], fill=INK, width=lw)
            d.line([(ex - side * 10 * u, by - 3 * u), (ex + side * 8 * u, by + k * u * 0.5)], fill=INK, width=lw)
    for side in (-1, 1):
        x = cx + side * 0.33 * bw
        d.ellipse((x - 7 * u, top + 0.55 * bh - 3 * u, x + 7 * u, top + 0.55 * bh + 3 * u), fill=(255, 140, 180))
    my = top + 0.56 * bh
    if isinstance(mouth, float):
        o = clamp(mouth)
        d.ellipse((cx - (6 + 4 * o) * u, my - 3 * u, cx + (6 + 4 * o) * u, my + (2 + 12 * o) * u), fill=INK)
        if o > 0.3:
            d.ellipse((cx - 4 * u, my + (1 + 7 * o) * u, cx + 4 * u, my + (2 + 11 * o) * u), fill=(255, 120, 150))
        return
    m = mouth or ('grin' if br in ('happy',) else 'smirk' if br == 'skeptic' else 'flat' if br in ('narrow', 'determined') else 'smile')
    if m == 'open':
        d.ellipse((cx - 7 * u, my - 4 * u, cx + 7 * u, my + 10 * u), fill=INK)
        d.ellipse((cx - 4 * u, my + 3 * u, cx + 4 * u, my + 9 * u), fill=(255, 120, 150))
    elif m == 'grin':
        d.chord((cx - 10 * u, my - 6 * u, cx + 10 * u, my + 10 * u), 0, 180, fill=INK)
        d.chord((cx - 7 * u, my - 4 * u, cx + 7 * u, my + 4 * u), 0, 180, fill=WHITE)
    elif m == 'smirk':
        d.arc((cx - 8 * u, my - 8 * u, cx + 10 * u, my + 4 * u), 10, 120, fill=INK, width=lw)
    elif m == 'flat':
        d.line([(cx - 7 * u, my + 1 * u), (cx + 7 * u, my - 1 * u)], fill=INK, width=lw)
    else:
        d.arc((cx - 9 * u, my - 8 * u, cx + 9 * u, my + 6 * u), 20, 160, fill=INK, width=lw)


def _human(d, cx, base, u, ol, look, blink, mouth, arm_l, arm_r, prop):
    """The human who built us: bigger than the agents, always a little worried."""
    skin, shirt, hair = (244, 204, 176), (96, 132, 204), (62, 46, 42)
    for side, ang in ((-1, arm_l), (1, arm_r)):
        sx, sy = cx + side * 36 * u, base - 44 * u
        a = math.radians(ang)
        hx, hy = sx + side * 30 * u * math.sin(a), sy + 30 * u * math.cos(a)
        _limb(d, (sx, sy), (hx, hy), 14 * u, shirt, ol)
        d.ellipse((hx - 8 * u, hy - 8 * u, hx + 8 * u, hy + 8 * u), fill=skin, outline=INK, width=int(ol * 0.7))
        if side == 1 and prop == 'mug':
            d.rounded_rectangle((hx - 2 * u, hy - 26 * u, hx + 22 * u, hy + 2 * u), radius=int(4 * u), fill=WHITE, outline=INK, width=int(ol))
            d.arc((hx + 16 * u, hy - 20 * u, hx + 30 * u, hy - 6 * u), 270, 90, fill=INK, width=max(2, int(3 * u)))
    d.rounded_rectangle((cx - 40 * u, base - 56 * u, cx + 40 * u, base + 2 * u), radius=int(18 * u), fill=shirt, outline=INK, width=int(ol))
    d.rectangle((cx - 7 * u, base - 62 * u, cx + 7 * u, base - 52 * u), fill=skin)
    if prop == 'box':                                  # fired: carrying his things in a box
        bx, by = cx, base - 14 * u
        d.ellipse((bx + 2 * u, by - 62 * u, bx + 26 * u, by - 34 * u), fill=(110, 190, 120), outline=INK, width=max(2, int(2 * u)))
        d.line([(bx + 14 * u, by - 36 * u), (bx + 14 * u, by - 22 * u)], fill=(80, 140, 90), width=max(2, int(3 * u)))
        d.rounded_rectangle((bx - 22 * u, by - 46 * u, bx - 6 * u, by - 26 * u), radius=int(3 * u), fill=WHITE, outline=INK, width=max(2, int(2 * u)))
        d.rectangle((bx - 36 * u, by - 30 * u, bx + 36 * u, by + 12 * u), fill=(206, 162, 112), outline=INK, width=int(ol))
        d.line([(bx - 36 * u, by - 20 * u), (bx + 36 * u, by - 20 * u)], fill=INK, width=max(2, int(2 * u)))
        for side in (-1, 1):
            d.ellipse((bx + side * 36 * u - 8 * u, by - 18 * u, bx + side * 36 * u + 8 * u, by - 2 * u), fill=skin, outline=INK, width=max(2, int(1.5 * u)))
    d.ellipse((cx - 28 * u, base - 122 * u, cx + 28 * u, base - 56 * u), fill=skin, outline=INK, width=int(ol))
    d.chord((cx - 29 * u, base - 126 * u, cx + 29 * u, base - 84 * u), 180, 360, fill=hair)
    ey = base - 92 * u
    for side in (-1, 1):
        ex = cx + side * 11 * u + look * 2 * u
        if blink:
            d.line([(ex - 4 * u, ey), (ex + 4 * u, ey)], fill=INK, width=max(2, int(2.5 * u)))
        else:
            d.ellipse((ex - 3.5 * u, ey - 4 * u, ex + 3.5 * u, ey + 4 * u), fill=INK)
        d.line([(ex - side * 6 * u, ey - 9 * u), (ex + side * 5 * u, ey - 12 * u)], fill=INK, width=max(2, int(2.8 * u)))
    my = base - 72 * u
    if isinstance(mouth, float):
        o = clamp(mouth)
        d.ellipse((cx - (4 + 3 * o) * u, my - 2 * u, cx + (4 + 3 * o) * u, my + (2 + 8 * o) * u), fill=INK)
    else:
        d.arc((cx - 6 * u, my, cx + 6 * u, my + 8 * u), 200, 340, fill=INK, width=max(2, int(2.5 * u)))
    d.ellipse((cx + 27 * u, base - 112 * u, cx + 35 * u, base - 100 * u), fill=(120, 200, 255), outline=INK, width=max(1, int(1.5 * u)))


@functools.lru_cache(maxsize=192)
def _sprite(key, h, look, blink, squash, arm_l, arm_r, mouth, ps, swing, prop, sticker):
    u = h / 100.0
    SW, SH = int(2.3 * h), int(1.9 * h)
    im = Image.new('RGBA', (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, base = SW / 2, 1.6 * h
    if key == 'human':
        _human(d, cx, base, u, max(3, 4.2 * u), look, blink, mouth, arm_l, arm_r, prop)
        return im
    c = CAST.get(key, CAST['content'])
    sq = clamp(squash, -0.25, 0.25)
    bw, bh = 84 * u * (1 + sq), 100 * u * (1 - sq)
    top = base - bh
    ol = max(3, 4.2 * u); col = c['col']
    for fx in (-0.22, 0.22):
        x = cx + fx * bw
        d.ellipse((x - 14 * u, base - 9 * u, x + 14 * u, base + 6 * u), fill=INK)
    dh = min(bw, bh * 0.95)
    for g, fill in ((ol, INK), (0, col)):
        r = bw / 2 + g
        d.ellipse((cx - r, top - g, cx + r, top + dh + g), fill=fill)
        d.rectangle((cx - r, top + dh / 2, cx + r, base - 12 * u), fill=fill)
        d.ellipse((cx - r, base - 26 * u - g, cx + r, base + g), fill=fill)
    belly = mix(col, WHITE, 0.38)
    d.ellipse((cx - 0.3 * bw, top + 0.52 * bh, cx + 0.3 * bw, base - 6 * u), fill=belly)
    if key == 'planner':   # the boss wears a tie
        ty = top + 0.66 * bh
        d.polygon([(cx - 7 * u, ty), (cx + 7 * u, ty), (cx + 4 * u, ty + 6 * u), (cx + 9 * u, ty + 30 * u), (cx, ty + 38 * u),
                   (cx - 9 * u, ty + 30 * u), (cx - 4 * u, ty + 6 * u)], fill=(220, 40, 70), outline=INK)
    _face(d, c, cx, top, bw, bh, u, ol, look, blink, mouth)
    if c['eyes']:
        ey = top + 0.36 * bh
        for side in (-1, 1):
            ex = cx + side * 0.2 * bw
            if c['eyes'] == 'round':
                d.ellipse((ex - 16 * u, ey - 16 * u, ex + 16 * u, ey + 16 * u), outline=INK, width=max(2, int(3.4 * u)))
            else:
                d.rounded_rectangle((ex - 17 * u, ey - 12 * u, ex + 17 * u, ey + 12 * u), radius=int(4 * u), outline=INK, width=max(2, int(3.4 * u)))
        d.line([(cx - 0.2 * bw + 16 * u, ey), (cx + 0.2 * bw - 16 * u, ey)], fill=INK, width=max(2, int(3 * u)))
    if c['hat']:
        _hat(d, c['hat'], cx, top, bw, u, ol)
    hand = None
    for side, ang in ((-1, arm_l), (1, arm_r)):
        sx, sy = cx + side * 0.44 * bw, top + 0.62 * bh
        a = math.radians(ang)
        hx, hy = sx + side * 28 * u * math.sin(a), sy + 28 * u * math.cos(a)
        _limb(d, (sx, sy), (hx, hy), 13 * u, col, ol)
        if side == 1:
            hand = (hx, hy)
    kind = prop if prop not in (None, '', 'default') else c['prop']
    if prop != 'none' and kind:
        _prop(d, kind, hand[0], hand[1], u, ol, ps, swing)
    if sticker:
        a = im.getchannel('A').filter(ImageFilter.MaxFilter(int(2 * round(5 * u / 2) + 1) if u > 2 else 7))
        out = Image.new('RGBA', im.size, (255, 255, 255, 0)); out.putalpha(a)
        out.alpha_composite(im); im = out
    return im


def agent(key, h, **pose):
    """RGBA sprite and its anchor (centre x, feet y). Pose values are rounded so frames can share cache."""
    p = dict(look=0.0, blink=False, squash=0.0, arm_l=22, arm_r=22, mouth=None, ps=0.0, swing=0.0, prop='default', sticker=False)
    p.update(pose)
    m = p['mouth']
    if isinstance(m, (int, float)) and not isinstance(m, bool):
        m = round(float(clamp(m)) * 3) / 3.0
    im = _sprite(key if (key in CAST or key == 'human') else 'content', int(h), round(p['look'], 1), bool(p['blink']), round(p['squash'], 2),
                 int(p['arm_l']) // 4 * 4, int(p['arm_r']) // 4 * 4, m, round(p['ps'], 2), int(p['swing']) // 3 * 3,
                 p['prop'], bool(p['sticker']))
    return im, (im.width / 2, 1.6 * int(h))


def put(frame, sprite_anchor, x, y, tilt=0.0, alpha=1.0, shadow=True):
    sp, (ax, ay) = sprite_anchor
    if shadow:
        d = ImageDraw.Draw(frame, 'RGBA'); r = sp.width * 0.16
        d.ellipse((x - r, y - r * 0.18, x + r, y + r * 0.18), fill=(30, 26, 36, 38))
    if tilt:
        sp = sp.rotate(tilt, resample=Image.BICUBIC, center=(ax, ay))
    if alpha < 1:
        sp = sp.copy(); sp.putalpha(sp.getchannel('A').point(lambda v: int(v * alpha)))
    frame.paste(sp, (int(x - ax), int(y - ay)), sp)


def blink_at(t, seed):
    ph = (t + seed * 0.37) % 2.6
    return ph < 0.09


# ---------------- scenes ----------------
# each returns an RGB frame (before camera); ctx carries timing helpers for the scene

def scene_team(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    y = 340
    kick = S(sc.get('kicker'), 16)
    if kick:
        k = back(t / 0.25) if not ctx['first'] else 1.0
        f = F_BLACK(56); w = dr.textlength(kick, font=f) + 64
        dr.rounded_rectangle((SAFE_L, y, SAFE_L + w * k, y + 92), radius=46, fill=ACC)
        if k > 0.6:
            dr.text((SAFE_L + 32, y + 46), kick, font=f, fill=WHITE, anchor='lm')
        y += 120
    title = S(sc.get('title'), 120)
    if title:
        f, _ = fit(dr, title.replace('*', ''), F_BLACK, SAFE_R - SAFE_L, 3, 104, 64)
        y = marked_title(dr, title, f, SAFE_L, y, SAFE_R - SAFE_L, t if not ctx['first'] else t + 0.35) + 20
    agents = [a for a in (sc.get('agents') or HQ_AGENTS) if a in CAST][:6] or list(HQ_AGENTS)
    n = len(agents)
    rows = [agents] if n <= 3 else [agents[:(n + 1) // 2], agents[(n + 1) // 2:]]
    h = 250 if n <= 3 else 220
    feet = [1120] if len(rows) == 1 else [max(y + 300, 960), 1150]
    for ri, row in enumerate(rows):
        gap = (SAFE_R - SAFE_L + 60) / len(row)
        for j, key in enumerate(row):
            i = ri * len(rows[0]) + j
            x = SAFE_L - 30 + gap * (j + 0.5) + (gap * 0.5 if ri == 1 and len(row) < len(rows[0]) else 0)
            ph = t * 1.7 - i * 0.14
            jump = max(0.0, math.sin(2 * math.pi * ph)) if ph > 0 else 0.0
            sq = -0.1 * jump + (0.12 * max(0.0, -math.sin(2 * math.pi * ph)) if ph > 0 else 0)
            look = clamp((540 - x) / 300, -1, 1)
            lvl = ctx['talk'](key)
            put(im, agent(key, h, look=look, blink=blink_at(t, i), squash=sq, arm_l=20 + 120 * jump, arm_r=20 + 60 * jump,
                          mouth=lvl if lvl > 0.04 else None), x, feet[ri] - 70 * jump)
    return im


SIDE = {'planner': 'L', 'human': 'R', 'analyst': 'R', 'content': 'L', 'research': 'R', 'builder': 'L'}


def _who(v):
    return v if (v in CAST or v == 'human') else None


def bubble(im, text, cx, head_y, t, reveal, side='L', top_limit=300):
    """Speech bubble above a character's head. The text types on while the character babbles (reveal 0..1)."""
    text = S(text, 60)
    if not text or t < 0:
        return
    dr0 = ImageDraw.Draw(im)
    f, lines = fit(dr0, text, F_BLACK, 780, 2, 72, 46)
    lh = f.size * 1.12
    bw = int(max(dr0.textlength(l, font=f) for l in lines) + 96)
    bh = int(len(lines) * lh + 64)
    bottom = max(top_limit + bh, head_y - 46)
    top = bottom - bh
    x0 = int(clamp(cx - bw / 2 + (90 if side == 'L' else -90), 40, W - 150 - bw))
    tail_x = clamp(cx + (40 if side == 'L' else -40), x0 + 60, x0 + bw - 60)
    lay = Image.new('RGBA', (bw + 30, bh + 90), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((10, 16, bw + 10, bh + 16), radius=44, fill=INK)                      # shadow
    tx = tail_x - x0
    d.polygon([(tx - 34, bh - 4), (tx + 26, bh - 4), (tx + (-8 if side == 'L' else 8), bh + 70)], fill=INK)
    d.rounded_rectangle((0, 0, bw, bh), radius=44, fill=WHITE, outline=INK, width=8)
    d.polygon([(tx - 26, bh - 12), (tx + 18, bh - 12), (tx + (-6 if side == 'L' else 6), bh + 56)], fill=WHITE)
    d.line([(tx - 30, bh - 6), (tx + (-6 if side == 'L' else 6), bh + 56), (tx + 22, bh - 6)], fill=INK, width=8)
    shown = int(round(len(text) * clamp(reveal)))
    left = shown
    for i, ln in enumerate(lines):
        part = ln[:max(0, left)]; left -= len(ln) + 1
        if part:
            d.text((48, 30 + i * lh), part, font=f, fill=INK)
    k = back(t / 0.16, 1.8)
    s = clamp(k, 0.05, 1.12)
    if abs(s - 1) > 0.01:
        lay = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BILINEAR)
    px = int(x0 + tx - tx * s); py = int(top + (bh + 56) - (bh + 56) * s)
    im.paste(lay, (px, py), lay)


def scene_talk(sc, t, d, ctx):
    """Two characters in the office, one talking: shot and reverse shot, like a sitcom.
    The talker's words appear in a bubble while it babbles (babble.py); the title, if any, is the frame-0 hook."""
    spk = _who(sc.get('agent')) or 'planner'
    lis = _who(sc.get('to'))
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    title = S(sc.get('title'), 90)
    line = S(sc.get('line'), 60) if not title else ''
    ty = 0
    if title:
        f, _ = fit(dr, title.replace('*', ''), F_BLACK, SAFE_R - SAFE_L, 3, 104, 64)
        ty = marked_title(dr, title, f, SAFE_L, 300, SAFE_R - SAFE_L, t if not ctx['first'] else t + 0.35)
    elif not line:
        dr.rounded_rectangle((600, 330, 960, 640), radius=26, fill=(196, 228, 255), outline=INK, width=7)
        cx = 560 + ((_T * 50) % 460)
        dr.ellipse((cx - 70, 420, cx + 30, 470), fill=WHITE); dr.ellipse((cx - 30, 400, cx + 50, 460), fill=WHITE)
        dr.line([(780, 330), (780, 640)], fill=INK, width=6)
        dr.ellipse((130, 360, 260, 490), fill=WHITE, outline=INK, width=7)
        a = _T * 2.2
        dr.line([(195, 425), (195 + 42 * math.cos(a), 425 + 42 * math.sin(a))], fill=ACC, width=7)
        dr.line([(195, 425), (195, 380)], fill=INK, width=7)
    s_side = SIDE.get(spk, 'L')
    sx, lx = (390, 820) if s_side == 'L' else (700, 270)
    lvl = ctx['talk'](spk)
    react = sc.get('react') if sc.get('react') in ('open', 'grin', 'smirk', 'flat', 'smile') else None
    hprop = sc.get('prop') if sc.get('prop') in ('mug', 'box') else 'mug'
    if lis:
        hh = 330 if lis == 'human' else 380
        jump = 0.12 * math.exp(-t * 8) * math.cos(t * 30) if react == 'open' else 0.0
        put(im, agent(lis, hh, look=-0.9 if s_side == 'R' else 0.9, blink=blink_at(t, 5), mouth=react, squash=jump,
                      arm_l=20, arm_r=20 if lis != 'human' else 25, prop=hprop if lis == 'human' else 'none'), lx, 1080)
    sh = 470 if spk == 'human' else 540
    if title and ty > 600:
        sh = int(sh * max(0.62, 1 - (ty - 600) / 700))
    put(im, agent(spk, sh, look=0.8 if s_side == 'L' else -0.8, blink=blink_at(t, 1), mouth=lvl if lvl > 0.04 else (react or 'smile'),
                  squash=0.025 * math.sin(t * 7) + 0.05 * lvl, arm_l=20 + 25 * lvl, arm_r=40 + 90 * lvl,
                  prop='none' if spk != 'human' else hprop), sx, 1160)
    dr.rounded_rectangle((-40, 1040, W + 40, 1200), radius=30, fill=(226, 184, 140), outline=INK, width=8)
    dr.rounded_rectangle((420, 990, 660, 1050), radius=10, fill=INK)
    nick = S(sc.get('nick') or NICK.get(spk, spk.upper()), 22)       # a nameplate on the desk
    f2 = F_BLACK(42); w = dr.textlength(nick, font=f2) + 56
    x0 = clamp(sx - w / 2, 30, W - 30 - w)
    col = CAST[spk]['col'] if spk in CAST else (96, 132, 204)
    dr.rounded_rectangle((x0, 1072, x0 + w, 1146), radius=14, fill=col, outline=INK, width=6)
    dr.text((x0 + w / 2, 1109), nick, font=f2, fill=INK, anchor='mm')
    if line:
        head = 1160 - sh - (0.12 * sh if spk in CAST and CAST[spk]['hat'] else 0)
        bubble(im, line, sx, head, t - 0.05, ctx['reveal'](t), side=s_side)
    return im


def scene_hook(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    tt = t if not ctx['first'] else t + 0.35
    y = 350
    kick = S(sc.get('kicker'), 16)
    if kick:
        f = F_BLACK(60); w = dr.textlength(kick, font=f) + 70
        dr.rounded_rectangle((SAFE_L, y, SAFE_L + w, y + 100), radius=50, fill=ACC)
        dr.text((SAFE_L + 35, y + 50), kick, font=f, fill=WHITE, anchor='lm')
        y += 140
    title = S(sc.get('title'), 120)
    f, _ = fit(dr, title.replace('*', ''), F_BLACK, SAFE_R - SAFE_L, 4, 132, 72)
    y2 = marked_title(dr, title, f, SAFE_L, y, SAFE_R - SAFE_L, tt)
    chip = S(sc.get('chip'), 40)
    if chip and tt > 0.5:
        k = back((tt - 0.5) / 0.25)
        f2 = F_BLACK(58); w = dr.textlength(chip, font=f2) + 70
        dr.rounded_rectangle((SAFE_L, y2 + 40, SAFE_L + w * k, y2 + 144), radius=52, fill=WHITE, outline=INK, width=5)
        if k > 0.7:
            dr.text((SAFE_L + 35, y2 + 92), chip, font=f2, fill=INK, anchor='lm')
    key = sc.get('agent') if sc.get('agent') in CAST else None
    if key:
        put(im, agent(key, 300, look=-0.6, blink=blink_at(t, 2), squash=0.06 * math.sin(t * 9), arm_r=40 + 30 * math.sin(t * 6)), 760, 1140)
    return im


def scene_intro(sc, t, d, ctx):
    """Film-style hero intro: the character bursts in from the side, lands with a hit, and its name slams in
    BELOW it, so the face always stays clear."""
    key = sc.get('agent') if sc.get('agent') in CAST else 'content'
    c = CAST[key]
    side = sc.get('from') if sc.get('from') in ('left', 'right') else ('left' if ctx['intro_n'] % 2 == 0 else 'right')
    sgn = -1 if side == 'left' else 1
    T0, HIT = 0.05, 0.38
    HCH, FEET, X = 560, 1000, 540
    im = bg_pattern(mix(c['col'], INK, 0.18), 'rays' if ctx['intro_n'] % 2 else 'dots', t)
    dr = ImageDraw.Draw(im, 'RGBA')
    if t < HIT:
        q = (t - T0) / (HIT - T0)
        for k in range(9):                                    # speed lines on the trailing side
            yy = 420 + k * 68
            ln = 240 + 160 * ((k * 37) % 5) / 5
            xs = X + sgn * (260 + ((k * 53) % 7) * 30) + sgn * W * (1 - back(max(q, 0.0), 1.2))
            dr.line([(xs, yy), (xs + sgn * ln, yy)], fill=(255, 255, 255, 170), width=10)
        pose = dict(arm_l=80, arm_r=80, squash=-0.12, mouth='open', prop='none')
        for g, a in ((3, 0.14), (2, 0.24), (1, 0.38)):        # motion trail
            qg = (t - 0.03 * g - T0) / (HIT - T0)
            if qg > 0:
                put(im, agent(key, HCH, **pose), X + sgn * W * (1 - back(qg, 1.2)), FEET, tilt=-sgn * 12, alpha=a, shadow=False)
        if q > 0:
            put(im, agent(key, HCH, **pose), X + sgn * W * (1 - back(q, 1.2)), FEET, tilt=-sgn * 12 * (1 - clamp(q)))
    else:
        tl = t - HIT
        if tl < 0.32:
            r = 140 + 800 * ease(tl / 0.32); a = int(210 * (1 - tl / 0.32))
            dr.ellipse((X - r, 700 - r, X + r, 700 + r), outline=(255, 255, 255, a), width=34)
        sq = 0.16 * math.exp(-tl * 9) * math.cos(tl * 30)
        lvl = ctx['talk'](key)
        bob = 6 * math.sin(tl * 5)
        put(im, agent(key, HCH, squash=sq, arm_l=30, arm_r=150, mouth=lvl if lvl > 0.04 else 'grin', ps=1.0,
                      look=0.0, blink=blink_at(t, 4), sticker=True), X, FEET + bob)
    num = S(sc.get('num'), 10)
    if num:
        pill(dr, SAFE_L, 336, 'AGENT ' + num, F_BLACK(40), INK, WHITE, padx=26)
    if t >= HIT:
        tl = t - HIT
        name = S(sc.get('name') or NICK.get(key, key.upper()), 16).upper()
        k = back(tl / 0.16, 2.0)
        base = fit(dr, name, F_BLACK, SAFE_R - SAFE_L + 40, 1, 190, 100)[0].size
        f = F_BLACK(int(base * (1 + 0.5 * (1 - clamp(k, 0, 1.2)))))
        layer = Image.new('RGBA', (W, 380), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        outlined(ld, (W / 2 - 30, 190), name, f, WHITE, stroke=14, anchor='mm', shadow=14)
        layer = layer.rotate(-3, resample=Image.BICUBIC)
        im.paste(layer, (0, 930), layer)
        tag = S(sc.get('tag') or (key + ' agent'), 32).upper()
        if tl > 0.12:
            kk = ease((tl - 0.12) / 0.18)
            f2 = F_BLACK(48); w = dr.textlength(tag, font=f2) + 70
            x = (W - w) / 2 - 30 + sgn * 320 * (1 - kk)
            dr.rounded_rectangle((x, 1268, x + w, 1360), radius=46, fill=WHITE, outline=INK, width=7)
            dr.text((x + 35, 1314), tag, font=f2, fill=INK, anchor='lm')
    return im


def _moment_object(im, dr, action, key, p, cx, cy, text):
    """The thing the agent acts on, drawn next to it. p runs 0..1 across the beat."""
    c = CAST[key]
    if action in ('flash', 'post'):
        if 0.3 < p < 0.5:
            a = int(255 * (1 - abs(p - 0.4) / 0.1))
            dr.ellipse((cx - 260, cy - 260, cx + 260, cy + 260), fill=(255, 255, 255, a))
            for k in range(12):
                ang = 2 * math.pi * k / 12
                dr.line([(cx + 140 * math.cos(ang), cy + 140 * math.sin(ang)), (cx + 330 * math.cos(ang), cy + 330 * math.sin(ang))], fill=(255, 255, 255, a), width=14)
        for k in range(3):
            q = ease((p - 0.45 - k * 0.08) / 0.3)
            if q > 0:
                x = cx + 40 + q * (200 + 0 * k) - 120; y = cy - 330 + k * 175
                dr.rounded_rectangle((x, y, x + 120, y + 150), radius=18, fill=mix(c['col'], WHITE, 0.2), outline=INK, width=6)
                dr.polygon([(x + 48, y + 52), (x + 48, y + 98), (x + 84, y + 75)], fill=WHITE)
    elif action == 'check':
        x, y = cx - 230, cy - 380
        dr.rounded_rectangle((x, y, x + 460, y + 520), radius=30, fill=WHITE, outline=INK, width=8)
        for k in range(3):
            yy = y + 70 + k * 145
            dr.rounded_rectangle((x + 40, yy, x + 120, yy + 80), radius=14, outline=INK, width=7)
            dr.rounded_rectangle((x + 150, yy + 28, x + 400, yy + 52), radius=12, fill=(214, 206, 222))
            q = back((p - 0.2 - k * 0.2) / 0.15)
            if p > 0.2 + k * 0.2:
                s = 1 + 0.4 * (1 - q)
                dr.line([(x + 50, yy + 38), (x + 74, yy + 66 * s), (x + 118 * s, yy + 6)], fill=ACC, width=16)
    elif action == 'alarm':
        wob = 10 * math.sin(p * 60) if p < 0.7 else 0
        r = 190
        dr.ellipse((cx - r + wob, cy - r - 120, cx + r + wob, cy + r - 120), fill=WHITE, outline=INK, width=12)
        for s in (-1, 1):
            dr.ellipse((cx + s * 150 - 50 + wob, cy - 330 - 50, cx + s * 150 + 50 + wob, cy - 330 + 50), fill=ACC, outline=INK, width=8)
        tx = S(text, 10) or '5:51'
        dr.text((cx + wob, cy - 120), tx, font=F_BLACK(110), fill=INK, anchor='mm')
        if p < 0.7:
            for s in (-1, 1):
                for k in range(3):
                    dr.arc((cx + s * (230 + k * 40) - 60, cy - 220 - 60, cx + s * (230 + k * 40) + 60, cy - 220 + 60),
                           300 if s > 0 else 120, 60 if s > 0 else 240, fill=INK, width=10)
    elif action == 'chart':
        x, y = cx - 250, cy - 430
        dr.rounded_rectangle((x, y, x + 500, y + 470), radius=30, fill=WHITE, outline=INK, width=8)
        for k, hgt in enumerate((0.35, 0.55, 0.8, 1.0)):
            q = back((p - 0.1 - k * 0.1) / 0.25)
            bh = 330 * hgt * clamp(q, 0, 1.15)
            dr.rounded_rectangle((x + 50 + k * 110, y + 420 - bh, x + 130 + k * 110, y + 420), radius=12, fill=ACC if k == 3 else c['col'], outline=INK, width=6)
        if p > 0.55:
            q = ease((p - 0.55) / 0.25)
            dr.line([(x + 60, y + 330), (x + 60 + 380 * q, y + 330 - 260 * q)], fill=INK, width=14)
    elif action == 'stamp':
        tx = (S(text, 18) or 'REAL').upper()
        x, y = cx - 260, cy - 420
        dr.rounded_rectangle((x, y, x + 520, y + 380), radius=20, fill=WHITE, outline=INK, width=8)
        for k in range(5):
            dr.rounded_rectangle((x + 50, y + 50 + k * 60, x + 470 - (k % 2) * 90, y + 72 + k * 60), radius=10, fill=(222, 214, 230))
        if p < 0.32:
            q = ease(p / 0.32); sy = y - 300 + 360 * q
            dr.rounded_rectangle((cx - 90, sy - 140, cx + 90, sy), radius=24, fill=(150, 104, 70), outline=INK, width=8)
            dr.rectangle((cx - 130, sy, cx + 130, sy + 40), fill=(230, 50, 80), outline=INK, width=8)
        else:
            lay = Image.new('RGBA', (560, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            f, _ = fit(ld, tx, F_BLACK, 470, 1, 110, 50)
            ld.rounded_rectangle((10, 20, 550, 180), radius=26, outline=(230, 40, 80, 235), width=14)
            ld.text((280, 100), tx, font=f, fill=(230, 40, 80, 235), anchor='mm')
            lay = lay.rotate(-9, resample=Image.BICUBIC, expand=True)
            im.paste(lay, (int(cx - lay.width / 2), int(y + 90)), lay)
    elif action in ('magnify', 'tabs'):
        n = 3 if action == 'magnify' else 4
        for k in range(n):
            q = ease((p - k * 0.12) / 0.2) if action == 'tabs' else 1
            if q <= 0:
                continue
            x = cx - 330 + k * (60 if action == 'tabs' else 0); y = cy - 470 + k * (70 if action == 'tabs' else 160)
            w, hh = (520, 330) if action == 'tabs' else (560, 130)
            dr.rounded_rectangle((x, y, x + w * q, y + hh), radius=20, fill=WHITE, outline=INK, width=7)
            if q > 0.9:
                dr.rounded_rectangle((x + 24, y + 26, x + 200, y + 50), radius=10, fill=c['col'])
                dr.rounded_rectangle((x + 24, y + 70, x + w - 60, y + 90), radius=10, fill=(222, 214, 230))
                ok = action == 'tabs' or k != 1
                if p > (0.55 if action == 'magnify' else 0.2 + k * 0.12):
                    bx, by = x + w - 70, y + 20
                    dr.ellipse((bx - 34, by - 4, bx + 34, by + 64), fill=(60, 190, 110) if ok else (230, 50, 80), outline=INK, width=6)
                    if ok:
                        dr.line([(bx - 16, by + 30), (bx - 4, by + 44), (bx + 18, by + 14)], fill=WHITE, width=10)
                    else:
                        dr.line([(bx - 14, by + 16), (bx + 14, by + 44)], fill=WHITE, width=10)
                        dr.line([(bx + 14, by + 16), (bx - 14, by + 44)], fill=WHITE, width=10)
    elif action == 'hammer':
        x, y = cx - 70, cy - 130
        dr.rounded_rectangle((x - 150, y, x + 150, y + 90), radius=14, fill=(150, 156, 172), outline=INK, width=8)
        if 0.3 < p < 0.55:
            for k in range(10):
                ang = math.pi + math.pi * k / 9
                r1, r2 = 60 + 300 * (p - 0.3), 120 + 420 * (p - 0.3)
                dr.line([(x + r1 * math.cos(ang), y + r1 * math.sin(ang)), (x + r2 * math.cos(ang), y + r2 * math.sin(ang))], fill=(255, 205, 60), width=12)
        if p > 0.45:
            q = back((p - 0.45) / 0.25)
            yy = y - 120 - 330 * q
            tx = S(text, 16) or 'NEW AGENT'
            dr.rounded_rectangle((x - 210, yy - 150, x + 210, yy + 10), radius=24, fill=WHITE, outline=INK, width=8)
            ff, _ = fit(dr, tx.upper(), F_BLACK, 360, 1, 64, 34)
            dr.text((x, yy - 70), tx.upper(), font=ff, fill=ACC, anchor='mm')
    elif action == 'ship':
        q = ease((p - 0.3) / 0.5) if p > 0.3 else 0
        y = cy - 200 - 700 * q
        dr.rectangle((cx - 120, y - 200, cx + 120, y), fill=(206, 162, 112), outline=INK, width=8)
        dr.rectangle((cx - 25, y - 200, cx + 25, y), fill=(236, 214, 170))
        if q > 0:
            for k in range(5):
                dr.line([(cx - 100 + k * 50, y + 20), (cx - 100 + k * 50, y + 20 + 220 * q)], fill=WHITE, width=12)
    elif action in ('type', 'mail', 'coins', 'megaphone'):
        if action == 'type':
            x, y = cx - 280, cy - 450
            dr.rounded_rectangle((x, y, x + 560, y + 380), radius=26, fill=INK)
            dr.rounded_rectangle((x + 20, y + 20, x + 540, y + 360), radius=18, fill=(250, 246, 252))
            lines = int(p * 6)
            for k in range(lines):
                dr.rounded_rectangle((x + 50, y + 60 + k * 50, x + 50 + (380 if k % 2 else 460), y + 84 + k * 50), radius=10, fill=c['col'])
        elif action == 'mail':
            for k in range(4):
                q = ease((p - k * 0.15) / 0.25)
                if q <= 0:
                    continue
                tx = cx - 300 + (k % 3) * 220; ty = cy - 600 + 380 * q
                dr.rectangle((tx, ty, tx + 170, ty + 110), fill=WHITE, outline=INK, width=7)
                dr.line([(tx, ty), (tx + 85, ty + 60), (tx + 170, ty)], fill=INK, width=6)
        elif action == 'coins':
            for k in range(6):
                q = ease((p - k * 0.1) / 0.2)
                if q <= 0:
                    continue
                yy = cy - 700 + (560 - k * 46) * q
                dr.ellipse((cx - 300, yy, cx - 120, yy + 60), fill=(255, 205, 60), outline=INK, width=6)
        else:
            for k in range(3):
                q = (p * 2.2 - k * 0.3) % 1.0
                r = 80 + 260 * q
                dr.arc((cx - 60 - r, cy - 300 - r, cx - 60 + r, cy - 300 + r), 300, 60, fill=(30, 26, 36, int(255 * (1 - q))), width=14)


def scene_moment(sc, t, d, ctx):
    key = sc.get('agent') if sc.get('agent') in CAST else 'content'
    c = CAST[key]; p = clamp(t / max(d, 0.1))
    action = sc.get('action') if sc.get('action') in ACTION_PROP else c['move']
    side = -1 if ctx['index'] % 2 else 1
    im = bg_pattern(mix(c['col'], WHITE, 0.5 if side > 0 else 0.3), 'stripes', t, speed=320 * side)
    dr = ImageDraw.Draw(im, 'RGBA')
    big = action in ('check', 'chart', 'stamp', 'magnify', 'tabs', 'alarm', 'type', 'mail', 'hammer', 'ship')
    ox = 540 + (side * 120 if big else 0)
    _moment_object(im, dr, action, key, p, ox - side * 10, 760, sc.get('text'))
    prop = ACTION_PROP.get(action) or 'none'
    lvl = ctx['talk'](key)
    pose = dict(look=-side * 0.8, blink=False, squash=0.08 * math.sin(p * 20) * (1 - p), arm_l=30, arm_r=40,
                mouth=lvl if lvl > 0.04 else ('open' if action in ('alarm', 'flash') else None), prop=prop, ps=p)
    if action == 'hammer':
        pose.update(arm_r=150 - 110 * ease(p / 0.3), swing=-60 + 90 * ease(p / 0.3), prop='hammer')
    elif action in ('flash', 'post', 'megaphone', 'coins', 'magnify'):
        pose.update(arm_r=40 + 110 * ease(p / 0.25))
    elif action in ('check', 'chart', 'type', 'mail'):
        pose.update(arm_r=120 + 20 * math.sin(p * 30), prop='none')
    elif action == 'stamp':
        pose.update(arm_r=160 - 120 * ease(p / 0.32), prop='none')
    hx = 300 if (big and side > 0) else 780 if big else 540
    hh = 520 if big else 700
    put(im, agent(key, hh, **pose), hx, 1170)
    tx = S(sc.get('text'), 30)
    if tx and action not in ('stamp', 'hammer', 'alarm'):
        k = back(t / 0.2)
        f, _ = fit(dr, tx.upper(), F_BLACK, SAFE_R - SAFE_L, 2, 92, 52)
        layer = Image.new('RGBA', (W, 260), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        outlined(ld, (W / 2, 130), tx.upper(), F_BLACK(int(f.size * (0.6 + 0.4 * k))), WHITE, stroke=11, anchor='mm', shadow=8)
        im.paste(layer, (0, 250), layer)
    return im


def scene_card(sc, t, d, ctx):
    """What the agent does for YOU: name, the 'for you' list, the shift. The face stays visible at the top right."""
    dr0 = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    team = sc.get('agent') not in CAST
    key = sc.get('agent') if not team else 'planner'
    c = CAST[key] if not team else dict(col=mix(ACC, WHITE, 0.35))
    im = bg_pattern(mix(c['col'], WHITE, 0.62), 'dots', t)
    dr = ImageDraw.Draw(im, 'RGBA')
    x0, y0, x1, y1 = 90, 310, 990, 1160
    if not team:
        its = [S(x, 44) for x in (sc.get('items') or []) if isinstance(x, (str, int, float))][:3]
        nl = sum(min(2, len(wrap(dr0, it, F_BLACK(54), x1 - x0 - 200))) for it in its) if its else 0
        y1 = min(1160, y0 + 370 + len(its) * 50 + nl * 62 + (120 if S(sc.get('foot'), 40) else 30))
    k = back(t / 0.22, 1.4)
    if k < 0.98:
        cw = (x1 - x0) * max(0.06, k)
        cxm = (x0 + x1) / 2
        dr.rounded_rectangle((cxm - cw / 2, y0, cxm + cw / 2, y1), radius=56, fill=WHITE, outline=INK, width=9)
        dr.rounded_rectangle((cxm - cw / 2 + 9, y0 + 9, cxm + cw / 2 - 9, y0 + 230), radius=48, fill=c['col'])
        return im
    dr.rounded_rectangle((x0 + 14, y0 + 16, x1 + 14, y1 + 16), radius=56, fill=INK)
    dr.rounded_rectangle((x0, y0, x1, y1), radius=56, fill=WHITE, outline=INK, width=9)
    dr.rounded_rectangle((x0 + 9, y0 + 9, x1 - 9, y0 + 240), radius=48, fill=c['col'])
    dr.rectangle((x0 + 9, y0 + 150, x1 - 9, y0 + 240), fill=c['col'])
    name = S(sc.get('name') or ('THE TEAM' if team else NICK.get(key, key.upper())), 18)
    f, _ = fit(dr, name, F_BLACK, 560 if not team else 800, 1, 96, 56)
    dr.text((x0 + 50, y0 + 36), name, font=f, fill=INK)
    role = S(sc.get('role') or ('' if team else key.capitalize() + ' agent'), 60)
    if role:
        fr, lines = fit(dr, role, F_BOLD, 560 if not team else 800, 1, 42, 28)
        dr.text((x0 + 52, y0 + 160), lines[0] if lines else '', font=fr, fill=INK)
    if team:
        rows = [(a, b) for a, b in _items(sc, 6) if a.lower() in CAST]
        yy = y0 + 270
        for i, (who, what) in enumerate(rows):
            if t < 0.2 + i * 0.12:
                break
            q = back((t - 0.2 - i * 0.12) / 0.2)
            dx = 90 * (1 - clamp(q))
            put(im, agent(who.lower(), 78, look=0.5, prop='none'), x0 + 86 + dx, yy + 86, shadow=False)
            dr.text((x0 + 150 + dx, yy + 6), NICK.get(who.lower(), who.upper()), font=F_BLACK(32), fill=MUTE)
            dr.text((x0 + 150 + dx, yy + 42), wrap(dr, what, F_BOLD(42), x1 - x0 - 190)[0] if what else '', font=F_BOLD(42), fill=INK)
            yy += 104
        return im
    lvl = ctx['talk'](key)
    put(im, agent(key, 240, look=-0.6, blink=blink_at(t, 3), squash=0.04 * math.sin(t * 8), arm_r=120 + 25 * math.sin(t * 10),
                  mouth=lvl if lvl > 0.04 else 'grin', sticker=True), x1 - 140, y0 + 236, shadow=False)
    yy = y0 + 270
    pill(dr, x0 + 50, yy, 'FOR YOU', F_BLACK(40), ACC, WHITE, padx=26)
    yy += 96
    items = [S(x, 44) for x in (sc.get('items') or []) if isinstance(x, (str, int, float))][:3]
    times = _anchor_times(len(items), ctx, d) if ctx['words'] else [0.25 + i * 0.22 for i in range(len(items))]
    fi = F_BLACK(54)
    for i, it in enumerate(items):
        ti = max(0.22, min(times[i], 0.25 + i * 0.35))
        if t < ti:
            break
        q = back((t - ti) / 0.2)
        lines = wrap(dr, it, fi, x1 - x0 - 200)[:2]
        dx = 80 * (1 - clamp(q))
        r = 34 * clamp(q, 0, 1.2)
        dr.ellipse((x0 + 86 - r + dx, yy + 32 - r, x0 + 86 + r + dx, yy + 32 + r), fill=ACC, outline=INK, width=5)
        if q > 0.6:
            dr.line([(x0 + 70 + dx, yy + 32), (x0 + 82 + dx, yy + 46), (x0 + 104 + dx, yy + 18)], fill=WHITE, width=9)
        for j, ln in enumerate(lines):
            dr.text((x0 + 146 + dx, yy + j * 62), ln, font=fi, fill=INK)
        yy += 50 + 62 * len(lines)
    foot = S(sc.get('foot'), 40)
    if foot and t > 0.3:
        fa = F_BOLD(40)
        dr.rounded_rectangle((x0 + 40, y1 - 112, x0 + 104 + dr.textlength(foot, font=fa) + 40, y1 - 40), radius=34, fill=mix(c['col'], WHITE, 0.55))
        dr.ellipse((x0 + 56, y1 - 98, x0 + 100, y1 - 54), outline=INK, width=5)
        dr.line([(x0 + 78, y1 - 90), (x0 + 78, y1 - 76), (x0 + 90, y1 - 70)], fill=INK, width=5)
        dr.text((x0 + 120, y1 - 76), foot, font=fa, fill=INK, anchor='lm')
    return im


KIT12 = ['planner', 'chief', 'inbox', 'sales', 'marketing', 'content', 'finance', 'research', 'ops', 'analyst', 'coach', 'network']


def scene_slam(sc, t, d, ctx):
    bgk = sc.get('bg') if sc.get('bg') in ('pink', 'ink', 'light') else 'pink'
    col = ACC if bgk == 'pink' else INK if bgk == 'ink' else mix(BLUE, WHITE, 0.3)
    im = bg_pattern(col, 'rays', t)
    dr = ImageDraw.Draw(im, 'RGBA')
    text = S(sc.get('text'), 24)
    k = back(t / 0.18, 2.4)
    f, lines = fit(dr, text, F_BLACK, SAFE_R - SAFE_L + 60, 1, 330, 150)
    if dr.textlength(lines[0] if lines else '', font=f) > SAFE_R - SAFE_L + 60 or len(wrap(dr, text, f, SAFE_R - SAFE_L + 60)) > 1:
        f, lines = fit(dr, text, F_BLACK, SAFE_R - SAFE_L + 60, 2, 330, 110)
    size = int(f.size * (1 + 1.1 * (1 - k)))
    fg = WHITE if bgk != 'light' else INK
    layer = Image.new('RGBA', (W, 900), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
    for i, ln in enumerate(lines):
        outlined(ld, (W / 2, 450 + (i - (len(lines) - 1) / 2) * size * 0.98), ln, F_BLACK(size), fg, stroke=16, anchor='mm', shadow=16)
    im.paste(layer.rotate(-3, resample=Image.BICUBIC), (0, 330), layer.rotate(-3, resample=Image.BICUBIC))
    sub = S(sc.get('sub'), 40)
    if sub and t > 0.16:
        kk = back((t - 0.16) / 0.2)
        f2, _ = fit(dr, sub, F_BLACK, SAFE_R - SAFE_L - 40, 1, 64, 40)
        w = dr.textlength(sub, font=f2) + 80
        x = (W - w) / 2
        dr.rounded_rectangle((x, 1060 - 40 * (1 - kk), x + w, 1170 - 40 * (1 - kk)), radius=55, fill=WHITE, outline=INK, width=7)
        dr.text((W / 2, 1115 - 40 * (1 - kk)), sub, font=f2, fill=INK, anchor='mm')
    return im


def _items(sc, n_max):
    out = []
    for it in (sc.get('items') or [])[:40]:
        if isinstance(it, (list, tuple)):
            a = tuple(S(x, 90) for x in it[:2]) + ('', '')
            out.append(a[:2])
        elif isinstance(it, (str, int, float)):
            out.append(('', S(it, 90)))
    return out[:n_max]


def _anchor_times(n, ctx, d):
    ws = [w[1] for w in ctx['words']]
    if not ws:
        return [0.25 + k * (d * 0.7) / max(1, n) for k in range(n)]
    return [max(0.12, ws[min(len(ws) - 1, int(k * len(ws) / max(1, n)))] - 0.05) for k in range(n)]


def scene_list(sc, t, d, ctx, check=False):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    title = S(sc.get('title'), 60)
    y = 290
    if title:
        f, lines = fit(dr, title, F_BLACK, SAFE_R - SAFE_L, 2, 92, 60)
        for ln in lines:
            dr.text((SAFE_L, y), ln, font=f, fill=INK); y += f.size * 1.05
        y += 30
    items = _items(sc, 5)
    times = _anchor_times(len(items), ctx, d)
    hgt = 122 if len(items) >= 5 else 140
    for i, (who, what) in enumerate(items):
        tt = t - times[i]
        if tt < 0:
            break
        q = back(tt / 0.22)
        dx = int(140 * (1 - clamp(q)))
        dr.rounded_rectangle((SAFE_L + dx, y, SAFE_R + dx, y + hgt - 18), radius=34, fill=WHITE, outline=INK, width=6)
        if check:
            r = 30 * clamp(q, 0, 1.2)
            dr.ellipse((SAFE_L + 56 - r + dx, y + (hgt - 18) / 2 - r, SAFE_L + 56 + r + dx, y + (hgt - 18) / 2 + r), fill=ACC, outline=INK, width=5)
            if q > 0.6:
                cy = y + (hgt - 18) / 2
                dr.line([(SAFE_L + 42 + dx, cy), (SAFE_L + 53 + dx, cy + 12), (SAFE_L + 72 + dx, cy - 12)], fill=WHITE, width=8)
            fx = F_BOLD(48)
            dr.text((SAFE_L + 110 + dx, y + (hgt - 18) / 2), wrap(dr, what or who, fx, SAFE_R - SAFE_L - 140)[0] if (what or who) else '', font=fx, fill=INK, anchor='lm')
        else:
            key = str(who).lower()
            col = CAST[key]['col'] if key in CAST else ACC
            if key in CAST:
                put(im, agent(key, 96, look=0.5, prop='none'), SAFE_L + 60 + dx, y + hgt - 26, shadow=False)
            else:
                dr.ellipse((SAFE_L + 26 + dx, y + 26, SAFE_L + 92 + dx, y + 92), fill=col)
            f1 = F_BLACK(44); f2 = F_BOLD(40)
            dr.text((SAFE_L + 124 + dx, y + 18), who, font=f1, fill=INK)
            if what:
                dr.text((SAFE_L + 124 + dx, y + 66), wrap(dr, what, f2, SAFE_R - SAFE_L - 160)[0], font=f2, fill=MUTE)
        y += hgt
    return im


def scene_notif(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    items = [(a, b) for a, b in _items(sc, 4) if a.lower() in HQ_AGENTS]
    times = _anchor_times(len(items), ctx, d)
    shown = [i for i in range(len(items)) if t >= times[i]]
    y = 300
    for rank, i in enumerate(reversed(shown)):
        who, what = items[i]
        q = back((t - times[i]) / 0.25)
        yy = y + rank * 200 - (160 * (1 - clamp(q)) if rank == 0 else 0)
        dr.rounded_rectangle((SAFE_L - 20, yy, SAFE_R + 20, yy + 176), radius=40, fill=(255, 255, 255, 245), outline=INK, width=6)
        put(im, agent(who.lower(), 90, look=0.4, prop='none'), SAFE_L + 50, yy + 148, shadow=False)
        dr.text((SAFE_L + 120, yy + 30), BRAND + ' · ' + who.upper(), font=F_BLACK(34), fill=MUTE)
        dr.text((SAFE_L + 120, yy + 78), wrap(dr, what, F_BOLD(46), SAFE_R - SAFE_L - 140)[0] if what else '', font=F_BOLD(46), fill=INK)
        dr.text((SAFE_R - 10, yy + 30), 'now', font=F_BOLD(32), fill=MUTE, anchor='ra')
    return im


def scene_stat(sc, t, d, ctx):
    im = bg_pattern(mix(ACC, WHITE, 0.78), 'dots', t); dr = ImageDraw.Draw(im, 'RGBA')
    label = S(sc.get('label'), 40)
    if label:
        f = F_BLACK(70)
        dr.text((SAFE_L, 330), label.upper(), font=f, fill=INK)
    try:
        val = float(sc.get('value', 0))
    except (TypeError, ValueError):
        val = 0.0
    T = min(0.7, d * 0.5) if val else 0.18
    cur = val * ease(t / T)
    s = S(sc.get('prefix'), 3) + (f'{cur:,.0f}' if abs(val) >= 10 or val == int(val) else f'{cur:,.2f}') + S(sc.get('suffix'), 6)
    punch = 1 + (0.12 * math.exp(-(t - T) * 9) if t >= T else 0)
    f = F_BLACK(int(300 * punch))
    while dr.textlength(s, font=f) > SAFE_R - SAFE_L and f.size > 120:
        f = F_BLACK(f.size - 12)
    outlined(dr, (SAFE_L, 440), s, f, ACC if t >= T else INK, stroke=10, sfill=INK if t >= T else WHITE)
    note = S(sc.get('note'), 40)
    if note and t > T * 0.6:
        k = back((t - T * 0.6) / 0.22)
        f2 = F_BLACK(54); w = dr.textlength(note, font=f2) + 70
        dr.rounded_rectangle((SAFE_L, 860, SAFE_L + w * k, 960), radius=50, fill=INK)
        if k > 0.7:
            dr.text((SAFE_L + 35, 910), note, font=f2, fill=WHITE, anchor='lm')
    bar = sc.get('bar')
    if isinstance(bar, (int, float)):
        p = clamp(float(bar)) * ease(t / T)
        dr.rounded_rectangle((SAFE_L, 1020, SAFE_R, 1070), radius=25, fill=WHITE, outline=INK, width=5)
        if p > 0.01:
            dr.rounded_rectangle((SAFE_L + 6, 1026, SAFE_L + 6 + (SAFE_R - SAFE_L - 12) * p, 1064), radius=19, fill=ACC)
    return im


def scene_code(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    title = S(sc.get('title'), 50)
    y = 290
    if title:
        f, lines = fit(dr, title, F_BLACK, SAFE_R - SAFE_L, 2, 88, 56)
        for ln in lines:
            dr.text((SAFE_L, y), ln, font=f, fill=INK); y += f.size * 1.05
    top = y + 30
    dr.rounded_rectangle((SAFE_L - 30, top, SAFE_R + 30, 1150), radius=40, fill=INK)
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        dr.ellipse((SAFE_L + i * 46, top + 30, SAFE_L + 30 + i * 46, top + 60), fill=c)
    lines = [S(x, 80) for x in (sc.get('lines') or []) if isinstance(x, (str, int, float))][:8]
    fm = F_XB(42)
    total = sum(len(l) for l in lines) or 1
    typed = int(total * clamp(t / max(0.4, d * 0.8)))
    yy = top + 100
    for ln in lines:
        if typed <= 0 or yy > 1090:
            break
        part = ln[:typed]; typed -= len(ln)
        for seg in wrap(dr, part, fm, SAFE_R - SAFE_L - 20) or ['']:
            if yy > 1090:
                break
            dr.text((SAFE_L, yy), seg, font=fm, fill=(244, 238, 246)); yy += 56
        if typed <= 0 and int(t * 4) % 2 == 0:
            dr.rectangle((SAFE_L + dr.textlength(seg, font=fm) + 6, yy - 52, SAFE_L + dr.textlength(seg, font=fm) + 30, yy - 8), fill=ACC)
        yy += 8
    return im


def scene_chat(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    y = 290
    title = S(sc.get('title'), 50)
    if title:
        f, lines = fit(dr, title, F_BLACK, SAFE_R - SAFE_L, 1, 84, 56)
        dr.text((SAFE_L, y), lines[0], font=f, fill=INK); y += f.size * 1.2
    items = [(a, b) for a, b in _items(sc, 4) if a.lower() in HQ_AGENTS]
    times = _anchor_times(len(items), ctx, d)
    fm = F_BOLD(44)
    for i, (who, what) in enumerate(items):
        if t < times[i]:
            break
        q = back((t - times[i]) / 0.22)
        lines = wrap(dr, what, fm, 640)[:2]
        bw = min(760, max([dr.textlength(l, font=fm) for l in lines] + [200]) + 60)
        bh = 70 + len(lines) * 52
        if y + bh > 1150:
            break
        x0 = SAFE_L + 110
        s = clamp(q, 0.2, 1.1)
        put(im, agent(who.lower(), 90, look=0.6, prop='none'), SAFE_L + 46, y + bh, shadow=False)
        dr.rounded_rectangle((x0, y, x0 + bw * s, y + bh), radius=34, fill=WHITE, outline=INK, width=5)
        if q > 0.7:
            dr.text((x0 + 28, y + 14), who.capitalize(), font=F_BLACK(32), fill=MUTE)
            for j, ln in enumerate(lines):
                dr.text((x0 + 28, y + 56 + j * 52), ln, font=fm, fill=INK)
        y += bh + 24
    return im


_ART = {}
def scene_office(sc, t, d, ctx):
    im = bg_light(); dr = ImageDraw.Draw(im, 'RGBA')
    name = sc.get('image') if sc.get('image') in ('office', 'office_night') else 'office'
    if name not in _ART:
        p = os.path.join(ART_DIR, name + '.png')
        _ART[name] = Image.open(p if os.path.exists(p) else os.path.join(ART_DIR, 'office.png')).convert('RGBA')
    src = _ART[name]
    pts = [(0.5, 0.5, 1.0), (0.32, 0.42, 1.7), (0.68, 0.6, 1.7)]
    seg = min(len(pts) - 2, int(t / max(0.1, d) * (len(pts) - 1)))
    q = ease_io((t / max(0.1, d) * (len(pts) - 1)) - seg)
    a, b = pts[seg], pts[seg + 1]
    fx, fy, z = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q)
    tw = int((W - 40) * z); th = int(src.height * tw / src.width)
    o = src.resize((tw, th), Image.BILINEAR)
    im.paste(o, (int(W / 2 - fx * tw), int(760 - fy * th)), o)
    cap = S(sc.get('caption'), 60)
    if cap:
        k = back(t / 0.22)
        f, lines = fit(dr, cap, F_BLACK, SAFE_R - SAFE_L - 60, 2, 76, 50)
        hgt = len(lines) * f.size * 1.1 + 60
        dr.rounded_rectangle((SAFE_L - 10, 270, SAFE_L - 10 + (SAFE_R - SAFE_L + 20) * clamp(k), 270 + hgt), radius=36, fill=WHITE, outline=INK, width=6)
        if k > 0.8:
            for i, ln in enumerate(lines):
                dr.text((SAFE_L + 24, 300 + i * f.size * 1.1), ln, font=f, fill=INK)
    return im


def scene_offer(sc, t, d, ctx):
    """The product shot: TinyOfficeLab, the 12 agents popping in, the 3 facts, the price sticker."""
    im = bg_pattern(mix(ACC, WHITE, 0.8), 'rays', t); dr = ImageDraw.Draw(im, 'RGBA')
    title = S(sc.get('title') or BRAND, 24)
    if title.replace(' ', '').lower() != BRAND.lower():
        title = title.upper()
    f, _ = fit(dr, title, F_BLACK, SAFE_R - SAFE_L - 270, 1, 128, 64)
    outlined(dr, (SAFE_L, 318), title, f, WHITE, stroke=12, shadow=10)
    sub = S(sc.get('sub') or 'Your own AI team', 40)
    dr.text((SAFE_L + 4, 330 + f.size * 1.08), sub, font=F_BLACK(54), fill=ACC, stroke_width=5, stroke_fill=WHITE)
    agents = [a for a in (sc.get('agents') or KIT12) if a in CAST][:12] or KIT12
    tile, gap = 172, 16
    gx0 = (W - (4 * tile + 3 * gap)) / 2 - 30
    gy0 = 545
    for i, key in enumerate(agents):
        ti = 0.08 + i * 0.05
        if t < ti:
            continue
        q = back((t - ti) / 0.2, 2.0)
        cx = gx0 + (i % 4) * (tile + gap) + tile / 2; cy = gy0 + (i // 4) * (tile + gap) + tile / 2
        s = clamp(q, 0.1, 1.1)
        hw = tile / 2 * s
        dr.rounded_rectangle((cx - hw, cy - hw, cx + hw, cy + hw), radius=int(30 * s), fill=WHITE, outline=INK, width=6)
        if q > 0.5:
            put(im, agent(key, int(108 * s), look=0.0, prop='none', blink=blink_at(t, i)), cx, cy + 40 * s, shadow=False)
            dr.text((cx, cy + 62 * s), key.upper(), font=F_BLACK(int(24 * s)), fill=INK, anchor='mm')
    items = [S(x, 40) for x in (sc.get('items') or ['12 agents + a dashboard', '15-minute setup, no code', 'Runs on your Claude plan']) if isinstance(x, str)][:3]
    yy = gy0 + 3 * (tile + gap) + 10
    for i, it in enumerate(items):
        ti = 0.75 + i * 0.25
        if t < ti:
            break
        q = back((t - ti) / 0.18)
        dx = 60 * (1 - clamp(q))
        dr.ellipse((SAFE_L + dx, yy + 6, SAFE_L + 52 + dx, yy + 58), fill=ACC, outline=INK, width=5)
        dr.line([(SAFE_L + 12 + dx, yy + 32), (SAFE_L + 22 + dx, yy + 44), (SAFE_L + 40 + dx, yy + 20)], fill=WHITE, width=7)
        dr.text((SAFE_L + 72 + dx, yy + 32), it, font=F_BOLD(48), fill=INK, anchor='lm')
        yy += 72
    price = S(sc.get('price') or '', 8)
    tp = max(0.6, d * 0.42)
    if price and t >= tp:
        k = back((t - tp) / 0.16, 2.4)
        r = 128 * clamp(k, 0.1, 1.15)
        cx, cy = 850, 390
        pts = []
        for j in range(24):
            a = math.pi * 2 * j / 24 + 0.2
            rr = r * (1.0 if j % 2 == 0 else 0.84)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        dr.polygon([(x + 10, y + 12) for x, y in pts], fill=INK)
        dr.polygon(pts, fill=(255, 214, 64), outline=INK)
        lay = Image.new('RGBA', (300, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text((150, 100), price, font=F_BLACK(int(92 * clamp(k, 0.1, 1.15))), fill=INK, anchor='mm')
        lay = lay.rotate(12, resample=Image.BICUBIC)
        im.paste(lay, (int(cx - 150), int(cy - 100)), lay)
    return im


def scene_cta(sc, t, d, ctx):
    im = bg_pattern(mix(ACC, WHITE, 0.72), 'rays', t); dr = ImageDraw.Draw(im, 'RGBA')
    y = 330
    kick = S(sc.get('kicker') or ctx.get('teaser') or '', 30)
    if kick:
        fk = F_BLACK(46); w = dr.textlength(kick, font=fk) + 60
        dr.rounded_rectangle((SAFE_L, y, SAFE_L + w, y + 84), radius=42, fill=INK)
        dr.text((SAFE_L + 30, y + 42), kick, font=fk, fill=WHITE, anchor='lm')
        y += 110
    title = S(sc.get('title'), 70)
    f, _ = fit(dr, title.replace('*', ''), F_BLACK, SAFE_R - SAFE_L, 3, 112, 64)
    y = marked_title(dr, title, f, SAFE_L, y, SAFE_R - SAFE_L, t)
    sub = S(sc.get('sub') or 'Link in profile', 30)
    if t > 0.25:
        k = back((t - 0.25) / 0.2)
        pulse = 1 + 0.05 * math.sin((t - 0.25) * 10)
        f2 = F_BLACK(int(66 * pulse)); w = dr.textlength(sub, font=f2) + 90
        dr.rounded_rectangle((SAFE_L, y + 50, SAFE_L + w * clamp(k), y + 170), radius=60, fill=ACC, outline=INK, width=7)
        if k > 0.7:
            dr.text((SAFE_L + 45, y + 110), sub, font=f2, fill=WHITE, anchor='lm')
    agents = [a for a in (sc.get('agents') or []) if a in CAST][:6]
    if agents:
        gap = (SAFE_R - SAFE_L + 60) / len(agents)
        for i, key in enumerate(agents):
            wave = max(0.0, math.sin(2 * math.pi * (t * 1.8 - i * 0.12)))
            put(im, agent(key, 190, look=0.0, blink=blink_at(t, i), arm_r=40 + 120 * wave, squash=-0.06 * wave),
                SAFE_L - 30 + gap * (i + 0.5), 1150 - 40 * wave)
    return im


SCENES = {'offer': scene_offer, 'team': scene_team, 'hook': scene_hook, 'talk': scene_talk, 'intro': scene_intro, 'moment': scene_moment, 'card': scene_card,
          'slam': scene_slam, 'list': scene_list, 'check': lambda sc, t, d, ctx: scene_list(sc, t, d, ctx, check=True),
          'notif': scene_notif, 'stat': scene_stat, 'code': scene_code, 'chat': scene_chat, 'office': scene_office,
          'cta': scene_cta}


# ---------------- voice, timing, captions ----------------

def _syll(word):
    w = re.sub(r'[^a-z0-9]', '', word.lower())
    if not w:
        return 0.0
    if w.isdigit():
        return 1.0 + 0.9 * min(len(w), 6)
    s = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and s > 1 and not w.endswith(('le', 'ee')):
        s -= 1
    return float(max(1, s))


def _display_words(text):
    """[(shown word, weight, pause after, key)]; *starred* words are keys (camera punch, highlight)."""
    out = []
    try:
        import voice as V
        speak = V.speakable
    except Exception:
        speak = lambda x: x
    for w in str(text).split()[:40]:
        key = '*' in w
        shown = w.replace('*', '')
        if not shown:
            continue
        sp = speak(shown)
        wt = sum(_syll(x) for x in sp.split()) or 0.4
        pause = 1.3 if shown[-1:] in '.!?' else 0.8 if shown[-1:] in ',;:' else 0.0
        out.append((shown, wt, pause, key))
    return out


def _align(clip, sr, text):
    """Word times inside a voice clip: syllable-weighted, snapped to the quiet dips between words."""
    words = _display_words(text)
    if not words:
        return [], 0, len(clip)
    a = np.abs(clip)
    peak = float(a.max()) if len(a) else 0.0
    if peak <= 0:
        return [], 0, len(clip)
    idx = np.where(a > peak * 0.05)[0]
    s0 = max(0, int(idx[0]) - int(0.02 * sr)); s1 = min(len(clip), int(idx[-1]) + int(0.05 * sr))
    hop = max(1, sr // 100)
    env = np.sqrt(np.convolve(clip[s0:s1] ** 2, np.ones(hop) / hop, 'same'))[::hop]
    span = (s1 - s0) / sr
    total = sum(w[1] + w[2] for w in words[:-1]) + words[-1][1]
    t = 0.0; bounds = []
    for i, (w, wt, pause, key) in enumerate(words):
        st = t; t += span * wt / total; en = t
        if i < len(words) - 1:
            t += span * pause / total
        bounds.append([st, en, w, key])
    med = float(np.median(env)) if len(env) else 0.0
    for i in range(len(bounds) - 1):
        b = bounds[i][1]; lo, hi = int(max(0, (b - 0.12) * 100)), int(min(len(env), (b + 0.12) * 100))
        if hi - lo > 2:
            j = lo + int(np.argmin(env[lo:hi]))
            if env[j] < 0.45 * med:
                nb = j / 100.0
                if bounds[i][0] + 0.06 < nb < bounds[i + 1][1] - 0.06:
                    bounds[i][1] = nb
                    bounds[i + 1][0] = max(nb, bounds[i + 1][0] if bounds[i][2][-1:] in '.!?,;:' else nb)
    return [(w, st, en, key) for st, en, w, key in bounds], s0, s1


def _squeeze(clip, sr, keep=0.38):
    """Shorten every pause longer than `keep` seconds to `keep`: no dead air between words."""
    hop = max(1, sr // 100)
    n = len(clip) // hop
    if n < 3:
        return clip
    env = np.sqrt(np.mean(clip[:n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = env < max(1e-4, float(env.max()) * 0.05)
    parts, i, k = [], 0, int(keep * 100)
    while i < n:
        j = i
        while j < n and quiet[j] == quiet[i]:
            j += 1
        if quiet[i] and j - i > k and 0 < i and j < n:
            parts.append(clip[i * hop:(i + k // 2) * hop]); parts.append(clip[(j - k // 2) * hop:j * hop])
        else:
            parts.append(clip[i * hop:j * hop])
        i = j
    parts.append(clip[n * hop:])
    return np.concatenate(parts).astype(np.float32)


def _tempo(clip, sr, speed, semis=0.0):
    """Change speed (and pitch, in semitones) with ffmpeg; the net speed is always `speed`."""
    if (abs(speed - 1.0) < 0.01 and abs(semis) < 0.01) or not len(clip):
        return clip
    import voice as V
    r = 2 ** (semis / 12.0)
    filt = (f'asetrate={int(sr * r)},aresample={sr},' if abs(semis) >= 0.01 else '') + f'atempo={clamp(speed / r, 0.5, 2.0):.4f}'
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, 'a.wav'), os.path.join(td, 'b.wav')
        V.write_wav(a, clip)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-filter:a', filt, '-ar', str(sr), '-ac', '1', b], check=True)
        with wave.open(b) as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32767.0


def speaker_of(sc):
    """Who talks in a beat: the agent whose bubble it is, else the narrator (the only human voice)."""
    if S(sc.get('line'), 60) and _who(sc.get('agent')):
        return sc['agent']
    return 'narrator'


def voices(spec, scenes):
    """The narrator's clip and word times per beat with a "say": ([None or (clip, words)], sr, info).
    One voice only (alba, best of 3 takes per line); characters speak in bubbles with babble."""
    lines = [sc.get('say') if isinstance(sc.get('say'), str) else '' for sc in scenes]
    if not any(l.strip() for l in lines):
        return [None] * len(scenes), 24000, 'none'
    sp = spec.get('voice_speed', 1.0)
    sp = clamp(float(sp), 0.95, 1.08) if isinstance(sp, (int, float)) and not isinstance(sp, bool) else 1.0
    try:
        import voice as V
        name = spec.get('voice') if spec.get('voice') in V.ALLOWED_VOICES else V.VOICE
        idxs = [i for i, l in enumerate(lines) if l.strip()]
        arrs = V.synth([lines[i].replace('*', '') for i in idxs], voice=name, speed=1.0)
        raw = [None] * len(lines)
        for i, a in zip(idxs, arrs):
            raw[i] = a
        sr = V.SR; info = V.LAST_ENGINE
    except Exception as e:
        return [None] * len(scenes), 24000, f'off: {e}'[:200]
    out = []
    for i, line in enumerate(lines):
        c = raw[i]
        if not line.strip() or c is None or not len(c):
            out.append(None); continue
        c = _squeeze(np.asarray(c, dtype=np.float32), sr)
        words, s0, s1 = _align(c, sr, line)
        c = _tempo(c[s0:s1], sr, sp, 0.0)
        words = [(w, st / sp, en / sp, k) for w, st, en, k in words]
        out.append((c, words))
    return out, sr, info


def estimate_words(text, start, rate=3.1):
    words = _display_words(text); out = []; t = start
    total = sum(w[1] for w in words) or 1
    span = len(words) / rate
    for w, wt, pause, key in words:
        dt = span * wt / total
        out.append((w, t, t + dt * 0.9, key)); t += dt + (0.12 if pause else 0)
    return out


BAB_LEAD = 0.12


def has_line(sc):
    return bool(S(sc.get('line'), 60)) and _who(sc.get('agent')) is not None and not S(sc.get('title'), 90)


def timeline(spec, scenes, clips, bpm, babbles=None):
    """Scene starts and durations, cuts snapped to the eighth-note grid; absolute word times.
    A bubble beat lasts as long as its babble plus time to read the line, and it ends the narrator's span,
    so the narrator never talks over a character."""
    grid = 60.0 / bpm / 2
    babbles = babbles or [None] * len(scenes)
    base = []
    for k, sc in enumerate(scenes):
        d = sc.get('dur')
        b = BASE_DUR.get(sc['type'], 1.5)
        if isinstance(d, (int, float)) and not isinstance(d, bool) and 0.4 <= d <= 6:
            b = float(d)
        if babbles[k] is not None:
            words = len(S(sc.get('line'), 60).split())
            b = max(b, BAB_LEAD + len(babbles[k][0]) / 44100 + 0.3 + 0.07 * words)
        base.append(b)
    LEAD, TAIL = 0.08, 0.16
    need = list(base)
    i = 0
    while i < len(scenes):          # a voice span: a scene with "say" and the beats after it without one
        j = i + 1
        while j < len(scenes) and not (isinstance(scenes[j].get('say'), str) and scenes[j]['say'].strip()) and babbles[j] is None:
            j += 1
        cl = clips[i]
        if cl is not None:
            want = (LEAD + (0.04 if i == 0 else 0)) + len(cl[0]) / SR_VOICE[0] + TAIL
        elif isinstance(scenes[i].get('say'), str) and scenes[i]['say'].strip():
            ws = estimate_words(scenes[i]['say'], 0)
            want = (ws[-1][2] if ws else 0) + LEAD + TAIL
        else:
            want = 0
        have = sum(need[i:j])
        if want > have:
            extra = want - have
            room = [max(0.0, 3.0 - need[k]) for k in range(i, j)]
            tot = sum(room) or 1
            for k in range(i, j):
                need[k] += min(room[k - i], extra * room[k - i] / tot)
            short = want - sum(need[i:j])
            if short > 0:
                need[j - 1] += short
        i = j
    starts, durs, t = [], [], 0.0
    for k, n in enumerate(need):
        end = math.ceil((t + n - 0.05) / grid) * grid
        end = max(end, t + 0.4)
        starts.append(t); durs.append(end - t); t = end
    words, vstarts = [], []
    for k, sc in enumerate(scenes):
        say = sc.get('say') if isinstance(sc.get('say'), str) else ''
        if not say.strip():
            vstarts.append(None); continue
        st = starts[k] + LEAD + (0.04 if k == 0 else 0)
        vstarts.append(st)
        cl = clips[k]
        ws = [(w, st + a, st + b, key) for w, a, b, key in cl[1]] if cl is not None else estimate_words(say, st)
        words += [(w, a, b, key, k) for w, a, b, key in ws]
    return starts, durs, vstarts, words

SR_VOICE = [24000]


def caption_groups(words, scenes):
    groups, cur = [], []
    for w in words:
        if scenes[w[4]]['type'] in NO_CAPTIONS or scenes[w[4]].get('captions') is False:
            if cur:
                groups.append(cur); cur = []
            continue
        if cur and cur[-1][4] != w[4] and len(cur) >= 2:
            groups.append(cur); cur = []
        cur.append(w)
        chars = sum(len(x[0]) for x in cur)
        if len(cur) >= 3 or chars >= 13 or w[0][-1:] in ',.!?:;':
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups


def draw_captions(img, groups, t, ends=None, off=False):
    if off:
        return
    g = None
    for i, gr in enumerate(groups):
        st = gr[0][1] - 0.05
        en = groups[i + 1][0][1] - 0.05 if i + 1 < len(groups) else gr[-1][2] + 0.35
        en = min(en, gr[-1][2] + 0.6)
        if ends:
            en = min(en, ends.get(gr[-1][4], en))
        if st <= t < en:
            g = gr; break
    if g is None:
        return
    dr = ImageDraw.Draw(img)
    words = [w[0].upper() for w in g]
    size = 92
    while size > 56:
        f = F_BLACK(size)
        widths = [dr.textlength(w, font=f) for w in words]
        if sum(widths) + 26 * (len(words) - 1) <= SAFE_R - SAFE_L + 40:
            break
        size -= 6
    f = F_BLACK(size); widths = [dr.textlength(w, font=f) for w in words]
    total = sum(widths) + 26 * (len(words) - 1)
    x = (W - total) / 2 - 20
    k = back((t - (g[0][1] - 0.05)) / 0.1, 1.4)
    for w, wd, wt in zip(words, widths, g):
        active = wt[1] - 0.04 <= t
        cur = active and (t < wt[2] + 0.06 or wt is g[-1])
        s = 1.0
        if cur:
            s = 1.0 + 0.14 * clamp(1 - (t - wt[1]) / 0.16)
        fs = F_BLACK(int(size * s * clamp(0.75 + 0.25 * k, 0.75, 1.05)))
        col = ACC if (cur or (wt[3] and active)) else WHITE
        dr.text((x + wd / 2, CAP_Y), w, font=fs, fill=col, anchor='mm', stroke_width=max(6, size // 9), stroke_fill=INK)
        x += wd + 26


# ---------------- camera, transitions ----------------

def apply_camera(img, s, dx, dy, rot):
    if abs(s - 1) < 1e-3 and abs(dx) < 0.5 and abs(dy) < 0.5 and abs(rot) < 0.01:
        return img
    cx, cy = W / 2, H / 2
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    A, B = ca / s, sa / s
    C = cx - (ca * (cx + dx) + sa * (cy + dy)) / s
    D, E = -sa / s, ca / s
    F = cy - (-sa * (cx + dx) + ca * (cy + dy)) / s
    return img.transform((W, H), Image.AFFINE, (A, B, C, D, E, F), resample=Image.BILINEAR)


def camera_at(k, t, d, punches, shakes, first):
    s = (1.03 + 0.06 * ease_io(t / d)) if k % 2 == 0 else (1.09 - 0.06 * ease_io(t / d))
    if d > 1.6:                                   # long beat: a second push half-way, so nothing sits still
        u = t - d / 2
        if 0 <= u < 0.5:
            s += 0.05 * (ease(u / 0.08) if u < 0.08 else math.exp(-(u - 0.08) / 0.2))
    if first:
        s += 0.06 * (1 - ease(t / 0.35))
    for tp in punches:
        u = t - tp
        if 0 <= u < 0.6:
            s += 0.085 * (ease(u / 0.06) if u < 0.06 else math.exp(-(u - 0.06) / 0.22))
    dx = dy = rot = 0.0
    for ts, amp in shakes:
        u = t - ts
        if 0 <= u < 0.4:
            e = amp * math.exp(-u / 0.09)
            dx += e * math.sin(2 * math.pi * 23 * u + ts); dy += e * math.cos(2 * math.pi * 19 * u + 1.3 * ts)
            rot += 0.05 * e * math.sin(2 * math.pi * 17 * u)
    return s, dx, dy, rot


def transition_kind(scenes, k):
    if k == 0:
        return None
    cur, prev = scenes[k]['type'], scenes[k - 1]['type']
    if cur == 'intro':
        return 'cut'
    if cur == 'slam':
        return 'flash'
    if cur == 'moment' and prev in ('intro', 'moment'):
        return 'cut'
    if cur == 'talk' and prev == 'talk':
        return 'cut'
    if cur == 'card':
        return 'zoom'
    return 'whip' if k % 2 else 'zoom'


def blend_transition(prev, cur, i, n, kind):
    q = ease_io((i + 1) / (n + 1))
    if kind == 'whip':
        off = int(H * q)
        fr = Image.new('RGB', (W, H)); fr.paste(prev, (0, -off)); fr.paste(cur, (0, H - off))
        arr = np.asarray(fr, dtype=np.uint16)
        acc = arr.copy()
        for sft in (14, 28, 42):
            acc += np.roll(arr, sft, axis=0)
        return Image.fromarray((acc // 4).astype(np.uint8))
    if kind == 'zoom':
        sp = 1 + 0.6 * q
        p2 = apply_camera(prev, sp, 0, 0, 0)
        c2 = apply_camera(cur, 1.3 - 0.3 * q, 0, 0, 0)
        return Image.blend(p2, c2, clamp(q * 1.3))
    return cur


# ---------------- music ----------------

def music(path, seconds, seed=0, bpm=120, drops=()):
    """Upbeat loop made from scratch (kick, clap, hats, bass, plucks, riser and crash). No samples, no rights issues."""
    sr = 44100; n = int((seconds + 0.6) * sr)
    rng = np.random.default_rng(seed + 11)
    L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
    beat = 60.0 / bpm
    hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)

    def add(sig, t0, gl=1.0, gr=1.0):
        i = int(t0 * sr)
        if i >= n or i + len(sig) <= 0:
            return
        j = min(n, i + len(sig)); s = sig[:j - i]
        L[i:j] += s * gl; R[i:j] += s * gr

    tk = np.arange(int(0.32 * sr)) / sr
    kick = (np.sin(2 * np.pi * np.cumsum(46 + 90 * np.exp(-tk * 30)) / sr) * np.exp(-tk * 8)).astype(np.float32)
    nz = rng.uniform(-1, 1, int(0.22 * sr)).astype(np.float32); tc = np.arange(len(nz)) / sr
    clap = (np.diff(nz, prepend=0) * np.exp(-tc * 24) + 0.25 * np.sin(2 * np.pi * 190 * tc) * np.exp(-tc * 30)).astype(np.float32)
    nh = rng.uniform(-1, 1, int(0.05 * sr)).astype(np.float32); th = np.arange(len(nh)) / sr
    hat = (np.diff(nh, prepend=0) * np.exp(-th * 90)).astype(np.float32)
    keys = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59]]
    shift = [0, -2, 3, -5][seed % 4]
    nb = int(seconds / beat) + 2
    duck = np.ones(n, np.float32)
    for b in range(nb):
        t0 = b * beat
        add(kick, t0, 0.9, 0.9)
        i = int(t0 * sr); j = min(n, i + int(0.22 * sr))
        if i < n:
            duck[i:j] = np.minimum(duck[i:j], 1 - 0.6 * np.exp(-np.arange(j - i) / sr / 0.09))
        if b % 2 == 1:
            add(clap, t0, 0.34, 0.30)
        for h8 in (0, 0.5):
            add(hat, t0 + h8 * beat, 0.10 if h8 == 0 else 0.16, 0.14 if h8 == 0 else 0.11)
    tb = np.arange(int(beat / 2 * sr)) / sr
    for e in range(nb * 2):
        bar = (e // 8) % 4
        root = keys[bar][0] - 24 + shift + (12 if e % 4 == 3 else 0)
        f = hz(root)
        env = np.minimum(1, tb / 0.005) * np.exp(-tb * 6)
        sig = (np.sin(2 * np.pi * f * tb) + 0.45 * np.sin(4 * np.pi * f * tb) + 0.2 * np.sin(6 * np.pi * f * tb)) * env * 0.22
        add(sig.astype(np.float32), e * beat / 2)
    tp = np.arange(int(beat / 4 * 1.6 * sr)) / sr
    for e in range(nb * 4):
        bar = (e // 16) % 4
        note = keys[bar][e % 3] + shift + (12 if (e // 3) % 2 else 0)
        f = hz(note)
        sig = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(6 * np.pi * f * tp) * np.exp(-tp * 30)) * np.exp(-tp * 14) * 0.05
        pan = 0.3 * math.sin(e * 0.7)
        add(sig.astype(np.float32), e * beat / 4, 1 - pan, 1 + pan)
    tcr = np.arange(int(1.2 * sr)) / sr
    crash = (np.diff(rng.uniform(-1, 1, len(tcr)).astype(np.float32), prepend=0) * np.exp(-tcr * 3.2) * 0.22).astype(np.float32)
    add(crash, 0.0, 0.8, 0.8)
    for dt in drops:
        if 1.0 < dt < seconds:
            tr = np.arange(int(1.0 * sr)) / sr
            f = 300 + 2500 * tr ** 2
            riser = (np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.03 + np.diff(rng.uniform(-1, 1, len(tr)), prepend=0) * 0.1) * (tr / 1.0) ** 2
            add(riser.astype(np.float32), dt - 1.0)
            add(crash, dt, 1.0, 1.0); add(kick, dt, 1.0, 1.0)
    L *= duck; R *= duck
    peak = max(1e-6, float(np.max(np.abs(L))), float(np.max(np.abs(R))))
    fade = np.ones(n, np.float32); fl = int(0.5 * sr); fade[-fl:] = np.linspace(1, 0, fl)
    pcm = np.clip(np.stack([L, R], 1) * (0.7 / peak) * fade[:, None], -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((pcm * 32767).astype('<i2').tobytes())


# ---------------- sound effects ----------------

def sfx_events(scenes, starts, durs, words, kinds):
    ev = [(0.0, 'thump', 0.0)]
    for k, sc in enumerate(scenes):
        t0, d, typ = starts[k], durs[k], sc['type']
        if kinds[k] in ('whip', 'zoom') and k % 3 != 2:
            ev.append((max(0.0, t0 - 0.1), 'whoosh', -0.4 if k % 2 else 0.4))
        if typ == 'intro':
            side = sc.get('from') if sc.get('from') in ('left', 'right') else ('left' if sum(1 for x in scenes[:k] if x['type'] == 'intro') % 2 == 0 else 'right')
            ev.append((t0 + 0.04, 'whoosh', -0.6 if side == 'left' else 0.6))
            ev.append((t0 + 0.38, 'hit', 0.0)); ev.append((t0 + 0.38, 'thump', 0.0))
        elif typ == 'slam':
            ev.append((t0 + 0.1, 'hit', 0.0))
        elif typ == 'offer':
            ev += [(t0 + 0.08 + i * 0.05, 'tick', -0.4 + 0.07 * i) for i in range(12)]
            ev += [(t0 + 0.75 + i * 0.25, 'click', 0.2) for i in range(3)]
            ev.append((t0 + max(0.6, d * 0.42), 'hit', 0.0)); ev.append((t0 + max(0.6, d * 0.42) + 0.05, 'ding', 0.0))
        elif typ == 'talk' and has_line(sc):
            ev.append((t0 + 0.05, 'pop', -0.3 if SIDE.get(sc.get('agent'), 'L') == 'L' else 0.3))
        elif typ == 'card':
            ev.append((t0 + 0.2, 'pop', 0.2))
            n = len([x for x in (sc.get('items') or [])][:3])
            ws = [w[1] - starts[k] for w in words if w[4] == k]
            times = _anchor_times(n, {'words': [(None, x) for x in ws]}, d) if ws else [0.25 + i * 0.22 for i in range(n)]
            for i in range(n):
                ev.append((t0 + max(0.22, min(times[i], 0.25 + i * 0.35)), 'click', -0.2 + 0.15 * i))
        elif typ == 'moment':
            act = sc.get('action') if sc.get('action') in ACTION_PROP else CAST.get(sc.get('agent'), CAST['content'])['move']
            if act in ('flash', 'post'):
                ev.append((t0 + 0.38 * d, 'shutter', 0.3))
            elif act == 'check':
                ev += [(t0 + (0.2 + i * 0.2) * d, 'click', 0.1 * i) for i in range(3)]
            elif act == 'stamp':
                ev.append((t0 + 0.32 * d, 'stamp', 0.0))
            elif act == 'hammer':
                ev.append((t0 + 0.3 * d, 'spark', 0.2)); ev.append((t0 + 0.3 * d, 'thump', 0.0))
            elif act in ('chart', 'coins'):
                ev += [(t0 + (0.1 + i * 0.1) * d, 'tick', 0.2) for i in range(4)]
            elif act in ('magnify', 'tabs'):
                ev.append((t0 + 0.55 * d, 'pop', 0.3))
            elif act == 'alarm':
                ev += [(t0 + i * 0.07, 'tick', (-1) ** i * 0.5) for i in range(int(d * 0.7 / 0.07))]
            elif act == 'ship':
                ev.append((t0 + 0.3 * d, 'whoosh', 0.0))
            elif act in ('type', 'mail'):
                ev += [(t0 + i * 0.08, 'tick', 0.1) for i in range(int(d / 0.08))]
        elif typ in ('list', 'check', 'chat', 'notif'):
            n = len(_items(sc, 5 if typ in ('list', 'check') else 4))
            ws = [w[1] - starts[k] for w in words if w[4] == k]
            for tt in (_anchor_times(n, {'words': [(None, x) for x in ws]}, d)):
                ev.append((t0 + tt, 'ping' if typ == 'notif' else 'pop' if typ == 'check' else 'click', 0.2))
        elif typ == 'stat':
            T = min(0.7, d * 0.5); x = 0.0
            while x < T:
                ev.append((t0 + x, 'tick', 0.2)); x += 0.05
            ev.append((t0 + T, 'ding', 0.0))
        elif typ == 'code':
            x = 0.0
            while x < d * 0.8:
                ev.append((t0 + x, 'tick', 0.1)); x += 0.07
        elif typ in ('team', 'hook') and k == 0:
            ev.append((t0 + 0.5, 'pop', 0.3))
        elif typ == 'cta':
            ev.append((t0 + 0.25, 'pop', 0.0))
    for w in words:
        if w[3]:
            ev.append((w[1], 'thump', 0.0))
    return ev


# ---------------- render ----------------

def sanitize(spec):
    out = []
    for sc in (spec.get('scenes') or [])[:24]:
        if isinstance(sc, dict) and sc.get('type') in TYPES:
            out.append(sc)
    if not out:
        raise SystemExit('spec has no usable scenes')
    return out


def render(spec, out):
    scenes = sanitize(spec)
    seed = int(spec.get('seed', 1)) if isinstance(spec.get('seed'), int) else 1
    set_theme(spec['theme'] if isinstance(spec.get('theme'), int) and not isinstance(spec.get('theme'), bool) else seed - 1)
    bpm = [120, 124, 118, 122][seed % 4]
    clips, sr, voice_info = voices(spec, scenes)
    SR_VOICE[0] = sr
    import babble as B
    babbles = [B.make(S(sc.get('line'), 60), sc['agent']) if has_line(sc) else None for sc in scenes]
    starts, durs, vstarts, words = timeline(spec, scenes, clips, bpm, babbles)
    total = starts[-1] + durs[-1]
    kinds = [transition_kind(scenes, k) for k in range(len(scenes))]
    groups = caption_groups(words, scenes)
    rnd = random.Random(seed * 7 + 1)
    _SPARKS[:] = [(rnd.uniform(40, W - 40), rnd.uniform(0, H), rnd.uniform(3, 7), rnd.uniform(14, 34), rnd.uniform(0, 6.3)) for _ in range(16)]
    punch_abs = [w[1] for w in words if w[3]]
    shake_abs = [(0.0, 7.0)]
    for k, sc in enumerate(scenes):
        if sc['type'] == 'intro':
            shake_abs.append((starts[k] + 0.38, 15.0))
        elif sc['type'] == 'slam':
            shake_abs.append((starts[k] + 0.12, 16.0))
        elif sc['type'] == 'moment':
            act = sc.get('action') if sc.get('action') in ACTION_PROP else CAST.get(sc.get('agent'), CAST['content'])['move']
            if act in ('stamp', 'hammer'):
                shake_abs.append((starts[k] + (0.32 if act == 'stamp' else 0.3) * durs[k], 13.0))
    spk = [speaker_of(sc) for sc in scenes]
    span_end, cur = {}, None          # a caption may run over the beats of its own voice span, not past them
    for k, sc in enumerate(scenes):
        if isinstance(sc.get('say'), str) and sc['say'].strip():
            cur = k
        elif babbles[k] is not None:
            cur = None
        if cur is not None:
            span_end[cur] = starts[k] + durs[k]
    talks = []
    for k, c in enumerate(clips):
        if c is not None and vstarts[k] is not None:
            a = c[0]; hop = max(1, sr // FPS)
            env = np.array([math.sqrt(float(np.mean(a[i:i + hop] ** 2))) for i in range(0, len(a), hop)] or [0.0])
            env = np.clip(env / (np.percentile(env, 90) + 1e-6), 0, 1)
            talks.append((vstarts[k], env, spk[k]))
    for k, bb in enumerate(babbles):       # characters' mouths follow their babble
        if bb is not None:
            a = bb[0]; hop = max(1, 44100 // FPS)
            env = np.array([math.sqrt(float(np.mean(a[i:i + hop] ** 2))) for i in range(0, len(a), hop)] or [0.0])
            env = np.clip(env / (np.percentile(env, 90) + 1e-6), 0, 1)
            talks.append((starts[k] + BAB_LEAD, env, scenes[k]['agent']))
    est = [(w[1], w[2], spk[w[4]]) for w in words] if not any(c is not None for c in clips) else []

    def talk_level(key):
        for st, env, who in talks:
            if who == key and st <= _T < st + len(env) / FPS:
                return float(env[min(len(env) - 1, int((_T - st) * FPS))])
        for a0, a1, who in est:
            if who == key and a0 <= _T < a1:
                return 0.5 + 0.5 * abs(math.sin(_T * 22))
        return 0.0
    tmp = tempfile.mkdtemp(prefix='tiny-video-')
    vwav = None
    if any(c is not None for c in clips):
        import voice as V
        track = np.zeros(int((total + 0.5) * sr), np.float32)
        for c, st in zip(clips, vstarts):
            if c is not None and st is not None:
                i = int(st * sr); j = min(len(track), i + len(c[0]))
                track[i:j] += c[0][:j - i]
        vwav = os.path.join(tmp, 'voice.wav'); V.write_wav(vwav, track)
    drops = [starts[k] for k, sc in enumerate(scenes) if sc['type'] in ('cta',) or (sc['type'] == 'stat' and k > 0)][:2]
    mwav = os.path.join(tmp, 'music.wav'); music(mwav, total, seed, bpm, drops)
    swav = os.path.join(tmp, 'sfx.wav')
    import sfx
    extra = [(starts[k] + BAB_LEAD, bb[0], -0.25 if SIDE.get(scenes[k]['agent'], 'L') == 'L' else 0.25)
             for k, bb in enumerate(babbles) if bb is not None]
    sfx.track(swav, total + 0.3, sfx_events(scenes, starts, durs, words, kinds), seed=seed, extra=extra)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', mwav]
    if vwav:
        cmd += ['-i', vwav, '-i', swav, '-filter_complex',
                '[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.5[m];'
                '[2:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v1][v2];'
                '[3:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.85[s];'
                '[m][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300[md];'
                '[md][s][v2]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
                '-map', '0:v', '-map', '[a]']
    else:
        cmd += ['-i', swav, '-filter_complex',
                '[1:a]aformat=sample_rates=48000:channel_layouts=stereo[m];'
                '[2:a]aformat=sample_rates=48000:channel_layouts=stereo[s];'
                '[m][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
                '-map', '0:v', '-map', '[a]']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{total:.3f}', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    global _T
    prev = None
    ep = spec.get('episode') if isinstance(spec.get('episode'), int) and not isinstance(spec.get('episode'), bool) and spec['episode'] > 0 else None
    label = S(spec.get('label') or (f'{BRAND} · EP. {ep} · made by AI agents' if ep else f'{BRAND} · made by AI agents'), 48)
    teaser = (f"EP. {ep + 1} · {'LATER TODAY' if spec.get('next') == 'today' else 'TOMORROW'}"
              if ep and spec.get('next') in ('today', 'tomorrow') else '')
    try:
        for k, sc in enumerate(scenes):
            d = durs[k]; fn = SCENES[sc['type']]
            bl = len(babbles[k][0]) / 44100 if babbles[k] is not None else 0.0
            ctx = {'first': k == 0, 'index': k, 'words': [(w[0], w[1] - starts[k]) for w in words if w[4] == k], 'talk': talk_level,
                   'intro_n': sum(1 for x in scenes[:k] if x['type'] == 'intro'), 'teaser': teaser,
                   'reveal': (lambda tt, bl=bl: clamp((tt - BAB_LEAD) / max(bl * 0.92, 0.1)) if bl else 1.0)}
            pr = [tp - starts[k] for tp in punch_abs if starts[k] <= tp < starts[k] + d]
            sh = [(ts - starts[k], a) for ts, a in shake_abs if starts[k] - 0.4 <= ts < starts[k] + d]
            frames = int(round((starts[k] + d) * FPS)) - int(round(starts[k] * FPS))
            ntr = {'whip': 5, 'zoom': 6}.get(kinds[k], 0)
            for i in range(frames):
                t = i / FPS
                _T = starts[k] + t
                img = fn(sc, t, d, ctx).convert('RGB')
                img = apply_camera(img, *camera_at(k, t, d, pr, sh, k == 0))
                if prev is not None and i < ntr:
                    img = blend_transition(prev, img, i, ntr, kinds[k])
                if kinds[k] == 'flash' and i < 3:
                    img = Image.blend(img, Image.new('RGB', (W, H), WHITE), [0.75, 0.45, 0.18][i])
                draw_captions(img, groups, _T, span_end, sc['type'] in NO_CAPTIONS or sc.get('captions') is False)
                dr = ImageDraw.Draw(img, 'RGBA')
                dark = sc['type'] in ('intro', 'slam')
                dr.text((SAFE_L, 226), label, font=F_BOLD(32), fill=(255, 255, 255, 220) if dark else MUTE + (230,))
                dr.rectangle((0, 0, int(W * min(1.0, _T / max(total, 0.1))), 12), fill=WHITE if dark else ACC)
                p.stdin.write(img.tobytes())
                last = img
            prev = last
    finally:
        p.stdin.close(); p.wait()
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    if p.returncode != 0:
        raise SystemExit('ffmpeg failed')
    return total, voice_info


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    if not isinstance(spec, dict):
        raise SystemExit('spec must be a JSON object')
    secs, voice_info = render(spec, sys.argv[2])
    print(json.dumps({'ok': True, 'out': sys.argv[2], 'seconds': round(secs, 2), 'bytes': os.path.getsize(sys.argv[2]), 'voice': voice_info}))
