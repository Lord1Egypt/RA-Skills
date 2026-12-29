# HTML visual templates

These are platform-neutral starting points for visual content. They use plain HTML and CSS, carry no personal names, no external assets, and no remote fonts. Every template passes `tools/design-lint.mjs` and the browser checks in `tools/render.mjs`.

| Template | Language | Recommended size | Export |
|---|---|---|---|
| `social-cover.html` | English | 1080 x 1350 px | PNG |
| `carousel-slide.html` | English | 1080 x 1350 px | PNG per slide |
| `pitch-slide.html` | English | 1280 x 720 px | PNG or PDF |
| `report.html` | English | A4 print, screen 1200 px audit | PDF |
| `id/social-cover.html` | Indonesian | 1080 x 1350 px | PNG |
| `id/carousel-slide.html` | Indonesian | 1080 x 1350 px | PNG per slide |
| `id/pitch-slide.html` | Indonesian | 1280 x 720 px | PNG or PDF |
| `id/report.html` | Indonesian | A4 print, screen 1200 px audit | PDF |

## Use

Copy a template before editing, replace every `[fill in: ...]` or `[isi: ...]` marker with a sourced fact, and keep the source line visible. Then check and render:

```text
node tools/design-lint.mjs templates/html/social-cover.html --strict
node tools/render.mjs templates/html/social-cover.html --check --width 1080 --height 1350
node tools/render.mjs templates/html/social-cover.html --out cover.png --width 1080 --height 1350
node tools/render.mjs templates/html/report.html --out report.pdf --format pdf
node tools/render.mjs templates/html/pitch-slide.html --out slide-01.png --width 1280 --height 720
```

The carousel and pitch deck templates are reusable single-frame slides. Duplicate the file or the main frame for each slide, and change the slide counter. Do not add a personal name, logo, or external image unless the campaign has the right to use it. Render output stays local; nothing is published.

## Checks

`tests/templates.test.mjs` runs static design lint on every template, verifies that placeholder markers exist and personal names or remote assets are absent, and runs browser checks at the recommended viewport when a Chromium-family browser is installed. Browser checks skip otherwise.
