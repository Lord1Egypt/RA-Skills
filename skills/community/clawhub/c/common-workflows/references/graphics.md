# Graphics

SVG is the source of every mark. PNG and ICO are exports of it, made again
whenever the SVG changes.

## The files

| File | What it is | Size |
| --- | --- | --- |
| `assets/icon.svg` | The mark alone, square | `viewBox="0 0 64 64"` |
| `assets/logo.svg` | The mark with the project's name beside it | about 4 to 1, for example `viewBox="0 0 256 64"` |
| `icon.png` | The icon, exported, at the repository's root | 256 by 256 pixels |
| `docs/favicon.ico` | The site's favicon: 16, 32 and 48 pixels in one file | ICO, or `docs/favicon.png` at 48 pixels without `magick` |
| `docs/images/*.png` | Screenshots for the instructions | as taken |
| `docs/images/*.svg` | Labelled diagrams of GUI parts | as drawn |

The favicon is linked from `docs/_includes/head-custom.html`
([../templates/head-custom.html](../templates/head-custom.html)).

## The design

- **The project's own logo comes first.** When there is one, use it, and make only
  the sizes and the favicon that are missing.
- **Original and simple:** one idea from what the project does (a counter, a
  folder, a ruler), drawn from a few basic shapes. Never another project's or
  company's mark.
- **Reads at 16 pixels:** no thin lines (strokes at least 8 units in the
  64-unit icon, which is 2 pixels at 16), no small text, no fine detail, and
  a shape that stays recognizable when it is shrunk. Check it: export a
  16-pixel PNG and look at it enlarged.
- **Enough contrast:** at least 3 to 1 between the mark and its background,
  and at least 4.5 to 1 for the name in the logo. Two colors and white is
  usually enough.
- **Text in the logo** uses a generic font stack
  (`font-family="system-ui, -apple-system, 'Segoe UI', sans-serif"`), so it
  draws the same on every machine.
- Use the graphic-designer and html-css-style-color-guide skills when they are
  installed.

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <rect width="64" height="64" rx="12" fill="#1f4e79"/>
  <circle cx="32" cy="32" r="16" fill="#ffffff"/>
</svg>
```

## Exporting

Use the first tool that works, in this order, from the repository's top
folder.

| Order | Tool | PNG | ICO |
| --- | --- | --- | --- |
| 1 | `magick` (ImageMagick 7) | yes | yes |
| 2 | `rsvg-convert` | yes | no |
| 3 | `inkscape` | yes | no |
| 4 | `npx --yes @resvg/resvg-js-cli` | yes | no |

```shell
# 1. ImageMagick: the PNG and the favicon
magick -background none -density 384 assets/icon.svg -resize 256x256 -depth 8 icon.png
magick -background none -density 384 assets/icon.svg -define icon:auto-resize=48,32,16 docs/favicon.ico

# 2. rsvg-convert
rsvg-convert -w 256 -h 256 -o icon.png assets/icon.svg
rsvg-convert -w 48 -h 48 -o docs/favicon.png assets/icon.svg

# 3. Inkscape
inkscape assets/icon.svg --export-type=png --export-width=256 --export-filename=icon.png
inkscape assets/icon.svg --export-type=png --export-width=48 --export-filename=docs/favicon.png

# 4. resvg through npx
npx --yes @resvg/resvg-js-cli --fit-width 256 assets/icon.svg icon.png
npx --yes @resvg/resvg-js-cli --fit-width 48 assets/icon.svg docs/favicon.png
```

`npx --yes` fetches the package and runs it, so it comes last: say so before
using it.

Without `magick`, the favicon is `docs/favicon.png`; set the link's `href` and
`type` to match ([../templates/head-custom.html](../templates/head-custom.html)).

### Check the size

```shell
magick identify icon.png
node -e "const b = require('fs').readFileSync('icon.png'); console.log(b.readUInt32BE(16) + 'x' + b.readUInt32BE(20))"
```

Either prints `256x256` (`magick identify` also prints more).

## Screenshots

Taken from the running project, for the steps the docs describe. For a page,
serve it as "Getting Started" says, then take the shot with a headless
browser:

```shell
<browser> --headless=new --hide-scrollbars --window-size=1280,800 --screenshot="<absolute path>/docs/images/home.png" http://localhost:8080/
```

| System | `<browser>` |
| --- | --- |
| Windows | `"C:\Program Files\Google\Chrome\Application\chrome.exe"`, or `"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"` |
| macOS | `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"` |
| Linux | `google-chrome`, `chromium` or `microsoft-edge` |

- The path of the picture must be absolute.
- In PowerShell, put `&` before a quoted path to run it.
- Use made-up data in the project before taking the shot, and look at the
  picture: no real name, address or account may show.
- A command line tool's output goes in the docs as a text block, not as a
  picture of text.

## Labelled diagrams

For a GUI part (a panel, a toolbar, a dialog), an SVG in `docs/images/` that
draws the part's outline and marks each control with a numbered circle, with a
legend below or beside it naming each number. Labels at least 12 units high,
in the same font stack as the logo, with the same contrast rules.
