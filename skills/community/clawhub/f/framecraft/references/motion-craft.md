# Motion craft: what makes a code-made video look designed

## Write the direction before the code

Put this comment at the top of `video.html` and keep it true as you build:

```
DIRECTION
Look: <background, 1 accent for emphasis only, 1 support colour, muted text colour>
Type: <family, title size, body size, weights>
Motion: <how things enter / hold / leave; the one signature move of this video>
Ambient: <what keeps moving slowly the whole time>
Shots
  0.0-2.8  <what the viewer reads> | <main move> | <how it hands over>
  ...
```

Start from what the user gave (brand kit, logo, earlier videos, a reference they like). Decide the rest yourself
and keep it consistent: one look per video.

## Hierarchy

- **One hero per moment.** Biggest, brightest, most motion. At least 1.5× the size of the next thing. Three size
  levels at most on screen.
- **Lead the eye in order.** Hero lands → 0.2-0.4 s later its key word gets the accent (colour, underline wipe,
  weight) → support arrives. When focus moves, dim what is no longer the point (opacity 0.35-0.5, or blur 4-6 px).
- **Colour roles are strict.** Accent marks the one thing that matters. Body text in the ink colour, secondary in a
  muted grey. If everything is accent, nothing is.

## Timing numbers that work

| Thing | Time |
|---|---|
| Small element entering | 0.4-0.6 s |
| Title, card, hero entering | 0.6-0.9 s |
| Exit | 60-70 % of its entrance |
| Stagger between letters / words / items | 0.03-0.05 / 0.06-0.1 / 0.08-0.15 s |
| Hold after text lands | 1 s + 0.25 s per word |
| Scene transition | 0.5-0.9 s (whip 0.35-0.5 s) |
| Counter running up | 1-1.8 s, `outCubic` so it settles |
| Logo sting | 2.5-4 s total |
| Social clip hook | the point is on screen by 1.5 s |

Contrast is what reads as "designed": fast in, slow settle; a quick move next to a slow drift; a hold before the next
beat. Everything at one speed with one curve reads as a slideshow.

## Easing by role

| Role | Ease |
|---|---|
| Arrives and stops | `outExpo`, `outQuart`, `outCubic` |
| Arrives with weight / bounce | `outBack(1.3-2)`, `spring` |
| Leaves | `inCubic`, `inQuart` |
| Travels while visible, camera moves | `inOutCubic`, `inOutSine` |
| Ambient drift | long `inOutSine` (whole scene length) |
| Loops, progress bars, tickers | `linear` |

## Three layers on every key moment

1. **Main move**: the title rises, the card flies in.
2. **Detail that sells it**: blur that clears as it slows (`blur: [12, 0]`), a slight overshoot, a glow that blooms,
   letter spacing that tightens (`letterSpacing: ['0.2em', '-0.02em']`), a shadow that grows on landing, a ring or a
   few particles on impact.
3. **Ambient**: a glow drifting across the whole scene, `data-push` on a background, `fc.noise` wobble on a
   decoration. No sampled frame should be identical to the next for more than 2.5 s (`check` flags it).

## Continuity

- **Things come from things.** A dot grows into the card; the underline slides over and becomes the next divider;
  the clicked button expands into the next screen; the logo's mark becomes the end card's mark. Fly an element from
  one place to another with a tween on `x/y/scale` instead of fading one out and another in.
- **Plant the next thing early**, small or dim, so the next beat is a reveal, not an appearance.
- **Camera moves mean "look here".** Push (`scale` on a scene wrapper) only toward what the viewer reads next. To
  leave a scene, move sideways (push, whip, wipe) or carry an element across.

## Layout

- Margins: 6 % of the width on each side (115 px at 1920). Nothing important touches the edge.
- Titles 110-200 px, subtitles 48-64 px, body and labels 36-44 px at 1080p. Scale with the frame for other sizes.
- Line length under ~28 characters for titles, ~45 for body. Break lines by meaning, not by width.
- Use CSS grid and flex for layout, `position: absolute` for things that fly around.
- Fonts: system stacks look different on every computer. For brand work, put the font files beside the video and
  load them with `@font-face` (see `media.md`).

## Looks that are quick to get right

Each look has a finished example in `examples/<look>/video.html` (dark tech is `launch-promo`): read it before building in that look.

| Look | Recipe |
|---|---|
| Dark tech | near-black navy, faint 80 px grid, one warm accent, blurred glows, monospace labels |
| Clean light | off-white, black type, one saturated accent, soft shadows (`0 30px 60px rgba(0,0,0,.12)`) |
| Bold editorial | huge condensed caps, two flat colours, hard wipes, no gradients |
| Paper cut | warm paper colour, stacked shapes with offset shadows, `swing` and `pop` entrances |
| Blueprint | blue background, white 1-2 px lines, `draw` on every line, monospace labels |
| Neon | black, saturated magenta/cyan, `text-shadow` glow, `brightness` pulses on the beat |
| Kinetic typography | one or two colours, word size follows meaning (key word 3× the rest), words land at speaking pace (~0.35 s a word), `spring` and `outBack` |
| Retro VHS | sunset gradient, chrome text (gradient clipped to text), red/cyan copies offset for colour bleed, scan lines, a rolling bright band, monospace on-screen display, `fc.noise` jitter |
| Hand-drawn whiteboard | off-white board, round-capped 7-9 px strokes with `draw`, text revealed with `wipe` (linear), a pen that follows `getPointAtLength` |
| Glassmorphism | dark base with big blurred colour blobs that drift, cards at white 12 % with `backdrop-filter: blur()` and a 1-2 px light border, slow floating |
| Comic book | halftone dots (`radial-gradient` pattern), thick black borders with hard offset shadows, flat primaries, caps with a text stroke, burst shapes, page shake on impact |
| Minimal Swiss | white, black and one red, a visible 12-column grid, flush-left text, rules that draw, `outQuart`/`inOutQuart`, no bounce or blur |
| Pixel art | draw on a small canvas (320×180) scaled up with `image-rendering: pixelated`, a limited palette, a bitmap font, stepped animation (8 fps walk cycles) |
| Data news | navy and white with a red accent, LIVE badge, lower third, a chart with a value label riding its tip, a scrolling ticker, tabular numbers; label sample data as such |

## Common mistakes

- Text on screen too short to read, or so long the viewer waits.
- Everything fades. Use direction and scale; fades are for support.
- A transition between every beat. Many beats can live in one scene.
- Zooming into empty space to change scene.
- Effects crossing the hero (rings, particles over the words).
- Extra copy the user didn't ask for. Use their words exactly.
