#!/usr/bin/env python3
"""TinyOfficeLab cartoon renderer: dialogue episodes with real character voices.

Every character has the voice of a real person who donated it as CC0, acted by Chatterbox-Turbo (MIT, run locally,
see voice.py): no pitch shifting, no speed change. Lip-flap from the audio, pose cutouts, sets, word captions timed
by a second listen, censored swearing (write {word}: the first letter is heard, a dolphin or a kitten covers the rest,
the caption shows f***), acting tags ([chuckle], [sigh], [sarcastic]), sound effects, a music bed under the voices,
and characters that walk on and off instead of vanishing.

usage: episode.py SCRIPT.json OUT.mp4 [--art DIR] [--sfx DIR] [--preview]
"""
import argparse, json, math, os, random, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice as V

W, H, FPS, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))

CHAR = {  # caption colour, display name. The voice is assets/voices/<key>.ogg
    'boss':       ('#78B0FF', 'THE BOSS'),
    'skeptic':    ('#B292FF', 'THE SKEPTIC'),
    'influencer': ('#5CD0E6', 'THE INFLUENCER'),
    'detective':  ('#8496FF', 'THE DETECTIVE'),
    'engineer':   ('#FF8CB8', 'THE ENGINEER'),
    'human':      ('#F2C5A0', 'GARY (HUMAN)'),
    'chief':      ('#FF78AA', 'THE CHIEF'),
    'gatekeeper': ('#6ED2AC', 'THE GATEKEEPER'),
    'closer':     ('#FFAA78', 'THE CLOSER'),
    'hype':       ('#FFC450', 'THE HYPE'),
    'accountant': ('#70CC84', 'THE ACCOUNTANT'),
    'fixer':      ('#A4B2C8', 'THE FIXER'),
    'coach':      ('#FF965C', 'THE COACH'),
    'connector':  ('#B6D064', 'THE CONNECTOR'),
}
PINK = '#FF2D8A'
# the line that closes every video: said by the Boss on the end card, shown above the button
SLOGAN_SAY = 'Twelve agents. Nineteen bucks. Zero raises. Link in bio.'
SLOGAN_TEXT = '12 agents. $19. *Zero raises.*'
BUTTON_TEXT = 'LINK IN BIO'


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
load_audio, ffproc = V.load_audio, V.ffproc

# sounds that would cover the first word of a line: speech waits for them
MASKING = {'whoosh', 'record', 'scratch', 'camera', 'shok', 'crash', 'laugh', 'airhorn', 'faa', 'applause', 'cheer', 'laugh2',
           'bambam', 'trombone', 'gasp', 'buzzer', 'glitch', 'rewind', 'tapestop', 'among', 'riser', 'bra'}


def music_bed(path, total, voice, gain=1.0):
    """The bed under the whole episode: looped to length, 16 dB under the voices, 5 dB lower still while somebody talks,
    a small lift on the end card, faded in and out. voice: the voices-only track, used for the ducking."""
    m = ffproc(load_audio(path), SR, 'highpass=f=110,equalizer=f=2300:t=q:w=1.1:g=-4')     # leave room for the consonants
    n = int((total + 0.3) * SR)
    xf = int(1.2 * SR)
    out = m.copy()
    while len(out) < n:                      # loop with a crossfade, so the seam is not heard
        k = np.linspace(0, 1, xf, dtype=np.float32)
        out = np.concatenate([out[:-xf], out[-xf:] * (1 - k) + m[:xf] * k, m[xf:]])
    out = out[:n]
    hop = SR // 50
    v = np.array([np.sqrt(np.mean(voice[i:i + hop] ** 2)) for i in range(0, n, hop)])
    talk = (v > max(1e-4, v.max() * 0.06)).astype(np.float32)
    sm, cur = np.zeros_like(talk), 0.0
    for i, x in enumerate(talk):             # down fast (60 ms), back up slowly (0.5 s)
        cur += (x - cur) * (0.33 if x > cur else 0.04)
        sm[i] = cur
    duck = np.interp(np.arange(n), np.arange(len(sm)) * hop, 1 - 0.44 * sm)
    act = voice[np.abs(voice) > np.abs(voice).max() * 0.05]
    vr = float(np.sqrt((act ** 2).mean())) if len(act) else 0.1
    base = vr * 10 ** (-16 / 20) / (float(np.sqrt((out ** 2).mean())) + 1e-9)
    out = out * duck * base * gain
    fi, fo = int(0.35 * SR), int(0.9 * SR)
    out[:fi] *= np.linspace(0, 1, fi); out[-fo:] *= np.linspace(1, 0, fo)
    return out.astype(np.float32)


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
        if meta.get('strip'):                    # all poses side by side in one file
            if ('strip', who) not in self.cache:
                self.cache[('strip', who)] = Image.open(os.path.join(d, meta['strip'])).convert('RGBA')
            im = self.cache[('strip', who)].crop(tuple(meta['poses'][pose - 1]['in_strip']))
        else:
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


