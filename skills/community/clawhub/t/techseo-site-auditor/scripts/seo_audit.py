#!/usr/bin/env python3
"""
TechSEO Auditor — Local-First Technical SEO, Meta, OpenGraph & Schema Auditor (Zero Dependencies)

Audits local HTML, Next.js (layout.js/page.js/tsx), robots.txt, and sitemap.xml offline:
  - SEO-001 (HIGH): Missing or poorly sized <title> / metadata.title (target 30-60 chars)
  - SEO-002 (HIGH): Missing or poorly sized meta description (target 110-165 chars)
  - SEO-003 (HIGH): Missing or multiple <h1> tags on a single page (target exactly 1 H1)
  - SEO-004 (MEDIUM): Missing OpenGraph metadata (og:title / og:image / openGraph)
  - SEO-005 (MEDIUM): Missing robots.txt or sitemap.xml / sitemap.js in project root/public
  - SEO-006 (LOW): Missing JSON-LD structured data (application/ld+json) or canonical link

Usage:
  python scripts/seo_audit.py --path .
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__", "dist", "build", "out"}
PAGE_EXTS = {".html", ".htm", ".jsx", ".tsx", ".js"}

HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
NEXT_TITLE_RE = re.compile(r"""title\s*:\s*['"`]([^'"`]+)['"`]""")
HTML_DESC_RE = re.compile(r"""<meta[^>]+name=['"]description['"][^>]+content=['"]([^'"]+)['"]""", re.IGNORECASE)
NEXT_DESC_RE = re.compile(r"""description\s*:\s*['"`]([^'"`]+)['"`]""")
H1_RE = re.compile(r"<h1\b", re.IGNORECASE)

PENALTIES = {"HIGH": 15, "MEDIUM": 8, "LOW": 4}
ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def audit_seo(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")

    findings: List[Dict[str, Any]] = []
    pages_checked = 0
    has_robots = False
    has_sitemap = False
    has_og = False
    has_jsonld = False
    has_title = False
    has_desc = False

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            low = fname.lower()
            fp = Path(dirpath) / fname
            if low in {"robots.txt", "robots.js", "robots.ts"}:
                has_robots = True
            if low in {"sitemap.xml", "sitemap.js", "sitemap.ts"}:
                has_sitemap = True

            is_target_page = (
                fp.suffix.lower() in {".html", ".htm"}
                or low in {"page.js", "page.jsx", "page.tsx", "layout.js", "layout.jsx", "layout.tsx", "index.html"}
            )
            if not is_target_page or fp.name == "seo_audit.py":
                continue

            try:
                text = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            pages_checked += 1
            rel = fp.relative_to(root).as_posix()

            if "og:title" in text.lower() or "opengraph" in text.lower() or "og:image" in text.lower():
                has_og = True
            if "application/ld+json" in text.lower():
                has_jsonld = True

            t_match = HTML_TITLE_RE.search(text) or NEXT_TITLE_RE.search(text)
            if t_match:
                has_title = True
                t_val = re.sub(r"\s+", " ", t_match.group(1)).strip()
                if len(t_val) < 20 or len(t_val) > 65:
                    findings.append({
                        "rule_id": "SEO-001",
                        "severity": "MEDIUM",
                        "file": rel,
                        "issue": f"Title length is {len(t_val)} chars ('{t_val[:45]}...'); optimal is 30-60 chars.",
                        "fix": "Tighten or expand title to 30-60 characters with primary keyword near the front.",
                    })

            d_match = HTML_DESC_RE.search(text) or NEXT_DESC_RE.search(text)
            if d_match:
                has_desc = True
                d_val = re.sub(r"\s+", " ", d_match.group(1)).strip()
                if len(d_val) < 80 or len(d_val) > 170:
                    findings.append({
                        "rule_id": "SEO-002",
                        "severity": "MEDIUM",
                        "file": rel,
                        "issue": f"Meta description is {len(d_val)} chars; optimal is 110-160 chars.",
                        "fix": "Write a compelling 120-160 char meta description summarizing user value + CTA.",
                    })

            if not low.startswith("layout."):
                h1_count = len(H1_RE.findall(text))
                if h1_count == 0:
                    findings.append({
                        "rule_id": "SEO-003",
                        "severity": "HIGH",
                        "file": rel,
                        "issue": "Page is missing an <h1> heading.",
                        "fix": "Add exactly one descriptive <h1> heading containing the page's core keyword.",
                    })
                elif h1_count > 1:
                    findings.append({
                        "rule_id": "SEO-003",
                        "severity": "MEDIUM",
                        "file": rel,
                        "issue": f"Page has {h1_count} <h1> headings (best practice is exactly 1).",
                        "fix": "Keep one primary <h1> and demote secondary headings to <h2>/<h3>.",
                    })

    if pages_checked > 0 and not has_title:
        findings.append({"rule_id": "SEO-001", "severity": "HIGH", "file": "layout / index.html", "issue": "No <title> or Next.js metadata.title detected.", "fix": "Add a descriptive 30-60 char title tag or export const metadata = { title: '...' }."})
    if pages_checked > 0 and not has_desc:
        findings.append({"rule_id": "SEO-002", "severity": "HIGH", "file": "layout / index.html", "issue": "No meta description detected.", "fix": "Add a 120-160 char meta description for search snippets."})
    if pages_checked > 0 and not has_og:
        findings.append({"rule_id": "SEO-004", "severity": "MEDIUM", "file": "layout / index.html", "issue": "No OpenGraph (og:title / og:image / openGraph) social share metadata found.", "fix": "Add OpenGraph title, description, and 1200x630 og:image for rich X/LinkedIn/WhatsApp previews."})
    if not has_robots:
        findings.append({"rule_id": "SEO-005", "severity": "MEDIUM", "file": "public/robots.txt", "issue": "Missing robots.txt (or Next.js app/robots.js).", "fix": "Add robots.txt allowing search crawlers and pointing to your sitemap URL."})
    if not has_sitemap:
        findings.append({"rule_id": "SEO-005", "severity": "MEDIUM", "file": "public/sitemap.xml", "issue": "Missing sitemap.xml (or Next.js app/sitemap.js).", "fix": "Add sitemap.xml / app/sitemap.js so Google discovers all public routes rapidly."})
    if pages_checked > 0 and not has_jsonld:
        findings.append({"rule_id": "SEO-006", "severity": "LOW", "file": "page / layout", "issue": "No JSON-LD structured schema (SoftwareApplication / Organization / FAQPage) detected.", "fix": "Embed a clean application/ld+json schema block for rich Google snippets."})

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "SEO_LAUNCH_READY" if (score >= 85 and counts["HIGH"] == 0) else ("NEEDS_SEO_FIXES" if score >= 60 else "POOR_SEARCH_VISIBILITY")

    return {
        "target": str(root),
        "pages_audited": pages_checked,
        "has_robots": has_robots,
        "has_sitemap": has_sitemap,
        "has_opengraph": has_og,
        "has_jsonld_schema": has_jsonld,
        "technical_seo_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="TechSEO Auditor — Local Technical SEO, Meta, OG & Schema Engine")
    parser.add_argument("--path", default=".", help="Website or Next.js frontend directory to audit")
    args = parser.parse_args()
    try:
        report = audit_seo(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
