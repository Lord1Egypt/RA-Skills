---
name: tiktok-video-stats-tracker
description: TikTok video stats tracker. Snapshots public TikTok videos' plays, likes, comments, shares and saves on a schedule into a CSV, then reports growth, growth per hour, and when a video stalled or took off. Use when the user wants to monitor a video, measure a campaign or launch post over days, watch a video go viral, or build a TikTok stats time series. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
compatibility: Needs DATAFORTOK_API_KEY (or the DataForTok MCP server for one-off snapshots). Scripts need Python 3.9+, standard library only.
metadata:
  author: DataForTok
  version: "1.0"
  openclaw:
    requires:
      env:
        - DATAFORTOK_API_KEY
      bins:
        - python3
    primaryEnv: DATAFORTOK_API_KEY
    envVars:
      - name: DATAFORTOK_API_KEY
        required: true
        description: DataForTok API key (sk_live_ for real data, free sk_test_ for sample data). https://datafortok.com/dashboard/keys
      - name: DATAFORTOK_BASE_URL
        required: false
        description: Optional API base URL; defaults to https://api.datafortok.com
    homepage: https://datafortok.com
---

# TikTok video stats tracker

DataForTok returns a video's counts at the moment of the fetch. A time series is a set of fetches: this skill stores them in a CSV and reports the change.

## Setup

1. Get the video URLs from the user (browser URLs, short links or ids).
2. Agree the schedule and the cost: each snapshot of each video is one result (4 credits). Example: 5 videos x every 6 hours x 7 days = 140 results = 560 credits. Say the number before scheduling anything.
3. Pick the CSV path (default `tiktok_video_stats.csv` in the working directory).

## Take a snapshot

```bash
python3 scripts/track_video.py snapshot <url> [<url> ...] --file tiktok_video_stats.csv
```

Each line printed is JSON: `status: ok` with the stats, or `unavailable` / `error`. A video that turns `not_found` later was deleted, hidden or taken down: report the time it disappeared. With the MCP tools instead of the script, call `tiktok_video` per URL and append `finishedAt, id, url, author.username, stats.*` to the CSV yourself.

## Schedule it (only with the user's go-ahead)

- cron (every 6 hours): `0 */6 * * * cd /path && DATAFORTOK_API_KEY=... python3 /path/to/scripts/track_video.py snapshot <urls> --file /path/tiktok_video_stats.csv`
- GitHub Actions: a `schedule:` workflow that runs the same command with the key in a repository secret, and commits the CSV.
- n8n: Schedule Trigger -> DataForTok node (Video -> Get) -> Google Sheets append.

Do not schedule more often than hourly unless the user asks: TikTok rounds large counts, so frequent snapshots of big videos often show no change and still cost credits.

## Report

```bash
python3 scripts/track_video.py report --file tiktok_video_stats.csv
```

Prints, per video: first and latest snapshot, each stat's change and change per hour. Then write:

```markdown
# TikTok video tracking report (<from> to <to>)

| Video | Snapshots | Plays now | Plays change | Plays/hour | Likes change | Comments change | Shares change | Saves change |
|---|---|---|---|---|---|---|---|---|

## What happened
- <video>: <grew fastest between X and Y / flattened after day N / disappeared at T>

## Notes
TikTok rounds large counts; changes under the rounding step do not show. Cost so far: <snapshots x 4> credits.
```

For "when did it take off", compare plays per hour between consecutive snapshots (read the CSV) and name the interval with the largest jump.

## Pitfalls

- Results from a `sk_test_` key are sample data and do not change like real videos: never report them as growth.
- Snapshot times are fetch times (UTC), not TikTok's.
- Keep the CSV: results on DataForTok are kept 30 days, the CSV is your history.
