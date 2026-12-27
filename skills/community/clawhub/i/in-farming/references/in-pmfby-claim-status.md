---
name: in-pmfby-claim-status
description: Check whether a PMFBY crop insurance claim is settled and the paid amount (bima claim ka paisa, claim status, Krishak Rakshak).
homepage: https://pmfby.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "mr", "te"],
        "users": ["farmers"],
        "evidence": "https://www.freepressjournal.in/amp/indore/madhya-pradesh-ratlam-farmers-still-await-insurance-payouts-for-crop-loss-incurred-years-ago",
        "checked": "2026-12-19",
      },
  }
---

# PMFBY claim status

## When to use

- "meri bima claim ka paisa kab aayega"
- "Has my PMFBY claim been paid?"
- "Claim status batao, receipt number ye hai"

## What you need

The application or policy number, or the claim ticket number, and the season and year.
The user types any OTP or captcha.

## Steps

1. Open https://pmfby.gov.in/ in the OpenClaw browser and go to the claim status page in the Farmer Corner. If the page needs a different route, use the insurer's portal named on the policy.
2. Enter the numbers the user gave. Ask the user to type the captcha and any OTP.
3. Read: claim stage (intimated, surveyed, approved, rejected, paid), the amount, the payment date and the bank account's last four digits.
4. If it is pending, say how long since intimation and suggest `in-pmfby-grievance` when it is long overdue. If rejected, read the reason and say so.
5. If the portal shows no data or an upload error, say that this is known to happen; ask the user to try again later, to contact the insurer, or to call 14447.
6. If the page has changed, say so and link it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep policy or bank numbers; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the stage and the amount first, then the date, then the next action.
Answer in the user's language.

## Sources

https://pmfby.gov.in/
