# Icon sets

Use `node "$SKILL_DIR/icons.mjs" --help` to choose a preset or subset. Use responsive square HTML or SVG, or a square raster with enough native resolution. Prefer a self-contained SVG. Passthrough copies it unsanitized.

```sh
node "$SKILL_DIR/icons.mjs" mark.svg public --preset web --pwa --bg "#1b3fd8"
node "$SKILL_DIR/icons.mjs" mark.svg build --preset electron --only ico,icns,png
```

Use `--small` for simpler favicon artwork (one alternate source for 16/32px). For hand-tuned Windows icons, use repeated `--ico-frame SIZE=SOURCE` flags instead:

```sh
node "$SKILL_DIR/icons.mjs" mark.svg build --preset electron --only ico \
  --ico-frame 16=mark-16.svg --ico-frame 20=mark-20.svg \
  --ico-frame 24=mark-24.svg --ico-frame 32=mark-32.svg \
  --ico-frame 40=mark-40.svg --ico-frame 48=mark.svg \
  --ico-frame 64=mark.svg --ico-frame 128=mark.svg --ico-frame 256=mark.svg
```

The ICO contains **exactly** the requested sizes, sorted ascending (1–256px, no duplicates). Each SVG/HTML is rendered at its own square viewport; square local rasters must be at least that size unless `--allow-upscale` is set. Multiple sizes can reuse the same file. Quote paths containing spaces, e.g. `--ico-frame "20=art/small mark.svg"`. No network sources; use `--offline` to block remote subresources. Do not combine with `--small`. The positional master still drives all non-ICO outputs. The PNG-in-ICO frames preserve independent artwork as 8-bit RGBA (even if fully opaque) so their actual format agrees with the 32bpp directory and Windows native decoders; the default ICO keeps small BMP frames for older Windows versions and uses RGBA PNG at 64px and above. Regenerate older ICO files if Windows only shows the small frames. Verify the exact frame list with the [ICO inspector](inspect.md). Inspect actual 16/20/24/32/40px frames on light/dark backgrounds and use the required DPI sizes.

For macOS ICNS, the master drives all frames. The generator retains modern PNG chunks and writes exact 16/32px legacy RGB channel streams with separate alpha masks; the independent decoder regression checks actual pixels, not just the container header. Regenerate affected earlier files with the fixed encoder.

Choose an opaque Apple touch background. Next App Router icons belong in app, PWA files in public. Verify printed URLs against the hosting base and review stale variants separately. Avoid concurrent writers and keep recovery files if rollback fails. [Inspect](inspect.md) the outputs on target platforms.
