---
name: in-refund-status-2
description: Track an IRCTC refund after cancellation or TDR and flag a delay (IRCTC refund status, refund nahi aaya, TDR refund).
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "💸", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://contents.irctc.co.in/en/RefundCancellationRules.pdf",
        "checked": "2026-12-19",
      },
  }
---

# IRCTC refund status

## When to use

- "refund abhi tak nahi aaya"
- "Where is my IRCTC refund for the cancelled ticket?"
- "Cancel kiya tha, paisa kab milega?"

## What you need

The PNR or booking date, and the user logged in to IRCTC in the browser on their own machine. The user types the password, captcha and OTP.

## Steps

1. Open https://www.irctc.co.in in the user's browser and ask the user to sign in themselves.
2. Go to the user's booked ticket history or transaction list and open the cancelled ticket. Read the cancellation date, refund amount and refund status.
3. Compare the date with the rules in https://contents.irctc.co.in/en/RefundCancellationRules.pdf and say whether the refund is within the stated time; do not state a number of days unless you read it in that document.
4. If the refund is delayed, tell the user to file a TDR or complaint on the IRCTC site, and offer `in-tdr-filing`. Check with their bank only after the stated period has passed.
5. On captcha or OTP, ask the user to enter it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show only the last four digits of any card or bank account. Do not keep the IRCTC password.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Refund status and amount first, then whether it is late and what to do.

## Sources

https://www.irctc.co.in
https://contents.irctc.co.in/en/RefundCancellationRules.pdf
