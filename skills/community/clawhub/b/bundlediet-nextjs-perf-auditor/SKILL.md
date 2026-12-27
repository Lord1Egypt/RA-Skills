---
name: bundlediet-nextjs-perf-auditor
description: Audit Next.js and React repositories offline for heavy dependencies (moment, lodash), static imports of charts/PDF libs, barrel imports, unused npm packages, and raw img tags with estimated KB savings.
---

# BundleDiet — Next.js & React Bundle Bloat Auditor

Slash First Load JS size and boost Core Web Vitals without guessing. **BundleDiet** scans `package.json` and React/Next.js source files locally to identify heavy dependencies, missing dynamic imports, barrel-file traps, and unused packages.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Shrink a slow Next.js or React production bundle (`0–100 Performance Score` + `estimated_gzipped_kb_savings`).
- Replace heavy legacy packages (`moment`, `lodash`, `jquery`) with zero-overhead native APIs or lightweight alternatives.
- Convert top-level static imports of heavy client libraries (`recharts`, `jspdf`, `tesseract.js`, `monaco-editor`) into lazy `next/dynamic` or on-demand `await import()` calls.

---

## Step 1: Run the Deterministic Bundle Auditor

```bash
python scripts/bundle_audit.py --path .
```

Review `performance_score`, `estimated_gzipped_kb_savings`, `unused_dependencies`, and every `file:line` finding.

---

## Step 2: Apply High-Impact Optimizations

1. **`BND-001` (Heavy Deps):** Swap `moment` → `Intl.DateTimeFormat`/`dayjs`, `lodash` → native ES6, `uuid` → `crypto.randomUUID()`.
2. **`BND-002` (Dynamic Loading):** Move heavy charting/PDF/OCR imports behind `next/dynamic({ ssr: false })` or button-click `await import(...)`.
3. **`BND-003` / `BND-004` / `BND-005`:** Replace wildcard barrel imports with named imports, remove unused npm packages, and upgrade hero `<img>` tags to `next/image`.
4. Re-run `python scripts/bundle_audit.py --path .` to confirm `LEAN_AND_FAST` (`>= 85/100`).
