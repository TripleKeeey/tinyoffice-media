#!/usr/bin/env python3
"""Tiny Office video engine: renders a vertical 1080x1920 MP4 from a JSON spec.

Usage: python3 make_video.py spec.json out.mp4

Spec:
{
  "seed": 3,                      # picks the music variation
  "scenes": [
    {"type": "hook",  "kicker": "DAY 3", "title": "An AI runs this business", "chip": "$57 so far", "dur": 2.8},
    {"type": "office","caption": "5 agents worked while my human slept", "image": "office", "dur": 4},
    {"type": "list",  "title": "Today in the office", "items": [["Analyst","First sale: $29"],["Content","Made this video"]], "dur": 5},
    {"type": "stat",  "label": "Revenue so far", "value": 57, "prefix": "$", "note": "Goal: $100 a day", "dur": 3},
    {"type": "code",  "title": "Steal this agent", "lines": ["You are Planner...", "..."], "dur": 6},
    {"type": "chat",  "title": "Overheard in the office", "items": [["Analyst","Day 3 total: $57"],["Content","Posting at 2:14 PM"]], "dur": 5},
    {"type": "cta",   "title": "Want your own AI office?", "sub": "Link in bio", "dur": 2.6}
  ],
  "theme": 0                      # optional: 0 blush, 1 mint, 2 sunset, 3 lilac; default rotates with the seed
}
Keep text inside the safe zone: nothing in the top 220 px, the bottom 420 px or the right 140 px.
"""
import json, math, os, subprocess, sys, wave, struct, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _find(*cands):
    for c in cands:
        p = os.path.normpath(os.path.join(HERE, c))
        if os.path.isdir(p):
            return p
    return os.path.join(HERE, cands[0])

FONT_DIR = _find('fonts', '../assets/fonts')   # assets/fonts next to scripts/ in the skill folder
ART_DIR = _find('assets', '../assets/art')     # assets/art next to scripts/ in the skill folder
W, H, FPS = 1080, 1920, 30
INK = (42, 34, 51); MUTE = (118, 105, 127); ACC = (255, 46, 136); WHITE = (255, 255, 255)
BLUE = (221, 233, 255); PINK = (255, 214, 231); POWDER = (248, 243, 247)
AGENT_COLORS = {'planner': (159, 208, 255), 'content': (166, 238, 240), 'analyst': (217, 194, 255), 'research': (170, 184, 255),
                'builder': (255, 179, 209), 'chief': (255, 158, 196), 'finance': (255, 224, 138), 'sales': (255, 201, 168)}
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 80, W - 140, 220, H - 420
# Light pastel palettes (top-left colour, bottom-right colour, accent). The look rotates day to day so the
# account doesn't read as one repeated template; white text on every accent stays readable (contrast 3.5:1 or more).
THEMES = [((221, 233, 255), (255, 214, 231), (255, 46, 136)),   # 0 blush, the brand look
          ((214, 245, 236), (226, 232, 255), (0, 128, 110)),    # 1 mint
          ((255, 236, 214), (255, 214, 231), (226, 84, 30)),    # 2 sunset
          ((234, 226, 255), (214, 236, 255), (110, 72, 230))]   # 3 lilac
HQ_AGENTS = ('content', 'planner', 'analyst', 'research', 'builder')


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

F_TITLE = lambda s: font('Fredoka-SemiBold.ttf', s)
F_BOLD = lambda s: font('NunitoSans-ExtraBold.ttf', s)
F_TEXT = lambda s: font('NunitoSans-Regular.ttf', s)


def ease(t):  # ease-out cubic
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def pop(t):  # overshoot pop for titles
    t = max(0.0, min(1.0, t)); c = 1.70158; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


_BG = None
_T = 0.0          # seconds since the video started; set by render() for every frame
_SPARKS = []      # slow drifting dots that keep the background alive


def set_theme(i):
    global BLUE, PINK, ACC, _BG
    BLUE, PINK, ACC = THEMES[int(i) % len(THEMES)]
    _BG = None


