#!/usr/bin/env python3
"""Natural voice-over for TinyOfficeLab videos, made on this machine for free.

Engine 1 (the brand voice): Kyutai Pocket TTS, 100M parameters, runs on CPU. Code MIT, weights
CC BY 4.0. Voice "alba": casual dialogue recorded by voice actor Alba MacKenna, CC BY 4.0.
Alba is the ONLY human-sounding voice in a video: the narrator. Characters babble in speech bubbles
(babble.py). Other Pocket voices (javert, marius, caro_davy) were tried in December 2026 and rejected:
they sounded synthetic. Never add a voice from the ears/ or expresso/ sets: they are non-commercial.
Pocket TTS samples each take a little differently, so the narrator records 3 takes of every line and
keeps the most natural one (best_take: no long gaps, normal length, the most lively pitch).
It sounds like a person talking, not reading: in our test its pitch moved about 50% more
than Kokoro's and speech recognition got every word.
Engine 2 (fallback): Kokoro-82M (Apache-2.0) with the voice "af_heart".
No account, no API key, no per-use cost.

Setup, once per shift (pinned versions):
    python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-requirements.txt
    python3 -m pip install -q --break-system-packages -r skills/tiny-office-studio/scripts/voice-pocket-requirements.txt
Model files download on first use and are checked against the SHA-256 below before use.
A mismatch or a failed download moves to the next engine; if none works, VoiceUnavailable:
the video is then made without a voice, never with a file we haven't checked.
Credit line for public text when the "alba" voice was used: CREDIT below.

CLI test:  python3 voice.py "Day one. Five agents, zero dollars." out.wav
"""
import hashlib, os, re, sys, urllib.request

VOICE = 'alba'              # the brand narrator (Pocket TTS); falls back to Kokoro's af_heart
KOKORO_VOICE = 'af_heart'
CREDIT = 'voice: alba mackenna (cc by 4.0)'
POCKET_REPO = 'models--kyutai--pocket-tts-without-voice-cloning'
POCKET_PINS = {
    'languages/english/model.safetensors': '4c56cbd171c63e8a26ea61f5d48b8a0cd8f3c51f4652c0ab9a19bfcced8c931d',
    'languages/english/embeddings/alba.safetensors': '5850f417028fb2bf6de31e5e395e56ee7a21ac0e52ef31aebd4a6a2847d72e9c',
    'languages/english/tokenizer.json': 'f498428e1eafee50492f7be13dc9bfafcfc12e508cd0eb1b01c92ecd5d8c6687',
}
POCKET_VOICES = {}   # alba only (pinned above); no other Pocket voice is allowed
LAST_ENGINE = 'none' 
SPEED = 1.05
SR = 24000
CACHE = os.path.expanduser('~/.cache/tiny-office-voice')
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
FILES = {
    'kokoro-v1.0.onnx': '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5',
    'voices-v1.0.bin': 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d',
}
ALLOWED_VOICES = {'alba', 'af_heart'}
KOKORO_FOR = {}


class VoiceUnavailable(RuntimeError):
    pass


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def ensure_model():
    os.makedirs(CACHE, exist_ok=True)
    for name, want in FILES.items():
        path = os.path.join(CACHE, name)
        if not (os.path.exists(path) and _sha(path) == want):
            tmp = path + '.part'
            try:
                urllib.request.urlretrieve(BASE + name, tmp)
            except Exception as e:
                raise VoiceUnavailable(f'download of {name} failed: {type(e).__name__}')
            if _sha(tmp) != want:
                os.remove(tmp)
                raise VoiceUnavailable(f'{name} failed its SHA-256 check; not used')
            os.replace(tmp, path)
    return os.path.join(CACHE, 'kokoro-v1.0.onnx'), os.path.join(CACHE, 'voices-v1.0.bin')


NUM = r'\d[\d,]*(?:\.\d+)?'


def _clock(m):
    h, mm = m.group(1), m.group(2)
    if mm == '00':
        return h
    return f'{h} oh {mm[1]}' if mm[0] == '0' else f'{h} {mm}'


def speakable(text):
    """Write numbers, money and symbols the way a person says them, so the voice reads them right."""
    t = str(text)
    t = re.sub(r'https?://\S+|www\.\S+', '', t)                      # links never belong in speech
    t = re.sub(r'#(\w+)', r'\1', t)                                  # hashtags: just the word
    t = re.sub(r'(?i)\btiny\s*office\s*lab\b', 'Tiny Office Lab', t)  # the brand is written as one word, said as three
    t = re.sub(r'\$(' + NUM + r')\s*[kK]\b', lambda m: f'{m.group(1)} thousand dollars', t)
    t = re.sub(r'\$1(?![\d,.])', '1 dollar', t)
    t = re.sub(r'\$(' + NUM + ')', r'\1 dollars', t)
    t = re.sub(r'\b(\d{1,2}):(\d{2})\b', _clock, t)
    t = re.sub(r'(' + NUM + r')\s*%', r'\1 percent', t)
    t = t.replace('&', ' and ').replace(' vs ', ' versus ').replace(' vs. ', ' versus ').replace('w/', 'with ')
    t = re.sub(r'(?<=\d)x\b', ' times', t)
    t = re.sub(r'[^\w\s.,!?;:\'\"()-]', ' ', t)                      # emoji and stray symbols
    return re.sub(r'\s+', ' ', t).strip()


_K = None
_P = None


