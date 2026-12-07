#!/usr/bin/env python3
"""Remove old videos from the media repo clone by the date in their file name.

Usage (run inside the clone): python3 prune_videos.py videos 7
Runs `git rm` on videos/YYYY-MM-DD[-slot][-tiktok].mp4 and .json files older than N days
(Los Angeles date). File times in a fresh clone are all "now", so the date in
the name is the only reliable age.
"""
import datetime, os, re, subprocess, sys
from zoneinfo import ZoneInfo

folder, keep = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 7
today = datetime.datetime.now(ZoneInfo('America/Los_Angeles')).date()
gone = []
for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
    m = re.match(r'(\d{4}-\d{2}-\d{2})(?:-[abc])?(?:-tiktok)?\.(mp4|json)$', name)
    if m and (today - datetime.date.fromisoformat(m.group(1))).days > keep:
        subprocess.run(['git', 'rm', '-q', '--', os.path.join(folder, name)], check=False)
        gone.append(name)
print({'removed': gone})
