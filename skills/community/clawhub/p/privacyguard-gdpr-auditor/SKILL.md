---
name: privacyguard-gdpr-auditor
description: Audit frontend HTML/JS/React/Next.js code locally for unconsented GA4, Meta Pixel, Hotjar trackers, insecure cookies, and missing GDPR/CCPA consent gates.
---

# PrivacyGuard — GDPR & CCPA Cookie, Tracker & Consent Auditor

Catch GDPR/CCPA privacy compliance blockers before launch or enterprise security review. PrivacyGuard runs a deterministic, zero-dependency Python 3 scanner (`scripts/gdpr_audit.py`) locally across HTML, JS, TS, React, Next.js, Vue, Svelte, and Astro codebases.

## When to Use This Skill
- Launching a SaaS, landing page, or e-commerce store targeting EU (GDPR) or California (CCPA/CPRA) users.
- Checking whether Google Analytics, Meta Pixel, TikTok Pixel, or Hotjar fire before explicit user opt-in.
- Auditing client-side `document.cookie` calls and PII capture forms for missing disclosures.

## Workflow
1. Run the deterministic privacy scanner on the frontend directory:
   ```bash
   python scripts/gdpr_audit.py <frontend-dir>
   ```
2. Review the **0–100 Privacy Compliance Score** and verdict (`PRIVACY_READY`, `NEEDS_CONSENT_HARDENING`, or `NON_COMPLIANT`).
3. Inspect `trackers_detected`, `consent_mechanism_detected`, and every finding (`PRIV-001` through `PRIV-005`).
4. Deliver a prioritized remediation plan with exact code fixes:
   - Gate GA4/GTM with **Google Consent Mode v2** (`analytics_storage: 'denied'`, `ad_storage: 'denied'` default).
   - Defer Meta/TikTok/Hotjar initialization until explicit opt-in.
   - Add `Secure; SameSite=Lax` (or server-side `HttpOnly`) to cookies and add a footer `/privacy` + CCPA opt-out link.

## Disclaimer
- Technical privacy engineering audit; consult a qualified privacy attorney for formal GDPR/CCPA legal sign-off.
