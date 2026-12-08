#!/usr/bin/env python3
"""Voices for TinyOfficeLab episodes.

Engine: Chatterbox-Turbo (Resemble AI, MIT) on CPU through onnxruntime. It acts the line like a voice actor:
breaths, emphasis, and tags such as [chuckle], [sigh], [sarcastic].
Timbre: a 10 second clip of a real person who donated the voice as CC0 (assets/voices, Unmute Voice Donation Project).
Nothing is pitch-shifted, sped up or slowed down.

Swearing, Kevin's way: the word is really spoken, its first letter stays audible, the rest is muted and covered by a
censor sound at its natural speed (dolphin, kitten). The sound is chosen by length, never stretched.

  python3 voice.py fetch          download the model files (pinned revision, checked by SHA-256)
  python3 voice.py say boss "Today, we change everything. {Fuck}, again." out.wav
"""
import difflib, glob, hashlib, json, os, re, subprocess, sys, tempfile, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR, MSR = 48000, 24000
REPO, REV = 'ResembleAI/chatterbox-turbo-ONNX', 'd21799bd0354adb85e348b8a0442a8405110a2cf'
FILES = {  # the only files fetched from the web: pinned revision, refused if the SHA-256 differs
    'tokenizer.json': '3f04e34bea22f9144d1a19151154095bc9ce0430bf421304f5797e716288a906',
    'onnx/embed_tokens_q4.onnx': 'fd6ba1d22902e8f539d3dd6d7c1c44b98ebb4c84ebbb5e47fcb826ddcf667561',
    'onnx/embed_tokens_q4.onnx_data': 'f54a51e234b509b64c3a03bb79e1149fba7e2eba6c2d9c222f18883379e1f5d8',
    'onnx/language_model_q4.onnx': 'b39d03d3f8b943b9e60c6fce3fb41191dbc1df4589f913291db1e214eef669b1',
    'onnx/language_model_q4.onnx_data': '2c029dc0acf48752473d8c74c72b5ceaaad76b9886fe106eaf2022142d5b5d5e',
    'onnx/speech_encoder_q4.onnx': '37956c20b67bed85a0da4bc83509d67b5969a1b257d1c546516a5236a17ad71e',
    'onnx/speech_encoder_q4.onnx_data': '58956db217c6443e49c91bdd54d7cf76b4a243f225c748b7bf746459fc27bc7d',
    'onnx/conditional_decoder.onnx': '8c43f3a1d0ddb1a86e226a244d7cda5396c67f5c6412789c23900c646e3ffc50',
    'onnx/conditional_decoder.onnx_data': '05f162a519f3e9abaf0b7337ae037f4af8b2b30c4455d39b2c61ed3a9b2b5476',
}
CACHE = os.path.expanduser('~/.cache/tiny-office-voice/turbo')
START, STOP, SILENCE, KV_HEADS, HEAD_DIM = 6561, 6562, 4299, 16, 64
# acting tags the model knows; anything else in [brackets] would be read aloud
TAGS = ['angry', 'fear', 'surprised', 'whispering', 'advertisement', 'dramatic', 'narration', 'crying', 'happy', 'sarcastic',
        'clear throat', 'sigh', 'shush', 'cough', 'groan', 'sniff', 'gasp', 'chuckle', 'laugh']
MUST = {'claude': {'claude', 'clawed', 'claud', 'claudes'}, 'tinyofficelab': {'tinyofficelab', 'tinyoffice', 'officelab'}}
MIN_BLEEP = 0.6      # a censor sound is never rushed: at least this long, the speech waits for it
SWEAR = re.compile(r'\{([^}|]+)(?:\|([^}]*))?\}')
TAG = re.compile(r'\[([a-z ]+)\]')


# ------------------------------------------------------------------ files
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def fetch():
    """Download what is missing, then check every file. A file that does not match its pinned SHA-256 stops the run."""
    os.makedirs(CACHE, exist_ok=True)
    stamp = os.path.join(CACHE, '.verified-' + REV[:12])
    if os.path.exists(stamp) and all(os.path.exists(os.path.join(CACHE, f)) for f in FILES):
        return CACHE
    for f in FILES:
        p = os.path.join(CACHE, f)
        if not os.path.exists(p):
            from huggingface_hub import hf_hub_download
            hf_hub_download(REPO, f, revision=REV, local_dir=CACHE)
    for f, h in FILES.items():
        if sha(os.path.join(CACHE, f)) != h:
            sys.exit(f'{f}: SHA-256 mismatch. Delete {CACHE} and run "python3 voice.py fetch" again. Do not use the file.')
    open(stamp, 'w').write('ok')
    return CACHE


