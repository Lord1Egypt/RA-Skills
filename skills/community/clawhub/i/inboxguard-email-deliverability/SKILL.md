---
name: inboxguard-email-deliverability
description: Cold email spam-word, deliverability, and DNS alignment auditor — scores subject lines and bodies 0-100 against Google/Yahoo rules, removes spam triggers, and rewrites high-reply plain-text outreach.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# InboxGuard — Cold Email Deliverability & Spam Auditor

Keep your outbound domains out of spam folders under strict Google/Yahoo `<0.1%` complaint mandates. **InboxGuard** scores any cold email offline for spam phrases, link bloat, word count, and casing, then rewrites it for Primary Inbox placement.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a B2B cold email draft for **spam trigger phrases, link risk, and length** (`0–100 Inbox Placement Score`).
- Rewrite promotional cold outreach into concise, high-reply **50–90 word plain-text emails**.
- Verify **SPF, DKIM, and DMARC** domain alignment requirements before launching a campaign.

---

## Step 1: Run the Deterministic Deliverability Auditor

```bash
python scripts/email_deliverability.py \
  --subject "Quick question about your checkout flow" \
  --body "Hi Alex, noticed your store..."
```

---

## Step 2: Rewrite for Primary Inbox Placement

1. Eliminate every flagged phrase in `spam_phrases_found`.
2. Tighten subject to **3–6 natural words** (`<= 50 chars`) and body to **50–90 words** with **0 links** on touch #1.
3. End with a low-friction, interest-based CTA (e.g., *"Worth a quick 2-minute look?"*) + polite opt-out line.
4. Re-run `email_deliverability.py` on the rewritten version to confirm `PRIMARY_INBOX_READY` (`>= 85/100`).

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** Static email deliverability & DNS SPF/DKIM/DMARC record analyzer; optional DNS lookup only on user-specified domains.




