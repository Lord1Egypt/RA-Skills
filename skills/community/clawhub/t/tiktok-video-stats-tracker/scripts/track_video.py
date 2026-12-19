#!/usr/bin/env python3
"""Snapshot TikTok video stats into a CSV, and report the change since the last snapshot.

    python3 track_video.py snapshot <video URL> [...] [--file tiktok_video_stats.csv]
    python3 track_video.py report [--file tiktok_video_stats.csv]

`snapshot` fetches each video once with DataForTok (one result = 4 credits each) and appends a
row per video: fetched_at, video id, url, author, plays, likes, comments, shares, saves.
`report` reads the CSV and prints, per video, the first and latest snapshot, the change, and
the change per hour. Run `snapshot` on a schedule (cron, a CI job, n8n) to build a time series.

TikTok rounds large counts, so small changes on a big video may not show between snapshots.
Standard library only; uses dft.py from the same folder.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dft  # noqa: E402

COLUMNS = ["fetched_at", "video_id", "url", "author", "plays", "likes", "comments", "shares", "saves"]
STATS = COLUMNS[4:]


def snapshot(urls: list[str], path: str) -> int:
    new_file = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        for url in urls:
            try:
                row = dft.summarize(url, dft.run_job("tiktok/video", {"url": url}))
            except dft.ApiError as error:
                print(json.dumps({"input": url, "status": "error", "code": error.code, "message": error.message}))
                if error.code in dft.FATAL:
                    return 1
                continue
            if row["status"] != "ok":
                print(json.dumps(row))
                continue
            video = row["result"]
            writer.writerow({"fetched_at": row["fetchedAt"], "video_id": video["id"], "url": video["url"],
                             "author": video["author"]["username"], **{k: video["stats"][k] for k in STATS}})
            print(json.dumps({"input": url, "status": "ok", "video_id": video["id"], **video["stats"]}))
    return 0


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def report(path: str) -> int:
    if not os.path.exists(path):
        print(f"no snapshots yet: {path}")
        return 1
    by_video: dict[str, list[dict]] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            by_video.setdefault(row["video_id"], []).append(row)
    for video_id, rows in by_video.items():
        rows.sort(key=lambda r: r["fetched_at"])
        first, last = rows[0], rows[-1]
        hours = max((_time(last["fetched_at"]) - _time(first["fetched_at"])).total_seconds() / 3600, 0)
        out = {"video_id": video_id, "url": last["url"], "snapshots": len(rows),
               "from": first["fetched_at"], "to": last["fetched_at"], "hours": round(hours, 1)}
        for stat in STATS:
            delta = int(last[stat]) - int(first[stat])
            out[stat] = int(last[stat])
            out[f"{stat}_change"] = delta
            if hours > 0:
                out[f"{stat}_per_hour"] = round(delta / hours, 1)
        print(json.dumps(out))
    return 0


def main(argv: list[str]) -> int:
    path = "tiktok_video_stats.csv"
    if "--file" in argv:
        i = argv.index("--file")
        path = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if argv[:1] == ["snapshot"] and len(argv) > 1:
        return snapshot(argv[1:], path)
    if argv[:1] == ["report"]:
        return report(path)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
