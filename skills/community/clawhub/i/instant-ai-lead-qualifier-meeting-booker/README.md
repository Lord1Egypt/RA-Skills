# Instant AI Lead Qualifier & Meeting Booker (Enterprise Edition)

Engage every inbound lead within **60 seconds**, qualify them with a conversational **BANT framework** (Budget, Authority, Need, Timeline), handle objections gracefully, filter spam/low-budget leads, and auto-book Hot leads straight onto your calendar—using pure Python stdlib with **\$0.00 monthly SaaS cost**.

## Included Files
- `SKILL.md` — Complete Agensi.io SDR skill with YAML frontmatter, 60-second greeting protocol, 4-step BANT qualification, objection-handling scripts, multilingual support, and GDPR/PDPL compliance guardrails.
- `app.py` — Zero-dependency Python 3 BANT scoring engine (`LeadQualifierEngine`) that computes deterministic `0–100` scores, classifies leads (`Hot`, `Warm`, `Cold`), and persists structured JSON & CSV outputs.
- `cover.png` & `logo.png` — Branded marketplace cover banner and icon.

## Quickstart (30 Seconds)
Requires **Python 3.10+** (zero third-party packages needed for `app.py`).

```bash
python app.py
```

## Using with Agensi.io
1. Import `SKILL.md` into your Agensi.io agent workspace.
2. Customize `[Client Company Name]`, `[Calendar Link]` (Calendly / Cal.com), and budget thresholds.
3. Connect inbound WhatsApp, Web Chat, or Email webhooks to `app.py` for deterministic BANT scoring and CRM-ready CSV/JSON logging.
