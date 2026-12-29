---
name: seo-topical-authority-cluster-internal-link-architect
description: Zero-dependency offline SEO topical-authority cluster, keyword-cannibalization, and hub-and-spoke internal-linking architect. Audits site content maps against 6 deterministic SEO rules (SEO-001 to SEO-006) detecting keyword cannibalization, orphan pages, broken pillar-spoke links, thin content, SERP title/meta truncation, and missing JSON-LD schema plans, and generates Mermaid internal-link diagrams with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# SEO Topical-Authority Cluster & Internal-Link Architect

A production-grade, 100% offline, zero-dependency SEO architecture planner and auditor for content marketers, niche site builders, SaaS growth teams, and AI writers. Audits hub-and-spoke content plans locally to eliminate keyword cannibalization, fix orphan pages, enforce bidirectional pillar-spoke internal links, and prevent SERP title/meta truncation—generating Mermaid link-graph blueprints without paid SEO subscriptions.

## When to Use This Skill

- Before publishing a new blog hub, documentation cluster, or programmatic SEO section.
- When diagnosing why multiple articles on your site are competing against each other for the same keyword (cannibalization).
- To audit internal-link coverage, anchor-text distribution, and SERP title (`<= 60` chars) / meta description (`<= 160` chars) limits in CI.

## Topical SEO & Internal-Link Rule Matrix (SEO-001 to SEO-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `SEO-001` | Keyword Cannibalization Conflict | Critical | Two or more pages targeting the exact same normalized `primary_keyword`. |
| `SEO-002` | Orphan Content Page (`0` Inbound Links) | Critical | Non-pillar content page receiving `0` internal links from any other page in the cluster. |
| `SEO-003` | Broken Hub-and-Spoke Link Loop | High | Spoke page not linking back up to its `pillar_slug`, or pillar page missing links down to its spokes. |
| `SEO-004` | Thin Content or Missing Search Intent | High | Page missing `search_intent` (`informational`, `commercial`, `transactional`) or `word_count < 600` on pillar guides. |
| `SEO-005` | SERP Title / Meta Truncation | Medium | `seo_title > 60` chars or `meta_description > 160` chars (or missing). |
| `SEO-006` | Missing Structured Data (`schema_type`) | Medium | Page missing explicit JSON-LD schema plan (`Article`, `FAQPage`, `HowTo`, `SoftwareApplication`). |

## CLI Usage

### 1. Scaffold a Clean Hub-and-Spoke Content Cluster Plan
```bash
python3 app.py init-demo --out ./seo_cluster/site_plan.json
```

### 2. Audit Topical Cluster & Generate Mermaid Link Graph (0-100 Score)
```bash
python3 app.py audit-site \
  --plan ./seo_cluster/site_plan.json \
  --out ./seo_cluster/report.json \
  --md ./seo_cluster/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Execution:** Zero external crawlers, zero paid SEO API keys, and zero telemetry—unpublished content strategies stay strictly on your machine.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
