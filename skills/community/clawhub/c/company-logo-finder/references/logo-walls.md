# Logo walls: customer, partner and integration logos

A "trusted by" wall works when no logo shouts louder than another. The usual mistake is giving every logo the same
height: a wide wordmark then looks huge and a square mark looks tiny.

## Equal visual weight

Give every logo the same area, not the same height. For a logo with aspect ratio `r = width / height` and a base size
`H` (the height a square logo gets):

```
width  = H * sqrt(r)
height = H / sqrt(r)
```

| Logo | Ratio | At H = 32 |
|---|---|---|
| Square mark | 1 | 32 x 32 px |
| Wordmark | 4:1 | 64 x 16 px |
| Very wide wordmark | 8:1 | 91 x 11 px (cap it with `--max-width`) |
| Tall mark | 1:2 | 23 x 45 px |

`scripts/logo_wall.py` reads each file's true size (SVG viewBox, PNG, JPG, GIF, WebP) and prints the sizes as HTML,
CSS, a React component or JSON:

```bash
python3 scripts/logo_wall.py public/logos/*.svg public/logos/*.png --height 32 --format react --grayscale
```

Then look at the result: a logo with a lot of empty space inside its file (padding in the viewBox) looks small. Trim
that padding, or nudge its size by hand.

## Layout

- One row of 4 to 6 logos on desktop; let it wrap on phones (`flex-wrap: wrap`) rather than shrinking the logos.
- Center the logos vertically (`align-items: center`) so marks of different heights line up on their middles.
- Space them by at least half a logo height; the script uses 0.75 x `--height` between rows and twice that across.
- One color for all (`--grayscale`, or white versions on a dark band) reads calmer than a mix of brand colors.
  Bring the color back on hover.
- Use the light version (`light: true` from the finder, or `svg_recolor.py --color white`) on dark bands.

## Accessibility

- Each logo gets `alt="<Company> logo"`; the list gets a label such as `aria-label="Trusted by"`.
- Logos that link to a case study get the link text in `alt` ("Acme case study").
- Respect `prefers-reduced-motion` for any marquee or fade (the script's grayscale hover does).
- Keep `width` and `height` on every image so the wall does not shift while it loads.

## Getting the files

- With a key: `scripts/find_logo.py --site <host> --out public/logos --prefer svg` for each company.
- Without one: the Logo Wall Maker builds a wall from a list of websites:
  https://proofscene.com/tools/logo-wall-maker/?ref=skill-logo-finder
