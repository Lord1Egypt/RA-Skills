# Artifact checks

Run from the project root on fresh outputs. For a custom GitHub card name enable the byte guard on both commands. Use PNG or JPEG.

```bash
node "$SKILL_DIR/render.mjs" "public/share.html" "share-new.png" --github-card
node "$SKILL_DIR/inspect.mjs" --size 1280x640 --format png --opacity opaque --github-card "share-new.png"
node "$SKILL_DIR/check-contrast.mjs" "public/share.html"
```

```bash
node "$SKILL_DIR/inspect.mjs" --format png --opacity transparent "public/badge.png"
node "$SKILL_DIR/inspect.mjs" --icon "public/favicon.ico" "public/apple-touch-icon.png" "public/icon-192.png" "public/icon-512.png"
```

For a custom ICO, assert the exact frames with `node "$SKILL_DIR/inspect.mjs" --icon --ico-sizes 16,20,24,32,40,48,64,128,256 build/icon.ico`. Without `--ico-sizes`, the usual 16/32/256 minimum remains required.

Use --size to distinguish Next and desktop icon.png. Review overlays, image text, complex backgrounds, ICNS and site integration separately. Contrast sampling uses local HTML and CSS with scripts disabled.
