# SEO Topical-Authority Cluster & Internal-Link Architect

A zero-dependency, 100% offline topical SEO and hub-and-spoke internal-linking auditor. Detect keyword cannibalization, orphan pages, broken pillar-spoke link loops, thin content, SERP title/meta truncation, and missing JSON-LD schema plans (`SEO-001` to `SEO-006`)—and export Mermaid link graphs.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a clean hub-and-spoke content plan
python3 app.py init-demo --out ./seo_cluster/site_plan.json

# 3. Audit topical cluster & export Mermaid + Markdown report
python3 app.py audit-site --plan ./seo_cluster/site_plan.json --md ./seo_cluster/report.md
```
