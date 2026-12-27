# framecraft API reference

## Video settings (on `<html>`)

| Attribute | Default | Meaning |
|---|---|---|
| `data-width`, `data-height` | 1920, 1080 | Frame size in px. Even numbers. 1080×1920 for vertical, 1080×1080 square. |
| `data-fps` | 30 | Frames per second. 24, 25, 30, 60. `render --fps` overrides. |
| `data-duration` | end of the last clip | Video length. Use it when only tweens set the length. |
| `data-background` | none | Page background colour (or set it on `body`). |
| `data-seed` | 7 | Seed for `Math.random`, `fc.random()` and `fc.noise()`. Change it to reshuffle. |

## Times

Numbers are seconds. Strings: `"1.5"`, `"1.5s"`, `"500ms"`, `"45f"` (frames), `"1:02.5"` (minutes:seconds).

## Clips

| Attribute | Meaning |
|---|---|
| `data-start` | When the element appears, relative to the clip it sits in (or the video). |
| `data-dur` | How long it stays. |
| `data-end` | When it goes, relative to its parent clip (instead of `data-dur`). |

An element with none of these is always there (inside its parent's window). Hidden clips are `display: none`, so
they take no space. Everything timed inside a clip (presets, `data-count`, `data-type`, CSS animations, tweens with a
`scope`) counts from that clip's start.

## Scenes

```html
<main data-scenes data-transition="push-left 0.7 inOutCubic">
  <section class="scene" data-dur="3">...</section>
  <section class="scene" data-dur="4" data-transition="iris 0.8">...</section>   <!-- own way in -->
  <section class="scene" data-dur="2" data-transition="cut">...</section>        <!-- hard cut -->
</main>
```

- Children play one after another. Each needs `data-dur`. `data-start` on the container delays the whole group.
- `data-transition="name seconds [ease]"` on the container is the default way each scene comes in; a scene's own
  `data-transition` overrides it. The first scene has none.
- A transition overlaps the outgoing and incoming scene, so it shortens the total: three 4 s scenes with 0.5 s
  transitions last 11 s.
- `.scene` is `position: absolute; inset: 0; overflow: hidden`. Give each scene a background if the scene behind
  should not show through during a transition.
- The runtime writes `opacity`, `translate`, `scale`, `clip-path`, `filter` and `z-index` on scene elements during a
  transition. Tween the scene's children, not the scene element itself.

| Transition | What happens |
|---|---|
| `fade` | New scene fades in over the old one. |
| `dip` | Old fades out, then new fades in (through the background). |
| `push-left/right/up/down` | New scene pushes the old one out. |
| `slide-*` | New slides over; old dims. `cover-*` is the same without dimming. |
| `whip-*` | Fast push with motion blur at the middle. |
| `wipe-left/right/up/down` | A hard edge travels that way and reveals the new scene. |
| `iris` | Circle opens from the centre. |
| `zoom` | Old grows and fades; new settles from 85 %. |
| `blur` | Old blurs out; new comes in from a blur. |
| `cut` / `none` | No transition, no overlap. |

## Presets

`data-in="name [dur=0.7] [delay=0] [ease]"` plays the entrance `delay` seconds after the element's clip starts.
`data-out="name [dur=0.7] [at] [ease]"` plays the exit; without `at` it ends exactly at the clip's end (the element
needs a clip end: its own `data-dur`, or its scene's). Use `_` to skip a position: `data-out="fade 0.4 _ linear"`.

| Preset | Starts from | Default ease in |
|---|---|---|
| `fade` | opacity 0 | outExpo |
| `rise` / `drop` | 60 px below / above, transparent | outExpo |
| `slide-left` / `slide-right` | 140 px right / left, transparent | outExpo |
| `pop` | scale 0.6, transparent | outBack(1.7) |
| `zoom` | scale 1.25, transparent | outExpo |
| `blur` | blur 18 px, transparent | outExpo |
| `focus` | blur 14 px, scale 1.08, transparent | outExpo |
| `stamp` | scale 2.2, blur 8 px, transparent | outBack(1.3) |
| `swing` | rotated -14°, 40 px down | outBack(1.4) |
| `flip` | rotateX 80° | outExpo |
| `wipe` / `wipe-up` / `iris` | fully clipped | inOutQuart |
| `draw` | SVG stroke undrawn (use on a `path`, `line`, `circle`...) | inOutCubic |

Exits use the same names and move to those values, with `inCubic` by default.

| Attribute | Meaning |
|---|---|
| `data-split="words"` / `"chars"` | Wraps each word (`.fc-word`) or letter (`.fc-char`) in a span. Presets on the element then play per piece. Style pieces with `.title .fc-char:nth-child(n+6)`. |
| `data-stagger="0.05"` | Delay between pieces (default 0.05 s when split). |

## Text helpers

| Attribute | Meaning |
|---|---|
| `data-count="249"` | Counts the text up to 249. `data-count-from` (0), `data-count-at` (0), `data-count-dur` (1.4), `data-decimals` (0), `data-prefix`, `data-suffix`, `data-separator` ("," ; "" for none). |
| `data-type="0.04"` | Types the element's text, seconds per character. `data-type-at` delay; `data-caret` adds a blinking caret. Plain text only. |
| `data-push="1.06"` | Slow zoom from 1 to 1.06 over the element's clip (ambient). Writes the `scale` property. |
| `data-float="10"` | Gentle up-and-down bob of 10 px. Writes the `translate` property. |

## Tweens

```js
fc.tween(targets, props, options)
fc.tween('.card', { y: [80, 0], opacity: [0, 1] }, { at: 1.2, dur: 0.8, ease: 'outExpo', stagger: 0.08 });
fc.tween('#logo', { x: 400 }, { at: 3, dur: 1 });               // from wherever it is at 3 s
```

- `targets`: a selector, an element or a list. With `scope`, the selector is looked up inside the scope.
- `props`: `to` or `[from, to]`. With `[from, to]` the element shows `from` until the tween starts (so it is hidden
  before its entrance). With a bare `to`, it starts from the end of the previous tween on that property, or the
  element's own value.
- `options`: `at` (seconds, relative to the scope's clip, or to the element's own clip without a scope), `dur`
  (0.6), `ease`, `stagger` (number or `{ each, from: 'start'|'end'|'center'|'random'|index }`), `repeat` (extra
  laps), `yoyo` (every other lap runs backwards), `scope`, `format` (for `count`: `{ decimals, prefix, suffix, separator }`).
- Several tweens on one property: the latest one that has started wins.
- Values: numbers (px for `x/y/z`, degrees for rotations), strings with units (`'50%'`, `'2em'`), colours (`#hex`,
  `rgb()`, names, `hsl()`).

| Prop | Writes | Notes |
|---|---|---|
| `x`, `y`, `z` | CSS `translate` | Adds to any `transform` in your CSS (`translate(-50%,-50%)` centring keeps working). |
| `scale`, `scaleX`, `scaleY` | CSS `scale` | Set `transform-origin` in CSS for bars that grow from the bottom. |
| `rotate` | CSS `rotate` | degrees |
| `rotateX`, `rotateY`, `skewX`, `skewY` | `transform` (with perspective 1200 px) | appended to the element's own inline transform |
| `opacity` | `opacity` | |
| `blur`, `brightness`, `saturate`, `grayscale`, `hue` | `filter` | blur in px, hue in degrees |
| `wipe`, `wipeLeft`, `wipeUp`, `wipeDown`, `iris` | `clip-path` | 0 hidden … 1 shown |
| `draw` | stroke dash | 0 … 1 of an SVG shape's length |
| `count` | text | number; formatting via `format` |
| anything else (`backgroundColor`, `letterSpacing`, `borderRadius`, `width`...) | that CSS property | numbers and colours interpolate; other values switch at the end |

### Timelines

```js
fc.timeline('#scene2')                                         // times are relative to #scene2's start
  .tween('.title .fc-word', { y: [90, 0], opacity: [0, 1] }, { dur: 0.7, stagger: 0.06 })   // at 0
  .tween('.underline', { wipe: [0, 1] }, { at: '+=0.2', dur: 0.5 })                     // 0.2 s after the previous ends
  .tween('.subtitle', { opacity: [0, 1] }, { at: '<', dur: 0.5 })                       // with the previous one
  .tween('.badge', { scale: [0, 1] }, { at: '<+=0.15', dur: 0.5, ease: 'outBack(2)' })   // 0.15 s after it starts
  .from('.photo', { scale: 1.3, blur: 10 }, { at: 1.4, dur: 1.2 })                      // from these values to its own
  .set('.flash', { opacity: 1 }, 2.5)                                                   // jump
  .call(() => { /* runs once when 2.6 s is reached */ }, 2.6);
```

Without `at`, a tween starts where the previous one ended (stagger included).

## Easing

`linear`, and `in`/`out`/`inOut` + `Quad Cubic Quart Quint Sine Expo Circ Back Elastic Bounce`: `outExpo`,
`inOutSine`, `outBack(1.6)` (overshoot amount), `outElastic(0.4)` (period), `spring`, `spring(1.5)` (more wobble),
`cubic-bezier(.2,.8,.2,1)`. Defaults: `[from, to]` tweens `outExpo` (or `inCubic` when fading out), bare `to`
tweens `inOutCubic`.

## JavaScript

| Function | Use |
|---|---|
| `fc.onFrame(fn)` | `fn(t, { t, fps, duration })` every frame with the video time. Draw canvas, WebGL, particles here. Make it depend only on `t`. |
| `fc.onFrame('#scene', fn)` | `fn(localT, info, el)` with time counted from that clip's start. |
| `fc.random(seed)` | A seeded random function. `Math.random` is already seeded. |
| `fc.noise(x)` | Smooth noise in -1..1 for organic drift: `fc.noise(t * 0.8) * 20`. |
| `fc.ease(name)` | An easing function `p => value` for your own maths. |
| `fc.split(el, 'words')` | Split text from script; returns the pieces. |
| `fc.clip(el)` | `{ start, end }` of the clip that governs an element, in video seconds. |
| `fc.time()` | Current video time. |
| `fc.parseTime('45f')` | Seconds. |

Timers (`setTimeout`, `setInterval`), `requestAnimationFrame`, `Date`, `performance.now()` and
`Element.animate()` run on the video clock. CSS `@keyframes` and transitions run on their clip's clock: use
`animation-fill-mode: both` so an element is hidden before its delay. Build elements from data in a normal
`<script>`: anything created before the page finishes loading gets its clip and presets like written HTML.