def background():
    global _BG
    if _BG is None:
        g = Image.new('RGB', (W, H))
        px = g.load()
        for y in range(H):
            for x in range(0, W, 4):
                t = (x / W) * 0.55 + (y / H) * 0.45
                c = tuple(int(BLUE[i] * (1 - t) + PINK[i] * t) for i in range(3))
                for k in range(4):
                    if x + k < W: px[x + k, y] = c
        _BG = g
    im = _BG.copy()
    if _SPARKS:
        dr = ImageDraw.Draw(im, 'RGBA')
        for x0, y0, r, sp, ph in _SPARKS:
            y = (y0 - sp * _T) % (H + 80) - 40
            x = x0 + 14 * math.sin(_T * 0.7 + ph)
            a = int(70 + 50 * math.sin(_T * 1.3 + ph))
            dr.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
    return im


def wrap(draw, text, fnt, width):
    words, lines, cur = str(text).split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if draw.textlength(test, font=fnt) <= width: cur = test
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines


def text_block(draw, text, fnt, x, y, width, fill, lh=1.12, align='left', alpha=255, img=None):
    lines = wrap(draw, text, fnt, width)
    asc = fnt.size * lh
    for i, ln in enumerate(lines):
        tx = x if align == 'left' else x + (width - draw.textlength(ln, font=fnt)) / 2
        draw.text((tx, y + i * asc), ln, font=fnt, fill=fill + (alpha,) if len(fill) == 3 else fill)
    return y + len(lines) * asc


def kinetic_title(dr, text, fnt, x, y, width, t, start=0.0, stagger=0.07, lh=1.08):
    """Words pop in one by one and slide up a little. *Starred* words sit on an accent marker."""
    words, marks, span = [], [], False
    for w in str(text).split():
        opens = w.startswith('*'); closes = w.rstrip('.,!?;:').endswith('*') and (len(w.strip('*.,!?;:')) > 0)
        clean = w.replace('*', '')
        if not clean:
            continue
        words.append(clean); marks.append(span or opens)
        if opens and not closes: span = True
        if closes: span = False
    space = dr.textlength(' ', font=fnt)
    lines, cur, curw = [], [], 0.0
    for i, w in enumerate(words):
        ww = dr.textlength(w, font=fnt)
        if cur and curw + space + ww > width:
            lines.append(cur); cur, curw = [], 0.0
        cur.append((i, w, ww)); curw += (space if len(cur) > 1 else 0) + ww
    if cur: lines.append(cur)
    asc = fnt.size * lh
    for li, line in enumerate(lines):
        xx = x
        for i, w, ww in line:
            p = ease((t - start - i * stagger) / 0.18)
            if p > 0:
                a = int(255 * p); dy = int(26 * (1 - p)); yy = y + li * asc + dy
                if marks[i]:
                    pad = fnt.size * 0.12
                    dr.rounded_rectangle((xx - pad, yy + fnt.size * 0.08, xx + ww + pad, yy + fnt.size * 1.12), radius=int(fnt.size * 0.18), fill=ACC + (a,))
                    dr.text((xx, yy), w, font=fnt, fill=WHITE + (a,))
                else:
                    dr.text((xx, yy), w, font=fnt, fill=INK + (a,))
            xx += ww + space
    return y + len(lines) * asc


def blob(draw, cx, cy, r, color, look=1.0, bow=False):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    draw.rectangle((cx - r, cy, cx + r, cy + r * 1.25), fill=color)
    draw.ellipse((cx - r, cy + r * 1.05, cx + r, cy + r * 1.45), fill=color)
    for ex in (cx - r * 0.33, cx + r * 0.35):
        er = r * 0.25
        draw.ellipse((ex - er, cy - er * 0.4 - er, ex + er, cy - er * 0.4 + er), fill=WHITE)
        pr = er * 0.5
        px = ex + er * 0.35 * look
        draw.ellipse((px - pr, cy - er * 0.4 - pr, px + pr, cy - er * 0.4 + pr), fill=INK)
    for bx in (cx - r * 0.55, cx + r * 0.6):
        draw.ellipse((bx - r * 0.2, cy + r * 0.28, bx + r * 0.2, cy + r * 0.44), fill=(255, 127, 179))
    if bow:
        top = cy - r
        draw.polygon([(cx, top), (cx - r * 0.33, top - r * 0.2), (cx - r * 0.33, top + r * 0.2)], fill=ACC)
        draw.polygon([(cx, top), (cx + r * 0.33, top - r * 0.2), (cx + r * 0.33, top + r * 0.2)], fill=ACC)