def load_audio(path, sr=SR):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def ffproc(a, sr_in, filt, sr_out=SR):
    with tempfile.TemporaryDirectory() as d:
        i = os.path.join(d, 'i.f32'); np.asarray(a, np.float32).tofile(i)
        out = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'f32le', '-ar', str(sr_in), '-ac', '1', '-i', i, '-af', filt,
                              '-ar', str(sr_out), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.float32).copy()


def trim(a, sr=SR, thr=0.004, pad=0.05):
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - int(pad * sr)): idx[-1] + int(0.06 * sr)]


# ------------------------------------------------------------------ the model
def punc_norm(text):
    text = re.sub(r'\s+', ' ', text.strip())
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    for a, b in (('...', ', '), ('…', ', '), (':', ','), (' - ', ', '), (';', ', '), ('—', '-'), ('–', '-'), (' ,', ','),
                 ('“', '"'), ('”', '"'), ('‘', "'"), ('’', "'")):
        text = text.replace(a, b)
    if not text.rstrip().endswith(('.', '!', '?', '-', ',')):
        text += '.'
    return text


class Turbo:
    def __init__(self, root=None, threads=None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        root = root or fetch()
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads or max(1, os.cpu_count() or 2)
        so.inter_op_num_threads = 1
        so.log_severity_level = 3
        self._S = lambda n: ort.InferenceSession(os.path.join(root, 'onnx', n + '.onnx'), so, providers=['CPUExecutionProvider'])
        self.emb, self.lm, self.dec = self._S('embed_tokens_q4'), self._S('language_model_q4'), self._S('conditional_decoder')
        self.enc = None
        self.tok = Tokenizer.from_file(os.path.join(root, 'tokenizer.json'))
        self.kv = [(i.name, np.float16 if i.type == 'tensor(float16)' else np.float32) for i in self.lm.get_inputs() if 'past_key_values' in i.name]
        self.voices = {}

    def voice(self, clip):
        """reference clip -> conditioning (kept for the whole run)"""
        if clip not in self.voices:
            if self.enc is None:
                self.enc = self._S('speech_encoder_q4')
            self.voices[clip] = self.enc.run(None, {'audio_values': load_audio(clip, MSR)[None, :]})
        return self.voices[clip]

    def say(self, text, clip, seed=0, temperature=0.8, top_p=0.95, top_k=1000, rep=1.2, max_new=1000):
        cond_emb, prompt_token, spk_emb, spk_feat = self.voice(clip)
        rng = np.random.default_rng(seed)
        ids = np.array([self.tok.encode(punc_norm(text)).ids], np.int64)
        gen = [START]
        past = {n: np.zeros([1, KV_HEADS, 0, HEAD_DIM], dt) for n, dt in self.kv}
        x = np.concatenate([cond_emb, self.emb.run(None, {'input_ids': ids})[0]], axis=1)
        mask = np.ones((1, x.shape[1]), np.int64)
        pos = np.arange(x.shape[1], dtype=np.int64)[None, :]
        for _ in range(max_new):
            logits, *present = self.lm.run(None, dict(inputs_embeds=x, attention_mask=mask, position_ids=pos, **past))
            lg = logits[0, -1, :].astype(np.float64)
            g = np.array(gen)
            sc = lg[g]
            lg[g] = np.where(sc < 0, sc * rep, sc / rep)
            lg = lg / temperature
            if top_k and top_k < len(lg):
                lg[lg < np.partition(lg, -top_k)[-top_k]] = -np.inf
            p = np.exp(lg - lg.max()); p /= p.sum()
            order = np.argsort(-p); cum = np.cumsum(p[order])
            p[order[cum - p[order] > top_p]] = 0; p /= p.sum()
            nxt = int(rng.choice(len(p), p=p))
            gen.append(nxt)
            if nxt == STOP:
                break
            x = self.emb.run(None, {'input_ids': np.array([[nxt]], np.int64)})[0]
            mask = np.concatenate([mask, np.ones((1, 1), np.int64)], axis=1)
            pos = pos[:, -1:] + 1
            past = {n: present[j] for j, (n, _) in enumerate(self.kv)}
        sp = np.array([gen[1:-1] if gen[-1] == STOP else gen[1:]], np.int64)
        sp = np.concatenate([prompt_token, sp, np.full((1, 3), SILENCE, np.int64)], axis=1)
        wav = self.dec.run(None, dict(speech_tokens=sp, speaker_embeddings=spk_emb, speaker_features=spk_feat))[0].squeeze()
        return wav.astype(np.float32)


_T = _W = None


def turbo():
    global _T
    if _T is None:
        _T = Turbo()
    return _T


def whisper():
    global _W
    if _W is None:
        from faster_whisper import WhisperModel
        _W = WhisperModel('small', compute_type='int8', cpu_threads=max(1, os.cpu_count() or 2))
    return _W


# ------------------------------------------------------------------ words and their times
NUM = {'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
       'eleven': '11', 'twelve': '12', 'thirteen': '13', 'fourteen': '14', 'fifteen': '15', 'sixteen': '16', 'seventeen': '17', 'eighteen': '18',
       'nineteen': '19', 'twenty': '20', 'thirty': '30', 'forty': '40', 'fifty': '50', 'hundred': '100'}


def norm(w):
    w = re.sub(r'[^a-z0-9]', '', w.lower())
    return NUM.get(w, w)


def parse(text):
    """-> what the model says, tokens [{cap, norm, swear, fam}] in spoken order. Acting tags are not words."""
    bad = [t for t in TAG.findall(text) if t not in TAGS]
    if bad:
        raise ValueError(f'unknown acting tag {bad}: allowed {TAGS}')
    tts = SWEAR.sub(lambda m: m.group(1), text)
    toks = []
    for raw in TAG.sub(' ', text).split():
        m = SWEAR.search(raw)
        cap = SWEAR.sub(lambda mm: mm.group(1)[0] + '*' * (len(mm.group(1)) - 1), raw)
        n = norm(m.group(1) if m else raw)
        if not n and toks:                       # a lone dash or mark: it belongs to the word before it
            toks[-1]['cap'] += ' ' + cap
            continue
        toks.append(dict(cap=cap, norm=n, swear=bool(m), fam=(m.group(2) or None) if m else None))
    return tts, toks


def align(a16, toks):
    """Where each word of the script sits in the audio, by a second pair of ears (Whisper). -> times, share understood, what was heard"""
    segs, _ = whisper().transcribe(a16, language='en', beam_size=3, word_timestamps=True, condition_on_previous_text=False)
    hyp = [(norm(w.word), float(w.start), float(w.end)) for s in segs for w in (s.words or [])]
    hyp = [h for h in hyp if h[0]]
    ref = [t['norm'] for t in toks]
    sm = difflib.SequenceMatcher(a=ref, b=[h[0] for h in hyp], autojunk=False)
    times, good = [None] * len(ref), 0.0
    extra = dict(lead=0, tail=0, mid=0)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'insert':
            extra['lead' if i1 == 0 else 'tail' if i1 == len(ref) else 'mid'] += j2 - j1
        if tag == 'equal':
            for k in range(i2 - i1):
                times[i1 + k] = (hyp[j1 + k][1], hyp[j1 + k][2])
            good += i2 - i1
        elif tag == 'replace':
            t0, t1 = hyp[j1][1], hyp[j2 - 1][2]
            wts = [max(1, len(r)) for r in ref[i1:i2]]
            acc = t0
            for k in range(i2 - i1):
                d = (t1 - t0) * wts[k] / sum(wts)
                times[i1 + k] = (acc, acc + d); acc += d
            # "paid" heard as "pade" still counts; a different word does not
            good += sum(0.7 for k in range(min(i2 - i1, j2 - j1)) if difflib.SequenceMatcher(a=ref[i1 + k], b=hyp[j1 + k][0]).ratio() >= 0.6)
    dur, i = len(a16) / 16000, 0
    while i < len(times):                         # words nobody heard: squeezed between their neighbours
        if times[i] is None:
            j = i
            while j < len(times) and times[j] is None:
                j += 1
            left = times[i - 1][1] if i else 0.0
            right = times[j][0] if j < len(times) else dur
            for k in range(j - i):
                times[i + k] = (left + max(0.0, right - left) * k / (j - i), left + max(0.0, right - left) * (k + 1) / (j - i))
            i = j
        else:
            i += 1
    return times, good / max(1, len(ref)), ' '.join(h[0] for h in hyp), extra, {h[0] for h in hyp}


# ------------------------------------------------------------------ censor sounds
def find_pack():
    """Kevin's own sound pack lives in his account skill tiktok-sfx. It is used when this session has it and never copied into the repo."""
    if os.environ.get('TINY_OFFICE_NO_PACK'):
        return None
    hits = glob.glob(os.path.expanduser('~/.claude/skills/**/tiktok-sfx/pack/pack.json'), recursive=True) \
        + glob.glob('/mnt/skills/**/tiktok-sfx/pack/pack.json', recursive=True)
    return hits[0] if hits else None


def censor_library(sfx_dir):
    """-> {'dolphin': [(file, seconds)], 'kitten': [...], 'beep': [...]}, source. Only whole sounds at natural speed."""
    lib, src = {'dolphin': [], 'kitten': [], 'beep': []}, 'cc0'
    pj = find_pack()
    if pj:
        root = os.path.dirname(pj)
        for s in json.load(open(pj))['sounds']:
            f = s['file']
            if f.startswith('censor/delfin_'):
                lib['dolphin'].append((os.path.join(root, f), float(s['dur'])))
            elif f.startswith('censor/myau_') and 'short' not in f:      # the short meows are sped up: not used
                lib['kitten'].append((os.path.join(root, f), float(s['dur'])))
        if lib['dolphin'] and lib['kitten']:
            src = 'pack'
    cj = os.path.join(sfx_dir, 'censor', 'censor.json')
    if os.path.exists(cj):
        own = json.load(open(cj))
        for fam in ('dolphin', 'kitten', 'beep'):
            if src == 'cc0' or fam == 'beep' or not lib[fam]:
                lib[fam] = [(os.path.join(sfx_dir, 'censor', f), float(d)) for f, d in own.get(fam, {}).items()]
    for fam in lib:
        lib[fam].sort(key=lambda t: t[1])
    return lib, src


def band_db(x, lo, hi, n=512, hop=80):
    w = np.hanning(n)
    fr = np.array([x[i:i + n] * w for i in range(0, max(1, len(x) - n), hop)])
    if not len(fr):
        return np.array([-120.0])
    S = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / 16000)
    return 10 * np.log10(S[:, (f >= lo) & (f < hi)].sum(1) + 1e-12)


