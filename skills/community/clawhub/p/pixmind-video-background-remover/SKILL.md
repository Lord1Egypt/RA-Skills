---
name: pixmind-video-background-remover
description: "Remove video backgrounds with AI foreground masks or chroma keying and export a transparent MOV with audio."
metadata: {"openclaw":{"requires":{"bins":["python","ffmpeg","ffprobe"]}}}
---

# Pixmind Video Background Remover

For an ordinary background use the default foreground model. It needs Python's rembg[cpu] and downloads U²-Net weights on first use. Explain that download and the temporary PNG space required. For an evenly lit green screen use --key 00ff00 --similarity 0.18 instead, sampling the actual key color from a frame.

Review hair and moving edges against both light and dark mattes. Keep the alpha MOV as the master. For a requested solid backdrop, composite it over an equal-size color source using FFmpeg overlay=shortest=1 with the original audio, then deliver the opaque MP4 separately.

Use Python 3.10+ and FFmpeg with ffprobe. Choose a new output path. Run --help for options.

Resolve {baseDir} to the installed skill directory.

```sh
python "{baseDir}/scripts/media.py" "source.mp4" foreground.mov
```

Verify the resulting file with ffprobe and report the actual path, duration, dimensions and audio status.
