# Version 1.1 cut lists

Use one JSON file per cut. Times are source-relative seconds. Array order determines the exported sequence. In a real plan, align each range to speech, and preserve caveats and attribution. Confirm edits that rearrange or remove substantive content.

```json
{"title":"Find where users stop","cuts":[{"start":68,"end":74},{"start":42,"end":65}]}
```

```sh
python3 scripts/render_clip.py source.mp4 cues.json output/C02-A-preview.mp4 \
  --plan C02-A.json --preview-seconds 10 --show-title
python3 scripts/render_clip.py source.mp4 cues.json output/C02-A.mp4 --plan C02-A.json
```

The optional title appears for about 2.5 seconds and requires FFmpeg with drawtext support. Each plan render writes an MP4, rebased SRT, and an editable `.edit.json`. The latter keeps the complete `cuts` and the actual `rendered_cuts` separately. Duplicate and edit the relevant plan, then use a new output path. Preview truncation can stop mid-sentence; verify final boundaries against the audio.

Use local video and cue files with FFmpeg from the trusted system PATH or the supported macOS Video Transcriber AI desktop bundle.
