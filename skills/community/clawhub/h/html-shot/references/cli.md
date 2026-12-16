# Rendering reference

## Capture modes and pixels

```bash
node "$SKILL_DIR/render.mjs" <local.html|local.svg|file-url|http-url> <output> [options]
```

Create the parent output directory first. Body capture is the default. With no explicit
size, measure the body's rendered box at an initial viewport of 1200×630, growing only
as needed. If viewport-dependent sizing cannot converge, capture the initial viewport
and print a warning. Body overflow is not included. A body with no fixed width fills its
viewport; this is not content-aware auto-cropping.

- Default mode: `--width/--height` set viewport and capture dimensions on the given axes.
- `--selector CSS`: capture one visible element; width/height set its layout viewport only.
  A selector matching several elements is an error; make the selector unique.
- `--full`: capture the full scrollable document; width/height set viewport, not output size.
- If both selector and full are supplied, selector wins with a note.
- Final pixels = CSS capture size × dpr, rounded to whole pixels. Element/full capture uses
  the actual intermediate bitmap's size, so fractional CSS boxes may round by one pixel.
- Render density = max(scale,dpr). Supersampling can alter fine filter/grain appearance;
  use `--scale 1` to compare with a 1× screenshot. Never promise identical pixels across OSes.

## Parameters

Run `node "$SKILL_DIR/render.mjs" --help` for flags, limits and defaults. Use the installed version's help when reproducing a capture.

The pixel budget covers intermediate renders too. A 1200×630 card at scale 2 first renders 2400×1260. If the budget is exceeded, reduce scale or crop before raising limits. For unexpected sandboxed iframe sizes, compare at `--scale 1 --dpr 1` in the same browser and check the frame at delivery size.

Use `--palette` for flat PNG art and inspect gradients after quantization. The four `--colors` choices are CLI presets. JPEG/WebP quality and palette reduction can change pixels. Explicit `--channel` or `--executable` overrides HTML_SHOT_EXECUTABLE.

## Local assets

A throwaway loopback HTTP server serves the input directory first, then the explicit
`--base` or the nearest project `public/`. Relative paths and site-absolute paths therefore
resolve natively; MIME types and UTF-8 headers are supplied for common web resources.
All ancillary files must reside inside those roots. Parent-directory assets outside them
are intentionally unavailable: copy assets into a dedicated render folder or pass a suitable
base directory. Symlink escapes and hidden path segments are refused; `.well-known` is allowed.

Use a narrow asset-only base. Do not choose a home directory or a project containing secrets.
The page can read any non-hidden file within the served roots. The server answers only the
per-run hostname `<random-token>.localhost`, which limits other local clients; it does not
protect those files from the page being rendered. Its responses send
`Referrer-Policy: same-origin`, so that hostname is not passed to other origins.

A `file://` source is treated as a local file and served through the same mechanism. SVG is
wrapped in HTML, uses intrinsic dimensions/viewBox, and preserves aspect ratio when only one
output axis is specified. Width/height without a usable viewBox are used to repair it. Relative
SVG resources still require files under the permitted roots. The helper is not a complete XML
validator and does not resolve DTD entities; export self-contained SVG without custom entities.

## Formats and alpha

Infer PNG/JPEG/WebP from output extension, or select explicitly with `--format`. Be deliberate
if extension and encoded format differ. PNG/WebP can retain alpha; JPEG is flattened on white.
Try palette only for flat artwork and inspect small type/gradients after conversion. For photos,
start with WebP quality 82 or JPEG quality 90 instead of reduced-colour PNG.

Use `inspect.mjs`: it reports dimensions, format, alpha-channel presence, and pixel opacity.
A rounded badge should have non-opaque pixels; an apple-touch icon must be fully opaque.

## Readiness and failures

Wait for page load, then network-idle for at most 10s, fonts, an optional visible marker, and
extra wait. Browser launch, navigation, readiness checks, and capture share the
`--timeout` budget. Service workers are blocked.
Finish finite animations and cancel infinite animations before measurement and capture; this
is a static capture policy, not timeline/frame capture. JS timers, canvas, videos, random data,
and remote content are not guaranteed deterministic. Lazy below-fold images are not force-loaded;
provide a readiness marker after the source has made required content available.

Main-document HTTP errors are fatal. HTTP subresource errors, failed requests, broken decoded
images and uncaught page JS errors print notes and exit nonzero. If a capture is available,
the CLI reports the diagnostic image path. It uses the requested path when it is free
and the filesystem supports atomic creation by hard link. Otherwise it writes a unique
`*.incomplete-*.png` sibling (or the corresponding JPEG or WebP extension). Pass
`--allow-missing` to accept the incomplete capture at the requested path with exit code 0.
The browser's own missing `/favicon.ico` tab-icon request is ignored. Network-idle warnings
do not alone make the run fail.

Playwright can omit network events for `/favicon.ico`. A broken `<img>` still fails the decoded-image check. A missing CSS-only favicon background can go undetected. Avoid interception that hides real favicon images.

A temporary image is encoded beside the target and published only after successful encoding.
Expected failures close Chromium and the local server. Do not expect guaranteed cleanup after
SIGKILL, a machine crash, or an OS/filesystem failure.

## Examples

```bash
node "$SKILL_DIR/render.mjs" card.html preview.png --width 1280 --height 640
node "$SKILL_DIR/render.mjs" card.html preview@2x.png --dpr 2 --offline
node "$SKILL_DIR/render.mjs" chart.html chart.png --selector "#chart" --wait-for "[data-ready]"
node "$SKILL_DIR/render.mjs" logo.svg logo.png --width 1024 --transparent
node "$SKILL_DIR/render.mjs" sheet.html mark.png --selector "#mark" --transparent \
  --style "html,body,.cell{background:transparent!important}"
node "$SKILL_DIR/render.mjs" https://example.com page.webp --full --quality 82
```
