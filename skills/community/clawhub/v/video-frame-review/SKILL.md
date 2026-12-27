---
name: video-frame-review
description: "Use when reviewing a video cut, checking dialogue against captions, finding flashes or frozen frames, or comparing exports with timestamped evidence from contact sheets and audio."
metadata: {"openclaw":{"requires":{"bins":["python3","ffmpeg","ffprobe"]}}}
---

# Video Frame Review

Choose the method that answers the question. Review a cut for clarity, audit an export for glitches, or verify a fix against an earlier version. Combine them when needed. Keep the source intact and derived media in the approved workspace.

## Review with Astra 6.3

When sound matters and the session can return both frames and playable audio, review them together. Use the same approach on other capable hosts. A model name or an audio track in metadata alone proves neither capability.

1. Check the media duration and available streams. In a session with `video_view`, request `frames` and `audio` together for the same time range. Otherwise use the host's available media tools. Stay within the approved processing boundary. Never upload the clip to another service to fill a gap.
2. Watch and listen around the relevant moment, including the lead-in and aftermath. For a full review, cover the timeline in consecutive windows within tool limits. Check what actually arrived, including gaps or truncated audio. Sampled images can miss a flash between them.
3. Match a visible cue to a sound. Does the title disappear before the line ends? Does the music mask a word? Replay a shorter window to check. Separate what you heard from captions or a transcript. If you got only text or images, say what remains unheard. Use frame and audio timing evidence before claiming an exact sync offset.

For a visual question, use contact sheets or an available editorial viewer. With Diffusion Studio, follow its installed watch.md for probe, filmstrip and grab. Settled frames can skip transitions.

## OpenClaw setup

Install with `openclaw skills install @theangrypit/video-frame-review`. OpenClaw checks the host for Python 3, FFmpeg and FFprobe. If the agent is
sandboxed, check those binaries inside the sandbox too. Confirm Pillow
with the built-in diagnostic `python3 -m PIL` in the runtime that will decode the video.

Try `/skill video-frame-review Inspect the transition at 13 seconds in this local clip.`
Use a readable local input in the active runtime. If the agent cannot reach the
clip or save results in its workspace, report the missing access. Keep the
source and all derived frames within the approved workspace or media location.

## Local inspection

Check Python 3, Pillow, ffprobe and ffmpeg in the active runtime. Report missing dependencies without installing them or switching hosts. Use a fresh output directory per run. Both scripts inspect visuals only. Each media subprocess defaults to 300 seconds (`--timeout SECONDS`).

### Inspect details

~~~bash
python3 "{baseDir}/scripts/video_frame_review.py" "$VIDEO" --output "$SHEETS"
python3 "{baseDir}/scripts/video_frame_review.py" "$VIDEO" --output "$DETAIL" --start 10 --end 18 --dense 12:14:0.25 --full 13.25
~~~

Use `manifest.json` → `samples` as the timeline. Each row links a requested time to the actual frame, sheet, one-based cell and any full-size image. Repeated frames count once in `unique_frames`. Inspect the sheets and open relevant full images at native dimensions. Neither script watches motion or listens. Report only the intervals you actually played and heard, and flag gaps separately. Cite the actual presentation time (PTS) and frame index. The requested time can land between frames. Default spacing is two seconds. Adjust `--interval`, repeat `--dense START:END:STEP` within the window (end exclusive), or repeat `--full SECONDS`. Split runs above 240 sample times, 12 pages or 24 full-size selections. Allow space for temporary PNGs.

### Audit an export

~~~bash
python3 "{baseDir}/scripts/video_audit.py" "$VIDEO" --output "$AUDIT"
~~~

Read audit.json. The scanner checks each decoded frame of the first video stream at 160×90 in grayscale. It flags large brightness changes lasting one or two frames that return to a similar image, and identical previews spanning at least one second. Frame numbers start at zero. Open the before/during/after strips for the first 20 pulses. All events have timestamps. Check the original in colour at full size and replay the surrounding motion before judging.

Group rapid alternations into one sequence. A strobe, a deliberate freeze or a static title can trigger the detector. Small overlays, subtle motion and colour-only changes can escape it. Check captions, cropping and continuity visually. No flags means only that these detectors found nothing.

### Verify a fix

~~~bash
python3 "{baseDir}/scripts/video_audit.py" "$AFTER" --before "$BEFORE" --output "$COMPARISON"
~~~

Compare exports of the same edit. Equal frame timestamps allow comparison by start frame. Check added, retained, absent and changed events (different extent). Matching clocks do not prove matching content. If unaligned or recut, locate the same scene manually. Recheck the original issue and nearby material in both versions, including audio if relevant. A vanished signal alone cannot prove a fix.

## Return the decision

Lead with what needs attention. For each finding give the time, observable evidence, viewer impact and smallest useful next step. Call it a defect when it breaks the brief or a checkable expectation. Otherwise flag uncertainty or label it a creative suggestion. State coverage separately for scanned frames, visually inspected moments and audio actually heard.

Example: “At 00:12.480 a single white frame interrupts the interview. Check the edit against the source before removing it. The pause after the answer reads as deliberate.”

Test the local tools with `python3 "{baseDir}/tests/prove_synthetic.py"` and `python3 "{baseDir}/tests/test_video_audit.py"`.
