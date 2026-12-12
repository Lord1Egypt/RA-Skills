---
name: demo-recorder
description: Record a demo video and GIF of a web page or local app from a short script of steps. Runs on this machine in a new, empty browser profile.
homepage: https://github.com/macman321/demo-recorder
metadata: {"openclaw": {"emoji": "🎬", "homepage": "https://github.com/macman321/demo-recorder", "os": ["darwin", "linux"], "requires": {"bins": ["node", "git", "ffmpeg"]}}}
---

# Record a demo of a web page

Use this when the user asks to record a demo, a walkthrough, a GIF or a short video of a web page, of their app,
or of "this page". You write a small script file that lists the steps (click, type, scroll, zoom, caption), and
`demo-recorder` opens the page in its own browser, plays the steps with a drawn pointer, and writes an MP4 and a
GIF. To change the video you change the script and record again.

Everything runs on this machine. The browser is a Chromium that starts with a new, empty profile: it has none of
the user's cookies or logins, and it cannot see their own browser or their screen.

## 1. Check what is installed

```bash
{baseDir}/scripts/demo-recorder.sh doctor
```

It prints one line per requirement, `ok` or `MISSING` with the fix, and changes nothing. Needed: Node.js 20 or
newer, `ffmpeg`, the tool itself, and the Chromium that Playwright records with.

If the tool or Chromium is missing, tell the user what will be downloaded, then run:

```bash
{baseDir}/scripts/demo-recorder.sh install
```

This downloads demo-recorder from https://github.com/macman321/demo-recorder at one fixed commit into
`~/.cache/demo-recorder`, installs its two packages (`playwright`, `yaml`) with install scripts switched off, and
runs `npx playwright install chromium` there (once; about 600 MB on disk on a Mac). It does not install `ffmpeg`: if that is
missing, give the user the fix line from `doctor` (macOS: `brew install ffmpeg`).

## 2. Write the script

Ask only for what you cannot work out: which page (an address, or an `.html` file), and what the viewer should
see happen. Then write a YAML file, by default `demo.yaml` in the user's project folder. Do not overwrite a file
that already exists without asking.

- Paths in the script (`output`, a file path in `url`, `serve.cwd`) are relative to the script file.
- Selectors are Playwright selectors: CSS (`#save`, `.card`), `text=Get started`, `role=button[name="Save"]`,
  and `>> nth=2` to pick one of several. Read the page's HTML to find real ones; do not guess.
- Durations are `1s`, `1.5s`, `250ms`, `2m`. A small bare number such as `pause: 2` is rejected.
- Keep it short: 10 to 25 seconds. Put `speed: 2` under a step that is slow to watch (long typing, loading).
- A starter with comments: `{baseDir}/scripts/demo-recorder.sh init demo.yaml` (refuses to overwrite).

### Top of the file

Only `url` and `steps` are required.

| Setting | Default | Meaning |
| --- | --- | --- |
| `url` | (required) | Web address, or path to a local `.html` file. |
| `size` | `1280x720` | Viewport in CSS pixels. |
| `theme` | browser default | `light` or `dark`. |
| `output` | `demo` | Output path without extension: `docs/demo` writes `docs/demo.mp4` and `docs/demo.gif`. |
| `mask` | | CSS selectors to blur in every frame: `[".email", "#api-key"]`, or `{ selectors: [...], style: blur \| cover, blur: 8 }`. |
| `serve` | | Start a server for the recording: `{ command, waitOn, timeout, cwd }`. See the rules below. |
| `mp4` | on | `false`, or `{ width, fps: 30, crf: 23 }`. |
| `gif` | on | `false`, or `{ width: 720, fps: 12, colors: 128, maxSizeMB, dither: bayer \| sierra \| none, loop: 0 }`. |
| `webm` | off | `true`, or `{ width, fps: 30, crf: 32 }`. |
| `poster` | off | `true` (first frame), a time such as `2s`, or `{ mark: name, width }`. Writes `<output>.png`. |
| `stills` | `false` | Save a PNG at every `mark`. |
| `mobile` | `false` | Touch input, phone viewport (`390x844`), taps instead of clicks. |
| `device` | | A Playwright device name such as `"iPhone 13"`. |
| `deviceScaleFactor` | 1 (2 for `mobile`) | Sharpens stills, not the video. |
| `reducedMotion` | `false` | Sets `prefers-reduced-motion: reduce`. |
| `cursor` | `true` | `false`, or `{ style: arrow \| dot \| auto, size: 24, color: "#111111", ripple: true, rippleColor: "#3b82f6" }`. |
| `hideScrollbars` | `true` | |
| `waitForFonts` | `true` | |
| `timeout` | `10s` | How long a step waits for its element. |
| `browser` | | `{ gpu: auto \| hardware \| software \| off, args: [...], channel, executablePath }`. |
| `seed` | 1 | Same seed, same pointer paths and typing rhythm. |

