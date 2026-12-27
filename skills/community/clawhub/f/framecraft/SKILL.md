---
name: framecraft
description: Make videos as code and render them to MP4, WebM, MOV or GIF on the user's own computer with framecraft (free, MIT, no npm dependencies; uses the installed Chrome and ffmpeg). One HTML file is the video; CSS, SVG, canvas and JavaScript run on a virtual clock, so every render is frame-exact and identical. Use when the user asks to make, edit, check or render a video, animation, motion graphic, explainer, product or launch promo, logo sting, title card, lower third, animated chart or data story, code or UI walkthrough, kinetic typography, or a vertical clip with captions, or when a framecraft composition (an HTML file with data-width / data-scenes / fc.tween) is open.
---

# framecraft: write the video as a web page, get the file

A composition is **one HTML file**. The page at time *t* is the frame at time *t*. framecraft injects a runtime
(`window.fc`) that replaces the page's clocks, timers, `requestAnimationFrame`, `Date` and `Math.random` with
virtual, seeded ones, then a headless Chrome steps through the frames and ffmpeg encodes them. Same file in, same
video out. A small edit changes only what it touches.

## Run the engine

The engine ships with this skill (`engine/cli.mjs`). Use whichever works, in this order:

```bash
node <this-skill-folder>/engine/cli.mjs doctor     # path of this SKILL.md's folder
npx -y github:aimwear23/framecraft doctor          # no install, straight from GitHub
```

Below, `framecraft` means either form. `doctor` must show Node 20+, ffmpeg and a Chrome-family browser (Chrome,
Chromium, Edge or Brave; `FRAMECRAFT_CHROME=/path` if it lives somewhere unusual). If one is missing, tell the user
what to install; don't download browsers yourself.

## The loop

1. **Brief.** Read or write `brief.md` (`framecraft init <folder>` makes one with `video.html`): purpose, where it
   plays, length, size, brand colours and fonts, exact words and numbers, beats. Use the user's words and numbers
   exactly; your craft goes into layout and motion, not into extra copy.
2. **Direction.** At the top of the HTML, in a comment, write the look (palette roles, type sizes), the motion
   language (how things enter, hold, leave) and a shot list with times. `references/motion-craft.md` says how.
