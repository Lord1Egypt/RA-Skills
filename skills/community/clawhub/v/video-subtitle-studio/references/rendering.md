# Cue and rendering guide

The six default presets are `minimal`, `keyword`, `follow`, `bilingual`, `speakers`, and `brand`. Optional presets are `pop`, `karaoke`, `lower-third`, `high-contrast`, and `word-spotlight`. Use `--all-styles` to render all eleven, or `--styles keyword word-spotlight` to compare the two emphasis styles.

Word Spotlight uses the cue's `keywords` list and needs only cue-level timing. Favor one or two key phrases per line, and check wrapping on portrait layouts. Karaoke keeps previously highlighted words or phrases active through the end of the cue. Pop In has a short entry animation; inspect the opening and settled frames.

Supply a UTF-8 JSON array of non-overlapping cues in ascending source time. Split speaker turns and break long text into readable cues. Optional fields can be edited independently. For `words`, supply exact substrings in speech order with source-relative start/end times. A timed unit can be a single word or a whole phrase. Spaces and punctuation from the source text are preserved. Times must fit inside their parent cue.

```json
[
  {
    "start": 1.0,
    "end": 3.4,
    "text": "Find the problem first, then test the answer.",
    "translation": "Primero encuentra el problema y luego comprueba la respuesta.",
    "speaker": "Host",
    "keywords": ["problem", "test the answer"],
    "words": [
      {"start": 1.0, "end": 1.9, "text": "Find the problem first"},
      {"start": 2.15, "end": 3.4, "text": "then test the answer"}
    ]
  }
]
```

Example from the Skill folder:

```sh
python3 scripts/render_subtitles.py source.mp4 cues.json versions-preview \
  --layout portrait --preview-start 0 --preview-duration 12 \
  --brand-font 'Arial' --brand-color '#FFFAEA' \
  --brand-accent '#FFB34D' --brand-background '#152433' --brand-position upper
```

Choose `landscape`, `portrait`, or `square` to match the source's display orientation. This controls safe margins and type sizes without cropping. Omit preview flags to render full videos. Use `--styles keyword bilingual` to render a subset. Use FFmpeg from the trusted system PATH or the supported macOS Video Transcriber AI desktop bundle. An explicit `--ffmpeg` path must match one of those locations. FFmpeg requires libass and libx264. The renderer accepts local containers such as MP4, MOV, MKV, and WebM, and rejects network inputs and playlists.

For each style the script writes an ASS and a burned MP4. Shared SRT and JSON retain the original source timeline. Preview MP4s start at the selected excerpt; accompanying ASS remains source-relative for editing and full-length export. Use a new output directory for a revised batch. When presenting previews, label each and show the same timestamp for a fair visual comparison. Spot-check at least one active highlight, pause, and translated or stacked cue when available.