### Steps

Each item in `steps` is one step.

| Step | Short form | Long form options | What it does |
| --- | --- | --- | --- |
| `wait` / `pause` | `- wait: 1s` | | Nothing, for that long. Both names mean the same. |
| `waitFor` | `- waitFor: ".results"` or `- waitFor: networkidle` | `selector`, `state` (`visible`, `hidden`, `attached`, `detached`), `text`, `url`, `idle: true`, `timeout`, `function` (needs `--allow-eval`) | Waits for an element, some text, an address, or a quiet network. |
| `click` | `- click: "#save"` | `selector` or `x` + `y`, `button` (`left`, `right`, `middle`), `count` (2 = double click), `offset: { x, y }` | Moves the pointer there and clicks. |
| `type` | `- type: "hello"` | `into` (clicks that field first), `text`, `delay` (per key, default `60ms`), `clear: true` | Types. Without `into`, the keys go to whatever has focus. |
| `press` | `- press: "Escape"` | `key`, `times`, `delay` | A key or a combination such as `Control+K`. |
| `hover` | `- hover: ".card"` | `selector` or `x` + `y`, `for` (default `600ms`) | Moves the pointer there and rests. |
| `drag` | | `from`, `to` (each a selector or `{ x, y }`), `duration` | Press at `from`, move to `to`, release. |
| `scroll` | `- scroll: "#pricing"`, `- scroll: bottom`, `- scroll: 400` | `to` (selector, `top`, `bottom`, pixels), `by` (pixels), `align` (`start`, `center`, `end`), `duration`; or `wheel` (pixels) with `over` (selector) | Smooth scroll. `wheel` sends mouse-wheel movement, for maps and 3D views. |
| `navigate` | `- navigate: "/pricing"` | `url`, `waitUntil` (`load`, `domcontentloaded`, `networkidle`) | Goes to another address. |
| `caption` | `- caption: "Now search"` | `text`, `for` (default `3s`), `position` (`bottom`, `top`), `wait: true` | Text over the page while the next steps run. `- caption: false` hides it. |
| `zoom` | `- zoom: reset` | `to` (selector or `{ x, y }`), `scale` (1 to 5), `duration` | Zooms in on the target; `reset` zooms back out. |
| `mark` | `- mark: results` | `name`, `still: true` | Names this moment, for `trim`, `poster` and stills. |
| `trim` | `- trim: start`, `- trim: end` | `from: <mark name>` | `start` drops everything recorded so far; `end` stops the video here; `{ from: name }` cuts from that mark to here. |
| `eval` | `- eval: "app.loadSampleData()"` | `code` | Runs JavaScript in the page. Refused without `--allow-eval`. |

Any step may also carry `speed: 2` (plays that step twice as fast) and `timeout: 30s`, written on the next line
at the same indent as the step name:

```yaml
  - type: { into: "#notes", text: "A long sentence nobody wants to watch being typed." }
    speed: 3
```

## 3. Check, then record

Always run `check` first. It plays every step in the browser without recording, so a wrong selector shows up in
seconds:

```bash
{baseDir}/scripts/demo-recorder.sh check demo.yaml
```

- `script error ...` (exit code 2): the file is wrong. Every problem is listed with its step number, line and a
  `Fix:`. Correct them all and check again.
- `failed Step N ...` (exit code 1): the step could not be done on the page, usually a selector that matches
  nothing. A picture of the page at that moment is saved as `<output>-failed-step-<n>.png`: look at it, read
  the page again, then fix the selector or add a `waitFor` before the step.
- `check <script> --no-run` only validates the file; it needs no browser.

When `check` ends with `ok all N steps ran`, record:

```bash
{baseDir}/scripts/demo-recorder.sh record demo.yaml
```

The last lines list each file with its size in pixels, frame rate, length and file size:

```
done in 13.9s: 11.6s of video from 14 steps, 367 frames
  out/plants.mp4  1280x720  30 fps  11.6s  389.0 KB
  out/plants.gif   720x405  12 fps  11.6s  918.9 KB  (128 colours; fits the 3.00 MB budget)
```

Tell the user those paths (they are relative to the script file), the sizes and the length, and anything that
was masked. A step that fails while recording is reported the same way as in `check`, with the same picture.

