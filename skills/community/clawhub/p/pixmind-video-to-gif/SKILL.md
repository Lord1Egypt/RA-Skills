---
name: pixmind-video-to-gif
description: "Convert a video segment into a looping GIF with custom timing, width, frame rate and an optimized color palette."
metadata: {"openclaw":{"requires":{"bins":["python","ffmpeg","ffprobe"]}}}
---

# Pixmind Video to GIF

Choose start and end seconds around one loopable action. Defaults are 480 pixels wide and 12 fps. The encoder builds a palette for that segment. For a byte limit measure the actual file, then reduce width or fps on a new path until it fits. Check the loop seam. GIF has no audio.

Use Python 3.10+ and FFmpeg with ffprobe. Choose a new output path. Run --help for options.

Resolve {baseDir} to the installed skill directory.

```sh
python "{baseDir}/scripts/media.py" "source.mp4" loop.gif --start 0 --end 3 --width 480 --fps 12
```

Verify the resulting file with ffprobe and report the actual path, duration, dimensions and audio status.
