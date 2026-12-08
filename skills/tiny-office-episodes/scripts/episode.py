#!/usr/bin/env python3
"""TinyOfficeLab cartoon renderer: dialogue episodes with real character voices.

Every character speaks real words in its own voice (Kokoro-82M, Apache-2.0, run locally),
with lip-flap from the audio, its own pose cutouts, sets, word captions, censored swearing
(write {word} in a line: the word is never synthesised, a censor sound and f*** caption take
its place), sound effects and camera moves.

usage: episode.py SCRIPT.json OUT.mp4 [--art DIR] [--sfx DIR] [--preview]
"""
import argparse, json, math, os, random, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))

CHAR = {  # voice, speed, pitch ratio, caption color, display name
    'boss':       ('bm_george',  1.02, 1.06, '#78B0FF', 'THE BOSS'),
    'skeptic':    ('af_nicole',  1.16, 1.04, '#B292FF', 'THE SKEPTIC'),
    'influencer': ('af_bella',   1.12, 1.18, '#5CD0E6', 'THE INFLUENCER'),
    'detective':  ('am_fenrir',  0.95, 0.94, '#8496FF', 'THE DETECTIVE'),
    'engineer':   ('am_puck',    1.08, 1.16, '#FF8CB8', 'THE ENGINEER'),
    'human':      ('am_michael', 1.10, 1.00, '#F2C5A0', 'GARY (HUMAN)'),
    'chief':      ('af_heart',   1.0,  1.08, '#FF78AA', 'THE CHIEF'),
    'gatekeeper': ('bf_emma',    1.0,  1.08, '#6ED2AC', 'THE GATEKEEPER'),
    'closer':     ('am_michael', 1.15, 1.12, '#FFAA78', 'THE CLOSER'),
    'hype':       ('af_bella',   1.2,  1.25, '#FFC450', 'THE HYPE'),
    'accountant': ('bm_fable',   1.0,  1.05, '#70CC84', 'THE ACCOUNTANT'),
    'fixer':      ('am_fenrir',  1.0,  1.02, '#A4B2C8', 'THE FIXER'),
    'coach':      ('am_puck',    1.12, 1.1,  '#FF965C', 'THE COACH'),
    'connector':  ('af_heart',   1.08, 1.15, '#B6D064', 'THE CONNECTOR'),
}
PINK = '#FF2D8A'
SPEED = 1.0  # episode-wide talk speed, set from the script


def font(name, size):
    for d in (os.path.join(HERE, '..', 'assets', 'fonts'), os.path.join(HERE, 'fonts')):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def ease(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


def back(x):  # overshoot ease for pops
    x = min(1, max(0, x)); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- audio
_K = None
MODEL_SHA256 = {'kokoro-v1.0.onnx': '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5',
                'voices-v1.0.bin': 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'}


def kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        import hashlib
        c = os.path.expanduser('~/.cache/tiny-office-voice/')
        for f, h in MODEL_SHA256.items():  # refuse model files that are not the pinned ones
            with open(c + f, 'rb') as fh:
                if hashlib.sha256(fh.read()).hexdigest() != h:
                    sys.exit(f'{f}: SHA-256 mismatch, delete it and download again')
        _K = Kokoro(c + 'kokoro-v1.0.onnx', c + 'voices-v1.0.bin')
    return _K


def load_audio(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def ffproc(a, sr_in, filt):
    with tempfile.TemporaryDirectory() as d:
        i, o = os.path.join(d, 'i.f32'), os.path.join(d, 'o.f32')
        a.astype(np.float32).tofile(i)
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr_in), '-ac', '1', '-i', i,
                        '-af', filt, '-ar', str(SR), '-f', 'f32le', o], check=True)
        return np.fromfile(o, np.float32)


def trim(a, thr=0.004):
    # a low threshold and a longer pre-roll: soft first sounds ("s", "y", "h") must survive the cut
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a[:0]
    return a[max(0, idx[0] - int(0.09 * SR)): idx[-1] + int(0.06 * SR)]


MASKING = {'whoosh', 'record', 'scratch', 'camera', 'shok', 'crash', 'laugh', 'airhorn', 'faa'}  # sounds that cover speech
BLEEPS = ['dolphin', 'squeak', 'dolphin2', 'quack']  # funny censor sounds, used in turn
_bn = [0]


