# Icon sets

Use `node "$SKILL_DIR/icons.mjs" --help` to choose a preset or subset. Use responsive square HTML or SVG, or a square raster with enough native resolution. Prefer a self-contained SVG. Passthrough copies it unsanitized.

```sh
node "$SKILL_DIR/icons.mjs" mark.svg public --preset web --pwa --bg "#1b3fd8"
node "$SKILL_DIR/icons.mjs" mark.svg build --preset electron --only ico,icns,png
```

Use --small for simpler favicon artwork. Choose an opaque Apple touch background. Next App Router icons belong in app, PWA files in public. Verify printed URLs against the hosting base and review stale variants separately. Avoid concurrent writers and keep recovery files if rollback fails. [Inspect](inspect.md) the outputs on target platforms.
