# Rendering

Use `node "$SKILL_DIR/render.mjs" --help` for current flags and budgets. Body capture follows the rendered box. For fixed art set CSS dimensions. A viewport-filling body can leave whitespace. Use a unique selector for a component or full-page capture for scrolling content.

```sh
node "$SKILL_DIR/render.mjs" chart.html chart.png --selector "#chart" --wait-for "[data-ready]"
node "$SKILL_DIR/render.mjs" https://example.com page.webp --full --quality 82
node "$SKILL_DIR/render.mjs" mark.svg mark.png --width 1024 --transparent
```

Choose a visible readiness signal for dynamic pages. Network idle cannot establish canvas or video readiness. Reduce area or density on budget failures. Use --optimize when smaller output matters more than exact pixels, then review gradients and fine text.

A nonzero exit can leave a previous file or diagnostic capture. Use --allow-missing only for an explicitly accepted partial image. Check CSS backgrounds and favicon assets visually.
