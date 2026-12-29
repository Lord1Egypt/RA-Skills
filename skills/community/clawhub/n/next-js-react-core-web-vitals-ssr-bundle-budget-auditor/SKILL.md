---
name: next-js-react-core-web-vitals-ssr-bundle-budget-auditor
description: Zero-dependency offline Next.js and React Core Web Vitals, SSR/RSC boundary, and bundle-budget auditor. Scans frontend repositories read-only (strictly excluding secrets, node_modules, and symlinks) against 6 performance rules (WEB-001 to WEB-006) catching unoptimized <img> tags without width/height, barrel imports bloating JS bundles, synchronous blocking <script> tags, overused 'use client' boundaries, sequential await waterfalls, and missing metadata/alt tags, generating Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Next.js & React Core Web Vitals, SSR & Bundle Budget Auditor

A production-grade, 100% offline, zero-dependency frontend performance auditor for Next.js App Router and React teams. Scans `.tsx`, `.jsx`, `.ts`, and `.js` source trees locally to catch LCP/CLS regressions, barrel-import bundle bloat, unnecessary `'use client'` boundaries, sequential `await` data-fetching waterfalls, and render-blocking `<script>` tags before they hurt Lighthouse scores.

## When to Use This Skill

- Before merging Next.js App Router or React PRs to protect Core Web Vitals (LCP, CLS, INP) and JS bundle budgets.
- When diagnosing slow page loads, bloated client bundles, or sequential server-component `await` waterfalls.
- As a zero-dependency CI/CD frontend performance gate without needing headless Chrome or Lighthouse CI on every PR.

## Core Web Vitals & Bundle Rule Matrix (WEB-001 to WEB-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `WEB-001` | Unoptimized `<img>` Missing Dimensions (CLS/LCP) | High | Raw `<img>` tags missing explicit `width`/`height` attributes or `next/image` optimization. |
| `WEB-002` | Heavy Barrel Import Bundle Bloat | High | Full-library barrel imports (`import _ from 'lodash'`, `import * as Icons from 'lucide-react'`, `import moment from 'moment'`) inflating client JS. |
| `WEB-003` | Render-Blocking Synchronous `<script src=...>` | Critical | External `<script src="...">` without `async` or `defer` (blocks HTML parsing and LCP). |
| `WEB-004` | Unnecessary `'use client'` on Static Component | Medium | Component marked `'use client'` without using any React hooks (`useState`, `useEffect`, `useRef`) or DOM event handlers (`onClick`, `onChange`). |
| `WEB-005` | Sequential `await` Fetch Waterfall | High | Consecutive independent `await fetch(...)` calls on adjacent lines instead of `Promise.all([...])`. |
| `WEB-006` | Missing `alt` Attribute on Images (A11y/SEO) | Medium | `<img>` or `<Image>` tags missing accessible `alt` attributes. |

## CLI Usage

### 1. Audit a Next.js / React Source Directory (0-100 Score)
```bash
python3 app.py audit --path ./src --out ./web_vitals_report.json --md ./web_vitals_report.md
```

### 2. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Static Scan:** Zero network calls, zero npm execution, and zero telemetry.
- **Strict Secret & Symlink Exclusion:** Skips symlinks (`followlinks=False`), `.env*`, `*.pem`, `*.key`, `node_modules`, `.next`, and `.git`.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