def speak(who, text, bleep_for):
    """-> audio at SR, word list [(word, t0, t1, bleeped)].
    {word} is never synthesised: a censor sound plays instead (dolphin, squeak, dolphin2, quack in turn),
    {word|quack} picks one (any key from BLEEPS, or beep for a plain 1 kHz beep)."""
    voice, speed, pitch, _, _ = CHAR[who]
    k = kokoro()
    parts = re.split(r'(\{[^}]+\})', text)
    pieces, words = [], []
    t = 0.0
    for p in parts:
        if not p.strip():
            continue
        if p.startswith('{'):
            w, _, key = p[1:-1].partition('|')
            if not key:
                key = BLEEPS[_bn[0] % len(BLEEPS)]; _bn[0] += 1
            b = load_audio(bleep_for(key))
            b = b / (np.abs(b).max() + 1e-6) * 0.8  # as loud as the voice: the joke must be heard
            pieces.append(b)
            words.append((w[0] + '*' * (len(w) - 1), t, t + len(b) / SR, True))
            t += len(b) / SR + 0.03
            pieces.append(np.zeros(int(0.03 * SR), np.float32))
            continue
        a, sr = k.create(p.strip(), voice=voice, speed=min(1.5, speed * SPEED), lang='en-gb' if voice[0] == 'b' else 'en-us')
        a = ffproc(np.asarray(a, np.float32), sr,
                   f'rubberband=pitch={pitch}:formant=shifted,highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=80')
        a = trim(a)
        a = a / (np.abs(a).max() + 1e-6) * 0.7
        ws = p.strip().split()
        weights = [max(2, len(re.sub(r'[^A-Za-z0-9$]', '', w)) + 1) for w in ws]
        dur = len(a) / SR
        acc = t
        for w, wt in zip(ws, weights):
            d = dur * wt / sum(weights)
            words.append((w, acc, acc + d, False)); acc += d
        pieces.append(a)
        t += dur
        gap = np.zeros(int(0.05 * SR), np.float32)
        pieces.append(gap); t += 0.05
    audio = np.concatenate(pieces) if pieces else np.zeros(1, np.float32)
    return audio, words


def envelope(a, fps=FPS):
    hop = SR // fps
    n = len(a) // hop + 1
    e = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(a) else 0 for i in range(n)])
    return e / (e.max() + 1e-6)


# ---------------------------------------------------------------- art
class Sprites:
    def __init__(self, art):
        self.art, self.cache, self.scale = art, {}, {}

    def get(self, who, pose, target_h, flip):
        key = (who, pose, target_h, flip)
        if key in self.cache:
            return self.cache[key]
        d = os.path.join(self.art, 'cutouts' if os.path.isdir(os.path.join(self.art, 'cutouts')) else 'cast', who)
        meta = json.load(open(os.path.join(d, who + '.json')))
        if who not in self.scale:
            b = meta['poses'][0]['box_in_sheet']
            self.scale[who] = target_h / (b[3] - b[1] - 24)
        pose = max(1, min(pose, len(meta['poses'])))
        im = Image.open(first(os.path.join(d, f'{who}_{pose}'), ('.png', '.webp'))).convert('RGBA')
        s = self.scale[who]
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        self.cache[key] = im
        return im


def first(stem, exts):
    for e in exts:
        if os.path.exists(stem + e):
            return stem + e
    raise FileNotFoundError(stem)


