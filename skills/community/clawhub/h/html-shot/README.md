# html-shot

> Turn HTML, SVG or a URL into PNG/JPEG/WebP, and build favicon and app-icon sets.

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/rockbenben/aishort-skills/blob/main/LICENSE) [![365 Open Source Plan #030](https://img.shields.io/badge/365%20Open%20Source%20Plan-%23030-1f6feb)](https://github.com/rockbenben/365opensource)

[中文文档](README.zh.md)

![html-shot renders an HTML design into an image](https://raw.githubusercontent.com/rockbenben/aishort-skills/main/assets/html-shot/hero.png)

Install with `clawhub install html-shot` or copy the complete skill. Use Node ≥20.9 on Windows, macOS or glibc Linux. In the skill directory run `npm ci` and point HTML_SHOT_EXECUTABLE at a trusted Chromium or run `node node_modules/playwright/cli.js install chromium`.

From your project, set SKILL_DIR to the installation directory. Use a dedicated input folder. Page scripts can read served files and contact the network. See [trust boundaries](references/security.md).

```sh
node "$SKILL_DIR/render.mjs" card.html preview.png --offline
node "$SKILL_DIR/icons.mjs" mark.svg public --preset web
```

For hand-tuned Windows icons, pass repeated `--ico-frame SIZE=SOURCE` options to build the exact ICO frames without a project-specific generation script.

Choose a [template](references/templates.md), [capture mode](references/cli.md) or [icon preset](references/icons.md). Create output directories first. [Inspect the result](references/inspect.md) before replacing an asset. For interactive work or authenticated pages use a browser session.
