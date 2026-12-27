# Security

This skill (`v2.0.3`, `会议纪要卡片 · 马甲实战Free` / `Meeting Minutes Visual Cards · Majia Free`) processes user-provided meeting transcripts strictly locally and outputs self-contained SVG, PNG, and optional standalone HTML exporter files.

The PNG conversion script (`scripts/svg2png.py`) uses locally installed headless Chrome / Puppeteer or pre-installed `cairosvg`, and falls back to generating a 100% offline, zero-external-request `<canvas>` HTML exporter when no local renderer is available. It performs **no network requests** and **no runtime package installations**. No data is stored externally or sent to any remote service.

## Reporting

If you find a security issue, please open a GitHub issue or contact the author directly via `m9224@163.com`.
