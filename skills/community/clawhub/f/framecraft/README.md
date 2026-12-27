# framecraft

**Write a video as one web page. Get a frame-exact MP4.**

framecraft is an agent skill and a tiny video engine for Claude Code, Codex, Cursor and any agent that reads
`SKILL.md`. Your agent writes the video in HTML, CSS, SVG and JavaScript; framecraft plays it on a virtual clock in
the Chrome you already have and ffmpeg turns the frames into a video file. Launch promos, explainers, animated
charts, logo stings, lower thirds, code and UI walkthroughs, vertical clips with captions.

- **Free and MIT.** No account, no fee per video, nothing uploaded. It renders on your computer.
- **Zero npm dependencies.** Node 20+, ffmpeg, and any Chrome-family browser (Chrome, Chromium, Edge, Brave).
- **Same file, same video.** Timers, `requestAnimationFrame`, `Date` and `Math.random` are virtual and seeded, so
  every render is identical and a small edit changes only what it touches.
- **Your agent checks its own work.** `framecraft check` samples the frames and flags text off the edge, text too
  small, overlaps, broken images, script errors and frozen stretches; `still` and `sheet` let it look before it renders.

<p align="center"><img src="docs/demo.gif" width="640" alt="framecraft demo: a wordmark stamps in, code turns into video, a bar chart grows with a counter, and an end card shows the install command"></p>
<p align="center"><i>The demo in <code>examples/launch-promo</code>, rendered by framecraft itself (14 s, 1920×1080, with sound). Thirteen more looks below.</i></p>

## Install the skill

```bash
npx skills add aimwear23/framecraft
```

Or copy this folder into `~/.claude/skills/framecraft/` (Claude Code) or `~/.agents/skills/framecraft/`.

Then ask your agent, for example:

> *"Make a 15-second launch video for our app with framecraft. Dark background, our amber accent, the logo in
> assets/logo.svg, and music under it."*

The agent writes a brief and a shot list, builds the key frames, animates them, runs the checks, looks at a contact
sheet, fixes what's off and renders `out/video.mp4`. Then ask for changes the way you would ask a motion designer:
*"make the title bigger"*, *"hold the chart one more second"*.

## Use the engine yourself

```bash
npx -y github:aimwear23/framecraft doctor                 # checks Node, ffmpeg and Chrome
npx -y github:aimwear23/framecraft init my-video          # starter video.html + brief.md
npx -y github:aimwear23/framecraft check my-video/video.html
npx -y github:aimwear23/framecraft sheet my-video/video.html -o my-video/sheet.png
npx -y github:aimwear23/framecraft render my-video/video.html -o my-video/out/video.mp4
```

Inside a clone, `node engine/cli.mjs <command>` does the same. `npm run demo` renders the example below.

## What a video looks like

```html
<!doctype html>
<html data-width="1920" data-height="1080" data-fps="30">
<head><style>
  body { background: #0b0f1a; color: #fff; font-family: Inter, Arial, sans-serif; }
  .scene { display: grid; place-items: center; }
  h1 { font-size: 170px; margin: 0; }
</style></head>
<body>
  <main data-scenes data-transition="push-left 0.7">
    <section class="scene" data-dur="3">
      <h1 data-split="chars" data-in="stamp 0.7 0.1" data-stagger="0.05">Hello</h1>
    </section>
    <section class="scene" data-dur="3">
      <h1><span data-count="1250" data-prefix="$">0</span></h1>
    </section>
  </main>
  <audio src="music.mp3" data-volume="0.6" data-fade-out="1.5"></audio>
</body>
</html>
```

- **Clips**: `data-start` / `data-dur` make anything appear and disappear on time.
- **Scenes**: `data-scenes` plays sections in order with 10 kinds of transition (push, slide, whip, wipe, iris, zoom, blur...), most in four directions.
- **Presets**: `data-in` / `data-out` with 16 entrances and exits, per word or per letter with `data-split`.
- **Tweens and timelines**: `fc.tween('#card', { y: [80, 0], opacity: [0, 1] }, { at: 1.2, ease: 'outBack(1.6)' })`,
  relative positions (`'+=0.2'`, `'<'`), stagger, yoyo, colours, SVG line drawing, number counting, clip-path wipes.
- **Anything else**: CSS `@keyframes`, Web Animations, canvas, WebGL, three.js through `fc.onFrame(t => ...)`.
- **Sound**: `<audio>` elements are mixed in with start times, trims, volume and fades.
- **Output**: MP4, WebM, MOV (ProRes, with transparency), GIF or a PNG sequence; `--scale 0.5` drafts, `--from/--to`
  parts, parallel workers.

The full reference is in [`references/api.md`](references/api.md); the craft guide the agent follows is in
[`SKILL.md`](SKILL.md) and [`references/`](references).

## Fourteen looks, one engine

Every example below is one HTML file in [`examples/`](examples), rendered by framecraft at 1920×1080. Open the
file to see how it is built, or ask your agent for a video "in the comic book look".