SLIDE = (130, 330, 950, 672)   # where slide text may go on a stage set (frame pixels): inside the screen, above the heads


def draw_slide(frame, sl):
    """slide text on the stage screen: {"title": small top line, "big": the main word or number, "sub": small bottom line}.
    Every line is shrunk until it fits the screen, so nothing spills over its edge."""
    d = ImageDraw.Draw(frame)
    x0, y0, x1, y1 = SLIDE
    cx, wmax = (x0 + x1) / 2, x1 - x0 - 40
    t, b, u = sl.get('title'), sl.get('big'), sl.get('sub')
    if b:   # title on top, the big word in the middle, the sub line at the bottom: fixed bands that cannot touch
        mid = (y0 + y1) / 2 + (36 if t else 0) - (30 if u else 0)
        rows = [(t, 52, y0 + 48, '#FFD63C'), (b, 170 if (t and u) else 200, mid, '#FFFFFF'), (u, 48, y1 - 40, '#EBE1FF')]
    else:   # two-line slide: both lines sit around the middle
        rows = [(t, 80, (y0 + y1) / 2 - 62, '#FFFFFF'), (u, 58, (y0 + y1) / 2 + 62, '#FFD63C')]
    for text, size, y, col in rows:
        if not text:
            continue
        f = font('FiraSans-Black.ttf', size)
        while d.textlength(text.replace('*', ''), font=f) > wmax and size > 30:
            size -= 4
            f = font('FiraSans-Black.ttf', size)
        rich(d, (cx, y), text, f, col, PINK)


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


