---
name: in-sebi-complaint
description: Draft and guide an investor complaint against a broker, AMC or listed company on SEBI SCORES (SEBI complaint, SCORES, broker, investor grievance).
homepage: https://scores.sebi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📣", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["investors"],
        "evidence": "https://scores.sebi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# File complaint on SEBI SCORES

## When to use

- "broker ne paise nahi diye complaint"
- "File a SEBI complaint against my broker"
- "Company ne dividend nahi diya, shikayat kaise karu?"

## What you need

The entity complained about, a short timeline, the amount, proof (statements, emails, contract notes) and whether the user first complained to the entity.
The user's own SCORES login; the user types the OTP.

## Steps

1. Ask whether the user already complained to the entity and kept the reply; the SCORES page may expect that, so confirm on https://scores.sebi.gov.in/.
2. Draft the complaint in plain English: who, what happened, dates, amount, what the user wants. Show it to the user and edit until they accept.
3. Open https://scores.sebi.gov.in/ in the OpenClaw browser and go to the new complaint page once the user is logged in. The user types credentials, OTP and captcha.
4. Choose the category and entity as the page lists them, paste the approved text, and attach the proof the user sends.
5. If the page changed or is down, say so and give the user the drafted text to submit themselves.
6. Before the final submit, show the full complaint and attachments and wait for yes. Note the complaint number shown and tell the user to save it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep contract notes, statements or client codes after the draft is done.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: complaint submitted with its number, or draft ready. Then the next action, such as tracking it on the same page or using `in-smart-odr` if unresolved.

## Sources

https://scores.sebi.gov.in/
