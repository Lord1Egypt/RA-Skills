---
name: coldscore-email-sequence-auditor
description: Audit B2B cold emails locally for spam-trigger words, length over 110 words, link bloat, missing personalization, and high-friction CTAs with a 0-100 Score.
---

# ColdScore — Cold Email Sequence & Spam-Trigger Reply-Rate Auditor

Stop landing in Promotions or Spam and boost B2B cold reply rates. ColdScore runs a zero-dependency Python 3 outreach analyzer (`scripts/cold_email_audit.py`) locally on any `.txt` or `.md` cold email draft and outputs a **0–100 Reply-Rate Readiness Score**.

## When to Use This Skill
- Reviewing cold outbound sequences before loading them into Instantly, Smartlead, Apollo, or HubSpot.
- Diagnosing why campaigns have low open/reply rates or land in spam folders.
- Tightening bloated 200-word sales pitches into crisp 70-word peer-to-peer messages.

## Workflow
1. Run the deterministic cold-email auditor on the draft file:
   ```bash
   python scripts/cold_email_audit.py <email-draft.txt>
   ```
2. Review the **0–100 Reply-Rate Readiness Score**, verdict (`INBOX_AND_REPLY_READY`, `TIGHTEN_FOR_HIGHER_REPLIES`, or `SPAM_OR_LOW_REPLY_RISK`), `spam_triggers_found`, `body_word_count`, and `links_count`.
3. Deliver a **High-Reply Rewrite Pack**:
   - 3 short (2–5 word) curiosity subject lines.
   - A tightened 60–90 word version with a personalized line-1 trigger, zero spam words, zero cold links, and a 3-second soft CTA.
   - A 2-sentence Day-3 follow-up bump.