def chunks(words, maxchars=16):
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
    SFX = json.load(open(os.path.join(HERE, 'sfx_map.json')))
    pack = None if S.get('pack') is False else V.find_pack()
    pack_dir = os.path.dirname(pack) if pack else None

    def sfxp(k):
        """Kevin's own sound when his pack is in this session, else the CC0 sound with the same job."""
        pk = SFX.get('_pack', {}).get(k)
        if pack_dir and pk and os.path.exists(os.path.join(pack_dir, pk)):
            return os.path.join(pack_dir, pk)
        k = k if k in SFX else SFX.get('_fallback', {}).get(k, k)
        return os.path.join(a.sfx, SFX[k])
    if S.get('pack') is False:
        os.environ['TINY_OFFICE_NO_PACK'] = '1'
    censor = V.Censor(a.sfx)
    print(f"sounds: {'Kevin pack + CC0' if pack_dir else 'CC0 only'}; censor: {censor.source}", file=sys.stderr)
    voices = os.path.join(a.art, 'voices')
    heard = []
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
        b['whip'] = i > 0 and (bool(b.get('card')) or (bool(b.get('set')) and b['set'] != (beats[-1]['set_'] if beats else None)))
        if b.get('endcard'):
            # every video ends the same way: the Boss says the slogan, the button says where to buy
            b['audio'], b['words'] = np.zeros(1, np.float32), []
            b['dur'] = b.get('hold', 2.4)
            if S.get('slogan', True):
                au, _, rep = V.speak('boss', SLOGAN_SAY if S.get('slogan', True) is True else S['slogan'], os.path.join(voices, 'boss.ogg'), censor)
                heard.append(dict(beat=i, who='boss', say='(slogan)', **rep))
                b['audio'], b['lead'] = au, 0.25
                b['dur'] = max(b['dur'], len(au) / SR + 0.9)
        else:
            au, words, rep = V.speak(b['who'], b['say'], os.path.join(voices, b['who'] + '.ogg'), censor)
            b['audio'], b['words'] = au, words
            heard.append(dict(beat=i, who=b['who'], say=b['say'], **rep))
            if rep['understood'] < 0.8:
                print(f"!! beat {i}: only {rep['understood']:.0%} of the line was understood (heard: {rep['heard']}). Reword it.", file=sys.stderr)
            # a whoosh, scratch or gasp at the top of a line would eat its first word: speech waits for it
            early = any(isinstance(off, (int, float)) and off <= 0.12 and key in MASKING for off, key in b.get('fx', []))
            b['lead'] = b.get('lead', 0.15 if (early and i > 0) else 0.05)
            # "end", "end+0.2", "end-0.3": the hall reacts after the line, never on top of it
            b['fx'] = [((b['lead'] + len(au) / SR + float(off.strip()[3:] or 0)) if isinstance(off, str) else off, key) for off, key in b.get('fx', [])]
            b['dur'] = max(len(au) / SR + (b['lead'] - 0.05) + b.get('pad', S.get('pace', 0.3)), 0.8)
        # the speaker's pose for this beat, kept on the stage for the next beats
        cast = [list(c) for c in cur_cast]
        for c in cast:
            if c[0] == b.get('who') and b.get('pose'):
                c[1] = b['pose']
        b['cast_'] = cast
        prev = beats[-1] if beats else None
        b['prev_cast_'] = prev['cast_'] if (prev and not prev.get('endcard') and not b.get('endcard') and prev['set_'] == b['set_']) else None
        if b['prev_cast_'] is not None and {c[0] for c in b['prev_cast_']} != {c[0] for c in cast}:
            b['walk'] = True        # somebody enters or leaves mid-scene: they slide, with a soft whoosh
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
    vox = np.zeros_like(mix)

    def put(arr, at, gain=1.0, track=None):
        track = mix if track is None else track
        i = int(at * SR)
        arr = arr[: max(0, len(track) - i)]
        track[i:i + len(arr)] += arr * gain

    for b in beats:
        put(b['audio'], b['t0'] + b.get('lead', 0.05), track=vox)
        for off, key in b.get('fx', []):
            g = SFX.get('_gain', {}).get(key, 0.35)
            put(load_audio(sfxp(key)), b['t0'] + off, g)
        if b.get('walk') and not any(off <= 0.2 and key == 'whoosh' for off, key in b.get('fx', [])):
            put(load_audio(sfxp('whoosh')), b['t0'], 0.16)
        if b.get('badge') or b.get('card'):
            put(load_audio(sfxp('pop')), b['t0'] + 0.1, 0.3)
    mix += vox
    mus = S.get('music', 'corporate')
    if mus:
        beds = json.load(open(os.path.join(a.art, 'music', 'music.json')))
        if mus not in beds:
            sys.exit(f'music "{mus}" is not in assets/music/music.json: {sorted(beds)} or false')
        bed = music_bed(os.path.join(a.art, 'music', beds[mus]['file']), total, vox, float(S.get('music_gain', 1.0)))
        mix[:len(bed)] += bed[:len(mix)]
        print(f"music: {mus} ({beds[mus]['title']}, {beds[mus]['license']})", file=sys.stderr)
    tmp = tempfile.mkdtemp()
    raw = os.path.join(tmp, 'mix.f32'); mix.tofile(raw)
    wav = os.path.join(tmp, 'mix.wav')
    def lufs(args):
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *args, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
        m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
        return float(m[-1]) if m else -14.0
    # two passes: bring the mix to the target, limit the peaks (AAC adds about 1.5 dB on top, so the ceiling is -3 dBFS), measure, correct once
    lim = f'aresample=192000,alimiter=limit=0.70:attack=1:release=80:level=0,aresample={SR}'
    src = ['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw]
    g1 = max(-12.0, min(12.0, -14.0 - lufs(src)))
    tmpw = os.path.join(tmp, 'pass1.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-af', f'volume={g1:.2f}dB,{lim}', '-ar', str(SR), '-ac', '1', tmpw], check=True)
    g2 = max(-3.0, min(3.0, -14.0 - lufs(['-i', tmpw])))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-af', f'volume={g1 + g2:.2f}dB,{lim}', '-ar', str(SR), '-ac', '2', wav], check=True)
    print(f'loudness: {lufs(["-i", wav]):.1f} LUFS', file=sys.stderr)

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
    # layout: the bottom 20% of the frame (y > 1536) and the right edge carry the platforms' own buttons and captions,
    # so the cast, the name tag and the subtitles all sit above that line
    FLOOR, HT = 1250, 560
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
            el = S.get('end_lines') or ['TinyOfficeLab', 'AI agents run this shop', '12 AI agents for your Claude',
                                        '*$19* · needs a paid Claude plan', 'Shop: see profile']
            spec = [(f_end, '#FFFFFF', 250), (f_end2, '#FFD6E7', 370), (f_end2, '#FFFFFF', 460),
                    (f_end, '#FFFFFF', 590), (f_end2, '#FFD6E7', 700)]
            slog = S.get('slogan', True)
            if slog:      # the button replaces the small "see profile" line
                el = [x for x in el if not re.search(r'profile|bio', x, re.I)][:4]
            for j, (txt, (fnt, col, y)) in enumerate(zip(el, spec)):
                kk = back((lt - 0.08 * j) / 0.35)
                if kk <= 0:
                    continue
                size = fnt.size   # a long line is shrunk until it fits: text never runs off the frame
                while d.textlength(txt.replace('*', ''), font=fnt) > 960 and size > 34:
                    size -= 4
                    fnt = fnt.font_variant(size=size)
                rich(d, (W / 2, y + (1 - min(1, kk)) * 60), txt, fnt, col, PINK, stroke=8, sfill='#1E1A24')
            if slog:
                ys = 250 + 120 * len(el) + (40 if len(el) > 3 else 0)
                ks = back((lt - 0.35) / 0.35)
                if ks > 0:
                    rich(d, (W / 2, ys + (1 - min(1, ks)) * 60), SLOGAN_TEXT, f_end2.font_variant(size=72), '#FFD63C', PINK, stroke=8, sfill='#1E1A24')
                kb = back((lt - 0.55) / 0.3)
                if kb > 0:    # a big pink button that keeps pulsing: nobody misses where to buy
                    pulse = 1 + 0.045 * math.sin(max(0, lt - 0.85) * 9)
                    bw, bh = int(760 * min(1, kb) * pulse), int(150 * min(1, kb) * pulse)
                    cy = ys + 170
                    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                    ld.rounded_rectangle((W / 2 - bw / 2 + 8, cy - bh / 2 + 12, W / 2 + bw / 2 + 8, cy + bh / 2 + 12), bh // 2, fill=(30, 26, 36, 190))
                    ld.rounded_rectangle((W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2), bh // 2, fill=PINK, outline='#FFFFFF', width=8)
                    ld.text((W / 2, cy), BUTTON_TEXT, font=f_end.font_variant(size=max(8, int(96 * min(1, kb) * pulse))), fill='#FFFFFF', anchor='mm')
                    frame.alpha_composite(lay)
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
            if 'stage' in b['set_']:   # the stage has a screen with slides: no drift, so the slide stays inside it
                dx, dy = (bg.width - W) // 2, (bg.height - H) // 2
            frame = bg.crop((dx, dy, dx + W, dy + H)).convert('RGBA')
            if b.get('slide'):
                draw_slide(frame, b['slide'])
            cast = b['cast_']
            n = len(cast)
            XS = {1: [540], 2: [300, 790], 3: [200, 540, 880]}
            ZF = {1: 1.0, 2: 0.97, 3: 0.8}                    # how big people are drawn when 1, 2 or 3 share the stage
            xs = XS.get(n, [540])
            env = b['env']
            ei = min(len(env) - 1, max(0, int((lt - b.get('lead', 0.05)) * FPS)))
            amp = env[ei] if b.get('who') else 0
            # Nobody pops in or out. Whoever was on stage in the previous beat of this scene keeps the place or glides to
            # the new one; a newcomer walks in from the nearest edge; whoever is gone walks out toward the nearest edge.
            TR = 0.36
            prev = b.get('prev_cast_')
            pxs = dict(zip([c[0] for c in prev], XS.get(len(prev), [540]))) if prev else {}
            moving = prev is not None and lt < TR
            zf = ZF.get(n, 0.8)
            if moving:
                zf = ZF.get(len(prev), 0.8) + (zf - ZF.get(len(prev), 0.8)) * ease(lt / TR)
            draw = []                                         # who, pose, x of the centre, speaking, flipped, phase
            if moving:
                here = {c[0] for c in cast}
                for who0, pose0 in prev:
                    if who0 not in here:
                        x0 = pxs[who0]
                        edge = -340 if x0 < W / 2 else W + 340
                        draw.append((who0, 1 if pose0 in (2, 3) else pose0, x0 + (edge - x0) * (lt / TR) ** 2, False, edge < 0, 5))
            for j in sorted(range(n), key=lambda j: cast[j][0] == b.get('who')):
                who, pose = cast[j]
                xc = xs[j]
                if moving:
                    k = ease(lt / TR)
                    if who in pxs:
                        xc = pxs[who] + (xs[j] - pxs[who]) * k
                    else:
                        edge = -340 if xs[j] < W / 2 else W + 340
                        xc = edge + (xs[j] - edge) * k
                draw.append((who, pose, xc, who == b.get('who'), xs[j] > W / 2 and n > 1, j))
            for who, pose, xc, speaking, flip, j in draw:
                p = pose
                if speaking and pose in (2, 3):
                    p = 3 if amp > 0.35 else 2
                target = HT if who != 'human' else HT * 1.02
                im = sp.get(who, p, int(target), flip)
                breathe = 1 + 0.014 * math.sin(t * 3.6 + j * 1.7)
                pop = 1.0
                if speaking and lt < 0.22 and b.get('pose'):
                    pop = 1 + 0.12 * (1 - ease(lt / 0.22))
                sx, sy = pop * (2 - breathe) * zf, pop * breathe * zf
                if speaking:
                    sy *= 1 + 0.03 * amp
                iw, ih = int(im.width * sx), int(im.height * sy)
                spr = im.resize((iw, ih), Image.BILINEAR) if (iw, ih) != im.size else im
                x = int(xc) - iw // 2
                y = FLOOR - ih - (int(10 * amp) if speaking else 0)
                if pose == 8 and b['newscene'] and prev is None and lt < 0.4:     # entrance slide at the start of a scene
                    x += int((1 - ease(lt / 0.4)) * (-700 if not flip else 700))
                if x + iw <= 0 or x >= W:
                    continue
                if 0 <= x and x + iw <= W:                   # soft contact shadow: the feet touch the floor
                    sh = Image.new('RGBA', (iw, 40), (0, 0, 0, 0))
                    ImageDraw.Draw(sh).ellipse((iw * 0.12, 6, iw * 0.88, 34), fill=(0, 0, 0, 70))
                    frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (x, FLOOR - 22))
                    frame.alpha_composite(spr, (x, y))
                else:
                    frame.paste(spr, (x, y), spr)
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
                fb = f_badge
                while d.textlength(b['badge'], font=fb) > 900 and fb.size > 30:
                    fb = fb.font_variant(size=fb.size - 4)
                tw = d.textlength(b['badge'], font=fb)
                y = 560 + (1 - min(1, k)) * -200
                d.rounded_rectangle((W / 2 - tw / 2 - 40, y - 58, W / 2 + tw / 2 + 40, y + 58), 58, fill=PINK)
                d.text((W / 2, y), b['badge'], font=fb, fill='white', anchor='mm')
            # captions
            if b.get('who'):
                col = CHAR[b['who']][0]
                name = CHAR[b['who']][1]
                nw = d.textlength(name, font=f_name)
                d.rounded_rectangle((W / 2 - nw / 2 - 24, 1305, W / 2 + nw / 2 + 24, 1365), 30, fill=col)
                d.text((W / 2, 1335), name, font=f_name, fill='#1E1A24', anchor='mm')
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
                        d.text((x, 1445), w, font=f_cap, fill=fill, anchor='lm', stroke_width=9, stroke_fill='#1E1A24')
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
            if t >= HU:  # after the hook: the series header. There is no sales counter and there will not be one
                hdr = S.get('header') or f"TinyOfficeLab · EP. {S.get('episode', 1)} · made by AI agents"
                d.text((W / 2, 200), hdr, font=f_lab, fill=(255, 255, 255, 220), anchor='mm', stroke_width=3,
                       stroke_fill=(0, 0, 0, 170))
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
            if b.get('whip') and lt < 0.16:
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
    json.dump(dict(censor_source=censor.source, pack=bool(pack_dir), music=S.get('music', 'corporate'), lines=heard),
              open(os.path.splitext(a.out)[0] + '_voices.json', 'w'), indent=1, ensure_ascii=False)
    weak = [h for h in heard if h['understood'] < 0.8]
    print(f"voices: {len(heard) - len(weak)}/{len(heard)} lines understood by the second listen" + (f"; reword beats {[h['beat'] for h in weak]}" if weak else ''), file=sys.stderr)
    print('done', a.out, f'{total:.1f}s', file=sys.stderr)


if __name__ == '__main__':
    main()
