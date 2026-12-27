# AI Voice Receptionist & Missed-Call Handler (Enterprise Edition)

Turn every missed call into a booked appointment or instant emergency dispatch in **under 10 seconds**—using pure Python stdlib and an Agensi.io-ready `SKILL.md` workflow with **\$0.00 monthly SaaS fees**.

## Included Files
- `SKILL.md` — Complete Agensi.io autonomous receptionist skill with YAML frontmatter, 10-second greeting protocol, 4-way multi-intent triage (Urgent Emergency, Appointment Booking, Price Inquiry, Spam Filtration), and anti-hallucination guardrails.
- `app.py` — Zero-dependency Python webhook router (`ReceptionistRouter`, `IntentClassifier`, `AppointmentManager`) with phone sanitization and JSON + CSV persistence.
- `B2B_PITCH_AND_PRICING_GUIDE.md` — Ready-to-use cold outreach templates (Dental, Plumbers, Salons, Real Estate) and 3-tier ROI pricing sheet.
- `cover.png` — Branded marketplace cover graphic.

## Quickstart (30 Seconds)
Requires **Python 3.10+** (zero third-party packages required for `app.py`).

```bash
python app.py
```

The built-in self-test simulates an urgent dental emergency webhook payload, classifies it as `Urgent` (`CRITICAL`), triggers `[URGENT EMERGENCY]` escalation, and persists the record to JSON & CSV.

## Using with Agensi.io / AI Agents
1. Import `SKILL.md` into your Agensi.io agent or compatible AI agent runtime.
2. Connect your missed-call / SMS / WhatsApp webhook to `process_incoming_payload(payload)` in `app.py`.
3. Customize `[Business Name]`, operating hours, and calendar slots in your business config.
