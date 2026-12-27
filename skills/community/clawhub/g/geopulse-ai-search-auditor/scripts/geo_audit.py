#!/usr/bin/env python3
"""
GEO-Pulse — AI Search (ChatGPT, Perplexity, Claude, Google AI Overviews) Visibility Auditor
Zero-dependency Python 3 analyzer that inspects website HTML, robots.txt, and llms.txt locally
for AI crawler access (GPTBot, PerplexityBot, ClaudeBot, OAI-SearchBot), JSON-LD structured
schema (FAQPage, Organization, Product, Article), citable statistics/facts density,
answer-first heading structure, and llms.txt presence. Outputs a 0-100 GEO Visibility Score.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "anthropic-ai"]
SCHEMA_TYPES = {"FAQPage", "Organization", "Product", "SoftwareApplication", "Article", "HowTo", "LocalBusiness"}
STAT_FACT_RE = re.compile(r"(?:\b\d+(?:\.\d+)?%|\$\d[\d,]*(?:\.\d+)?|\b\d{1,3}(?:,\d{3})+\b|\b(?:according to|study|benchmark|survey|report)\b)", re.IGNORECASE)
QUESTION_HEADING_RE = re.compile(r"<h[23][^>]*>[^<]*(?:\?|how to|what is|why |best |vs\.|guide)[^<]*</h[23]>", re.IGNORECASE)


def check_robots_txt(robots_path: Path) -> tuple[bool, list[str]]:
    if not robots_path.is_file():
        return False, []
    text = robots_path.read_text(encoding="utf-8", errors="replace")
    blocked: list[str] = []
    current_agents: list[str] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("user-agent:"):
            agent = line.split(":", 1)[1].strip()
            current_agents = [agent]
        elif low.startswith("disallow:"):
            val = line.split(":", 1)[1].strip()
            if val == "/":
                for ag in current_agents:
                    if ag == "*":
                        blocked.append("* (all crawlers)")
                    else:
                        for bot in AI_BOTS:
                            if bot.lower() == ag.lower() and bot not in blocked:
                                blocked.append(bot)
    return True, blocked


def audit_geo(target: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    root = target if target.is_dir() else target.parent

    # 1. Check robots.txt for AI crawler blocks
    robots_exists, blocked_bots = check_robots_txt(root / "robots.txt")
    if blocked_bots:
        findings.append({
            "rule_id": "GEO-001",
            "severity": "CRITICAL",
            "file": "robots.txt",
            "issue": f"AI search crawlers blocked by `Disallow: /`: {', '.join(blocked_bots)}.",
            "fix": "Allow `OAI-SearchBot`, `PerplexityBot`, and `GPTBot` on public marketing/docs pages in `robots.txt`.",
        })

    # 2. Check llms.txt presence
    llms_txt = root / "llms.txt"
    has_llms_txt = llms_txt.is_file() or (root / "public" / "llms.txt").is_file()
    if not has_llms_txt:
        findings.append({
            "rule_id": "GEO-002",
            "severity": "HIGH",
            "file": "llms.txt",
            "issue": "Missing `/llms.txt` index file — AI agents lack a concise machine-readable map of your best pages.",
            "fix": "Add a root `/llms.txt` listing your product summary, pricing, docs, and key canonical URLs in Markdown.",
        })

    # 3. Inspect HTML files
    html_files = [target] if target.is_file() else sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in {".html", ".htm"} and "node_modules" not in p.parts
    )

    schemas_found: set[str] = set()
    total_stats = 0
    total_q_headings = 0
    pages_checked = 0

    for hf in html_files[:25]:
        text = hf.read_text(encoding="utf-8", errors="replace")
        pages_checked += 1
        rel = str(hf.relative_to(root)) if root in hf.parents else hf.name

        # JSON-LD extraction
        ld_blocks = re.findall(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', text, flags=re.IGNORECASE | re.DOTALL)
        for blk in ld_blocks:
            try:
                obj = json.loads(blk.strip())
                items = obj if isinstance(obj, list) else [obj]
                for item in items:
                    if isinstance(item, dict):
                        t = item.get("@type")
                        if isinstance(t, str):
                            schemas_found.add(t)
                        elif isinstance(t, list):
                            schemas_found.update(str(x) for x in t)
            except json.JSONDecodeError:
                findings.append({
                    "rule_id": "GEO-003",
                    "severity": "HIGH",
                    "file": rel,
                    "issue": "Malformed JSON-LD `<script type='application/ld+json'>` block — AI parsers will ignore it.",
                    "fix": "Validate JSON-LD syntax (no trailing commas or unescaped quotes).",
                })

        visible_text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", text, flags=re.IGNORECASE | re.DOTALL)
        stats_hits = STAT_FACT_RE.findall(visible_text)
        total_stats += len(stats_hits)
        total_q_headings += len(QUESTION_HEADING_RE.findall(text))

        if "<meta" in text.lower() and not re.search(r'<meta[^>]+name=["\']description["\']', text, re.IGNORECASE):
            findings.append({
                "rule_id": "GEO-004",
                "severity": "MEDIUM",
                "file": rel,
                "issue": "Missing `<meta name='description'>` concise summary.",
                "fix": "Add a clear 140–160 character factual meta description stating what the product/page answers.",
            })

    if pages_checked > 0 and not (schemas_found & SCHEMA_TYPES):
        findings.append({
            "rule_id": "GEO-005",
            "severity": "HIGH",
            "file": "site-wide",
            "issue": "No high-value JSON-LD schema (`FAQPage`, `Organization`, `Product`, `SoftwareApplication`, `Article`) detected.",
            "fix": "Embed JSON-LD `Organization` + `FAQPage` / `Product` schema so ChatGPT & Google AI Overviews cite accurate facts.",
        })

    if pages_checked > 0 and total_stats < 2:
        findings.append({
            "rule_id": "GEO-006",
            "severity": "MEDIUM",
            "file": "site-wide",
            "issue": f"Low citable fact/statistic density ({total_stats} quantitative facts found across {pages_checked} page(s)).",
            "fix": "Include concrete numbers, pricing, benchmarks, and verifiable claims — LLMs cite quantified facts 2x more often.",
        })

    if pages_checked > 0 and total_q_headings == 0:
        findings.append({
            "rule_id": "GEO-007",
            "severity": "MEDIUM",
            "file": "site-wide",
            "issue": "No question-style or answer-first `<h2>`/`<h3>` headings detected.",
            "fix": "Add natural-language Q&A headings (e.g., `<h2>How much does X cost?</h2>`) followed by a crisp 2-sentence direct answer.",
        })

    penalties = {"CRITICAL": 35, "HIGH": 18, "MEDIUM": 9}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "AI_CITATION_READY"
    elif counts["CRITICAL"] > 0 or score < 55:
        verdict = "INVISIBLE_TO_AI_SEARCH"
    else:
        verdict = "NEEDS_GEO_OPTIMIZATION"

    return {
        "target": str(target),
        "pages_checked": pages_checked,
        "robots_txt_found": robots_exists,
        "blocked_ai_bots": blocked_bots,
        "has_llms_txt": has_llms_txt,
        "schemas_detected": sorted(schemas_found),
        "citable_stats_count": total_stats,
        "question_headings_count": total_q_headings,
        "geo_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="GEO-Pulse — AI Search Visibility (GEO) Auditor")
    parser.add_argument("target", nargs="?", default=".", help="Path to website directory or HTML file")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(json.dumps({"error": f"Path not found: {args.target}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_geo(target), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
