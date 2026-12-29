#!/usr/bin/env python3
"""
Newsletter, Lead-Magnet & Course-Outline Blueprint Engine
Zero-dependency, 100% offline creator funnel auditor and synchronized launch-kit generator.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

SPAM_SUBJECT_RE = re.compile(
    r"(?:\bFREE\s+MONEY\b|\bACT\s+NOW\b|\b100%\s+GUARANTEED\b|\bGET\s+RICH\b|\bBUY\s+NOW!!!|!!!)",
    re.IGNORECASE,
)


@dataclass
class EduFinding:
    rule_id: str
    severity: str
    section: str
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


def audit_creator_brief(brief: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[EduFinding] = []

    # EDU-001: Persona & Transformation Promise
    persona = str(brief.get("target_persona", "")).strip()
    promise = str(brief.get("transformation_promise", "")).strip()
    if len(persona) < 10 or len(promise) < 20:
        findings.append(
            EduFinding(
                rule_id="EDU-001",
                severity="HIGH",
                section="Positioning",
                title="Vague target_persona or transformation_promise",
                evidence=f"persona_len={len(persona)}, promise_len={len(promise)}",
                remediation="Define a specific buyer persona and a measurable before-to-after outcome.",
            )
        )

    # EDU-002: Lead-Magnet Quick Win <= 15 min
    lm = brief.get("lead_magnet", {}) or {}
    lm_title = str(lm.get("title", "")).strip()
    lm_mins = int(lm.get("consume_minutes", 0))
    if not lm_title or lm_mins <= 0 or lm_mins > 15:
        findings.append(
            EduFinding(
                rule_id="EDU-002",
                severity="HIGH",
                section="Lead Magnet",
                title="Lead magnet missing title or exceeds 15-minute quick-win window",
                evidence=f"title='{lm_title}', consume_minutes={lm_mins}",
                remediation="Design a focused checklist, template, or mini-guide consumable in 5-15 minutes.",
            )
        )

    # EDU-003 & EDU-006: Welcome Sequence Value-First & Anti-Spam Hygiene
    emails = brief.get("welcome_emails", []) or []
    value_emails = sum(1 for e in emails if str(e.get("intent", "")).lower() == "value")
    if len(emails) < 5 or value_emails < 3:
        findings.append(
            EduFinding(
                rule_id="EDU-003",
                severity="HIGH",
                section="Welcome Sequence",
                title="Welcome sequence lacks >= 5 emails or >= 3 pure-value trust emails",
                evidence=f"total_emails={len(emails)}, value_emails={value_emails}",
                remediation="Deliver at least 3 pure-value emails (quick win, case study, myth-buster) before pitching.",
            )
        )

    spam_subjects = [str(e.get("subject", "")) for e in emails if SPAM_SUBJECT_RE.search(str(e.get("subject", "")))]
    if spam_subjects:
        findings.append(
            EduFinding(
                rule_id="EDU-006",
                severity="CRITICAL",
                section="Deliverability",
                title="Spam-trigger phrase or excessive punctuation detected in email subject line",
                evidence=spam_subjects[0][:70],
                remediation="Use calm, curiosity-driven lowercase/sentence-case subject lines without spam triggers.",
            )
        )

    # EDU-004: Course Curriculum Modules & Tangible Deliverables
    modules = brief.get("course_modules", []) or []
    missing_deliv = [str(m.get("title", "Module")) for m in modules if not str(m.get("deliverable", "")).strip()]
    if len(modules) < 4 or missing_deliv:
        findings.append(
            EduFinding(
                rule_id="EDU-004",
                severity="HIGH",
                section="Curriculum",
                title="Course has fewer than 4 modules or modules lacking hands-on deliverables",
                evidence=f"modules={len(modules)}, missing_deliverables={len(missing_deliv)}",
                remediation="Structure 4-8 concise modules where every module ends with a concrete template or project output.",
            )
        )

    # EDU-005: Pricing Anchor & Risk-Reversal Guarantee
    price = float(brief.get("price_usd", 0))
    guarantee = str(brief.get("guarantee", "")).strip()
    if price <= 0 or len(guarantee) < 12:
        findings.append(
            EduFinding(
                rule_id="EDU-005",
                severity="MEDIUM",
                section="Offer & Pricing",
                title="Missing pricing anchor or risk-reversal guarantee statement",
                evidence=f"price_usd={price}, guarantee_len={len(guarantee)}",
                remediation="Set a clear launch price and explicit 14-day or 30-day risk-reversal guarantee.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "LAUNCH_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "POLISH_RECOMMENDED"
    else:
        verdict = "CONVERSION_RISK"

    return {
        "product_name": brief.get("product_name", "Unnamed Creator Product"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "readiness_score": score,
            "verdict": verdict,
            "emails_planned": len(emails),
            "modules_planned": len(modules),
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def generate_launch_kit(brief: Dict[str, Any], out_dir: pathlib.Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    lm = brief.get("lead_magnet", {}) or {}

    # 1. Lead Magnet Blueprint
    lm_lines = [
        f"# Lead Magnet Blueprint: {lm.get('title', 'Quick-Win Guide')}",
        "",
        f"- **Target Audience:** {brief.get('target_persona', '')}",
        f"- **Estimated Consumption Time:** `{lm.get('consume_minutes', 10)} minutes`",
        f"- **Core Promise:** {brief.get('transformation_promise', '')}",
        "",
        "## Quick-Win Action Checklist",
        "",
    ]
    for idx, step in enumerate(lm.get("steps", []), start=1):
        lm_lines.append(f"{idx}. [ ] {step}")
    lm_lines.extend(["", "## Bridge to Paid Course", "", f"Ready to go deeper? Check out **{brief.get('product_name', '')}** (${brief.get('price_usd', 49)})."])

    # 2. Welcome Sequence
    ws_lines = [
        f"# 5-Day Newsletter Welcome Sequence: {brief.get('product_name', '')}",
        "",
    ]
    for idx, em in enumerate(brief.get("welcome_emails", []), start=1):
        ws_lines.extend([
            f"## Day {em.get('day', idx)} — `{em.get('intent', 'value').upper()}`",
            f"- **Subject:** {em.get('subject', '')}",
            f"- **Key Takeaway:** {em.get('key_point', '')}",
            f"- **CTA:** {em.get('cta', 'Reply and tell me your biggest bottleneck.')}",
            "",
        ])

    # 3. Course Outline
    co_lines = [
        f"# Course Curriculum Blueprint: {brief.get('product_name', '')}",
        "",
        f"- **Target Student:** {brief.get('target_persona', '')}",
        f"- **Transformation:** {brief.get('transformation_promise', '')}",
        f"- **Price & Guarantee:** `${brief.get('price_usd', 49)}` — {brief.get('guarantee', '')}",
        "",
        "## Module-by-Module Syllabus",
        "",
        "| Module | Title | Core Outcome | Hands-On Deliverable |",
        "| :---: | :--- | :--- | :--- |",
    ]
    for idx, mod in enumerate(brief.get("course_modules", []), start=1):
        co_lines.append(
            f"| M{idx} | {mod.get('title', '')} | {mod.get('outcome', '')} | {mod.get('deliverable', '')} |"
        )

    lm_p = out_dir / "lead_magnet.md"
    ws_p = out_dir / "welcome_sequence.md"
    co_p = out_dir / "course_outline.md"
    lm_p.write_text("\n".join(lm_lines) + "\n", encoding="utf-8")
    ws_p.write_text("\n".join(ws_lines) + "\n", encoding="utf-8")
    co_p.write_text("\n".join(co_lines) + "\n", encoding="utf-8")

    return {"lead_magnet": str(lm_p), "welcome_sequence": str(ws_p), "course_outline": str(co_p)}


def render_audit_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Creator Launch Blueprint Audit: `{report['product_name']}`",
        "",
        f"- **Launch Readiness Score:** **{s['readiness_score']} / 100** (`{s['verdict']}`)",
        f"- **Welcome Emails:** {s['emails_planned']} | **Course Modules:** {s['modules_planned']}",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Section | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Funnel & curriculum passed all conversion checks | 0 spam/structure risks | Ready to publish lead magnet, welcome sequence, and course. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['section']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_starter_brief() -> Dict[str, Any]:
    return {
        "product_name": "Ship Your First AI Micro-SaaS in 14 Days",
        "target_persona": "Solo developers and technical freelancers building their first recurring-revenue SaaS",
        "transformation_promise": "Go from blank repository to a deployed, Stripe-ready AI Micro-SaaS with your first 10 beta users in 14 days.",
        "price_usd": 79,
        "guarantee": "14-day no-questions-asked 100% money-back guarantee.",
        "lead_magnet": {
            "title": "The 10-Minute Micro-SaaS Idea Validation Scorecard",
            "consume_minutes": 10,
            "steps": [
                "Score 3 painful B2B workflow problems on urgency and willingness to pay.",
                "Write a 1-paragraph landing-page value proposition.",
                "Send 5 direct validation messages to target buyers before writing code.",
            ],
        },
        "welcome_emails": [
            {"day": 1, "intent": "value", "subject": "Here is your 10-minute Micro-SaaS validation scorecard", "key_point": "Deliver lead magnet immediately with a 3-step quick win.", "cta": "Reply with the idea you scored highest."},
            {"day": 2, "intent": "value", "subject": "The #1 mistake that kills solo SaaS launches", "key_point": "Building for 3 months in secret instead of shipping a 7-day MVP.", "cta": "Trim your MVP down to 1 core workflow today."},
            {"day": 3, "intent": "value", "subject": "How Priya landed 12 paying users with a 1-page tool", "key_point": "Concrete case study showing narrow positioning beats feature bloat.", "cta": "Notice how she priced at $29/mo on day one."},
            {"day": 4, "intent": "offer", "subject": "Want to build your Micro-SaaS with me in 14 days?", "key_point": "Introduce the full 4-module curriculum and starter templates.", "cta": "View the syllabus and launch offer."},
            {"day": 5, "intent": "offer", "subject": "Quick Q&A + 14-day guarantee details", "key_point": "Answer top 3 objections (time, tech stack, marketing) with risk reversal.", "cta": "Enroll before launch pricing closes."},
        ],
        "course_modules": [
            {"title": "Validation & Narrow Positioning", "outcome": "Pick a high-urgency B2B niche", "deliverable": "Completed Idea Scorecard & Landing Copy"},
            {"title": "Zero-Cost MVP Architecture", "outcome": "Ship core workflow in 5 days", "deliverable": "Deployed Auth + DB + Core Feature App"},
            {"title": "Pricing, Billing & Onboarding", "outcome": "Convert trials into paid plans", "deliverable": "Live Checkout & 3-Step Onboarding Flow"},
            {"title": "Organic Launch & First 10 Customers", "outcome": "Repeatable zero-ad distribution", "deliverable": "Executed Reddit/X/LinkedIn Launch Playbook"},
        ],
    }


def run_self_test() -> int:
    print("[-] Running Newsletter, Lead-Magnet & Course Blueprint Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: High-Converting Creator Brief -> LAUNCH_READY (100/100)
        brief = build_starter_brief()
        b_file = tmp_dir / "brief.json"
        b_file.write_text(json.dumps(brief, indent=2), encoding="utf-8")
        ok_rep = audit_creator_brief(brief)
        assert ok_rep["summary"]["verdict"] == "LAUNCH_READY" and ok_rep["summary"]["readiness_score"] == 100
        print("  [1] Launch-Ready Creator Brief  : PASS (Score: 100, Verdict: LAUNCH_READY)")

        # Test 2: Weak & Spammy Brief -> CONVERSION_RISK triggering EDU-001..EDU-006
        bad_brief = {
            "product_name": "Vague Course",
            "target_persona": "anyone",
            "transformation_promise": "get better",
            "price_usd": 0,
            "guarantee": "",
            "lead_magnet": {"title": "", "consume_minutes": 90},
            "welcome_emails": [{"day": 1, "intent": "offer", "subject": "FREE MONEY ACT NOW!!!"}],
            "course_modules": [{"title": "Intro", "deliverable": ""}],
        }
        bad_rep = audit_creator_brief(bad_brief)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CONVERSION_RISK"
        assert {"EDU-001", "EDU-002", "EDU-003", "EDU-004", "EDU-005", "EDU-006"}.issubset(rules)
        print(f"  [2] Conversion & Spam Risk Gate : PASS (Score: {bad_rep['summary']['readiness_score']}, Rules: {sorted(rules)})")

        # Test 3: Synchronized 3-File Launch Kit Generation
        gen_paths = generate_launch_kit(brief, tmp_dir / "kit")
        lm_txt = pathlib.Path(gen_paths["lead_magnet"]).read_text(encoding="utf-8")
        ws_txt = pathlib.Path(gen_paths["welcome_sequence"]).read_text(encoding="utf-8")
        co_txt = pathlib.Path(gen_paths["course_outline"]).read_text(encoding="utf-8")
        assert "Quick-Win Action Checklist" in lm_txt and "Day 5" in ws_txt and "| M4 |" in co_txt
        print(f"  [3] 3-File Launch Kit Generator : PASS (LM {len(lm_txt.splitlines())}L, WS {len(ws_txt.splitlines())}L, CO {len(co_txt.splitlines())}L)")

        # Test 4: Markdown Audit Report Rendering
        md = render_audit_markdown(bad_rep)
        assert "EDU-006" in md and "CONVERSION_RISK" in md
        print(f"  [4] Markdown Audit Report       : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(b_file).name == "brief.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="creator-blueprint-engine",
        description="Zero-dependency offline Newsletter, Lead-Magnet & Course-Outline Blueprint Engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-brief", help="Scaffold a launch-ready creator product brief JSON")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-brief", help="Audit a creator product brief against EDU-001..EDU-006")
    p_aud.add_argument("--brief", required=True, help="Path to brief.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_gen = sub.add_parser("generate", help="Generate synchronized lead_magnet.md, welcome_sequence.md, and course_outline.md")
    p_gen.add_argument("--brief", required=True, help="Path to brief.json")
    p_gen.add_argument("--out-dir", required=True, help="Output directory for generated assets")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-brief":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_starter_brief(), indent=2), encoding="utf-8")
        print(f"[+] Created starter creator brief: {out_p}")
        return 0

    if args.command == "audit-brief":
        brief = json.loads(_ensure_safe_file(pathlib.Path(args.brief)).read_text(encoding="utf-8"))
        rep = audit_creator_brief(brief)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_audit_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CONVERSION_RISK" else 1

    if args.command == "generate":
        brief = json.loads(_ensure_safe_file(pathlib.Path(args.brief)).read_text(encoding="utf-8"))
        paths = generate_launch_kit(brief, pathlib.Path(args.out_dir).resolve())
        print(json.dumps({"status": "GENERATED", "files": paths}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
