# Logo formats, sizes and dark mode

Condensed from the Proofscene guides: logo file formats, logo sizes and dark mode logos
(https://proofscene.com/guides/logo-file-formats/?ref=skill-logo-finder,
https://proofscene.com/guides/logo-sizes/?ref=skill-logo-finder,
https://proofscene.com/guides/dark-mode-logo/?ref=skill-logo-finder).

## Which file goes where

| Job | Use | Why |
|---|---|---|
| Website header, app | SVG | Sharp on every screen and small to load |
| Documents, slides, email signature | Transparent PNG | Keeps its clear background everywhere |
| Sending artwork to a printer | Vector PDF or EPS | No fixed resolution; prints sharp at any size |
| Fast websites | WebP | Transparent, smaller than PNG |
| Browser tab | favicon.ico plus PNG and SVG icons | The classic icon and the modern ones |
| Laser and vinyl cutters | SVG or DXF | Outlines only |

- Vector (SVG, PDF, EPS, AI) stays sharp at any size. Pictures (PNG, JPG, WebP) have a fixed number of pixels.
- PNG, SVG and WebP keep a transparent background. JPG never does: it always has a background.
- A complete set: a vector master, a transparent PNG and a white version for dark backgrounds.

## Pixel sizes

| Slot | Size |
|---|---|
| Website header, wide logo | About 400 x 100 px on desktop, 160 x 40 px on mobile, or an SVG |
| Website header, square logo | About 100 x 100 px on desktop, 60 x 60 px on mobile |
| Logo in the page's structured data | At least 112 x 112 px, looking right on white (Google Search Central) |
| High-resolution screens | Twice the displayed size, or an SVG |
| Social profile picture | Square, 320 to 720 px a side; one 1024 x 1024 px master covers them all |
| Email signature | Shown 100 to 300 px wide and 30 to 100 px tall; upload at double size; under 50 KB where you can |
| Favicon set | favicon.ico (16 to 256 px inside), 180 x 180 apple-touch-icon, 192 and 512 px manifest icons |
| Print | Vector, or 300 pixels for every inch printed (a 1,024 px PNG prints about 3.4 in wide) |

How wide each PNG prints at 300 dpi: 512 px to 1.7 in (43 mm), 1,024 px to 3.4 in (87 mm), 2,048 px to 6.8 in
(173 mm), 4,096 px to 13.7 in (347 mm).

Make every size from one vector master: enlarging a picture only makes its pixels bigger.

## Dark mode

| Background | Version that reads best |
|---|---|
| White or light gray | The original colors |
| Black or dark gray | All white, or a light two-tone |
| A strong brand color | All white |
| Photos and video | All white, with a soft shadow on busy pictures |

Three ways to show the right version on a website:

1. Both files in a `<picture>`, chosen by the reader's color scheme:

```html
<picture>
  <source srcset="/logos/acme.com-white.svg" media="(prefers-color-scheme: dark)">
  <img src="/logos/acme.com.svg" alt="Acme logo" width="200" height="50">
</picture>
```

2. An inline one-color SVG with `fill="currentColor"`: it takes the text color around it, so a light text color in
   dark mode brings a light logo (`scripts/svg_recolor.py --color currentColor`).
3. CSS on a one-color logo image: `filter: brightness(0) invert(1);` turns it white. It turns every color white,
   so use it for one-color logos only.

A site with its own theme switch swaps the logo with the same class that switches the theme. An SVG can also carry
its own `@media (prefers-color-scheme: dark)` style for its fills.

Check the logo on the real dark background, not only on pure black: dark gray sits closer to mid-tones. Thin lines
and small text need the strongest contrast; white is the safe choice for them.

## Alt text and size attributes

- `alt="<Company> logo"`; when the logo is a link home, `alt="<Company> home"`.
- Always set `width` and `height` (from the SVG viewBox or the PNG size) so the page does not jump while it loads.
