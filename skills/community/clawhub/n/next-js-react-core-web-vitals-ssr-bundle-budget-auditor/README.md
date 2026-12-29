# Next.js & React Core Web Vitals, SSR & Bundle Budget Auditor

A zero-dependency, 100% offline frontend performance auditor for Next.js App Router and React repositories. Catch unoptimized `<img>` tags missing dimensions (CLS/LCP risk), heavy barrel imports inflating JS bundles, render-blocking `<script>` tags, unnecessary `'use client'` boundaries, sequential `await fetch()` waterfalls, and missing `alt` attributes (`WEB-001` to `WEB-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Audit your frontend source directory
python3 app.py audit --path ./src --out ./web_vitals_report.json --md ./web_vitals_report.md
```
