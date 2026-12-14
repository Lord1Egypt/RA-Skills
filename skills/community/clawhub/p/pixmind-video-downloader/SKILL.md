---
name: pixmind-video-downloader
description: "Download a single authorized video with audio from a direct link or a supported video page using yt-dlp."
metadata: {"openclaw":{"requires":{"bins":["yt-dlp","ffmpeg","ffprobe"]}}}
---

# Pixmind Video Downloader

Use yt-dlp and FFmpeg for a single video the user is entitled to save. Inspect the requested public HTTPS link with yt-dlp --ignore-config --no-playlist -F -- "URL". Do not use browser credentials or bypass access restrictions.

```sh
yt-dlp --ignore-config --no-playlist --no-overwrites --restrict-filenames -f "bv*+ba/b" --merge-output-format mp4 --print after_move:filepath -o "video-%(id)s.%(ext)s" -- "URL"
```

Use a fresh destination. For direct files keep the source container if no merge is needed. Inspect the reported file with ffprobe -v error -show_streams -show_format and report path, duration, dimensions and audio presence. Stop on unavailable or protected content.
