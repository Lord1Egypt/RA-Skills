#!/usr/bin/env python3
"""
PrivacyGuard — GDPR & CCPA Cookie, Tracker & Consent Codebase Auditor
Zero-dependency Python 3 scanner that audits HTML/JSX/TSX/JS/Vue files locally
for unconsented third-party trackers (GA4, Meta Pixel, TikTok, Hotjar, Mixpanel),
missing Consent Mode v2 / CMP gates, non-HttpOnly/insecure cookies, and missing
privacy policy / opt-out links. Outputs a 0-100 Privacy Compliance Score.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SCAN_EXTS = {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
SKIP_DIRS = {"node_modules", ".next", "dist", "build", ".git", ".venv", "venv", "__pycache__"}

TRACKER_PATTERNS = [
    ("Google Analytics / GTM", re.compile(r"(?:googletagmanager\.com/gtag|google-analytics\.com|G-[A-Z0-9]{6,}|GTM-[A-Z0-9]{5,})", re.IGNORECASE), "HIGH", "Gate GA4/GTM behind Google Consent Mode v2 (`ad_storage: 'denied'`, `analytics_storage: 'denied'` by default)."),
    ("Meta / Facebook Pixel", re.compile(r"(?:connect\.facebook\.net|fbq\s*\(\s*['\"]init['\"])", re.IGNORECASE), "CRITICAL", "Do not initialize Meta Pixel before explicit marketing consent (`fbq('consent', 'revoke')` until opt-in)."),
    ("TikTok / LinkedIn Ad Pixel", re.compile(r"(?:analytics\.tiktok\.com|snap\.licdn\.com|lintrk\s*\()", re.IGNORECASE), "HIGH", "Load ad retargeting pixels only after user grants marketing consent."),
    ("Session Replay (Hotjar / Clarity / FullStory)", re.compile(r"(?:static\.hotjar\.com|clarity\.ms/tag|fullstory\.com/s/fs\.js)", re.IGNORECASE), "HIGH", "Mask PII form inputs and require analytics consent before starting session recording."),
    ("Product Analytics (Mixpanel / Segment / PostHog)", re.compile(r"(?:cdn\.mxpnl\.com|cdn\.segment\.com|posthog\.init)", re.IGNORECASE), "MEDIUM", "Configure cookieless/opt-out-by-default mode until consent is recorded."),
]

CONSENT_SIGNALS = re.compile(
    r"(?:CookieConsent|cookie-banner|consent_mode|gtag\s*\(\s*['\"]consent['\"]|OneTrust|Cookiebot|klaro|tarteaucitron|opt_out_capturing|acceptCookies)",
    re.IGNORECASE,
)

INSECURE_COOKIE_RE = re.compile(r"document\.cookie\s*=", re.IGNORECASE)
PRIVACY_LINK_RE = re.compile(r"(?:privacy[-_ ]?policy|/privacy|do not sell|ccpa|gdpr)", re.IGNORECASE)
PII_FORM_RE = re.compile(r"<input[^>]+(?:type=['\"]email['\"]|name=['\"](?:email|phone|ssn|dob|address)['\"])", re.IGNORECASE)
CONSENT_CHECKBOX_RE = re.compile(r"(?:agree.*privacy|consent|unsubscribe|opt[- ]?in|terms)", re.IGNORECASE)


def audit_directory(root: Path) -> dict[str, Any]:
    files_scanned = 0
    findings: list[dict[str, Any]] = []
    has_consent_mechanism = False
    has_privacy_link = False
    trackers_found: set[str] = set()

    target_files = [root] if root.is_file() else [
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in SCAN_EXTS and not any(part in SKIP_DIRS for part in p.parts)
    ]

    for fp in sorted(target_files):
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        files_scanned += 1
        rel = str(fp.relative_to(root)) if root.is_dir() else fp.name

        if CONSENT_SIGNALS.search(text):
            has_consent_mechanism = True
        if PRIVACY_LINK_RE.search(text):
            has_privacy_link = True

        # Check trackers
        for name, rx, sev, fix in TRACKER_PATTERNS:
            if rx.search(text):
                trackers_found.add(name)
                if not CONSENT_SIGNALS.search(text):
                    findings.append({
                        "rule_id": "PRIV-001",
                        "severity": sev,
                        "file": rel,
                        "issue": f"{name} detected without local consent gate in file.",
                        "fix": fix,
                    })

        # Check direct document.cookie writes missing Secure / SameSite
        for idx, line in enumerate(text.splitlines(), 1):
            if INSECURE_COOKIE_RE.search(line):
                low = line.lower()
                if "secure" not in low or "samesite" not in low:
                    findings.append({
                        "rule_id": "PRIV-002",
                        "severity": "MEDIUM",
                        "file": f"{rel}:{idx}",
                        "issue": "Client-side `document.cookie` set without `Secure` and `SameSite=Lax/Strict` attributes.",
                        "fix": "Set cookies server-side with `HttpOnly; Secure; SameSite=Lax` or append `; Secure; SameSite=Lax`.",
                    })

        # Check PII collection forms without nearby consent/privacy notice
        if PII_FORM_RE.search(text) and not CONSENT_CHECKBOX_RE.search(text):
            findings.append({
                "rule_id": "PRIV-003",
                "severity": "MEDIUM",
                "file": rel,
                "issue": "PII input form (email/phone/address) found without visible consent or privacy notice text.",
                "fix": "Add clear data-usage disclosure and a link to your Privacy Policy near form submission.",
            })

    if trackers_found and not has_consent_mechanism:
        findings.insert(0, {
            "rule_id": "PRIV-004",
            "severity": "CRITICAL",
            "file": "project-wide",
            "issue": f"{len(trackers_found)} third-party tracker(s) active ({', '.join(sorted(trackers_found))}) with zero Consent Management / Consent Mode v2 detected.",
            "fix": "Implement a GDPR/CCPA cookie consent banner and block non-essential scripts until explicit opt-in.",
        })

    if files_scanned > 0 and not has_privacy_link:
        findings.append({
            "rule_id": "PRIV-005",
            "severity": "HIGH",
            "file": "project-wide",
            "issue": "No Privacy Policy or CCPA 'Do Not Sell / Share' link detected in scanned frontend files.",
            "fix": "Add a persistent footer link to `/privacy` and a CCPA opt-out control.",
        })

    # Score 0-100
    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if counts["CRITICAL"] > 0 or score < 55:
        verdict = "NON_COMPLIANT"
    elif counts["HIGH"] > 0 or score < 85:
        verdict = "NEEDS_CONSENT_HARDENING"
    else:
        verdict = "PRIVACY_READY"

    return {
        "target": str(root),
        "files_scanned": files_scanned,
        "trackers_detected": sorted(trackers_found),
        "consent_mechanism_detected": has_consent_mechanism,
        "privacy_link_detected": has_privacy_link,
        "privacy_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="PrivacyGuard — GDPR & CCPA Cookie/Tracker Auditor")
    parser.add_argument("target", nargs="?", default=".", help="Path to frontend directory or HTML/JS file")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(json.dumps({"error": f"Path not found: {args.target}"}), file=sys.stderr)
        return 1

    report = audit_directory(target)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
