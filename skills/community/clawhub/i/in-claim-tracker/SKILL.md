---
name: in-claim-tracker
description: Track a pending insurance claim on the insurer portal after login, draft follow-ups and escalate via Bima Bharosa (claim status, IRDAI grievance)
homepage: https://bimabharosa.irdai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "credit-insurance",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "families"
      ],
      "evidence": "https://bimabharosa.irdai.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Track a claim and follow up

## When to use

- "claim ka status kya hai?"
- "Claim ka status kya hai?"
- "My insurance claim is pending, how do I follow up?"
- The user forwards a document or message related to this task.

## What you need

The insurer's name, claim number and policy number, and the user's own login on the insurer portal.
The portal differs by insurer; ask for the insurer's official site if not known.

## Steps

1. Open the insurer's official claim page in the OpenClaw browser, or https://bimabharosa.irdai.gov.in for a complaint already filed. Let the user log in and type OTP or captcha themselves.
2. Read, without changing anything: claim status, date of last update, documents pending and amount approved if shown.
3. If documents are pending, list them for the user.
4. If the claim has been stuck, draft a follow-up email to the insurer with the claim number and dates, asking for a written status and timeline.
5. If there is still no answer, explain the escalation: insurer grievance officer, then a complaint on Bima Bharosa, then the Insurance Ombudsman. Tell the user to check the linked pages for current time limits.
6. If the portal is down or changed, ask the user for a screenshot or SMS of the status.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the status and last update date, then what is pending and the follow-up draft.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://bimabharosa.irdai.gov.in
