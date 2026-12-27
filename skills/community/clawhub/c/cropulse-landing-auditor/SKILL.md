---
name: cropulse-landing-auditor
description: Audit HTML/React/Next.js landing pages locally for hero clarity, weak CTAs, high-friction forms, missing social proof, and mobile readiness with a 0-100 CRO Score.
---

# CRO-Pulse — Landing Page Conversion Rate & Friction Auditor

Stop leaking paid traffic to weak headlines, buried CTAs, and bloated signup forms. CRO-Pulse runs a zero-dependency Python 3 conversion analyzer (`scripts/cro_audit.py`) locally on any `.html`, `.jsx`, or `.tsx` landing page file and scores conversion readiness from `0–100`.

## When to Use This Skill
- Reviewing a SaaS homepage, waitlist, or lead-gen landing page before running ads or Product Hunt launches.
- Diagnosing low signup or demo-booking conversion rates.
- Rewriting weak hero copy, generic `"Submit"` buttons, and overly long lead forms.

## Workflow
1. Run the deterministic CRO auditor on the target landing page file:
   ```bash
   python scripts/cro_audit.py <path-to-page.html-or-tsx>
   ```
2. Check the **0–100 CRO Score**, verdict (`HIGH_CONVERTING`, `OPTIMIZATION_OPPORTUNITY`, or `HIGH_CONVERSION_LEAK`), and flags (`h1_headline`, `strong_ctas_count`, `max_form_fields`, `has_social_proof`, `has_faq`).
3. Present a structured conversion teardown:
   - **Above-the-Fold Rewrite:** 3 punchy 6–12 word `<h1>` headline options + benefit-driven primary CTA copy.
   - **Friction Removal:** Cut forms to 1–3 fields and add trust/guarantee microcopy right below the CTA.
   - **Objection Handling:** Add a concise 4–6 question FAQ section addressing price, setup, and risk.