def first_letter_end(x16, s, e):
    """The first letter = the first consonant plus about 50 ms of the vowel after it (a bare consonant is only a click)."""
    seg = x16[int(s * 16000):int(e * 16000)]
    voiced = band_db(seg, 150, 1000)
    on = np.where(voiced > voiced.max() - 10)[0]
    if not len(on):
        return s + 0.09
    t_vowel = on[0] * 80 / 16000 + 256 / 16000
    if t_vowel < 0.03:
        return s + 0.09
    return s + min(max(t_vowel + 0.05, 0.06), 0.22)


class Censor:
    def __init__(self, sfx_dir):
        self.lib, self.source = censor_library(sfx_dir)
        self.n, self.cache, self.used = 0, {}, set()

    def pick(self, need, fam=None):
        if fam not in self.lib or not self.lib.get(fam):
            fams = [f for f in ('dolphin', 'kitten') if self.lib[f]] or ['beep']
            fam = fams[self.n % len(fams)]          # dolphin, kitten, dolphin: never the same sound twice in a row
        self.n += 1
        files = self.lib[fam]
        fits = [(f, d) for f, d in files if d >= need - 0.02] or [files[-1]]
        f, d = next(((f, d) for f, d in fits if f not in self.used and d <= need + 0.6), fits[0])   # a fresh sound each time
        self.used.add(f)
        if f not in self.cache:
            self.cache[f] = load_audio(f)
        return self.cache[f], f

    def apply(self, a, times, toks):
        """a: 48 kHz voice. Mutes each swear after its first letter, lays the censor sound there, moves the rest of the line later."""
        a = a.copy()
        times = list(times)
        act = a[np.abs(a) > np.abs(a).max() * 0.05]
        speech_rms = float(np.sqrt((act ** 2).mean())) if len(act) else 0.1
        used = []
        for i, t in enumerate(toks):
            if not t['swear']:
                continue
            s, e = times[i]
            nxt = times[i + 1][0] if i + 1 < len(times) else len(a) / SR
            e = min(max(e, s + 0.14), max(nxt, s + 0.14), len(a) / SR)
            if 0 < nxt - e < 0.07:
                e = nxt
            if i + 1 < len(times) and e > nxt:
                e = nxt                                                   # never mute into the next word
            x16 = a[::3]                                                  # 48 kHz -> 16 kHz is enough for finding the vowel
            keep = min(first_letter_end(x16, s, e), e - 0.05)
            snd, f = self.pick(max(e - keep, MIN_BLEEP), t['fam'])
            sa = snd[np.abs(snd) > np.abs(snd).max() * 0.05]
            snd = snd * (speech_rms / (float(np.sqrt((sa ** 2).mean())) + 1e-9)) * 1.05
            snd = np.clip(snd, -0.95, 0.95)
            i0, i1, fd = int(keep * SR), int(e * SR), int(0.012 * SR)
            head, tail = a[:i0].copy(), a[i1:].copy()
            head[-fd:] *= np.linspace(1, 0, fd)
            if len(tail) >= fd:
                tail[:fd] *= np.linspace(0, 1, fd)
            hole = max(len(snd) + int(0.05 * SR), i1 - i0)                # the speech waits until the sound has finished
            mid = np.zeros(hole, np.float32)
            mid[:len(snd)] += snd
            a = np.concatenate([head, mid, tail]).astype(np.float32)
            shift = (hole - (i1 - i0)) / SR
            times[i] = (s, keep + len(snd) / SR)
            for j in range(i + 1, len(times)):
                times[j] = (times[j][0] + shift, times[j][1] + shift)
            used.append((t['cap'], os.path.basename(f), round(len(snd) / SR, 2), f'first letter {round(keep - s, 2)} s, then the sound'))
        return a, times, used


