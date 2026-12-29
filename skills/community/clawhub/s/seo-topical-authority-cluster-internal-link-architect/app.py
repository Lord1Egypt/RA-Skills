#!/usr/bin/env python3
"""
SEO Topical-Authority Cluster & Internal-Link Architect
Zero-dependency, 100% offline topical SEO, cannibalization & hub-and-spoke link auditor.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 16,
    "MEDIUM": 8,
}

VALID_INTENTS = {"informational", "commercial", "transactional", "navigational"}


@dataclass
class SEOFinding:
    rule_id: str
    severity: str
    slug: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def audit_site_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    pages = plan.get("pages", []) or []
    findings: List[SEOFinding] = []

    slug_map: Dict[str, Dict[str, Any]] = {str(p.get("slug", "")): p for p in pages if p.get("slug")}
    inbound_counts: Dict[str, int] = {slug: 0 for slug in slug_map}
    kw_to_slugs: Dict[str, List[str]] = defaultdict(list)

    for slug, page in slug_map.items():
        kw = re.sub(r"\s+", " ", str(page.get("primary_keyword", "")).strip().lower())
        if kw:
            kw_to_slugs[kw].append(slug)
        for target in (page.get("internal_links_to", []) or []):
            t_slug = str(target)
            if t_slug in inbound_counts and t_slug != slug:
                inbound_counts[t_slug] += 1

    # SEO-001: Keyword Cannibalization
    for kw, slugs in sorted(kw_to_slugs.items()):
        if len(slugs) > 1:
            findings.append(
                SEOFinding(
                    rule_id="SEO-001",
                    severity="CRITICAL",
                    slug=", ".join(slugs),
                    title=f"Keyword cannibalization on '{kw}' across {len(slugs)} pages",
                    evidence=f"pages={slugs}",
                    remediation="Consolidate into one canonical page or differentiate each page's primary keyword and search intent.",
                )
            )

    for slug, page in sorted(slug_map.items()):
        is_pillar = str(page.get("role", "spoke")).lower() == "pillar"
        pillar_slug = str(page.get("pillar_slug", "")).strip()
        links_out = {str(t) for t in (page.get("internal_links_to", []) or [])}

        # SEO-002: Orphan Content Page
        if not is_pillar and inbound_counts.get(slug, 0) == 0:
            findings.append(
                SEOFinding(
                    rule_id="SEO-002",
                    severity="CRITICAL",
                    slug=slug,
                    title=f"Orphan page '{slug}' has 0 inbound internal links",
                    evidence="inbound_links=0",
                    remediation="Add contextual internal links from its parent pillar page and 1-2 related spoke articles.",
                )
            )

        # SEO-003: Broken Hub-and-Spoke Link Loop
        if not is_pillar and pillar_slug:
            if pillar_slug not in links_out:
                findings.append(
                    SEOFinding(
                        rule_id="SEO-003",
                        severity="HIGH",
                        slug=slug,
                        title=f"Spoke '{slug}' does not link back up to pillar '{pillar_slug}'",
                        evidence=f"missing link -> {pillar_slug}",
                        remediation=f"Add an exact-match/partial-match anchor link back to '{pillar_slug}' in the intro or body.",
                    )
                )
            if pillar_slug in slug_map:
                pillar_out = {str(t) for t in (slug_map[pillar_slug].get("internal_links_to", []) or [])}
                if slug not in pillar_out:
                    findings.append(
                        SEOFinding(
                            rule_id="SEO-003",
                            severity="HIGH",
                            slug=pillar_slug,
                            title=f"Pillar '{pillar_slug}' missing downward link to spoke '{slug}'",
                            evidence=f"pillar missing link -> {slug}",
                            remediation=f"Link from '{pillar_slug}' down to '{slug}' to pass topical PageRank.",
                        )
                    )

        # SEO-004: Thin content or missing search intent
        intent = str(page.get("search_intent", "")).lower().strip()
        wc = int(page.get("word_count", 0))
        min_wc = 1200 if is_pillar else 600
        if intent not in VALID_INTENTS or wc < min_wc:
            findings.append(
                SEOFinding(
                    rule_id="SEO-004",
                    severity="HIGH",
                    slug=slug,
                    title=f"Thin content ({wc}w < {min_wc}w) or invalid search_intent ('{intent}')",
                    evidence=f"word_count={wc}, search_intent='{intent}'",
                    remediation=f"Classify search_intent and expand depth to >= {min_wc} words with original examples/tables.",
                )
            )

        # SEO-005: SERP Title (<=60) & Meta Description (<=160)
        title_str = str(page.get("seo_title", "")).strip()
        meta_str = str(page.get("meta_description", "")).strip()
        if not title_str or len(title_str) > 60 or not meta_str or len(meta_str) > 160:
            findings.append(
                SEOFinding(
                    rule_id="SEO-005",
                    severity="MEDIUM",
                    slug=slug,
                    title="Missing or truncated SERP seo_title (>60 chars) or meta_description (>160 chars)",
                    evidence=f"title_len={len(title_str)}, meta_len={len(meta_str)}",
                    remediation="Keep seo_title <= 60 chars and meta_description between 110 and 155 chars.",
                )
            )

        # SEO-006: Missing JSON-LD schema_type
        if not str(page.get("schema_type", "")).strip():
            findings.append(
                SEOFinding(
                    rule_id="SEO-006",
                    severity="MEDIUM",
                    slug=slug,
                    title="Missing JSON-LD structured data schema_type",
                    evidence="schema_type=''",
                    remediation="Assign Article, FAQPage, HowTo, or SoftwareApplication JSON-LD schema.",
                )
            )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 8)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "AUTHORITY_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "LINKING_GAPS"
    else:
        verdict = "CANNIBALIZATION_RISK"

    return {
        "site_name": plan.get("site_name", "Unnamed Content Site"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "pages_audited": len(slug_map),
            "authority_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "link_graph": {s: list(p.get("internal_links_to", []) or []) for s, p in sorted(slug_map.items())},
        "findings": [asdict(f) for f in findings],
    }


def render_mermaid(link_graph: Dict[str, List[str]]) -> str:
    lines = ["flowchart TD"]
    edges = 0
    for src, targets in sorted(link_graph.items()):
        s_id = re.sub(r"[^a-zA-Z0-9_]", "_", src)
        for tgt in targets:
            t_id = re.sub(r"[^a-zA-Z0-9_]", "_", tgt)
            lines.append(f'    {s_id}["{src}"] --> {t_id}["{tgt}"]')
            edges += 1
    if edges == 0:
        lines.append('    NoLinks["No internal links defined"]')
    return "\n".join(lines)


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# SEO Topical-Authority & Internal-Link Audit: `{report['site_name']}`",
        "",
        f"- **Topical Authority Score:** **{s['authority_score']} / 100** (`{s['verdict']}`)",
        f"- **Pages Audited:** {s['pages_audited']} | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Hub-and-Spoke Internal Link Graph",
        "",
        "```mermaid",
        render_mermaid(report["link_graph"]),
        "```",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Slug | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Clean topical cluster & bidirectional hub-spoke linking | 0 cannibalization, 0 orphans | Ready to publish and index! |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['slug']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_plan() -> Dict[str, Any]:
    return {
        "site_name": "Vexora AI Engineering Blog",
        "pages": [
            {
                "slug": "/guides/ai-agent-skills",
                "role": "pillar",
                "primary_keyword": "ai agent skills guide",
                "search_intent": "informational",
                "word_count": 2200,
                "seo_title": "AI Agent Skills Guide: Build Offline Python CLIs (2026)",
                "meta_description": "Learn how to build zero-dependency, offline AI Agent Skills with SKILL.md and Python CLIs for Claude Code, Cursor, and Windsurf.",
                "schema_type": "Article",
                "internal_links_to": ["/guides/mcp-security-audit", "/guides/llm-eval-harness"],
            },
            {
                "slug": "/guides/mcp-security-audit",
                "role": "spoke",
                "pillar_slug": "/guides/ai-agent-skills",
                "primary_keyword": "mcp server tool poisoning audit",
                "search_intent": "informational",
                "word_count": 1100,
                "seo_title": "MCP Server Security & Tool-Poisoning Audit Checklist",
                "meta_description": "Detect hidden prompt injections, BiDi Unicode smuggling, and wildcard permissions in MCP manifests offline.",
                "schema_type": "HowTo",
                "internal_links_to": ["/guides/ai-agent-skills", "/guides/llm-eval-harness"],
            },
            {
                "slug": "/guides/llm-eval-harness",
                "role": "spoke",
                "pillar_slug": "/guides/ai-agent-skills",
                "primary_keyword": "offline llm eval harness ci",
                "search_intent": "commercial",
                "word_count": 1050,
                "seo_title": "Offline LLM Eval Harness & Prompt-Regression CI Gate",
                "meta_description": "Catch RAG hallucinations and prompt regressions in CI without paying for LLM-as-a-judge API calls.",
                "schema_type": "SoftwareApplication",
                "internal_links_to": ["/guides/ai-agent-skills", "/guides/mcp-security-audit"],
            },
        ],
    }


def run_self_test() -> int:
    print("[-] Running SEO Topical-Authority Cluster & Internal-Link Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean Hub-and-Spoke Cluster -> AUTHORITY_READY (100/100)
        good = build_demo_plan()
        p_file = tmp_dir / "site_plan.json"
        p_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = audit_site_plan(good)
        assert ok_rep["summary"]["verdict"] == "AUTHORITY_READY" and ok_rep["summary"]["authority_score"] == 100
        print("  [1] Clean Hub-and-Spoke Cluster : PASS (Score: 100, Verdict: AUTHORITY_READY)")

        # Test 2: Cannibalized, Orphaned & Thin Plan -> CANNIBALIZATION_RISK (SEO-001..SEO-006)
        bad = {
            "site_name": "Broken Blog",
            "pages": [
                {
                    "slug": "/pillar",
                    "role": "pillar",
                    "primary_keyword": "best crm tool",
                    "search_intent": "",
                    "word_count": 200,
                    "seo_title": "A" * 75,
                    "meta_description": "",
                    "schema_type": "",
                    "internal_links_to": [],
                },
                {
                    "slug": "/orphan-spoke",
                    "role": "spoke",
                    "pillar_slug": "/pillar",
                    "primary_keyword": "best crm tool",
                    "search_intent": "informational",
                    "word_count": 300,
                    "seo_title": "Short",
                    "meta_description": "Ok meta description",
                    "schema_type": "",
                    "internal_links_to": [],
                },
            ],
        }
        bad_rep = audit_site_plan(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CANNIBALIZATION_RISK"
        assert {"SEO-001", "SEO-002", "SEO-003", "SEO-004", "SEO-005", "SEO-006"}.issubset(rules)
        print(f"  [2] Cannibalization & Orphan Gate: PASS (Score: {bad_rep['summary']['authority_score']}, Rules: {sorted(rules)})")

        # Test 3: Mermaid Internal-Link Graph Rendering
        mmd = render_mermaid(ok_rep["link_graph"])
        assert "flowchart TD" in mmd and "-->" in mmd
        print(f"  [3] Mermaid Hub-Spoke Diagram   : PASS ({len(mmd.splitlines())} lines)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "SEO-001" in md and "CANNIBALIZATION_RISK" in md
        print(f"  [4] Markdown SEO Audit Report   : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(p_file).name == "site_plan.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="seo-cluster-architect",
        description="Zero-dependency offline SEO Topical-Authority Cluster & Internal-Link Architect.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a clean hub-and-spoke site_plan.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-site", help="Audit a site content plan against SEO-001..SEO-006")
    p_aud.add_argument("--plan", required=True, help="Path to site_plan.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_demo_plan(), indent=2), encoding="utf-8")
        print(f"[+] Created demo SEO site plan: {out_p}")
        return 0

    if args.command == "audit-site":
        plan = json.loads(_ensure_safe_file(pathlib.Path(args.plan)).read_text(encoding="utf-8"))
        rep = audit_site_plan(plan)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CANNIBALIZATION_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
