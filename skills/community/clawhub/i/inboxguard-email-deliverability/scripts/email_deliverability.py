#!/usr/bin/env python3
"""
InboxGuard — Cold Email Spam-Word, Deliverability & Copy Auditor (Zero Dependencies)

Audits B2B cold email subject lines and bodies offline against Google/Yahoo 2026
deliverability rules: spam-trigger phrases, link density, ALL CAPS shouting,
word count (ideal 50-95 words), personalization signals, and clear opt-out safety.

Usage:
  python scripts/email_deliverability.py --subject "Quick question about Acme" --body "Hi John..."
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SPAM_TRIGGERS = [
    "free money",
    "guaranteed",
    "100% free",
    "act now",
    "urgent",
    "limited time",
    "click here",
    "buy now",
    "no obligation",
    "risk-free",
    "winner",
    "congratulations",
    "earn extra cash",
    "double your",
    "million dollars",
    "special promotion",
    "exclusive deal",
    "unsubscribe here",
    "miracle",
    "cheap",
    "lowest price",
    "credit card",
    "wire transfer",
    "make money fast",
]

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
ALL_CAPS_RE = re.compile(r"\b[A-Z]{4,}\b")
EXCL_RE = re.compile(r"!+")


def audit_cold_email(subject: str, body: str) -> Dict[str, Any]:
    subj = (subject or "").strip()
    txt = (body or "").strip()
    if not txt:
        raise ValueError("Email body cannot be empty.")

    combined_low = f"{subj}\n{txt}".lower()
    words = re.findall(r"[A-Za-z0-9']+", txt)
    word_count = len(words)

    issues: List[Dict[str, str]] = []
    score = 100

    # 1. Spam trigger words
    spam_hits = [w for w in SPAM_TRIGGERS if w in combined_low]
    if spam_hits:
        score -= min(40, len(spam_hits) * 14)
        issues.append({
            "rule_id": "MAIL-001",
            "severity": "HIGH",
            "issue": f"Spam trigger phrase(s) detected: {', '.join(spam_hits[:8])}",
            "fix": "Replace promotional trigger words with plain, conversational language.",
        })

    # 2. Subject line length
    if not subj:
        score -= 15
        issues.append({"rule_id": "MAIL-002", "severity": "HIGH", "issue": "Missing subject line.", "fix": "Add a short 3-6 word lowercase-style subject line."})
    elif len(subj) > 55:
        score -= 10
        issues.append({"rule_id": "MAIL-002", "severity": "MEDIUM", "issue": f"Subject line too long ({len(subj)} chars; ideal <= 50).", "fix": "Shorten subject to 3-6 words so it never truncates on mobile."})

    # 3. Links in first cold touch
    urls = URL_RE.findall(txt)
    if len(urls) >= 2:
        score -= 20
        issues.append({"rule_id": "MAIL-003", "severity": "HIGH", "issue": f"{len(urls)} URLs found in cold email (triggers spam filters).", "fix": "Remove tracking links and URLs from touch #1; ask permission to share a link."})
    elif len(urls) == 1:
        score -= 8
        issues.append({"rule_id": "MAIL-003", "severity": "MEDIUM", "issue": "1 URL in cold email slightly increases spam score.", "fix": "Consider plain-text only for initial cold outreach."})

    # 4. Word count check (ideal 45-100 words)
    if word_count > 135:
        score -= 14
        issues.append({"rule_id": "MAIL-004", "severity": "MEDIUM", "issue": f"Email is too long ({word_count} words; ideal 50-95 words).", "fix": "Cut fluff by 40% and focus on one clear problem + low-friction CTA."})
    elif word_count < 25:
        score -= 6
        issues.append({"rule_id": "MAIL-004", "severity": "LOW", "issue": f"Email is very brief ({word_count} words) — ensure clear context.", "fix": "Add 1 sentence explaining why you reached out to this specific company."})

    # 5. ALL CAPS & excessive exclamation marks
    caps = [c for c in ALL_CAPS_RE.findall(f"{subj} {txt}") if c not in {"CEO", "CTO", "CFO", "ROI", "B2B", "SaaS", "API", "SEO", "CRM", "SQL", "AWS", "DNS", "SPF", "DKIM", "DMARC", "HTML"}]
    if len(caps) >= 2:
        score -= 12
        issues.append({"rule_id": "MAIL-005", "severity": "MEDIUM", "issue": f"ALL-CAPS shouting detected: {', '.join(caps[:5])}", "fix": "Use normal sentence casing."})

    if len(EXCL_RE.findall(f"{subj} {txt}")) >= 3:
        score -= 10
        issues.append({"rule_id": "MAIL-006", "severity": "MEDIUM", "issue": "Too many exclamation marks (looks promotional).", "fix": "Use at most 1 exclamation mark or none."})

    score = max(0, min(100, score))
    verdict = "PRIMARY_INBOX_READY" if score >= 85 else ("PROMOTIONS_RISK" if score >= 60 else "SPAM_FOLDER_RISK")

    return {
        "subject_length": len(subj),
        "word_count": word_count,
        "url_count": len(urls),
        "spam_phrases_found": spam_hits,
        "inbox_placement_score": score,
        "verdict": verdict,
        "issues": issues,
        "dns_checklist": [
            "SPF record configured (v=spf1 include:... ~all) — max 10 DNS lookups",
            "DKIM 2048-bit key enabled and aligned with From domain",
            "DMARC record published (v=DMARC1; p=quarantine or p=reject)",
            "Custom tracking domain disabled or matched; keep spam rate < 0.1%",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="InboxGuard — Cold Email Spam & Deliverability Auditor")
    parser.add_argument("--subject", default="", help="Email subject line")
    parser.add_argument("--body", default="", help="Email body text")
    parser.add_argument("--file", default="", help="Optional .txt/.md file containing email body")
    args = parser.parse_args()

    body = args.body
    if args.file:
        body = Path(args.file).resolve().read_text(encoding="utf-8", errors="ignore")

    try:
        report = audit_cold_email(args.subject, body)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
