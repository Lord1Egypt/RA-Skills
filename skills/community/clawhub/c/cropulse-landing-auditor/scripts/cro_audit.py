#!/usr/bin/env python3
"""
CRO-Pulse — Landing Page Conversion Rate & Friction Auditor
Zero-dependency Python 3 analyzer that inspects HTML/JSX/TSX landing pages locally
for above-the-fold clarity, CTA strength, form friction (too many inputs),
social proof / trust signals, pricing/FAQ presence, and mobile viewport readiness.
Outputs a 0-100 Conversion Readiness Score with prioritized fixes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


WEAK_CTA_RE = re.compile(r"\b(submit|click here|learn more|send|go|continue)\b", re.IGNORECASE)
STRONG_CTA_RE = re.compile(r"\b(start free|get started|book a demo|try free|claim|download|build now|start trial|create account)\b", re.IGNORECASE)
TRUST_SIGNALS_RE = re.compile(r"(?:testimonial|trusted by|reviews?|stars?|rating|soc\s*2|gdpr|money[- ]back|guarantee|customers?|case study|as seen)", re.IGNORECASE)
PRICING_RE = re.compile(r"(?:\$\d+|\€\d+|£\d+|/mo|/month|free plan|pricing|starter|pro plan)", re.IGNORECASE)
FAQ_RE = re.compile(r"(?:frequently asked|faq|<details|accordion)", re.IGNORECASE)


def audit_landing_page(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[dict[str, Any]] = []

    # 1. H1 Headline check
    h1_matches = re.findall(r"<h1[^>]*>(.*?)</h1>", text, flags=re.IGNORECASE | re.DOTALL)
    h1_clean = [re.sub(r"<[^>]+>", "", m).strip() for m in h1_matches if re.sub(r"<[^>]+>", "", m).strip()]
    if not h1_clean:
        findings.append({
            "rule_id": "CRO-001",
            "severity": "CRITICAL",
            "issue": "Missing `<h1>` hero headline — visitors cannot immediately tell what the product does.",
            "fix": "Add one clear value-proposition `<h1>` (6–12 words) stating outcome + target audience.",
        })
    elif len(h1_clean) > 1:
        findings.append({
            "rule_id": "CRO-002",
            "severity": "MEDIUM",
            "issue": f"Multiple `<h1>` tags ({len(h1_clean)}) dilute hero hierarchy and SEO focus.",
            "fix": "Keep a single `<h1>` for the hero headline and demote secondary headings to `<h2>`.",
        })
    else:
        wc = len(h1_clean[0].split())
        if wc > 16:
            findings.append({
                "rule_id": "CRO-003",
                "severity": "MEDIUM",
                "issue": f"Hero `<h1>` is too long ({wc} words) — hard to scan in under 3 seconds.",
                "fix": "Tighten hero headline to 6–12 punchy words and move detail into a subheadline.",
            })

    # 2. CTA analysis
    cta_texts = re.findall(r"<(?:button|a)[^>]*>(.*?)</(?:button|a)>", text, flags=re.IGNORECASE | re.DOTALL)
    cta_clean = [re.sub(r"<[^>]+>", "", c).strip() for c in cta_texts if re.sub(r"<[^>]+>", "", c).strip()]
    strong_ctas = [c for c in cta_clean if STRONG_CTA_RE.search(c)]
    weak_ctas = [c for c in cta_clean if WEAK_CTA_RE.fullmatch(c.strip())]

    if not strong_ctas:
        findings.append({
            "rule_id": "CRO-004",
            "severity": "HIGH",
            "issue": "No high-intent action CTA detected (e.g., 'Start Free Trial', 'Book a Demo', 'Get Started').",
            "fix": "Replace generic links with a specific benefit-driven primary CTA button above the fold.",
        })
    if weak_ctas:
        findings.append({
            "rule_id": "CRO-005",
            "severity": "MEDIUM",
            "issue": f"Generic low-converting CTA labels detected: {', '.join(weak_ctas[:4])}.",
            "fix": "Use outcome-oriented microcopy (e.g., 'Get My Free Audit' instead of 'Submit').",
        })

    # 3. Form friction check
    forms = re.findall(r"<form[^>]*>(.*?)</form>", text, flags=re.IGNORECASE | re.DOTALL)
    max_inputs = 0
    for form in forms:
        inputs = re.findall(r"<(?:input|select|textarea)\b(?![^>]*type=['\"]hidden['\"])", form, flags=re.IGNORECASE)
        max_inputs = max(max_inputs, len(inputs))
    if max_inputs >= 6:
        findings.append({
            "rule_id": "CRO-006",
            "severity": "HIGH",
            "issue": f"High-friction form detected with {max_inputs} visible fields (causes steep drop-off).",
            "fix": "Trim initial capture form to 1–3 fields (e.g., Work Email only) and collect extra details post-signup.",
        })

    # 4. Social proof / trust signals
    has_trust = bool(TRUST_SIGNALS_RE.search(text))
    if not has_trust:
        findings.append({
            "rule_id": "CRO-007",
            "severity": "HIGH",
            "issue": "No social proof or trust signals detected (testimonials, ratings, customer logos, or guarantee).",
            "fix": "Add 2–3 quantified testimonials, customer logos, or a risk-reversal guarantee near the CTA.",
        })

    # 5. Pricing / Offer clarity & FAQ objection handling
    has_pricing = bool(PRICING_RE.search(text))
    has_faq = bool(FAQ_RE.search(text))
    if not has_faq:
        findings.append({
            "rule_id": "CRO-008",
            "severity": "MEDIUM",
            "issue": "No FAQ / objection-handling section detected.",
            "fix": "Add 4–6 FAQs addressing pricing, setup time, cancellation, and data security.",
        })

    # 6. Mobile viewport check (for full HTML documents)
    if "<html" in text.lower() and "name=\"viewport\"" not in text.lower() and "name='viewport'" not in text.lower():
        findings.append({
            "rule_id": "CRO-009",
            "severity": "HIGH",
            "issue": "HTML document missing `<meta name=\"viewport\">` — mobile visitors see broken zoomed layout.",
            "fix": "Add `<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">` inside `<head>`.",
        })

    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "HIGH_CONVERTING"
    elif score >= 60 and counts["CRITICAL"] == 0:
        verdict = "OPTIMIZATION_OPPORTUNITY"
    else:
        verdict = "HIGH_CONVERSION_LEAK"

    return {
        "file": str(path),
        "h1_headline": h1_clean[0] if h1_clean else None,
        "strong_ctas_count": len(strong_ctas),
        "max_form_fields": max_inputs,
        "has_social_proof": has_trust,
        "has_pricing_signals": has_pricing,
        "has_faq": has_faq,
        "cro_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="CRO-Pulse — Landing Page Conversion & Friction Auditor")
    parser.add_argument("file", help="Path to landing page HTML/JSX/TSX file")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    report = audit_landing_page(fp)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
