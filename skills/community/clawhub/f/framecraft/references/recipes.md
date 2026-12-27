# Recipes

Each recipe is a working pattern. Copy it, then change sizes, colours and times to fit the direction.

## Title that lands letter by letter

```html
<h1 class="title" data-split="chars" data-in="stamp 0.7 0.1" data-stagger="0.045">Launch day</h1>
```
Softer: `data-in="rise 0.8 0.1"` with `data-stagger="0.03"`. Add a detail: tighten the tracking while it lands.
```js
fc.tween('.title', { letterSpacing: ['0.25em', '-0.03em'] }, { at: 0.1, dur: 1.4, ease: 'outExpo' });
```

## Key word highlight drawn under the text

```html
<p class="line">Ship <span class="key">twice as fast<i class="hl"></i></span></p>
<style> .key { position: relative; color: var(--accent); }
        .hl { position: absolute; left: -4%; right: -4%; bottom: 6%; height: 28%; background: var(--accent); opacity: .25; z-index: -1; } </style>
<script> fc.tween('.hl', { wipe: [0, 1] }, { at: 1.1, dur: 0.45, ease: 'inOutCubic' }); </script>
```

## Kinetic type: words that slam and stack

```html
<section class="scene" data-dur="3" id="k">
  <div class="stack"><b class="w">NO</b><b class="w">MORE</b><b class="w hot">GUESSING</b></div>
</section>
<script>
  fc.timeline('#k')
    .tween('#k .w', { y: [200, 0], rotate: [8, 0], opacity: [0, 1] }, { dur: 0.45, stagger: 0.28, ease: 'outExpo' })
    .tween('#k .hot', { scale: [1, 1.12] }, { at: '+=0', dur: 0.12, yoyo: true, repeat: 1, ease: 'outQuad' })
    .tween('#k .stack', { scale: [1, 1.05] }, { at: 0, dur: 3, ease: 'inOutSine' });   // ambient
</script>
```

## Logo sting (2.5-4 s)

1. Mark draws (`draw` on its SVG paths) or pops in with `outBack`.
2. A light sweep crosses it: a skewed white gradient bar tweened `x: [-600, 600]`, `mix-blend-mode: overlay`.
3. Wordmark slides out from behind the mark (`x: [-60, 0]` with `wipeLeft: [0, 1]`).
4. Hold 1 s with a slow `scale: [1, 1.04]`.

```js
fc.timeline('#sting')
  .tween('#mark path', { draw: [0, 1] }, { dur: 0.9, stagger: 0.1 })
  .tween('#mark', { scale: [0.9, 1] }, { at: '<', dur: 1.1, ease: 'outBack(1.5)' })
  .tween('#sweep', { x: [-700, 700] }, { at: 0.9, dur: 0.7, ease: 'inOutCubic' })
  .tween('#wordmark', { x: [-60, 0], wipeLeft: [0, 1] }, { at: 1.0, dur: 0.7, ease: 'outExpo' })
  .tween('#lockup', { scale: [1, 1.04] }, { at: 1.6, dur: 1.6, ease: 'inOutSine' });
```

## Lower third (name and role)

```html
<div class="l3" data-start="2" data-dur="4">
  <div class="bar"></div><b class="name">Priya Raman</b><span class="role">Head of Product</span>
</div>
<script>
  fc.timeline('.l3')
    .tween('.l3 .bar', { scaleX: [0, 1] }, { dur: 0.5, ease: 'outExpo' })                     /* transform-origin: left */
    .tween('.l3 .name', { x: [-30, 0], wipeLeft: [0, 1] }, { at: 0.15, dur: 0.6 })
    .tween('.l3 .role', { opacity: [0, 1], y: [12, 0] }, { at: 0.35, dur: 0.5 })
    .tween('.l3', { opacity: 0, x: -20 }, { at: 3.6, dur: 0.35, ease: 'inCubic' });
</script>
```

## Bar chart that grows, with a counter

```html
<div class="chart">  <!-- display:flex; align-items:flex-end; gap -->
  <div class="col" style="height: 40%"></div><div class="col" style="height: 65%"></div><div class="col hot" style="height: 92%"></div>
</div>
<b class="big" data-count="92" data-suffix="%" data-count-at="0.9" data-count-dur="1.2">0</b>
<style> .col { transform-origin: bottom; } </style>
<script> fc.tween('.col', { scaleY: [0, 1] }, { at: 0.3, dur: 0.8, ease: 'outBack(1.3)', stagger: 0.12 }); </script>
```
Values from data: build the columns in a script from an array, then tween them. Label each bar under its base;
put the number on the hot bar, not on all of them.

## Line chart that draws

