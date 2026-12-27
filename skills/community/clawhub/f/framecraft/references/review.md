# Checking, reviewing and rendering

## `framecraft check video.html`

Reads the file, then opens it in Chrome and samples a frame every 0.5 s (`--step 0.25` for more, `--static` for the
file only, `--json` for machine output). Fix every ✖ before rendering.

| Code | Level | Meaning and fix |
|---|---|---|
| `no-html-tag` | ✖ | No `<html>` tag to hold the settings. |
| `size-missing` | ⚠ | No `data-width`/`data-height`: 1920×1080 is used. |
| `odd-size` | ✖ | MP4 needs even width and height. |
| `odd-fps` | ℹ | Unusual frame rate. |
| `unknown-preset` | ✖ | `data-in`/`data-out` name not in the preset list (`api.md`). |
| `unknown-transition` | ✖ | `data-transition` name not in the list. |
| `missing-file` | ✖ | A `src`/`href` points to a file that isn't there. |
| `network` | ℹ | Something loads from the internet. Keep a local copy. |
| `scene-no-dur` | ✖ | A child of `data-scenes` has no `data-dur`. |
| `other-lib` | ℹ | Another animation library is loaded; it must run on timers/rAF to follow the clock. |
| `page-error` | ✖ | A script error or failed request in the page. |
| `runtime` | ⚠ | framecraft warned: unknown ease, missing target, data-out with no end... |
| `off-frame` | ✖ | Visible text runs past the frame edge at that time. Shrink it, wrap it or move it. Text in a scene mid-transition or under a clip-path (wipes) is skipped. |
| `small-text` | ⚠ | Text under height/30 px (36 px at 1080p) at full opacity. |
| `text-overlap` | ⚠ | Two visible text blocks overlap by more than a quarter. Fine if it is a deliberate layered effect. |
| `broken-image` | ✖ | An image failed to load. |
| `frozen` | ⚠ | Sampled frames identical for 2.5 s or more. Add ambient motion or shorten the hold. |
| `no-browser` | ⚠ | No Chrome found: only the file was checked. Run `framecraft doctor`. |

## Looking at the video yourself

- `framecraft still video.html -t 1.2,3.5,6 -o review/f.png` writes one PNG per time. Open them and look.
- `framecraft sheet video.html -o review/sheet.png --count 16 --cols 4` puts evenly spaced moments on one image; the
  command prints which time each cell shows.
- `framecraft render video.html -o review/draft.mp4 --scale 0.5` renders a half-size draft about 3× faster.

## The critique list

Go through the stills and the sheet with the brief open, beat by beat:

1. **Readable**: every line is on screen long enough (1 s + 0.25 s per word) and big enough. Read it aloud.
2. **One hero**: in each still, can you say in one word what the eye goes to first? If not, shrink or dim the rest.
3. **Brief match**: exact words, numbers, colours, logo and order of beats. Nothing added that wasn't asked for.
4. **Edges and spacing**: nothing touches the edges; margins consistent; text not crammed into corners.
5. **Motion**: entrances decelerate, exits accelerate, nothing moves linearly except loops; no frozen stretches.
6. **Continuity**: scenes hand over (push, wipe, carry an element) rather than blink; the end card holds 2.5 s+.
7. **Sound** (if any): music not louder than the voice; effects land on the moves.

Fix the three worst problems, check again, look again. Two rounds are usually enough.

When the user asks for a change, change only that, then show a still of the changed moment before rendering it all.

## Render options

| Option | Meaning |
|---|---|
| `-o out/video.mp4` | Output. Extension picks the format: `.mp4` (H.264), `.webm` (VP9), `.mov` (ProRes), `.gif`, `.png` (folder of frames with `--frames`) |
| `--scale 0.5` | Render at half size (drafts) or `2` for 4K from a 1080p composition |
| `--fps 60` | Override the composition's frame rate |
| `--from 4 --to 8` | Render only that part (audio is trimmed to match) |
| `--workers 4` | Pages rendering in parallel (default: CPU cores − 1, at most 4) |
| `--crf 18` | Quality for MP4/WebM; lower is better and bigger (MP4 14-23 is typical) |
| `--transparent` | Keep the background transparent: `.webm`, `.mov` or `--frames` only; leave `body` without a background |
| `--png` | Capture frames as PNG instead of JPEG (slower, no compression artefacts) |
| `--mute` | Leave the audio out |
| `--gif-fps 15 --gif-width 720` | GIF settings |
| `--chrome /path/to/chrome` | Use a specific browser |
| `--json` | Machine-readable result |

Speed: rendering is about the speed of taking screenshots, so it scales with frame size and the number of workers.
Heavy blur filters and WebGL are the slowest things on screen; use `--scale 0.5` while iterating.
