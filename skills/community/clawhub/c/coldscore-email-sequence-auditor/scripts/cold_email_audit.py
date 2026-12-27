#!/usr/bin/env python3
"""
ColdScore — Cold Email Sequence & Spam-Trigger Reply-Rate Auditor
Zero-dependency Python 3 outreach analyzer that scores cold email drafts (.txt/.md)
for spam-trigger words, excessive length (>110 words), missing personalization tokens,
high link/URL count, weak or high-friction CTAs, and poor subject-line length.
Outputs a 0-100 Reply-Rate Readiness Score + concrete rewrite fixes.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SPAM_TRIGGERS = [
    "free money", "guaranteed", "act now", "limited time", "100% free",
    "click here", "buy now", "no obligation", "winner", "urgent", "risk-free",
    "double your", "earn extra", "miracle", "exclusive deal", "lowest price",
    "dear sir", "dear madam", "to whom it may concern", "congratulations",
]

PERSONALIZATION_RE = re.compile(r"(?:\{\{[^}]+\}\}|\[(?:First Name|Company|Name|Role)[^\]]*\]|\bnoticed you\b|\bsaw your\b|\bcongrats on\b)", re.IGNORECASE)
SOFT_CTA_RE = re.compile(r"(?:worth a quick|open to a|mind if i send|interested in seeing|quick 10-min|would it help if|make sense to chat)", re.IGNORECASE)
HIGH_FRICTION_CTA_RE = re.compile(r"(?:calendly\.com|cal\.com|book a 30|book a 45|schedule a demo now|sign up today|buy now)", re.IGNORECASE)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


def audit_cold_email(text: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    subject = ""
    body_lines = lines
    if lines and lines[0].lower().startswith("subject:"):
        subject = lines[0].split(":", 1)[1].strip()
        body_lines = lines[1:]

    body = "\n".join(body_lines).strip()
    words = re.findall(r"\b[\w'-]+\b", body)
    word_count = len(words)
    low_all = text.lower()

    spam_hits = [w for w in SPAM_TRIGGERS if re.search(r"\b" + re.escape(w) + r"\b", low_all)]
    urls = URL_RE.findall(body)
    has_personalization = bool(PERSONALIZATION_RE.search(body))
    has_soft_cta = bool(SOFT_CTA_RE.search(body))
    has_high_friction_cta = bool(HIGH_FRICTION_CTA_RE.search(body))
    all_caps_words = [w for w in re.findall(r"\b[A-Z]{4,}\b", text) if w not in {"HTML", "SAAS", "B2B", "CRM", "SEO", "GEO", "ROI", "KPI", "API", "SQL", "GDPR"}]
    exclamations = text.count("!")

    findings: list[dict[str, Any]] = []

    if spam_hits:
        findings.append({
            "rule_id": "COLD-001",
            "severity": "CRITICAL",
            "issue": f"Spam-filter trigger phrases detected ({len(spam_hits)}): {', '.join(spam_hits[:5])}.",
            "fix": "Remove promotional hype phrases immediately to protect inbox placement.",
        })

    if subject:
        subj_words = len(subject.split())
        if subj_words > 7 or len(subject) > 55:
            findings.append({
                "rule_id": "COLD-002",
                "severity": "MEDIUM",
                "issue": f"Subject line is too long ({subj_words} words / {len(subject)} chars) — truncates on mobile.",
                "fix": "Keep subject lines to 2–5 lowercase, internal-style words (e.g., `quick question on {{company}}`).",
            })
    else:
        findings.append({
            "rule_id": "COLD-002",
            "severity": "MEDIUM",
            "issue": "No `Subject:` line provided for audit.",
            "fix": "Include `Subject: ...` on line 1 (2–5 conversational words).",
        })

    if word_count > 125:
        findings.append({
            "rule_id": "COLD-003",
            "severity": "HIGH",
            "issue": f"Email body is too long ({word_count} words) — cold prospects skim on mobile in 5 seconds.",
            "fix": "Cut body to 55–95 words (1 observation + 1 concrete value proof + 1 low-friction question).",
        })

    if len(urls) >= 2:
        findings.append({
            "rule_id": "COLD-004",
            "severity": "HIGH",
            "issue": f"{len(urls)} external links detected — multiple links in cold email #1 hurt Gmail/Outlook deliverability.",
            "fix": "Remove all links from cold email #1; offer to send a short Loom/resource only after they reply.",
        })

    if not has_personalization:
        findings.append({
            "rule_id": "COLD-005",
            "severity": "HIGH",
            "issue": "No personalization hook or merge variable (`{{first_name}}`, `{{company}}`, specific trigger) detected.",
            "fix": "Open line 1 with a specific trigger about the prospect's company, role, or recent launch.",
        })

    if has_high_friction_cta:
        findings.append({
            "rule_id": "COLD-006",
            "severity": "MEDIUM",
            "issue": "High-friction CTA (calendar link / 30-min call ask) in initial cold email lowers reply rate.",
            "fix": "Switch to an interest-based soft CTA (e.g., `'Mind if I send a 60-second teardown?'`).",
        })
    elif not has_soft_cta:
        findings.append({
            "rule_id": "COLD-006",
            "severity": "MEDIUM",
            "issue": "No clear low-friction reply question at the end of the email.",
            "fix": "End with one simple yes/no question that takes 3 seconds to answer.",
        })

    if exclamations >= 3 or len(all_caps_words) >= 2:
        findings.append({
            "rule_id": "COLD-007",
            "severity": "MEDIUM",
            "issue": f"Over-excited punctuation/casing ({exclamations} exclamation marks, {len(all_caps_words)} ALL-CAPS words).",
            "fix": "Use calm, peer-to-peer tone with max 1 exclamation mark and zero ALL-CAPS hype.",
        })

    penalties = {"CRITICAL": 35, "HIGH": 16, "MEDIUM": 8}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "INBOX_AND_REPLY_READY"
    elif counts["CRITICAL"] > 0 or score < 55:
        verdict = "SPAM_OR_LOW_REPLY_RISK"
    else:
        verdict = "TIGHTEN_FOR_HIGHER_REPLIES"

    return {
        "subject": subject or None,
        "body_word_count": word_count,
        "links_count": len(urls),
        "spam_triggers_found": spam_hits,
        "has_personalization": has_personalization,
        "has_soft_cta": has_soft_cta,
        "reply_readiness_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ColdScore — Cold Email Sequence & Spam-Trigger Auditor")
    parser.add_argument("file", help="Path to cold email draft (.txt or .md)")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_cold_email(fp.read_text(encoding="utf-8", errors="replace")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