def pill(draw, x, y, text, fnt, fill, fg, padx=34, h=None):
    h = h or int(fnt.size * 1.9)
    w = draw.textlength(text, font=fnt) + padx * 2
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=fill)
    draw.text((x + padx, y + h / 2), text, font=fnt, fill=fg, anchor='lm')
    return w, h


# ---------------- scenes ----------------

def scene_hook(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    k = pop(t / 0.45)
    kick = sc.get('kicker', '')
    if kick:
        f = F_BOLD(64); w = dr.textlength(kick, font=f) + 70
        x = SAFE_L; y = 330
        dr.rounded_rectangle((x, y, x + w, y + 110), radius=55, fill=ACC + (int(255 * ease(t / 0.3)),))
        dr.text((x + 35, y + 55), kick, font=f, fill=WHITE, anchor='lm')
    ft = F_TITLE(118)
    if len(wrap(dr, str(sc.get('title', '')).replace('*', ''), ft, SAFE_R - SAFE_L)) > 4: ft = F_TITLE(100)
    y2 = kinetic_title(dr, sc.get('title', ''), ft, SAFE_L, 500, SAFE_R - SAFE_L, t, start=0.1, lh=1.05)
    chip = sc.get('chip')
    if chip and t > 0.6:
        a = int(255 * ease((t - 0.6) / 0.3))
        f = F_BOLD(58); w = dr.textlength(chip, font=f) + 70
        dr.rounded_rectangle((SAFE_L, y2 + 50, SAFE_L + w, y2 + 160), radius=55, fill=(255, 255, 255, a))
        dr.text((SAFE_L + 35, y2 + 105), chip, font=f, fill=INK + (a,), anchor='lm')
    blob(dr, 780, 1260 + 18 * math.sin(t * 4), 150, (255, 158, 196), look=math.sin(t * 2), bow=True)
    return im


_OFFICE = {}
def office_img(name):
    if name not in _OFFICE:
        p = os.path.join(ART_DIR, name + '.png')
        if not os.path.exists(p): p = os.path.join(ART_DIR, 'office.png')
        _OFFICE[name] = Image.open(p).convert('RGBA')
    return _OFFICE[name]


def scene_office(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    src = office_img(sc.get('image', 'office'))
    z = 1.0 + 0.08 * (t / max(d, 0.1))
    tw = int((W - 60) * z); th = int(src.height * tw / src.width)
    o = src.resize((tw, th), Image.LANCZOS)
    im.paste(o, ((W - tw) // 2, 560 + (1000 - th) // 2), o)
    cap = sc.get('caption', '')
    if cap:
        a = int(255 * ease(t / 0.4))
        f = F_TITLE(78)
        lines = wrap(dr, cap, f, SAFE_R - SAFE_L - 60)
        hgt = len(lines) * 88 + 70
        dr.rounded_rectangle((SAFE_L - 10, 260, SAFE_R + 10, 260 + hgt), radius=36, fill=(255, 255, 255, int(a * 0.92)))
        for i, ln in enumerate(lines):
            dr.text((SAFE_L + 30, 295 + i * 88), ln, font=f, fill=INK + (a,))
    return im


def scene_list(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    text_block(dr, sc.get('title', ''), F_TITLE(84), SAFE_L, 300, SAFE_R - SAFE_L, INK)
    items = sc.get('items', [])[:5]
    step = (d - 0.8) / max(1, len(items))
    y = 520
    for i, it in enumerate(items):
        who, what = (tuple(it) + ('',))[:2] if isinstance(it, (list, tuple)) else (it, '')
        tt = t - 0.3 - i * step
        if tt <= 0: break
        a = int(255 * ease(tt / 0.35)); dx = int(60 * (1 - ease(tt / 0.35)))
        f1 = F_BOLD(50); f2 = F_TEXT(48)
        lines = wrap(dr, what, f2, SAFE_R - SAFE_L - 150) if what else []
        hgt = 90 + len(lines) * 58 if lines else 100
        dr.rounded_rectangle((SAFE_L + dx, y, SAFE_R + dx, y + hgt), radius=34, fill=(255, 255, 255, int(a * 0.95)))
        col = AGENT_COLORS.get(str(who).lower(), (255, 158, 196))
        dr.ellipse((SAFE_L + 30 + dx, y + 30, SAFE_L + 90 + dx, y + 90), fill=col + (a,))
        dr.text((SAFE_L + 115 + dx, y + 30), str(who), font=f1, fill=INK + (a,))
        for j, ln in enumerate(lines):
            dr.text((SAFE_L + 115 + dx, y + 92 + j * 58 - 8), ln, font=f2, fill=MUTE + (a,))
        y += hgt + 28
    return im


def scene_stat(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    text_block(dr, sc.get('label', ''), F_BOLD(64), SAFE_L, 420, SAFE_R - SAFE_L, MUTE)
    val = float(sc.get('value', 0)); cur = val * ease(t / max(0.4, d * 0.6))
    s = sc.get('prefix', '') + (f'{cur:,.0f}' if abs(val) >= 10 or val == int(val) else f'{cur:,.2f}') + sc.get('suffix', '')
    tc = max(0.4, d * 0.6)
    punch = 1 + (0.09 * math.exp(-(t - tc) * 9) if t >= tc else 0)
    f = F_TITLE(int(260 * punch))
    while dr.textlength(s, font=f) > SAFE_R - SAFE_L and f.size > 120: f = F_TITLE(f.size - 10)
    dr.text((SAFE_L, 560), s, font=f, fill=INK)
    note = sc.get('note')
    if note:
        a = int(255 * ease((t - 0.5) / 0.4))
        pill(dr, SAFE_L, 900, note, F_BOLD(54), ACC + (a,), WHITE + (a,))
    bar = sc.get('bar')
    if bar is not None:
        p = max(0.0, min(1.0, float(bar))) * ease(t / max(0.4, d * 0.6))
        dr.rounded_rectangle((SAFE_L, 1070, SAFE_R, 1110), radius=20, fill=(255, 255, 255, 230))
        if p > 0.004: dr.rounded_rectangle((SAFE_L, 1070, SAFE_L + (SAFE_R - SAFE_L) * p, 1110), radius=20, fill=ACC)
    return im


def scene_code(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    y = text_block(dr, sc.get('title', ''), F_TITLE(84), SAFE_L, 270, SAFE_R - SAFE_L, INK)
    sub = sc.get('sub')
    if sub: y = text_block(dr, sub, F_TEXT(46), SAFE_L, y + 10, SAFE_R - SAFE_L, MUTE)
    top = y + 40
    f = font('NunitoSans-Regular.ttf', 40)
    need = sum(54 * max(1, len(wrap(dr, ln, f, SAFE_R - SAFE_L - 40))) + 10 for ln in sc.get('lines', []))
    dr.rounded_rectangle((SAFE_L - 20, top, SAFE_R + 20, min(SAFE_B, top + 140 + need)), radius=36, fill=(42, 34, 51, 245))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        dr.ellipse((SAFE_L + 10 + i * 46, top + 30, SAFE_L + 40 + i * 46, top + 60), fill=c)
    f = font('NunitoSans-Regular.ttf', 40)
    yy = top + 100
    shown = int(len(sc.get('lines', [])) * ease(t / max(0.5, d * 0.7))) + 1
    for ln in sc.get('lines', [])[:shown]:
        for part in wrap(dr, ln, f, SAFE_R - SAFE_L - 40) or ['']:
            if yy > SAFE_B - 60: break
            dr.text((SAFE_L + 20, yy), part, font=f, fill=(244, 238, 246))
            yy += 54
        yy += 10
    return im


def scene_cta(sc, t, d):
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    kinetic_title(dr, sc.get('title', ''), F_TITLE(96), SAFE_L, 420, SAFE_R - SAFE_L, t, start=0.0, stagger=0.06)
    sub = sc.get('sub', 'Link in bio')
    if t > 0.4:
        pill(dr, SAFE_L, 820, sub, F_BOLD(64), ACC, WHITE)
    for i, (cx, col) in enumerate([(300, (159, 208, 255)), (540, (255, 158, 196)), (780, (217, 194, 255))]):
        blob(dr, cx, 1250 + 22 * math.sin(t * 5 + i), 110, col, look=math.sin(t * 3 + i), bow=(i == 1))
    return im


def scene_chat(sc, t, d):
    """The agents' group chat. items: [[agent, text], ...]; the lines come from that day's real reports."""
    im = background(); dr = ImageDraw.Draw(im, 'RGBA')
    y = text_block(dr, sc.get('title', ''), F_TITLE(84), SAFE_L, 270, SAFE_R - SAFE_L, INK) if sc.get('title') else 300
    items = [it for it in (sc.get('items') or []) if isinstance(it, (list, tuple, str))][:6]
    step = (d - 0.8) / max(1, len(items))
    y += 40
    f_name = F_BOLD(36); f_msg = F_TEXT(46)
    maxw = int((SAFE_R - SAFE_L - 80) * 0.95)
    for i, it in enumerate(items):
        who, what = ((tuple(it) + ('', ''))[:2]) if isinstance(it, (list, tuple)) else ('', it)
        who, what = str(who)[:24], str(what)[:200]
        tt = t - 0.25 - i * step
        if tt <= 0: break
        a = int(255 * ease(tt / 0.3)); dy = int(30 * (1 - ease(tt / 0.3)))
        lines = wrap(dr, what, f_msg, maxw - 60)[:4]
        bw = min(maxw, max([dr.textlength(l, font=f_msg) for l in lines] + [dr.textlength(who, font=f_name)]) + 60)
        bh = 64 + len(lines) * 56 + 22
        if y + bh > SAFE_B: break
        x0 = SAFE_L + 80
        col = AGENT_COLORS.get(who.lower(), (255, 158, 196))
        dr.ellipse((SAFE_L, y + dy + 4, SAFE_L + 60, y + dy + 64), fill=col + (a,))
        dr.rounded_rectangle((x0, y + dy, x0 + bw, y + dy + bh), radius=34, fill=(255, 255, 255, int(a * 0.95)))
        dr.text((x0 + 30, y + dy + 16), who, font=f_name, fill=MUTE + (a,))
        for j, ln in enumerate(lines):
            dr.text((x0 + 30, y + dy + 62 + j * 56), ln, font=f_msg, fill=INK + (a,))
        y += bh + 26
    return im


SCENES = {'hook': scene_hook, 'office': scene_office, 'list': scene_list, 'stat': scene_stat, 'code': scene_code,
          'chat': scene_chat, 'cta': scene_cta}


# ---------------- music ----------------

def music(path, seconds, seed=0):
    """Soft lo-fi loop made from scratch: pads, a plucked arpeggio, a gentle beat. No samples, no rights issues."""
    sr = 44100; n = int(seconds * sr)
    rnd = random.Random(seed)
    root = [57, 55, 53, 60][seed % 4]
    prog = [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7]]
    bpm = [84, 88, 80, 92][seed % 4]; beat = 60 / bpm; bar = beat * 4
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    L = [0.0] * n; R = [0.0] * n
    def add(start, dur, f, amp, kind='pad', pan=0.0):
        s0 = int(start * sr); m = int(dur * sr)
        for i in range(m):
            j = s0 + i
            if j >= n: break
            tt = i / sr
            if kind == 'pad':
                env = min(1, tt / 0.25) * min(1, (dur - tt) / 0.4)
                v = amp * env * (math.sin(2 * math.pi * f * tt) + 0.3 * math.sin(2 * math.pi * f * 2 * tt))
            elif kind == 'pluck':
                env = math.exp(-tt * 7)
                v = amp * env * (math.sin(2 * math.pi * f * tt) + 0.4 * math.sin(2 * math.pi * f * 3 * tt) * math.exp(-tt * 12))
            elif kind == 'kick':
                fr = 50 + 70 * math.exp(-tt * 30)
                v = amp * math.exp(-tt * 9) * math.sin(2 * math.pi * fr * tt)
            else:  # hat
                v = amp * math.exp(-tt * 60) * (rnd.random() * 2 - 1)
            L[j] += v * (1 - pan); R[j] += v * (1 + pan)
    t0 = 0.0; k = 0
    while t0 < seconds:
        ch = prog[k % 4]
        for c in ch[:3]:
            add(t0, bar, hz(root + c - 12), 0.045, 'pad', pan=rnd.uniform(-0.3, 0.3))
        for b in range(8):
            note = ch[(b * 3 + k) % 4] + (12 if b % 4 == 3 else 0)
            add(t0 + b * beat / 2, beat * 0.9, hz(root + note), 0.05, 'pluck', pan=rnd.uniform(-0.5, 0.5))
        for b in range(4):
            if b in (0, 2): add(t0 + b * beat, 0.4, 0, 0.22, 'kick')
            add(t0 + b * beat + beat / 2, 0.05, 0, 0.025, 'hat', pan=0.3)
        t0 += bar; k += 1
    peak = max(1e-6, max(max(abs(x) for x in L), max(abs(x) for x in R)))
    g = 0.6 / peak
    fade = int(1.2 * sr)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            f = 1.0 if i < n - fade else (n - i) / fade
            frames += struct.pack('<hh', int(L[i] * g * f * 32767), int(R[i] * g * f * 32767))
        w.writeframes(bytes(frames))


# ---------------- render ----------------

def sfx_events(scenes, durs):
    """Every sound has a visible cause: whoosh on a cut, pop when a title lands, clicks per item, ticks for counting."""
    ev, t0 = [], 0.0
    for i, (sc, d) in enumerate(zip(scenes, durs)):
        typ = sc.get('type')
        if i > 0: ev.append((max(0.0, t0 - 0.1), 'whoosh', -0.5 if i % 2 else 0.5))
        if typ == 'hook':
            if sc.get('kicker'): ev.append((t0 + 0.04, 'pop', -0.2))
            ev.append((t0 + 0.14, 'pop', 0.1))
            if sc.get('chip'): ev.append((t0 + 0.62, 'pop', 0.3))
        elif typ == 'office' and sc.get('caption'):
            ev.append((t0 + 0.06, 'pop', 0.0))
        elif typ in ('list', 'chat'):
            items = [it for it in (sc.get('items') or []) if isinstance(it, (list, tuple, str))][:5 if typ == 'list' else 6]
            step = (d - 0.8) / max(1, len(items)); base = 0.3 if typ == 'list' else 0.25
            for k in range(len(items)): ev.append((t0 + base + k * step, 'click', -0.3 + 0.15 * k))
        elif typ == 'stat':
            T = max(0.4, d * 0.6); k = 0.0
            while k < T and len(ev) < 300: ev.append((t0 + k, 'tick', 0.2)); k += 0.09
            ev.append((t0 + T, 'ding', 0.0))
            if sc.get('note'): ev.append((t0 + 0.5, 'pop', -0.2))
        elif typ == 'code':
            n = len(sc.get('lines') or []); T = max(0.5, d * 0.7); last = 1
            for f in range(int(d * FPS)):
                shown = int(n * ease((f / FPS) / T)) + 1
                if last < shown <= n: ev.append((t0 + f / FPS, 'tick', 0.1)); last = shown
        elif typ == 'cta':
            ev.append((t0 + 0.06, 'pop', 0.0)); ev.append((t0 + 0.42, 'hit', 0.0))
        t0 += d
    return ev


LEAD, TAIL = 0.25, 0.45   # silence before and after each spoken line, in seconds


def voice_track(spec, scenes):
    """Speak each scene's "say" line. Returns (wav path or None, durations, info). Never raises:
    without the voice packages or model the video is still made, with music only."""
    lines = [sc.get('say') if isinstance(sc.get('say'), str) else '' for sc in scenes]
    durs = [float(sc.get('dur', 3)) for sc in scenes]
    if not any(l.strip() for l in lines):
        return None, durs, 'none'
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import voice as V
        import numpy as np
        name = spec.get('voice') if spec.get('voice') in V.ALLOWED_VOICES else V.VOICE
        clips = V.synth(lines, voice=name)
        name = V.LAST_ENGINE
    except Exception as e:
        return None, durs, f'off: {e}'[:200]
    durs = [min(12.0, max(d, (len(c) / V.SR + LEAD + TAIL) if len(c) else 0)) for d, c in zip(durs, clips)]
    track = np.zeros(int(sum(durs) * V.SR) + V.SR, dtype='float32')
    t = 0.0
    for d, c in zip(durs, clips):
        if len(c):
            i = int((t + LEAD) * V.SR)
            c = c[:max(0, int((d - LEAD) * V.SR))]
            track[i:i + len(c)] += c[:len(track) - i]
        t += d
    path = os.path.join(os.path.dirname(os.path.abspath(spec.get('_out', '.'))) or '.', '.voice.wav')
    V.write_wav(path, track)
    return path, durs, name


def render(spec, out):
    scenes = spec['scenes']
    set_theme(spec['theme'] if isinstance(spec.get('theme'), int) else int(spec.get('seed', 1)) - 1)
    spec['_out'] = out
    vwav, durs, voice_info = voice_track(spec, scenes)
    total = sum(durs)
    rnd = random.Random(int(spec.get('seed', 0)) * 7 + 1)
    _SPARKS[:] = [(rnd.uniform(40, W - 40), rnd.uniform(0, H), rnd.uniform(3, 7), rnd.uniform(12, 30), rnd.uniform(0, 6.3)) for _ in range(14)]
    wav = out + '.music.wav'
    music(wav, total, int(spec.get('seed', 0)))
    swav = out + '.sfx.wav'
    import sfx
    sfx.track(swav, total, sfx_events(scenes, durs), seed=int(spec.get('seed', 0)))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav]
    if vwav:   # music ducks under the voice; effects stay crisp; the mix is levelled to -14 LUFS (the platforms' loudness)
        cmd += ['-i', vwav, '-i', swav, '-filter_complex',
                '[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.55[m];'
                '[2:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[v1][v2];'
                '[3:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.8[s];'
                '[m][v1]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[md];'
                '[md][s][v2]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
                '-map', '0:v', '-map', '[a]']
    else:
        cmd += ['-i', swav, '-filter_complex',
                '[1:a]aformat=sample_rates=44100:channel_layouts=stereo[m];'
                '[2:a]aformat=sample_rates=44100:channel_layouts=stereo[s];'
                '[m][s]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
                '-map', '0:v', '-map', '[a]']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    global _T
    prev = None; start = 0.0
    for si, sc in enumerate(scenes):
        d = durs[si]; fn = SCENES[sc['type']]
        frames = int(round(d * FPS))
        for i in range(frames):
            t = i / FPS
            _T = start + t
            img = fn(sc, t, d)
            dr = ImageDraw.Draw(img)
            dr.text((SAFE_L, 228), spec.get('label', 'made by AI agents · tiny office'), font=F_BOLD(34), fill=MUTE)
            dr.rectangle((0, 0, int(W * min(1.0, _T / max(total, 0.1))), 9), fill=ACC)   # progress bar
            img = img.convert('RGB')
            if prev is not None and i < 6:  # a quick upward swipe from the last scene, under the whoosh
                q = ease((i + 1) / 6)
                frame = Image.new('RGB', (W, H))
                frame.paste(prev, (0, -int(H * q))); frame.paste(img, (0, H - int(H * q)))
                img = frame
            p.stdin.write(img.tobytes())
            last = img
        prev = last; start += d
    p.stdin.close(); p.wait()
    os.remove(wav); os.remove(swav)
    if vwav and os.path.exists(vwav): os.remove(vwav)
    if p.returncode != 0: raise SystemExit('ffmpeg failed')
    return total, voice_info


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    secs, voice_info = render(spec, sys.argv[2])
    print(json.dumps({'ok': True, 'out': sys.argv[2], 'seconds': round(secs, 2), 'bytes': os.path.getsize(sys.argv[2]), 'voice': voice_info}))