def load_set(art, name):
    p = first(os.path.join(art, 'scenes' if os.path.isdir(os.path.join(art, 'scenes')) else 'sets', name), ('.png', '.jpg'))
    im = Image.open(p).convert('RGB')
    s = max(W * 1.08 / im.width, H * 1.08 / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


# ---------------------------------------------------------------- text
def rich(draw, xy, text, fnt, base, hi, anchor='mm', stroke=0, sfill='#000'):
    """draw text where *word* is highlighted; returns width"""
    segs = re.split(r'(\*[^*]+\*)', text)
    plain = text.replace('*', '')
    total = draw.textlength(plain, font=fnt)
    x, y = xy
    x0 = x - total / 2 if anchor[0] == 'm' else x
    for s in segs:
        if not s:
            continue
        col = hi if s.startswith('*') else base
        s = s.strip('*')
        draw.text((x0, y), s, font=fnt, fill=col, anchor='l' + anchor[1], stroke_width=stroke, stroke_fill=sfill)
        x0 += draw.textlength(s, font=fnt)
    return total


def per_word(text):
    """'*the bank*' -> '*the* *bank*' so a highlight survives line wraps"""
    return re.sub(r'\*([^*]+)\*', lambda m: ' '.join('*' + w + '*' for w in m.group(1).split()), text)


def wrap(draw, text, fnt, maxw):
    if '\n' in text:  # explicit line breaks win
        return [l for part in text.split('\n') for l in wrap(draw, part, fnt, maxw)]
    words, lines, cur = per_word(text).split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t.replace('*', ''), font=fnt) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def chunks(words, maxchars=18):
    out, cur = [], []
    for w in words:
        if cur and (sum(len(x[0]) + 1 for x in cur) + len(w[0]) > maxchars or cur[-1][0][-1] in '.?!'):
            out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script'); ap.add_argument('out')
    ap.add_argument('--art', default=os.path.join(HERE, '..', 'assets'))
    ap.add_argument('--sfx', default=os.path.join(HERE, '..', 'assets', 'sfx'))
    ap.add_argument('--preview', action='store_true', help='render frames 1 in 6 at half size')
    a = ap.parse_args()
    S = json.load(open(a.script))
    global SPEED
    SPEED = S.get('speed', 1.0)
    SFX = json.load(open(os.path.join(HERE, 'sfx_map.json')))
    sfxp = lambda k: os.path.join(a.sfx, SFX[k])
    rnd = random.Random(S.get('episode', 1))

    # ---- voices and timeline
    beats, t = [], 0.0
    cur_set, cur_cast = None, []
    for i, b in enumerate(S['beats']):
        b = dict(b)
        if b.get('set'):
            cur_set = b['set']
        if b.get('cast'):
            cur_cast = [list(c) for c in b['cast']]
        b['set_'] = cur_set
        b['newscene'] = bool(b.get('set')) or bool(b.get('cast')) or i == 0
        if b.get('endcard'):
            b['audio'], b['words'] = np.zeros(1, np.float32), []
            b['dur'] = b.get('hold', 2.4)
        else:
            au, words = speak(b['who'], b['say'], lambda k: os.path.join(a.sfx, 'bleep_' + k + '.ogg'))
            b['audio'], b['words'] = au, words
            # a whoosh, scratch or gasp at the top of a line would eat its first word: speech waits for it
            early = any(off <= 0.12 and key in MASKING for off, key in b.get('fx', []))
            b['lead'] = b.get('lead', 0.15 if (early and i > 0) else 0.05)
            b['dur'] = max(len(au) / SR + (b['lead'] - 0.05) + b.get('pad', S.get('pace', 0.12)), 0.8)
        # the speaker's pose for this beat, kept on the stage for the next beats
        cast = [list(c) for c in cur_cast]
        for c in cast:
            if c[0] == b.get('who') and b.get('pose'):
                c[1] = b['pose']
        b['cast_'] = cast
        cur_cast = cast
        b['t0'] = t
        b['env'] = envelope(b['audio'])
        t += b['dur']
        beats.append(b)
        print(f"beat {i:2d} {b['t0']:5.2f}s {b['dur']:.2f}s {b.get('who', 'end')}: {b.get('say', '')}", file=sys.stderr)
    total = t
    nfr = int(math.ceil(total * FPS))
    print(f'total {total:.1f}s, {nfr} frames', file=sys.stderr)

    # ---- audio mix
    mix = np.zeros(int((total + 1) * SR), np.float32)

    def put(arr, at, gain=1.0):
        i = int(at * SR)
        arr = arr[: max(0, len(mix) - i)]
        mix[i:i + len(arr)] += arr * gain

    for b in beats:
        put(b['audio'], b['t0'] + b.get('lead', 0.05))
        for off, key in b.get('fx', []):
            g = SFX.get('_gain', {}).get(key, 0.35)
            put(load_audio(sfxp(key)), b['t0'] + off, g)
        if b.get('badge') or b.get('card'):
            put(load_audio(sfxp('pop')), b['t0'] + 0.1, 0.3)
    tmp = tempfile.mkdtemp()
    raw = os.path.join(tmp, 'mix.f32'); mix.tofile(raw)
    wav = os.path.join(tmp, 'mix.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw,
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', str(SR), '-ac', '2', wav], check=True)

    # ---- pictures
    sp = Sprites(a.art)
    sets = {}
    f_cap = font('Fredoka-SemiBold.ttf', 86)
    f_name = font('FiraSans-Black.ttf', 38)
    f_hook = font('FiraSans-Black.ttf', 80)
    f_card = font('FiraSans-Black.ttf', 76)
    f_lab = font('NunitoSans-ExtraBold.ttf', 30)
    f_stamp = font('FiraSans-Black.ttf', 170)
    f_badge = font('FiraSans-Black.ttf', 56)
    f_end = font('FiraSans-Black.ttf', 84)
    f_end2 = font('Fredoka-SemiBold.ttf', 60)
    endbg = None
    scale_out = 0.5 if a.preview else 1.0
    step = 6 if a.preview else 1
    ow, oh = int(W * scale_out) // 2 * 2, int(H * scale_out) // 2 * 2
    vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{ow}x{oh}',
                            '-r', str(FPS / step), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-maxrate', '2000k', '-bufsize', '4000k',
                            '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    FLOOR, HT = 1330, 600
    bi = 0
    for fr in range(0, nfr, step):
        t = fr / FPS
        while bi + 1 < len(beats) and beats[bi + 1]['t0'] <= t:
            bi += 1
        b = beats[bi]
        lt = t - b['t0']
        if b.get('endcard'):
            if endbg is None:
                endbg = load_set(a.art, '59_endcard')
            frame = endbg.crop(((endbg.width - W) // 2, (endbg.height - H) // 2,
                                (endbg.width - W) // 2 + W, (endbg.height - H) // 2 + H)).convert('RGBA')
            d = ImageDraw.Draw(frame)
            k = back(lt / 0.35)
            el = S.get('end_lines') or ['TinyOfficeLab', '5 AI agents run this business', 'Day 1. Sales: $0.',
                                        '12 agents for you: *$19*', 'Link in profile']
            spec = [(f_end, '#FFFFFF', 250), (f_end2, '#FFD6E7', 370), (f_end2, '#FFFFFF', 460),
                    (f_end, '#FFFFFF', 590), (f_end2, '#FFD6E7', 700)]
            for j, (txt, (fnt, col, y)) in enumerate(zip(el, spec)):
                kk = back((lt - 0.08 * j) / 0.35)
                if kk <= 0:
                    continue
                rich(d, (W / 2, y + (1 - min(1, kk)) * 60), txt, fnt, col, PINK, stroke=8, sfill='#1E1A24')
            out = frame.convert('RGB')
        else:
            if b['set_'] not in sets:
                sets[b['set_']] = load_set(a.art, b['set_'])
            bg = sets[b['set_']]
            # slow drift inside the oversized set
            sc_start = max(i for i in range(bi + 1) if beats[i]['newscene'])
            st = t - beats[sc_start]['t0']
            dx = int((bg.width - W) / 2 + math.sin(st * 0.35 + bi) * (bg.width - W) * 0.35)
            dy = int((bg.height - H) / 2 + math.cos(st * 0.3) * (bg.height - H) * 0.25)
            frame = bg.crop((dx, dy, dx + W, dy + H)).convert('RGBA')
            cast = b['cast_']
            n = len(cast)
            xs = {1: [540], 2: [300, 790], 3: [210, 540, 870]}.get(n, [540])
            env = b['env']
            ei = min(len(env) - 1, max(0, int((lt - b.get('lead', 0.05)) * FPS)))
            amp = env[ei] if b.get('who') else 0
            order = sorted(range(n), key=lambda j: cast[j][0] == b.get('who'))
            for j in order:
                who, pose = cast[j]
                speaking = who == b.get('who')
                p = pose
                if speaking and pose in (2, 3):
                    p = 3 if amp > 0.35 else 2
                flip = xs[j] > W / 2 and n > 1
                target = HT if who != 'human' else HT * 1.02
                im = sp.get(who, p, int(target), flip)
                breathe = 1 + 0.014 * math.sin(t * 3.6 + j * 1.7)
                pop = 1.0
                if speaking and lt < 0.22 and b.get('pose'):
                    pop = 1 + 0.12 * (1 - ease(lt / 0.22))
                sx, sy = pop * (2 - breathe), pop * breathe
                if speaking:
                    sy *= 1 + 0.03 * amp
                iw, ih = int(im.width * sx), int(im.height * sy)
                spr = im.resize((iw, ih), Image.BILINEAR) if (iw, ih) != im.size else im
                x = xs[j] - iw // 2
                y = FLOOR - ih - (int(10 * amp) if speaking else 0)
                if pose == 8 and b['newscene'] and lt < 0.4:     # entrance slide
                    x += int((1 - ease(lt / 0.4)) * (-700 if not flip else 700))
                # soft contact shadow
                sh = Image.new('RGBA', (iw, 40), (0, 0, 0, 0))
                ImageDraw.Draw(sh).ellipse((iw * 0.12, 6, iw * 0.88, 34), fill=(0, 0, 0, 70))
                frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (max(0, x), FLOOR - 22))
                frame.alpha_composite(spr, (x, y)) if x >= 0 and x + iw <= W else frame.paste(spr, (x, y), spr)
            ui = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ui)
            # stamp
            sa = b.get('stamp_at', 0.12)
            if b.get('stamp') and lt >= sa:
                k = back((lt - sa) / 0.22) if lt > sa else 0.35
                s = 2.2 - 1.2 * min(1, k)
                layer = Image.new('RGBA', (900, 300), (0, 0, 0, 0))
                ld = ImageDraw.Draw(layer)
                ld.rounded_rectangle((40, 40, 860, 260), 30, outline=PINK, width=16)
                ld.text((450, 152), b['stamp'], font=f_stamp, fill=PINK, anchor='mm')
                layer = layer.rotate(12, expand=True, resample=Image.BICUBIC)
                layer = layer.resize((int(layer.width * s * 0.8), int(layer.height * s * 0.8)), Image.BILINEAR)
                ui.alpha_composite(layer, (W // 2 - layer.width // 2, 560 - layer.height // 2))
            if b.get('badge') and lt > 0.1:
                k = back((lt - 0.1) / 0.3)
                tw = d.textlength(b['badge'], font=f_badge)
                y = 560 + (1 - min(1, k)) * -200
                d.rounded_rectangle((W / 2 - tw / 2 - 40, y - 58, W / 2 + tw / 2 + 40, y + 58), 58, fill=PINK)
                d.text((W / 2, y), b['badge'], font=f_badge, fill='white', anchor='mm')
            # captions
            if b.get('who'):
                col = CHAR[b['who']][3]
                name = CHAR[b['who']][4]
                nw = d.textlength(name, font=f_name)
                d.rounded_rectangle((W / 2 - nw / 2 - 24, 1418, W / 2 + nw / 2 + 24, 1478), 30, fill=col)
                d.text((W / 2, 1448), name, font=f_name, fill='#1E1A24', anchor='mm')
                st0 = lt - b.get('lead', 0.05)
                chs = chunks(b['words'])
                ch = None
                for c in chs:
                    if c[0][1] <= st0 + 0.05:
                        ch = c
                if ch is None and chs:
                    ch = chs[0]
                if ch:
                    widths = [d.textlength(w[0] + ' ', font=f_cap) for w in ch]
                    x = W / 2 - sum(widths) / 2
                    for (w, w0, w1, bl), ww in zip(ch, widths):
                        fill = PINK if bl else (col if w0 <= st0 < w1 + 0.05 else 'white')
                        d.text((x, 1575), w, font=f_cap, fill=fill, anchor='lm', stroke_width=9, stroke_fill='#1E1A24')
                        x += ww
            # re-hook card: a big banner for the whole beat
            if b.get('card'):
                k = back(lt / 0.25) if lt > 0 else 0.2
                lines = wrap(d, b['card'], f_card, 960)
                for li, ln in enumerate(lines):
                    tw = d.textlength(ln.replace('*', ''), font=f_card)
                    y = 470 + li * 104 + (1 - min(1, k)) * -120
                    d.rounded_rectangle((W / 2 - tw / 2 - 30, y - 56, W / 2 + tw / 2 + 30, y + 52), 20, fill=(255, 214, 60, 245))
                    rich(d, (W / 2, y), ln, f_card, '#1E1A24', PINK)
            # hook: on screen from the very first frame, then it leaves
            HU = S.get('hook_until', 2.6)
            if t < HU + 0.3:
                k = 1 - ease((t - HU) / 0.3) if t > HU else 1.0
                lines = wrap(d, S['hook'], f_hook, 900)
                yb = 300
                for li, ln in enumerate(lines):
                    tw = d.textlength(ln.replace('*', ''), font=f_hook)
                    y = yb + li * 92
                    d.rounded_rectangle((W / 2 - tw / 2 - 26, y - 50, W / 2 + tw / 2 + 26, y + 46), 18,
                                        fill=(30, 26, 36, int(225 * max(0, min(1, k)))))
                    if k > 0.05:
                        rich(d, (W / 2, y), ln, f_hook, 'white', PINK)
            if t >= HU:  # after the hook: series header and the live counter
                hdr = S.get('header') or f"TinyOfficeLab · EP. {S.get('episode', 1)} · made by AI agents"
                d.text((W / 2, 200), hdr, font=f_lab, fill=(255, 255, 255, 220), anchor='mm', stroke_width=3,
                       stroke_fill=(0, 0, 0, 170))
                if S.get('counter'):
                    tw = d.textlength(S['counter'], font=f_lab)
                    d.rounded_rectangle((W / 2 - tw / 2 - 22, 238, W / 2 + tw / 2 + 22, 292), 27, fill=(30, 26, 36, 215))
                    rich(d, (W / 2, 265), S['counter'], f_lab, 'white', PINK)
            if b.get('flash') and lt < 0.25:
                frame.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(230 * (1 - lt / 0.25)))))
            out = frame.convert('RGB')
            # camera: slow push, punch-in, shake, whip on scene change
            z = 1.0 + 0.025 * min(1, (t - beats[sc_start]['t0']) / 4)
            if b.get('zoom') == 'punch':
                z += 0.1 * ease(lt / 0.12)
            if b.get('zoom') == 'slam':
                z += 0.28 * (1 - ease(lt / 0.35))
            cx, cy = W / 2, 900
            if b.get('who') and b.get('zoom') == 'punch':
                j = [c[0] for c in cast].index(b['who'])
                cx = W / 2 + (xs[j] - W / 2) * 0.5
            ox = oy = 0
            if b.get('shake') and lt < 0.35:
                ox, oy = rnd.randint(-14, 14), rnd.randint(-14, 14)
            if z > 1.001 or ox or oy:
                cw, chh = W / z, H / z
                x0 = min(max(cx - cw / 2 + ox, 0), W - cw); y0 = min(max(cy - chh / 2 + oy, 0), H - chh)
                out = out.crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((W, H), Image.BILINEAR)
            if b['newscene'] and bi > 0 and lt < 0.16:
                k = 1 - ease(lt / 0.16)
                out = out.filter(ImageFilter.GaussianBlur(10 * k))
                sh = int(k * 260)
                out = Image.fromarray(np.roll(np.asarray(out), sh, axis=1))
            if ox or oy:  # text shakes a little with the hit, never zooms
                ui = ui.transform(ui.size, Image.AFFINE, (1, 0, -ox // 2, 0, 1, -oy // 2))
            out = out.convert('RGBA'); out.alpha_composite(ui); out = out.convert('RGB')
        if S.get('progress', True):
            pd = ImageDraw.Draw(out)
            pd.rectangle((0, H - 14, int(W * t / total), H), fill=PINK)
        if scale_out != 1:
            out = out.resize((ow, oh), Image.BILINEAR)
        enc.stdin.write(out.tobytes())
        if fr % 150 == 0:
            print(f'frame {fr}/{nfr}', file=sys.stderr)
    enc.stdin.close(); enc.wait()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', a.out], check=True)
    json.dump([{'t0': round(b['t0'], 2), 'lead': b.get('lead', 0.05), 'who': b.get('who'), 'say': b.get('say'),
                'words': [(w, round(x, 2), round(y, 2), bl) for w, x, y, bl in b['words']]} for b in beats],
              open(os.path.splitext(a.out)[0] + '_timeline.json', 'w'), indent=1)
    print('done', a.out, f'{total:.1f}s', file=sys.stderr)


if __name__ == '__main__':
    main()