Useful options for `record`: `--output <path>` (overrides `output`), `--no-gif`, `--no-mp4`, `--webm`,
`--no-cursor`, `--keep-frames`, `--quiet`. `--headed` shows the browser window while it runs.

## 4. Change it when the user asks

Edit the script, run `check`, record again. The files are overwritten.

- Too long or slow: remove pauses, add `speed: 2` to typing and loading steps.
- GIF too big: `gif: { maxSizeMB: 3 }` lowers frame rate, then colours, then width until it fits. `width: 640`
  and `fps: 10` are usually fine for a README.
- Start later: do the set-up steps, then `- trim: start`.
- Draw attention: `caption` before the action, `zoom` on a small detail and `zoom: reset` after it.
- A key press does nothing: a text field still has focus. `- press: "Escape"` or click elsewhere first.

## Rules

- **Record only what the user asked for.** Do not open other pages or sites to "see what is there".
- **It cannot record pages that need the user's own signed-in browser.** The browser starts empty every time,
  with no cookies and no saved logins. If the page needs the user's real session, say so and stop. Do not ask
  for passwords, cookies or tokens, and do not write any into a script. A demo or test account that the user
  gives you for this purpose, on their own app, may be typed in by the script; `- trim: start` after signing in
  keeps the sign-in out of the video.
- **`serve` runs a shell command.** Use it only with a command from the user's own project (their `package.json`
  script, their documented start command) or one the user gave you. Never invent one that downloads or installs
  something. There is no switch that stops a script's `serve` from running, so read a script you did not write
  before you check or record it.
- **Never add `--allow-eval`, `eval` steps or `waitFor: { function }` unless the user asks for them.** They run
  code in the page.
- **Mask private things.** Before recording, look at the page for anything that looks like an email address, a
  person's name, an account number, a key or a token, and put its CSS selector in `mask`. Tell the user what
  you masked. Masks take CSS selectors only. Ask the user to look at the result before they publish it.
- Do not upload or send the recording anywhere unless the user asks.
- Do not edit the tool's own files. Problems go to https://github.com/macman321/demo-recorder/issues.

## Worked examples

Both record the sample page that ships with the tool, so you can try them as they are.
`{baseDir}/scripts/demo-recorder.sh where` prints the tool's folder. Copy `examples/site` (the page) and
`examples/static-server.mjs` (a tiny web server) from it into an empty folder, and save the scripts there.

### A page in a file

Save as `demo.yaml`:

```yaml
url: site/index.html          # a local .html file, relative to this script
size: 1280x720
theme: dark
output: out/plants            # writes out/plants.mp4 and out/plants.gif
mask: [".email"]              # the address in the corner is blurred in every frame
gif: { width: 720, fps: 12, maxSizeMB: 3 }

steps:
  - wait: 600ms
  - caption: "Plan your plants in one place"
  - click: "text=Get started"
  - waitFor: ".card >> nth=5"
  - type: { into: "#search", text: "kitchen", delay: 75ms }
  - pause: 1s
  - press: { key: Backspace, times: 7 }
    speed: 2
  - hover: ".card >> nth=2"
  - scroll: { to: "#water" }
  - zoom: { to: "#month", scale: 1.7 }
  - click: "#month"
  - pause: 1.2s
  - zoom: reset
  - pause: 800ms
```

```bash
{baseDir}/scripts/demo-recorder.sh check demo.yaml
{baseDir}/scripts/demo-recorder.sh record demo.yaml
```

Then tell the user: the two files, their sizes and length, and that the email address in the corner was masked.

### A local dev server, started for the recording

Here the start command is `node static-server.mjs site 4173`. In a real project it is the user's own command,
for example `npm run dev`. Save as `served.yaml`:

```yaml
url: http://127.0.0.1:4173
size: 1024x640
output: out/served

serve:
  command: node static-server.mjs site 4173     # runs in this script's folder; stopped when recording ends
  waitOn: http://127.0.0.1:4173                 # polled until it answers
  timeout: 20s

mask: [".email"]

steps:
  - wait: 600ms
  - click: "text=Get started"
  - waitFor: ".card >> nth=5"
  - type: { into: "#search", text: "fern" }
  - pause: 1.2s
```

If something already answers at `waitOn`, nothing is started and that server is used. The server that `serve`
starts is stopped when the recording ends, also when a step fails.

## Limits worth telling the user

Chromium only. No sound. The video is the size of the viewport (`size`). Native dialogs (`alert`, file pickers)
are not recorded. Pages with heavy 3D can be choppy on machines without a GPU.
