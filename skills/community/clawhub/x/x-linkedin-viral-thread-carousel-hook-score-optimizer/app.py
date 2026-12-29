#!/usr/bin/env python3
"""
X & LinkedIn Viral Thread, Carousel & Hook-Score Optimizer
Zero-dependency, 100% offline social hook auditor and LinkedIn carousel formatter.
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

CORPORATE_FLUFF_RE = re.compile(
    r"\b(?:thrilled\s+to\s+announce|excited\s+to\s+share|humbled\s+and\s+honored|pleased\s+to\s+announce|happy\s+to\s+share)\b",
    re.IGNORECASE,
)
HOOK_SIGNAL_RE = re.compile(
    r"(?:\?|\b\d+(?:%|x|k|m|\+)?\b|\b(?:mistake|lesson|stopped|built|tested|secret|cost|why|how|never|truth|free)\b)",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
HASHTAG_RE = re.compile(r"(?:^|\s)#[A-Za-z0-9_]+")
AI_CLICHE_RE = re.compile(
    r"\b(?:delve|tapestry|game[\-\s]changer|in\s+today'?s\s+fast[\-\s]paced\s+world|unleash|unlock\s+the\s+power|synergy|testament\s+to)\b",
    re.IGNORECASE,
)
CTA_RE = re.compile(
    r"(?:\?|\b(?:bookmark|repost|retweet|reply|comment|follow|save\s+this|drop\s+a|link\s+in\s+(?:reply|comments))\b)",
    re.IGNORECASE,
)


@dataclass
class SocialFinding:
    rule_id: str
    severity: str
    location: str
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


def audit_social_draft(draft: Dict[str, Any]) -> Dict[str, Any]:
    platform = str(draft.get("platform", "x")).lower()  # x | linkedin
    posts: List[str] = [str(p) for p in (draft.get("posts", []) or [])]
    if not posts and draft.get("body"):
        posts = [str(draft["body"])]

    findings: List[SocialFinding] = []
    full_text = "\n\n".join(posts)
    first_post = posts[0] if posts else ""
    above_fold = first_post[:210]

    # SOC-001: Above-the-Fold Hook Strength
    fluff_m = CORPORATE_FLUFF_RE.search(above_fold)
    has_signal = bool(HOOK_SIGNAL_RE.search(above_fold))
    if fluff_m or not has_signal:
        findings.append(
            SocialFinding(
                rule_id="SOC-001",
                severity="CRITICAL",
                location="Hook (first 210 chars)",
                title="Weak above-the-fold hook risks low click-through and scroll-past",
                evidence=f"fluff='{fluff_m.group(0)}'" if fluff_m else "No number, contrast, or curiosity trigger in first 210 chars",
                remediation="Lead with a concrete number, contrarian takeaway, or specific result in line 1.",
            )
        )

    # SOC-002: Reach-Killing Outbound Link in Main Post / Tweet 1
    if URL_RE.search(first_post):
        findings.append(
            SocialFinding(
                rule_id="SOC-002",
                severity="HIGH",
                location="Main Post / Tweet 1",
                title="External URL in main post triggers feed algorithm reach suppression",
                evidence=URL_RE.search(first_post).group(0)[:60],
                remediation="Remove external links from Tweet 1 / LinkedIn body; place links in the first reply or final thread tweet.",
            )
        )

    # SOC-003: X 280-char limit & dense wall-of-text paragraphs
    overflow_items = [i + 1 for i, p in enumerate(posts) if platform == "x" and len(p) > 280]
    dense_paras = [
        len(para.split())
        for p in posts
        for para in re.split(r"\n\s*\n", p)
        if len(para.split()) > 55
    ]
    if overflow_items or dense_paras:
        findings.append(
            SocialFinding(
                rule_id="SOC-003",
                severity="HIGH",
                location="Formatting & Length",
                title="Character cap overflow (>280 on X) or dense wall-of-text paragraph (>55 words)",
                evidence=f"x_overflow_tweets={overflow_items}, max_para_words={max(dense_paras, default=0)}",
                remediation="Keep every X tweet <= 280 chars and break paragraphs every 1-2 short sentences for mobile scanners.",
            )
        )

    # SOC-004: Hashtag spam guard
    hashtags = HASHTAG_RE.findall(full_text)
    max_tags = 2 if platform == "x" else 3
    if len(hashtags) > max_tags:
        findings.append(
            SocialFinding(
                rule_id="SOC-004",
                severity="MEDIUM",
                location="Hashtags",
                title=f"Excessive hashtags ({len(hashtags)} > max {max_tags} for {platform.upper()})",
                evidence=f"hashtag_count={len(hashtags)}",
                remediation=f"Trim to 0-{max_tags} focused niche hashtags to avoid spammy visual clutter.",
            )
        )

    # SOC-005: Robotic AI-Cliché Filter
    cliches = AI_CLICHE_RE.findall(full_text)
    if cliches:
        findings.append(
            SocialFinding(
                rule_id="SOC-005",
                severity="MEDIUM",
                location="Voice & Authenticity",
                title=f"Robotic AI-cliché phrasing detected ({len(cliches)} hit(s))",
                evidence=", ".join(sorted({c.lower() for c in cliches}))[:70],
                remediation="Replace buzzwords with concrete numbers, plain verbs, and first-hand experience.",
            )
        )

    # SOC-006: Engagement CTA on final post
    last_post = posts[-1] if posts else ""
    if not CTA_RE.search(last_post):
        findings.append(
            SocialFinding(
                rule_id="SOC-006",
                severity="MEDIUM",
                location="Closing CTA",
                title="Closing post lacks a clear engagement or bookmark CTA",
                evidence="No question, bookmark, or reply prompt found in closing post",
                remediation="End with one crisp question or 'Bookmark this for later / link in reply' prompt.",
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
        verdict = "HIGH_VIRAL_POTENTIAL"
    elif score >= 60 and crit_count == 0:
        verdict = "POLISH_HOOK"
    else:
        verdict = "LOW_REACH_RISK"

    return {
        "platform": platform,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "post_count": len(posts),
            "total_chars": len(full_text),
            "hashtag_count": len(hashtags),
            "hook_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def format_linkedin_carousel(draft: Dict[str, Any]) -> str:
    posts: List[str] = [str(p).strip() for p in (draft.get("posts", []) or []) if str(p).strip()]
    lines = [
        f"# LinkedIn PDF Carousel Script ({len(posts)} Slides)",
        "",
        "> Tip: Export as 1080x1350px portrait PDF (4:5 ratio) with <= 35 words per slide for maximum mobile dwell time.",
        "",
    ]
    for idx, p in enumerate(posts, start=1):
        role = "COVER HOOK" if idx == 1 else ("FINAL CTA" if idx == len(posts) else f"KEY INSIGHT #{idx - 1}")
        words = p.split()
        trimmed = " ".join(words[:35]) + ("..." if len(words) > 35 else "")
        lines.extend([
            f"## Slide {idx} — {role}",
            trimmed,
            f"*(Word count: {min(len(words), 35)} / 35)*",
            "",
        ])
    return "\n".join(lines) + "\n"


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Social Viral Hook & Reach Audit (`{report['platform'].upper()}`)",
        "",
        f"- **Viral Hook Score:** **{s['hook_score']} / 100** (`{s['verdict']}`)",
        f"- **Posts / Tweets:** {s['post_count']} | **Total Chars:** {s['total_chars']} | **Hashtags:** {s['hashtag_count']}",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Location | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | High-reach hook, clean formatting & zero link throttling | 0 reach traps | Ready to publish! |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['location']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_thread() -> Dict[str, Any]:
    return {
        "platform": "x",
        "posts": [
            "We tested 80 offline AI agent skills across 4 platforms in 14 days.\n\nResult: 8,200+ organic downloads at $0.00 ad spend.\n\nHere are the 3 distribution lessons that actually moved the needle:",
            "1. Zero-dependency Python CLIs beat prompt-only files.\n\nDevelopers trust tools they can run locally with `self-test` before giving an agent permissions.",
            "2. Put your best value in Tweet 1 — never drop an external link in the hook.\n\nKeep the link in the final reply so the feed algorithm distributes the thread first.",
            "3. Ship in focused 5-skill waves around real user demand.\n\nBookmark this checklist for your next open-source launch — which workflow should we automate next? #AIAgents",
        ],
    }


def run_self_test() -> int:
    print("[-] Running X & LinkedIn Viral Thread & Hook Optimizer Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: High-Reach X Thread -> HIGH_VIRAL_POTENTIAL (100/100)
        good = build_demo_thread()
        t_file = tmp_dir / "thread.json"
        t_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = audit_social_draft(good)
        assert ok_rep["summary"]["verdict"] == "HIGH_VIRAL_POTENTIAL" and ok_rep["summary"]["hook_score"] == 100
        print("  [1] High-Reach X Thread Audit   : PASS (Score: 100, Verdict: HIGH_VIRAL_POTENTIAL)")

        # Test 2: Suppressed Corporate/Spam Draft -> LOW_REACH_RISK triggering SOC-001..SOC-006
        bad = {
            "platform": "x",
            "posts": [
                "I am thrilled to announce our update! Check out https://example.com right now as we delve into a game-changer tapestry in today's fast-paced world "
                + ("word " * 60)
                + "#ai #tech #saas #growth #startup #coding"
            ],
        }
        bad_rep = audit_social_draft(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "LOW_REACH_RISK"
        assert {"SOC-001", "SOC-002", "SOC-003", "SOC-004", "SOC-005", "SOC-006"}.issubset(rules)
        print(f"  [2] Algorithm & Fluff Risk Gate : PASS (Score: {bad_rep['summary']['hook_score']}, Rules: {sorted(rules)})")

        # Test 3: Mobile-Ready LinkedIn Carousel Slide Formatter
        slides_md = format_linkedin_carousel(good)
        assert "## Slide 1 — COVER HOOK" in slides_md and "## Slide 4 — FINAL CTA" in slides_md
        print(f"  [3] LinkedIn Carousel Formatter : PASS ({len(slides_md.splitlines())} lines, 4 slides)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "SOC-002" in md and "LOW_REACH_RISK" in md
        print(f"  [4] Markdown Hook Audit Report  : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(t_file).name == "thread.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="viral-hook-optimizer",
        description="Zero-dependency offline X & LinkedIn Viral Thread, Carousel & Hook-Score Optimizer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a high-reach demo thread.json")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_aud = sub.add_parser("audit-post", help="Audit an X thread or LinkedIn post against SOC-001..SOC-006")
    p_aud.add_argument("--input", required=True, help="Path to thread/post JSON")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_car = sub.add_parser("format-carousel", help="Format a draft into mobile-ready LinkedIn PDF carousel slides")
    p_car.add_argument("--input", required=True, help="Path to thread/post JSON")
    p_car.add_argument("--out", required=True, help="Output Markdown slides path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_dir = pathlib.Path(args.out).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        t_p = out_dir / "thread.json"
        t_p.write_text(json.dumps(build_demo_thread(), indent=2), encoding="utf-8")
        print(f"[+] Created demo social draft: {t_p}")
        return 0

    if args.command == "audit-post":
        draft = json.loads(_ensure_safe_file(pathlib.Path(args.input)).read_text(encoding="utf-8"))
        rep = audit_social_draft(draft)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "LOW_REACH_RISK" else 1

    if args.command == "format-carousel":
        draft = json.loads(_ensure_safe_file(pathlib.Path(args.input)).read_text(encoding="utf-8"))
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(format_linkedin_carousel(draft), encoding="utf-8")
        print(f"[+] Wrote LinkedIn carousel slides: {out_p}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
