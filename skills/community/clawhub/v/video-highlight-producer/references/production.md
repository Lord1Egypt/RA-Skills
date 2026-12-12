# Production guide

1. Use the attached source directly or retrieve the selected public source with an available authorized media tool. Preserve the original. Confirm the media matches the transcript and inspect the video/audio streams and duration with FFprobe when available. FFmpeg must support H.264 and the `subtitles` (libass) filter. On macOS, check PATH and, if installed, the Video Transcriber AI desktop app's `Contents/Resources/ffmpeg/ffmpeg`.
2. Refine the approved in/out near natural sentence boundaries using words, timed captions, or playback. Leave a little breathing room so consonants and final words survive. If a substantial boundary or content change is needed, return it to the user. Keep the time window contiguous by default.
3. Make a UTF-8 JSON array of subtitle cues using **source-relative seconds**. Prefer word timing for readable phrase breaks. When timing is coarse, verify against playback or leave the segment intact. Ensure each cue reflects the words still audible and avoid extending subtitles over long pauses. For translated/bilingual output, prepare aligned cue text explicitly; two lines can be separated with `\n`. The helper rebases cues and trims them to the window, but does not infer partial words. Align the text before passing a cue that straddles a cut.
4. Use the included helper for each continuous excerpt. Pick a font available on the render host that covers the subtitle language if necessary. Use `--denoise` for steady background noise after listening, or `--no-cleanup` for music-sensitive or already-mastered audio. The default applies a high-pass filter and loudness normalization while preserving the speech sequence. Semantic deletions such as false starts or repeated lines require specific authorization. For approved internal cuts, use editing tools and rebuild the subtitle timeline from the final edit before burn-in.

Example cue:

```json
[
  {"start": 24.43, "end": 27.10, "text": "先看用户在哪一步放弃。"},
  {"start": 27.45, "end": 29.80, "text": "再决定页面上要改什么。"}
]
```

Example invocation from the Skill folder:

```sh
python3 scripts/render_clip.py source.mp4 cues.json output/C02.mp4 \
  --start 24.30 --end 30.00 --title '用户在哪一步放弃？'
```

Use FFmpeg from the system PATH or the supported desktop bundle. A separate SRT is written beside the MP4. Use a new output path for each revision. For ordered edits and previews, see [version 1.1 cut lists](variants.md).

5. Check the final video duration, streams, opening and ending, several subtitle frames and a silence, and listen to audio before delivery. Inspect subtitle legibility, timing, line wrapping and visible font glyphs. Inspect measured loudness/peaks when available and spot-check for clipping, artifacts, or missing words, especially with denoise enabled. Report the score as editorial, and report checks you could not perform. Fix or disclose failed checks before calling a clip ready.
