#!/usr/bin/env python3
"""Make a contact sheet of a rendered video so you can look at it before posting.

Usage: python3 preview.py video.mp4 sheet.png
Takes 6 frames spread across the video, side by side, 300 px wide each.
Open the PNG and check: text fits and is readable, nothing is cut off, the
hook is clear in the first frame, and the numbers match the data.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image


def main(video, out):
    dur = float(json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', video]))['format']['duration'])
    tmp = tempfile.mkdtemp()
    shots = []
    for k, f in enumerate([0.06, 0.22, 0.4, 0.58, 0.76, 0.94]):
        p = os.path.join(tmp, f'{k}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{dur * f:.2f}', '-i', video, '-frames:v', '1',
                        '-vf', 'scale=300:-1', p], check=True)
        shots.append(Image.open(p).convert('RGB'))
    w = sum(s.width for s in shots) + 8 * (len(shots) - 1)
    sheet = Image.new('RGB', (w, shots[0].height), 'white')
    x = 0
    for s in shots:
        sheet.paste(s, (x, 0)); x += s.width + 8
    sheet.save(out)
    print(json.dumps({'ok': True, 'sheet': out, 'seconds': round(dur, 1)}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
