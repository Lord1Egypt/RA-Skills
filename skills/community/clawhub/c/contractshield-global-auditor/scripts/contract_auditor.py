#!/usr/bin/env python3
"""
ContractShield Global — Privacy-First NDA, MSA & Freelance Contract Red-Flag Auditor (Zero Dependencies)

Scans local .txt or .md contracts completely offline for 10 high-risk commercial clauses
(unlimited liability, background IP capture, unilateral termination, perpetual non-compete,
auto-renewal traps, Net 60/90 payment delays, and one-sided indemnification) and outputs
a 0-100 Contract Safety Score with exact compromise redline clauses.

Usage:
  python scripts/contract_auditor.py --file ./contract.txt
  python scripts/contract_auditor.py --text "Contractor agrees to unlimited liability..."
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

# (rule_id, severity, title, regex, redline_fix)
CLAUSE_RULES: List[Tuple[str, str, str, re.Pattern, str]] = [
    (
        "LEG-001",
        "CRITICAL",
        "Unlimited liability / uncapped damages exposure",
        re.compile(r"\b(?:unlimited\s+liability|no\s+cap\s+on\s+liability|liable\s+for\s+all\s+(?:direct,?\s+)?indirect|consequential\s+damages\s+without\s+limit)\b", re.IGNORECASE),
        "Redline: Cap total aggregate liability to fees paid in the preceding 12 months and mutually exclude indirect/consequential damages.",
    ),
    (
        "LEG-002",
        "CRITICAL",
        "Overbroad IP assignment (risk of losing pre-existing / background IP)",
        re.compile(r"\b(?:all\s+intellectual\s+property\s+(?:now\s+or\s+hereafter|past,?\s+present)|assigns?\s+all\s+right,?\s+title,?\s+and\s+interest\s+in\s+all\s+work|work\s+made\s+for\s+hire\s+including\s+pre-existing)\b", re.IGNORECASE),
        "Redline: Carve out Background IP explicitly — assign ownership ONLY to custom deliverables upon full payment, granting a non-exclusive license to pre-existing tools.",
    ),
    (
        "LEG-003",
        "HIGH",
        "Unilateral termination without notice or payment protection",
        re.compile(r"\b(?:terminate\s+(?:this\s+agreement\s+)?(?:immediately|at\s+any\s+time)\s+without\s+(?:cause|notice|liability)|cancel\s+without\s+payment)\b", re.IGNORECASE),
        "Redline: Require at least 14-30 days written notice for termination for convenience and guarantee payment for all work completed and non-cancellable expenses up to termination date.",
    ),
    (
        "LEG-004",
        "HIGH",
        "Restrictive or perpetual non-compete / non-solicitation clause",
        re.compile(r"\b(?:non-compete|not\s+compete|perpetual\s+restriction|for\s+a\s+period\s+of\s+(?:[3-9]|\d{2,})\s+years?\s+(?:following|after))\b", re.IGNORECASE),
        "Redline: Delete broad non-compete for independent contractors, or narrow strictly to named direct competitors for <= 6-12 months.",
    ),
    (
        "LEG-005",
        "HIGH",
        "One-sided indemnification obligation",
        re.compile(r"\b(?:shall\s+(?:solely\s+)?indemnify,?\s+defend,?\s+and\s+hold\s+harmless|indemnify\s+client\s+from\s+any\s+and\s+all\s+claims)\b", re.IGNORECASE),
        "Redline: Make indemnification mutual, limited to third-party IP infringement or gross negligence, and subject to the overall liability cap.",
    ),
    (
        "LEG-006",
        "MEDIUM",
        "Automatic renewal trap (auto-renewal)",
        re.compile(r"\b(?:automatically\s+renew|auto-renew(?:al)?|evergreen\s+term)\b", re.IGNORECASE),
        "Redline: Require written renewal consent or add a reminder + easy 15-30 day opt-out window before renewal.",
    ),
    (
        "LEG-007",
        "MEDIUM",
        "Delayed payment terms (Net 60 / Net 90 / Pay-when-paid)",
        re.compile(r"\b(?:net\s*(?:60|90|120)|within\s+(?:60|90|120)\s+days|pay[\s-]when[\s-]paid)\b", re.IGNORECASE),
        "Redline: Negotiate Net 15 or Net 30 payment terms, a 30-50% upfront milestone deposit, and a 1.5%/month late-payment fee.",
    ),
    (
        "LEG-008",
        "MEDIUM",
        "Unilateral right to modify terms or scope",
        re.compile(r"\b(?:reserves?\s+the\s+right\s+to\s+(?:modify|change|amend)\s+(?:these\s+)?terms\s+at\s+any\s+time|sole\s+discretion\s+to\s+change\s+scope)\b", re.IGNORECASE),
        "Redline: Require mutual written agreement (signed Change Order) for any modification to scope, fees, or contract terms.",
    ),
]

PENALTIES = {"CRITICAL": 25, "HIGH": 14, "MEDIUM": 7, "LOW": 3}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def audit_contract(text: str) -> Dict[str, Any]:
    clean = (text or "").strip()
    if not clean:
        raise ValueError("Contract text is empty. Provide --file or --text.")

    findings: List[Dict[str, Any]] = []
    lines = clean.splitlines()

    for lineno, line in enumerate(lines, start=1):
        s = line.strip()
        if not s:
            continue
        for rule_id, sev, title, pat, fix in CLAUSE_RULES:
            m = pat.search(line)
            if m:
                findings.append({
                    "rule_id": rule_id,
                    "severity": sev,
                    "line": lineno,
                    "title": title,
                    "matched_text": m.group(0),
                    "compromise_redline": fix,
                })

    low = clean.lower()
    if "governing law" not in low and "jurisdiction" not in low:
        findings.append({
            "rule_id": "LEG-009",
            "severity": "LOW",
            "line": 1,
            "title": "No Governing Law / Jurisdiction clause detected",
            "matched_text": "Missing clause",
            "compromise_redline": "Add a clear Governing Law & Venue clause specifying a neutral or home jurisdiction.",
        })

    if "confidential" in low and "mutual" not in low and "receiving party" not in low:
        findings.append({
            "rule_id": "LEG-010",
            "severity": "LOW",
            "line": 1,
            "title": "Confidentiality may be one-sided (check mutual protection)",
            "matched_text": "One-way confidentiality",
            "compromise_redline": "Make confidentiality obligations mutual so both parties' proprietary methods and pricing are protected.",
        })

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "HIGH_LEGAL_RISK" if (counts["CRITICAL"] > 0 or score < 60) else ("NEGOTIATE_REDLINES" if (counts["HIGH"] > 0 or score < 85) else "SIGN_SAFE")

    return {
        "word_count": len(re.findall(r"\S+", clean)),
        "contract_safety_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
        "disclaimer": "Assistive commercial contract review only — not formal legal advice. Consult a qualified attorney before signing high-value agreements.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ContractShield Global — NDA, MSA & Freelance Contract Red-Flag Auditor")
    parser.add_argument("--file", default="", help="Path to local .txt or .md contract file")
    parser.add_argument("--text", default="", help="Inline contract text to audit")
    args = parser.parse_args()

    raw = args.text
    if args.file:
        fp = Path(args.file).resolve()
        if not fp.exists():
            print(json.dumps({"error": f"File not found: {fp}"}, indent=2))
            return 2
        raw = fp.read_text(encoding="utf-8", errors="ignore")

    try:
        report = audit_contract(raw)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
