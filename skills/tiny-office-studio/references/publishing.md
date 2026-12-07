# Publishing: GitHub hosting and Buffer scheduling

## Contents
1. Why GitHub
2. Host the video
3. Schedule with Buffer
4. When something fails
5. Platform safety

## 1. Why GitHub

Buffer has no upload endpoint: a video must sit at a public URL that Buffer can fetch without logging in. The public repository "tinyoffice-media" is that place. jsDelivr serves files from public GitHub repos with the right video type, which is why its URL comes first.

## 2. Host the video

1. Find the owner: Claude Code Remote tool list_repos with query "tinyoffice-media".
2. Attach it: add_repo with that owner, repo "tinyoffice-media", access "push". Run the clone command it returns, with `--depth 1` added (only the newest commit is needed; it keeps the clone fast as old videos pile up in the history).
3. In the clone:
   ```bash
   git config user.name "TinyOfficeLab agents"; git config user.email "agents@tinyoffice.invalid"
   mkdir -p videos
   cp /path/to/YYYY-MM-DD-<slot>.mp4 /path/to/YYYY-MM-DD-<slot>.json videos/
   # keep the repo small: Buffer has fetched anything older than 7 days
   python3 <skill>/scripts/prune_videos.py videos 7
   git add videos && git commit -q -m "video YYYY-MM-DD" && git push -q
   SHA=$(git rev-parse HEAD)
   ```
4. URLs:
   - Primary: `https://cdn.jsdelivr.net/gh/<owner>/tinyoffice-media@<SHA>/videos/YYYY-MM-DD-<slot>.mp4`
   - Fallback: `https://raw.githubusercontent.com/<owner>/tinyoffice-media/<SHA>/videos/YYYY-MM-DD-<slot>.mp4`
   Using the commit SHA (not "main") makes the URL permanent and skips CDN caching problems.

## 3. Schedule with Buffer

1. Load the Buffer tools: ToolSearch with query "buffer". Read each tool's input schema before the first call: field names and enums matter and can change.
2. List the channels and map them by service: tiktok, youtube, instagram. Free plan: 3 channels, at most 10 scheduled posts per channel at a time.
3. Up to 3 posts per channel per day, one per slot (formats.md, section 1). Before creating, list that channel's posts for today (scheduled or sent); a slot that already has a post on that channel is skipped there.
   Brake: if Buffer shows views and a channel's last 6 posts older than 24 hours all have under 10 views while another channel's posts do better, post only slot c on that channel for the next 3 days and write "тормоз: <канал>" in the report (practice, not a platform rule).
4. For each open slot, create one post per channel:
   - text: the caption for that platform (see captions.md)
   - assets: the video URL as a video asset
   - schedulingType: automatic (never "notification": nobody is there to tap it)
   - mode: customScheduled, dueAt: inside the slot's window (America/Los_Angeles), a different minute per channel, never exactly :00 or :30, not yesterday's minute, never earlier than now + 30 minutes. A slot whose window ends within 30 minutes is skipped today.
   - YouTube: title (under 90 characters, ending with " #shorts"), category Science & Technology (category id 28), privacy public
   - Instagram: post type Reel
   - TikTok: privacy public; if there is an AI-generated content flag, set it
5. Read back each created post (get the post by id) and record ids and due times. If a post shows an error, handle it with the table in section 4.
6. Next shift, before creating new posts: get yesterday's posts by their ids (they are in yesterday's content item notes) and note any that ended with an error, with the error text, in your report.

## 4. When something fails

| Problem | What to do |
|---|---|
| Buffer cannot fetch the media | Retry once with the fallback raw.githubusercontent.com URL |
| TikTok refuses the video URL (the error mentions the URL, a domain, ownership or verification) | Retry once with the fallback URL. If it is refused again, skip TikTok today, write "tiktok: url refused" in the content item notes, and post to the other channels. No alert: Kevin can't fix it. Claude fixes it when Kevin asks |
| The same channel ended with an error two days in a row | Alert "Нужен Кевин: <канал> не публикует. Напиши Claude в чате: «проверь публикации»" (one alert per problem) |
| A field or value is rejected | Read the schema again, fix, retry once |
| Video too long or too big | Shorten the spec (fewer or shorter scenes), re-render, retry once |
| A channel is disconnected or needs re-auth | Skip it, post to the others, write an alert titled "Нужен Кевин: переподключи <канал> в Buffer" |
| Rate limit | Stop posting for this run and report it |
| GitHub push refused | Report it; post nothing (there is no public URL) |

Never loop on the same error. Two tries, then report.

## 5. Platform safety

Platforms restrict accounts that act like bots. Everything here goes through Buffer, an official publishing partner, at a human pace, and the account says openly that AI runs it. Keep it that way:
- up to 3 original videos per channel per day, one per slot, at varied times
- no automated likes, follows, comments, replies, DMs or cold outreach
- no engagement bait ("comment AI and I'll DM you") and no fake urgency
- no reposting the same video; every video is made from that day's data
- label AI content where a platform offers a label; say "made by ai agents" in captions