# ------------------------------------------------------------------ one line
def speak(who, text, clip, censor, tries=5, log=None):
    """-> 48 kHz audio, words [(caption, t0, t1, bleeped)], report {understood, heard, censor}"""
    tts, toks = parse(text)
    nwords = len(toks)
    best = None
    # a take is kept on disk, so the draft render and the full render (and a re-render after a picture fix) use the same voice
    key = hashlib.sha1(f'v2|{REV}|{who}|{tts}|{os.path.getsize(clip)}'.encode()).hexdigest()[:20]
    tdir = os.path.join(os.path.dirname(CACHE), 'takes')
    tw, tj = os.path.join(tdir, key + '.f32'), os.path.join(tdir, key + '.json')
    if os.path.exists(tw) and os.path.exists(tj):
        j = json.load(open(tj))
        best = (j['score'], np.fromfile(tw, np.float32), [tuple(x) for x in j['times']], j['heard'])
    for k in range(0 if best else tries):
        seed = zlib.crc32(f'{who}|{tts}'.encode()) % 100000 + 7919 * k
        wav = turbo().say(tts, clip, seed=seed)
        a = ffproc(wav, MSR, 'highpass=f=70,acompressor=threshold=-21dB:ratio=2.2:attack=8:release=140')
        a = trim(a)
        a = a / (np.abs(a).max() + 1e-6) * 0.7
        times, score, heard, extra, hset = align(a[::3].copy(), toks)
        dur = len(a) / SR
        if dur > nwords / 1.3 + 3.5 or dur < nwords / 6.0:       # the model wandered off or swallowed the line
            score -= 0.5
        sounding = len(re.findall(r'\[(?:chuckle|laugh|sigh|cough|groan|gasp|sniff|clear throat|shush)\]', text))
        added = max(0, extra['lead'] + extra['tail'] + extra['mid'] - 2 * sounding)
        score -= 0.12 * added                                    # words nobody wrote: try another take
        for t in toks:                                           # the product name must come out right
            if t['norm'] in MUST and not (MUST[t['norm']] & hset):
                score -= 0.2
        if added and extra['tail'] and not re.search(r'\]\s*$', text) and times:   # cut an invented tail off the best take anyway
            cut = int(min(len(a), (times[-1][1] + 0.18) * SR)); fd = int(0.04 * SR)
            a = a[:cut].copy(); a[-fd:] *= np.linspace(1, 0, fd)
        if best is None or score > best[0]:
            best = (score, a, times, heard)
        if score >= 0.97:          # every word heard as written: keep this take
            break
    score, a, times, heard = best
    if not os.path.exists(tj):
        os.makedirs(tdir, exist_ok=True)
        a.astype(np.float32).tofile(tw)
        json.dump(dict(score=score, times=times, heard=heard, who=who, text=tts), open(tj, 'w'))
    a, times, used = censor.apply(a, times, toks)
    words = [(t['cap'], float(t0), float(t1), t['swear']) for t, (t0, t1) in zip(toks, times)]
    rep = dict(understood=round(score, 2), heard=heard, censor=used)
    if log:
        log(rep)
    return a, words, rep


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'fetch':
        print('voice model ready:', fetch())
    elif len(sys.argv) >= 5 and sys.argv[1] == 'say':
        import soundfile as sf
        art = os.path.join(HERE, '..', 'assets')
        c = Censor(os.path.join(art, 'sfx'))
        au, words, rep = speak(sys.argv[2], sys.argv[3], os.path.join(art, 'voices', sys.argv[2] + '.ogg'), c)
        sf.write(sys.argv[4], au, SR)
        print(json.dumps(dict(words=[(w, round(x, 2), round(y, 2), b) for w, x, y, b in words], censor_source=c.source, **rep), ensure_ascii=False))
    else:
        sys.exit(__doc__)