<table>
<tr>
<td width="33%" valign="top"><img src="docs/styles/dark-tech.gif" width="100%" alt="Dark tech: a wordmark stamps in, code becomes video, a chart grows"><br><b>Dark tech</b><br><sub>14 s, with sound · <a href="examples/launch-promo/video.html">launch-promo</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/clean-light.gif" width="100%" alt="Clean light: an invoice card, a cursor clicks Send, a Paid note drops in"><br><b>Clean light</b><br><sub>8.6 s · <a href="examples/clean-light/video.html">clean-light</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/bold-editorial.gif" width="100%" alt="Bold editorial: huge caps slam in on red and cream, hard wipes"><br><b>Bold editorial</b><br><sub>8 s · <a href="examples/bold-editorial/video.html">bold-editorial</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="docs/styles/paper-cut.gif" width="100%" alt="Paper cut: hills slide up, the sun rises, trees pop up into a forest"><br><b>Paper cut</b><br><sub>9 s · <a href="examples/paper-cut/video.html">paper-cut</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/blueprint.gif" width="100%" alt="Blueprint: two gears draw on, then turn in mesh with labels"><br><b>Blueprint</b><br><sub>9 s · <a href="examples/blueprint/video.html">blueprint</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/neon.gif" width="100%" alt="Neon: a glowing LEVEL UP title, a moving grid floor, beat-synced bars and sparks"><br><b>Neon</b><br><sub>8 s · <a href="examples/neon/video.html">neon</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="docs/styles/kinetic-type.gif" width="100%" alt="Kinetic typography: words pop in at speaking pace, BIG fills the frame"><br><b>Kinetic typography</b><br><sub>7.4 s · <a href="examples/kinetic-type/video.html">kinetic-type</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/retro-vhs.gif" width="100%" alt="Retro VHS: tape static, a chrome SUMMER 89 title with colour bleed, scan lines and a timecode"><br><b>Retro VHS</b><br><sub>7.5 s · <a href="examples/retro-vhs/video.html">retro-vhs</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/whiteboard.gif" width="100%" alt="Whiteboard: a marker draws a bulb, a sprout and a tree while labels are written"><br><b>Hand-drawn whiteboard</b><br><sub>9 s · <a href="examples/whiteboard/video.html">whiteboard</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="docs/styles/glassmorphism.gif" width="100%" alt="Glassmorphism: frosted cards with stats float over drifting colour blobs"><br><b>Glassmorphism</b><br><sub>8 s · <a href="examples/glassmorphism/video.html">glassmorphism</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/comic-book.gif" width="100%" alt="Comic book: panels slam in, a POW burst shakes the page, a speech bubble types"><br><b>Comic book</b><br><sub>7.5 s · <a href="examples/comic-book/video.html">comic-book</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/minimal-swiss.gif" width="100%" alt="Minimal Swiss: a strict grid, red block, Form follows function and three numbered principles"><br><b>Minimal Swiss</b><br><sub>7.4 s · <a href="examples/minimal-swiss/video.html">minimal-swiss</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><img src="docs/styles/pixel-art.gif" width="100%" alt="Pixel art: an original robot walks and hops to collect gems on a dusk stage"><br><b>Pixel art</b><br><sub>7.5 s · <a href="examples/pixel-art/video.html">pixel-art</a></sub></td>
<td width="33%" valign="top"><img src="docs/styles/data-news.gif" width="100%" alt="Data news: a LIVE lower third, a line chart that draws with a riding value label, a ticker"><br><b>Data news</b><br><sub>8.5 s · <a href="examples/data-news/video.html">data-news</a></sub></td>
</tr>
</table>

What each one shows off:

- **Dark tech**: scenes, transitions, typing, counters and mixed audio.
- **Clean light**: a UI demo with a cursor, a click and a colour change.
- **Bold editorial**: kinetic type and hard wipes.
- **Paper cut**: layered shapes, elements built from data, elastic easing.
- **Blueprint**: SVG drawn on line by line; gears driven by `fc.onFrame`.
- **Neon**: glow, 3D perspective, beat timing and canvas sparks.
- **Kinetic typography**: words timed like speech, sizes that follow meaning.
- **Retro VHS**: seeded tape static, colour bleed, glitch hits and a running timecode.
- **Hand-drawn whiteboard**: a marker that follows each stroke as it draws, handwriting reveals.
- **Glassmorphism**: frosted glass (`backdrop-filter`), a ring chart and floating cards.
- **Comic book**: halftone panels, a jagged burst, a page shake and a speech bubble.
- **Minimal Swiss**: a strict 12-column grid, drawn rules and calm quartic easing.
- **Pixel art**: a whole game scene drawn on a 320×180 canvas with a built-in bitmap font.
- **Data news**: a live lower third, a chart with a value riding its tip, a ticker and a clock.

Render any of them: `node engine/cli.mjs render examples/comic-book/video.html -o out/comic.mp4`.

## How it works

1. `engine/runtime.js` is injected into the page before its own scripts. It replaces the clocks with a virtual one
   and exposes `window.fc`.
2. `engine/chrome.mjs` starts your browser headless and talks to it over the DevTools protocol through a pipe.
3. For each frame, the renderer sets the time (`fc.__seek(t)`): timers and animation frames run up to `t`, clips
   show or hide, CSS animations and transitions are set to their clip's time, tweens are computed, and video
   elements are seeked. Then it takes a screenshot.
4. `engine/ffmpeg.mjs` encodes the screenshots, joins the parts from parallel workers and mixes the audio.

## Requirements

- Node.js 20 or newer
- ffmpeg on your PATH (or `FRAMECRAFT_FFMPEG=/path/to/ffmpeg`)
- Chrome, Chromium, Edge or Brave (or `FRAMECRAFT_CHROME=/path/to/browser`)

## Tests

```bash
npm install     # jsdom, only for the tests
npm test
```

## License

MIT © 2026 