```html
<svg width="1400" height="600" viewBox="0 0 1400 600">
  <path id="line" d="M0 520 C 200 480, 300 300, 500 340 S 900 120, 1400 60" fill="none" stroke="#4fd1c5" stroke-width="8" stroke-linecap="round"/>
  <circle id="dot" r="14" fill="#ffb547" cx="1400" cy="60"/>
</svg>
<script>
  fc.tween('#line', { draw: [0, 1] }, { at: 0.3, dur: 1.8, ease: 'inOutCubic' });
  fc.tween('#dot', { scale: [0, 1] }, { at: 2.1, dur: 0.5, ease: 'outBack(2)' });   /* transform-box: fill-box; transform-origin: center */
</script>
```
To move something along the path, use `fc.onFrame` with `getPointAtLength`:
```js
const path = document.getElementById('line'), dot = document.getElementById('dot'), ease = fc.ease('inOutCubic');
fc.onFrame((t) => {
  const p = Math.min(1, Math.max(0, (t - 0.3) / 1.8));
  const pt = path.getPointAtLength(ease(p) * path.getTotalLength());
  dot.setAttribute('cx', pt.x); dot.setAttribute('cy', pt.y);
});
```

## Code typing in an editor

```html
<div class="editor"><div class="chrome"><i></i><i></i><i></i></div>
  <pre data-type="0.03" data-type-at="0.5" data-caret>const video = await render('promo.html');</pre></div>
```
`data-type` types plain text. For syntax colours, put each token in its own `<span data-type ...>` with increasing
`data-type-at`, or show the full code and reveal lines with `wipe` per line. Highlight a line afterwards with a
tweened `backgroundColor` on that line.

## UI demo with a cursor and a click

```html
<div class="app"> ... <button id="buy">Buy</button> ... </div>
<svg id="cursor" width="44" height="44" viewBox="0 0 24 24"><path d="M3 2l7 19 2.5-7.5L20 11z" fill="#fff" stroke="#000" stroke-width="1.2"/></svg>
<div id="ripple"></div>
<script>
  fc.timeline('#demo')
    .tween('#cursor', { x: [1500, 1180], y: [900, 610] }, { at: 0.6, dur: 1.0, ease: 'inOutCubic' })
    .tween('#cursor', { scale: [1, 0.85] }, { at: '+=0.1', dur: 0.08, yoyo: true, repeat: 1, ease: 'outQuad' })
    .tween('#buy', { scale: [1, 0.95] }, { at: '<', dur: 0.08, yoyo: true, repeat: 1 })
    .tween('#ripple', { scale: [0, 3], opacity: [0.5, 0] }, { at: '<', dur: 0.6, ease: 'outCubic' })
    .tween('#confirm', { y: [40, 0], opacity: [0, 1] }, { at: '+=0.1', dur: 0.6 });
</script>
```
Rebuild the UI in HTML/CSS (sharper than a screenshot). If you must use a screenshot, scale it to the frame and
animate a focus box over it instead of the whole image.

## Map route that draws, with pins

An SVG map (your own or a free one, see `media.md`), a route `path` with `draw`, pins that `pop` when the line reaches
them (time each pin's `at` to the fraction of the path length), and a slow `scale` push toward the destination on a
wrapper `<g>` or `div`.

## Particles, confetti, sparks (canvas)

```html
<canvas id="fx" width="1920" height="1080" style="position:absolute;inset:0"></canvas>
<script>
  const cx = document.getElementById('fx').getContext('2d');
  const rnd = fc.random(3);
  const bits = Array.from({ length: 140 }, () => ({ a: rnd() * Math.PI * 2, v: 300 + rnd() * 700, s: 6 + rnd() * 10, c: ['#ffb547', '#4fd1c5', '#fff'][Math.floor(rnd() * 3)] }));
  fc.onFrame((t) => {
    cx.clearRect(0, 0, 1920, 1080);
    const k = t - 2.0;                      // burst at 2.0 s
    if (k < 0 || k > 2.5) return;
    for (const b of bits) {
      const x = 960 + Math.cos(b.a) * b.v * k, y = 540 + Math.sin(b.a) * b.v * k + 500 * k * k;   // gravity
      cx.globalAlpha = Math.max(0, 1 - k / 2.5);
      cx.fillStyle = b.c; cx.fillRect(x, y, b.s, b.s * 0.6);
    }
  });
</script>
```
Always compute from `t` (never accumulate state between frames): frames may be rendered out of order by several workers.

## Three.js or other WebGL

Load the library from a local file, render one frame inside `fc.onFrame((t) => { ...; renderer.render(scene, camera); })`
with every position computed from `t`, and pass `preserveDrawingBuffer: true` to the renderer. WebGL in headless
Chrome may run on the CPU: keep scenes light and use `--scale 0.5` for drafts.

## End card

The logo's mark carries over from the previous scene (fly it with `x/y/scale`), the call to action rises under it,
the URL or command types into a pill (`data-type`), and a slow `data-push` keeps the last 2 s alive. Hold at least
2.5 s so people can read it.
