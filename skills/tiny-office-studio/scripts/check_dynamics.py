#!/usr/bin/env python3
"""Measure how dynamic a rendered video is, before it goes out.

Usage: python3 check_dynamics.py video.mp4
Prints JSON {"ok", "errors", "warnings", "stats"}; exit 1 on errors.

What it checks (rules and evidence: references/pacing.md):
- frame 0 is a picture, not an empty background (people decide in about a second);
- something visibly changes within the first 0.5 s;
- the picture never sits without a visible change for more than 2.0 s (warning above 1.2 s);
- cuts come at least every 3.0 s on average (warning above 2.2 s);
- something moves in at least 85% of frames;
- the sound starts at once, and the mix is about -14 LUFS (the platforms' loudness);
- the video runs 10 to 60 s (warning above 45 s: episodes run 20 to 35 s, a team pilot up to 45 s).
"""
import json, re, subprocess, sys
import numpy as np

FPS = 10                 # analysis rate
SW, SH = 108, 192        # analysis size


def probe(video):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', video],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)['format']['duration'])


def frames(video):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps={FPS},scale={SW}:{SH},format=gray',
                          '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    n = len(raw) // (SW * SH)
    return np.frombuffer(raw[:n * SW * SH], dtype=np.uint8).reshape(n, SH, SW).astype(np.float32)


def loudness(video):
    err = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', video, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?\d+(?:\.\d+)?) LUFS', err)
    return float(m[-1]) if m else None


def start_level(video):
    err = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-t', '0.4', '-i', video, '-af', 'volumedetect', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    m = re.search(r'max_volume:\s+(-?\d+(?:\.\d+)?) dB', err)
    return float(m.group(1)) if m else None


def main(video):
    errors, warnings = [], []
    try:
        dur = probe(video); fr = frames(video)
    except Exception as e:
        print(json.dumps({'ok': False, 'errors': [f'cannot read the video ({type(e).__name__})'], 'warnings': [], 'stats': {}}))
        return 1
    if len(fr) < 3:
        print(json.dumps({'ok': False, 'errors': ['the video is too short to judge'], 'warnings': [], 'stats': {}}))
        return 1
    diffs = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    events = np.where(diffs > 3.0)[0]                    # a visible change: a pop, a cut, a slam, a caption
    cuts = int((diffs > 22.0).sum())                     # a new picture
    gaps = np.diff(np.concatenate([[0], events + 1, [len(fr) - 1]])) / FPS
    longest = float(gaps.max()) if len(gaps) else dur
    first = float((events[0] + 1) / FPS) if len(events) else dur
    moving = float((diffs > 0.4).mean())
    f0 = fr[0]
    detail = float(np.abs(np.diff(f0, axis=1)).mean() + np.abs(np.diff(f0, axis=0)).mean())
    lufs = loudness(video); lvl = start_level(video)
    per_cut = dur / max(1, cuts)
    stats = {'seconds': round(dur, 2), 'cuts': cuts, 'seconds_per_cut': round(per_cut, 2), 'longest_still_s': round(longest, 2),
             'first_change_s': round(first, 2), 'moving_share': round(moving, 3), 'frame0_detail': round(detail, 2),
             'lufs': lufs, 'start_max_db': lvl}
    if detail < 2.0:
        errors.append('frame 0 is nearly empty: show the hook (text and a character) from the very first frame')
    if first > 0.5:
        errors.append(f'nothing changes until {first:.1f}s: start with movement (a camera push, a slam, a caption)')
    if longest > 2.0:
        errors.append(f'the picture sits still for {longest:.1f}s: cut, pop or move something at least every 1.2s')
    elif longest > 1.2:
        warnings.append(f'one stretch of {longest:.1f}s without a visible change; 1.2s or less keeps attention')
    if per_cut > 3.0:
        errors.append(f'a cut every {per_cut:.1f}s on average: use shorter beats (1 to 2.5s each)')
    elif per_cut > 2.2:
        warnings.append(f'a cut every {per_cut:.1f}s on average; about 1 to 2s reads as dynamic')
    if moving < 0.85:
        errors.append(f'only {moving:.0%} of frames move: keep the camera or the characters moving')
    if lvl is not None and lvl < -30:
        errors.append(f'the first 0.4s are almost silent ({lvl:.0f} dB): start the voice or a hit at once')
    if lufs is not None and not (-16.5 <= lufs <= -11.5):
        warnings.append(f'loudness {lufs:.1f} LUFS; the platforms play about -14')
    if not 10 <= dur <= 60:
        errors.append(f'{dur:.1f}s long; keep it between 10 and 60 seconds')
    elif dur > 45:
        warnings.append(f'{dur:.1f}s long; episodes run 20 to 35 s, a team pilot up to 45 s')
    print(json.dumps({'ok': not errors, 'errors': errors, 'warnings': warnings, 'stats': stats}, indent=1))
    return 1 if errors else 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
