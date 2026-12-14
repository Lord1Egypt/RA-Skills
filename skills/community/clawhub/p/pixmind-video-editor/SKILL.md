---
name: pixmind-video-editor
description: "Trim, crop, mute, retime and join local video clips with FFmpeg. Keep the original files intact."
metadata: {"openclaw":{"requires":{"bins":["python","ffmpeg","ffprobe"]}}}
---

# Pixmind Video Editor

Use seconds relative to the original source. --crop takes even width:height:x:y in pixels before encoding. --speed 0.5 to 2 retimes both picture and audio. --mute drops sound. Remove options the user did not request. To join matching clips use --append second.mp4 repeatedly in order, without edit flags. Normalize dimensions and audio presence first. Check sync and duration at the joins.

Use Python 3.10+ and FFmpeg with ffprobe. Choose a new output path. Run --help for options.

Resolve {baseDir} to the installed skill directory.

```sh
python "{baseDir}/scripts/media.py" "source.mp4" out.mp4 --start 0 --end 5 --speed 1.25
```

Verify the resulting file with ffprobe and report the actual path, duration, dimensions and audio status.
