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
    return _BG.copy()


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
    size = int(118 * max(0.2, k))
    y2 = text_block(dr, sc.get('title', ''), F_TITLE(max(20, size)), SAFE_L, 500, SAFE_R - SAFE_L, INK, lh=1.05)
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
    f = F_TITLE(260)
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
    k = pop(t / 0.45)
    text_block(dr, sc.get('title', ''), F_TITLE(int(96 * max(0.3, k))), SAFE_L, 420, SAFE_R - SAFE_L, INK)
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

def render(spec, out):
    scenes = spec['scenes']
    set_theme(spec['theme'] if isinstance(spec.get('theme'), int) else int(spec.get('seed', 1)) - 1)
    total = sum(float(s.get('dur', 3)) for s in scenes)
    wav = out + '.music.wav'
    music(wav, total, int(spec.get('seed', 0)))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev = None
    for si, sc in enumerate(scenes):
        d = float(sc.get('dur', 3)); fn = SCENES[sc['type']]
        frames = int(round(d * FPS))
        for i in range(frames):
            t = i / FPS
            img = fn(sc, t, d)
            ImageDraw.Draw(img).text((SAFE_L, 228), spec.get('label', 'made by AI agents · tiny office'), font=F_BOLD(34), fill=MUTE)
            img = img.convert('RGB')
            if prev is not None and i < 6:  # short crossfade from the last scene
                img = Image.blend(prev, img, (i + 1) / 7)
            p.stdin.write(img.tobytes())
            last = img
        prev = last
    p.stdin.close(); p.wait()
    os.remove(wav)
    if p.returncode != 0: raise SystemExit('ffmpeg failed')
    return total


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    secs = render(spec, sys.argv[2])
    print(json.dumps({'ok': True, 'out': sys.argv[2], 'seconds': secs, 'bytes': os.path.getsize(sys.argv[2])}))
