#!/usr/bin/env python3
"""Natural voice-over for Tiny Office videos, made on this machine for free.

Engine: Kokoro-82M (Apache-2.0 weights, commercial use allowed) through kokoro-onnx (MIT).
No account, no API key, no per-use cost. Runs on CPU at about 0.6x real time.

Setup, once per shift (pinned versions):
    python3 -m pip install -q -r skills/tiny-office-studio/scripts/voice-requirements.txt
The model files (about 350 MB) download on first use into ~/.cache/tiny-office-voice and are
checked against the SHA-256 below before anything loads them. A mismatch or a failed
download raises VoiceUnavailable: the video is then made without a voice, never with a
file we haven't checked.

CLI test:  python3 voice.py "Day one. Five agents, zero dollars." out.wav
"""
import hashlib, os, re, sys, urllib.request

VOICE = 'af_heart'          # the brand narrator: Kokoro's best-rated voice (grade A)
SPEED = 1.05
SR = 24000
CACHE = os.path.expanduser('~/.cache/tiny-office-voice')
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
FILES = {
    'kokoro-v1.0.onnx': '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5',
    'voices-v1.0.bin': 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d',
}
ALLOWED_VOICES = {'af_heart', 'af_bella', 'am_michael', 'am_puck', 'bf_emma'}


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


def synth(lines, voice=VOICE, speed=SPEED):
    """Return one float32 numpy array (24 kHz mono) per line; an empty line gives an empty array."""
    global _K
    if voice not in ALLOWED_VOICES:
        voice = VOICE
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