def _pocket_verified(voice='alba'):
    """The Hugging Face files pocket-tts downloaded must match our pins (safetensors and json: data, not code)."""
    import glob
    root = os.path.join(os.path.expanduser(os.environ.get('HF_HOME', '~/.cache/huggingface')), 'hub', POCKET_REPO, 'snapshots')
    pins = dict(POCKET_PINS)
    if voice in POCKET_VOICES:
        pins[f'languages/english/embeddings/{voice}.safetensors'] = POCKET_VOICES[voice]
    for rel, want in pins.items():
        found = [p for p in glob.glob(os.path.join(root, '*', rel)) if _sha(os.path.realpath(p)) == want]
        if not found:
            raise VoiceUnavailable(f'pocket file {rel} missing or failed its SHA-256 check')


_PV = {}


def _f0_spread(a, sr):
    """Pitch movement in semitones (standard deviation over voiced frames): flat reading scores low."""
    import numpy as np
    f0s = []
    for i in range(0, len(a) - 1024, 480):
        fr = a[i:i + 1024]
        if float(np.sqrt((fr ** 2).mean())) < 0.02:
            continue
        fr = fr - fr.mean(); ac = np.correlate(fr, fr, 'full')[1023:]
        lo, hi = sr // 400, sr // 70
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]:
            f0s.append(sr / k)
    if len(f0s) < 5:
        return 0.0
    st = 12 * np.log2(np.array(f0s) / np.median(f0s))
    return float(np.std(np.clip(st, -12, 12)))


def _longest_gap(a, sr):
    import numpy as np
    hop = sr // 100
    n = len(a) // hop
    if n < 3:
        return 0.0
    env = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1))
    quiet = env < float(env.max()) * 0.05
    idx = np.where(~quiet)[0]
    if not len(idx):
        return 9.9
    q = quiet[idx[0]:idx[-1] + 1]
    best = cur = 0
    for v in q:
        cur = cur + 1 if v else 0; best = max(best, cur)
    return best / 100.0


def best_take(takes, sr=None):
    """Pick the most natural of several takes: drop ones with a gap over 0.7 s or a length far from the
    others, then keep the liveliest pitch (capped, so a wobbly take doesn't win)."""
    import numpy as np
    sr = sr or SR
    takes = [t for t in takes if t is not None and len(t)]
    if len(takes) <= 1:
        return takes[0] if takes else None
    durs = np.array([len(t) / sr for t in takes]); med = float(np.median(durs))
    scored = []
    for t, d in zip(takes, durs):
        gap = _longest_gap(t, sr); dev = abs(d - med) / max(med, 0.1)
        score = min(_f0_spread(t, sr), 5.5) - (3.0 if gap > 0.7 else 0) - (2.0 if dev > 0.22 else 0) - 2.0 * max(0.0, gap - 0.45)
        scored.append((score, -dev, t))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return scored[0][2]


TAKES = 3


def _pocket(lines, voice='alba'):
    global _P
    try:
        import numpy as np
        from pocket_tts import TTSModel
    except Exception as e:
        raise VoiceUnavailable(f'pocket packages missing ({type(e).__name__})')
    if voice != 'alba' and voice not in POCKET_VOICES:
        raise VoiceUnavailable(f'{voice} is not a pinned pocket voice')
    if _P is None:
        _P = TTSModel.load_model()
    m = _P
    if voice not in _PV:
        st = m.get_state_for_audio_prompt(voice)
        _pocket_verified(voice)
        _PV[voice] = st
    st = _PV[voice]
    if m.sample_rate != SR:
        raise VoiceUnavailable(f'unexpected sample rate {m.sample_rate}')
    out = []
    for ln in lines:
        s = speakable(ln or '')
        if not s:
            out.append(np.zeros(0, dtype='float32')); continue
        takes = [m.generate_audio(st, s[:600]).numpy().astype('float32') for _ in range(max(1, TAKES))]
        out.append(best_take(takes, SR))
    return out


def synth(lines, voice=VOICE, speed=SPEED):
    """Return one float32 numpy array (24 kHz mono) per line; an empty line gives an empty array.
    Tries Pocket TTS ("alba") first, then Kokoro. LAST_ENGINE says which voice was used."""
    global _K, LAST_ENGINE
    LAST_ENGINE, note = 'none', ''
    if voice not in ALLOWED_VOICES:
        voice = VOICE
    if voice == 'alba' or voice in POCKET_VOICES:
        try:
            out = _pocket(lines, voice)
            LAST_ENGINE = voice
            return out
        except Exception as e:
            note = f'pocket failed: {str(e)[:80]}'
        voice = KOKORO_FOR.get(voice, KOKORO_VOICE)
    try:
        import numpy as np
        from kokoro_onnx import Kokoro
    except Exception as e:
        raise VoiceUnavailable(f'voice packages missing ({type(e).__name__}); install voice-requirements.txt')
    if _K is None:
        model, voices = ensure_model()
        _K = Kokoro(model, voices)
    out = []
    for ln in lines:
        s = speakable(ln or '')
        if not s:
            out.append(np.zeros(0, dtype='float32'))
            continue
        audio, sr = _K.create(s[:600], voice=voice, speed=speed, lang='en-us')
        if sr != SR:
            raise VoiceUnavailable(f'unexpected sample rate {sr}')
        out.append(np.asarray(audio, dtype='float32'))
    LAST_ENGINE = voice + (f' ({note})' if note else '')
    return out


def write_wav(path, samples, sr=SR):
    import numpy as np, wave
    x = np.clip(np.asarray(samples, dtype='float32'), -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    a = synth([sys.argv[1]])[0]
    write_wav(sys.argv[2], a)
    print({'ok': True, 'seconds': round(len(a) / SR, 2), 'spoken': speakable(sys.argv[1])})
