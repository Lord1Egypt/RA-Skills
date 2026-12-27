---
name: techseo-site-auditor
description: Local technical SEO auditor for HTML, React, and Next.js sites — checks title/meta length, H1 hierarchy, OpenGraph social cards, robots.txt, sitemap.xml, and JSON-LD schema with a 0-100 SEO Score.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# TechSEO Auditor — Technical SEO, Meta & Schema Engine

Audit any HTML or Next.js website locally before launch so Google, LinkedIn, X, and WhatsApp index and preview your pages cleanly.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a website or Next.js app for **technical SEO gaps** (`0–100 Technical SEO Score`).
- Verify `<title>` (30–60 chars), meta description (110–160 chars), single `<h1>` per page, OpenGraph (`og:image`), `robots.txt`, `sitemap.xml`, and **JSON-LD structured data**.

---

## Step 1: Run the Deterministic Technical SEO Scanner

```bash
python scripts/seo_audit.py --path .
```

Review `technical_seo_score`, `verdict`, and every flagged file.

---

## Step 2: Apply Exact Technical SEO Fixes

1. Fix `HIGH` issues first (`SEO-001` title, `SEO-002` description, `SEO-003` missing/duplicate `<h1>`).
2. Add **OpenGraph** metadata (`og:title`, `og:description`, `og:image`), **`robots.txt`**, **`sitemap.xml` / `app/sitemap.js`**, and a valid **JSON-LD** `SoftwareApplication` / `Organization` script block.
3. Re-run `python scripts/seo_audit.py --path .` to confirm `SEO_LAUNCH_READY` (`>= 85/100`).

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline read-only HTML/meta/SEO static auditor.




