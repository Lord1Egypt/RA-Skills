---
name: pixmind-remove-video-subtitle
description: "Remove subtitle tracks or repair a fixed watermark or caption area in your own footage with FFmpeg."
metadata: {"openclaw":{"requires":{"bins":["python","ffmpeg","ffprobe"]}}}
---

# Pixmind Subtitle & Watermark Removal

Use on footage the user is authorized to modify. Inspect ffprobe -show_streams first. Without --region this drops all switchable subtitle streams while copying compatible video and audio. For burned-in overlays inspect several frames and use --region x:y:width:height in pixels with a one-pixel border inside the frame. This interpolates the area. Check for ghosting. For moving marks, split into stable intervals and adjust the box, or request the clean source.

Use Python 3.10+ and FFmpeg with ffprobe. Choose a new output path. Run --help for options.

Resolve {baseDir} to the installed skill directory.

```sh
python "{baseDir}/scripts/media.py" "source.mp4" out.mp4
```

Verify the resulting file with ffprobe and report the actual path, duration, dimensions and audio status.