3. **Key frames first.** Build each scene's main hold as a still layout, then `framecraft still video.html -t 2.5 -o
   f.png` and look at it. Judge it like a poster: one focal point, clear hierarchy, nothing touching the edges.
4. **Animate.** Presets (`data-in`, `data-out`) for supporting elements; `fc.timeline` for anything that matters.
   Recipes for common shots: `references/recipes.md`.
5. **Check.** `framecraft check video.html`: fix every ✖, treat ⚠ as real unless intended. Codes: `references/review.md`.
6. **Review.** `framecraft sheet video.html -o sheet.png` shows 12 moments on one image; open it and the key stills,
   compare each beat with the brief, fix the worst three things, repeat once.
7. **Render.** Draft: `framecraft render video.html -o out/draft.mp4 --scale 0.5`. Final: `framecraft render video.html
   -o out/video.mp4`. Also `.webm`, `.mov`, `.gif`, `--transparent`, `--from/--to` for one part.

For an edit ("make the title blue", "hold the chart longer"), change only that, check, and render again.

## The format in one screen

```html
<!doctype html>
<html data-width="1920" data-height="1080" data-fps="30">   <!-- optional: data-duration, data-background, data-seed -->
<head><style>
  body { background: #0b0f1a; color: #fff; font-family: Inter, "Segoe UI", Arial, sans-serif; }
  .scene { display: grid; place-items: center; }               /* .scene is already absolute and full frame */
</style></head>
<body>
  <main data-scenes data-transition="push-left 0.7">          <!-- children play one after another -->
    <section class="scene" data-dur="3">
      <h1 data-split="chars" data-in="stamp 0.7 0.1" data-stagger="0.05">Launch day</h1>
    </section>
    <section class="scene" data-dur="4" data-transition="iris 0.8">
      <b id="n" data-count="1250" data-prefix="$" data-count-at="0.4">0</b>
      <p data-in="rise 0.6 0.8" data-out="fade 0.3">raised in a week</p>
    </section>
  </main>
  <audio src="music.mp3" data-volume="0.7" data-fade-out="1.5"></audio>
  <script>
    fc.timeline('.scene:nth-child(2)')
      .tween('#n', { scale: [0.6, 1], opacity: [0, 1] }, { at: 0.3, dur: 0.7, ease: 'outBack(1.6)' })
      .tween('#n', { y: -20 }, { at: '+=0.4', dur: 2, ease: 'inOutSine' });
  </script>
</body>
</html>
```

- **Clips:** `data-start`, `data-dur`, `data-end` make an element exist only in that window, relative to the clip it
  sits in. Elements without them are always there. The video ends with its last clip (or `data-duration`).
- **Scenes:** `data-scenes` on a container; every child needs `data-dur`. A transition overlaps two scenes and takes
  its length off the total. Transitions: `fade dip push-* slide-* cover-* wipe-* whip-* iris zoom blur cut`
  (`*` = left/right/up/down).
- **Presets:** `data-in="name dur delay [ease]"` and `data-out="name dur [at] [ease]"` (exit ends at the clip's end by
  default): `fade rise drop slide-left slide-right pop zoom blur focus wipe wipe-up iris flip swing stamp draw`.
  With `data-split="words|chars"` the preset plays per piece, `data-stagger` apart.
- **Text tools:** `data-count` (+ `-from -at -dur`, `data-prefix/suffix/decimals`), `data-type` (seconds per
  character, `data-type-at`, `data-caret`). **Ambient:** `data-push="1.06"` slow zoom over the clip, `data-float="10"` bob.
- **Tweens:** `fc.tween(targets, { prop: to | [from, to] }, { at, dur, ease, stagger, repeat, yoyo, scope })` or
  `fc.timeline(scope).tween(...)` with `at` as seconds, `'+=0.2'`, `'-=0.1'`, `'<'`, `'<+=0.15'`. Props: `x y z scale
  scaleX scaleY rotate rotateX rotateY skewX skewY opacity blur brightness saturate grayscale hue wipe wipeLeft wipeUp
  wipeDown iris draw count` and any CSS property with a number or colour (`backgroundColor`, `letterSpacing`...).
- **Anything else:** `fc.onFrame((t) => ...)` or `fc.onFrame('#scene', (localT) => ...)` to draw canvas, WebGL,
  particles. CSS `@keyframes`, `el.animate()`, timers and `requestAnimationFrame` all follow the virtual clock; CSS
  animations count from their clip's start.

Full reference: `references/api.md`.

## Craft rules that matter most

1. **One hero per moment.** The thing to read is the biggest, brightest and moves most; support is smaller (the hero
   at least 1.5× the next size), dimmer and arrives after it. One key word per line gets the accent colour.
2. **Ease by role.** Entering: decelerate (`outExpo`, `outCubic`, `outBack(1.4)` when it lands with weight). Leaving:
   accelerate (`inCubic`), about two thirds of the entrance time. Moving while visible: `inOutCubic`/`inOutSine`.
   `linear` only for loops and progress bars.
3. **Layer the hero moment:** the main move, a detail that sells it (blur while fast, a glow, a shadow that grows, an
   overshoot), and something slow in the background so no frame is ever frozen.
4. **Hold long enough to read:** about 1 s plus 0.25 s per word after something lands. Offsets of 0.04-0.12 s between
   related pieces; never move everything on the same beat with the same curve.
5. **Hand over, don't spawn.** New things grow out of things already on screen, and scenes push, wipe or carry an
   element across rather than cut to black. A camera push always moves toward what the viewer reads next.
6. **Size for the screen it plays on:** titles 110-200 px and body at least 36 px at 1080p (`check` warns under
   height/30). Keep 6% margins; vertical 9:16 keeps text out of the bottom 20% and the right 12%.
7. **Animate `x/y/scale/rotate/opacity/blur/wipe`,** not `width/top/left`, so motion is smooth and layout stays put.

Deep dives: `references/motion-craft.md`.

## References (read only what the video needs)

| When | Read |
|---|---|
| Any attribute, preset, transition, tween prop, ease name, `fc.*` function | `references/api.md` |
| Direction, timing numbers, hierarchy, colour, type, layouts | `references/motion-craft.md` |
| Ready recipes: title reveals, kinetic type, logo sting, lower third, charts and counters, code typing, UI demo with a cursor, maps and paths, particles, end card | `references/recipes.md` |
| Vertical 9:16, word-by-word captions from a transcript, safe zones | `references/vertical-and-captions.md` |
| Music, voice-over, sound effects, video clips, images, fonts, offline and determinism | `references/media.md` |
| `check` codes, reviewing frames, the critique list, render options and speed | `references/review.md` |
| A finished video in one of 14 looks to learn from: dark tech, clean light, bold editorial, paper cut, blueprint, neon, kinetic typography, retro VHS, whiteboard, glassmorphism, comic book, minimal Swiss, pixel art, data news | `examples/<look>/video.html` (dark tech is `examples/launch-promo/`; kinetic typography is `kinetic-type`, whiteboard is `whiteboard`) |

## Guardrails

- Keep every asset local (fonts, images, audio) next to the HTML so renders work offline and never change.
- Use only assets the user owns or that are free to use; note the source and licence in a `CREDITS.md` beside the video.
- Don't put real people's likeness, other brands' logos or copyrighted characters in a video unless the user owns them.
- Rendering runs locally and costs nothing; nothing is uploaded anywhere.
