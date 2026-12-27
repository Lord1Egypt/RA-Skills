---
name: in-kyc-status
description: Check whether PAN KYC is validated for mutual funds and stocks on KRA sites (KYC status, KRA, CVL KRA, CAMS KRA, KYC valid).
homepage: https://www.cvlkra.com/
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["beginners", "rural"],
        "evidence": "https://www.sebi.gov.in/investor.html",
        "checked": "2026-12-19",
      },
  }
---

# Check KYC status

## When to use

- "mera KYC valid hai ya nahi"
- "Check my KYC status with PAN"
- "Is my KYC registered for mutual funds?"

## What you need

The user's PAN and, where the page asks, their date of birth. The user types any OTP or captcha.
If the user is unwilling to share the PAN, say that the check cannot be done without it.

## Steps

1. Open https://www.cvlkra.com/ in the OpenClaw browser and find the KYC status enquiry. If it does not work, try https://www.camskra.com/ .
2. Enter the PAN in the field the page asks. If it asks for a date of birth, ask the user for it.
3. The page uses a captcha or an OTP. Ask the user to solve or type it themselves; do not attempt to bypass it.
4. Read the status: for example registered, validated, on hold or rejected, and the date. Report it as the page states it.
5. If the status is on hold or rejected, use the `in-kyc-reject-fix` skill for the next step.
6. If both pages are down or have changed, give the links and the SEBI investor page, and ask the user to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the PAN or date of birth after the check. Show the PAN only as the last four characters.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the KYC status as shown, with the date. Then what it means for investing and the next action.

## Sources

https://www.cvlkra.com/
https://www.camskra.com/
https://www.sebi.gov.in/investor.html
