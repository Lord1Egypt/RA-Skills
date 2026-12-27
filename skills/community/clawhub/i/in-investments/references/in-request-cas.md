---
name: in-request-cas
description: Request a free consolidated account statement (CAS) of all mutual funds by PAN and email through MFCentral (CAS, MFCentral, CAMS, KFintech, statement).
homepage: https://www.mfcentral.com/
metadata:
  {
    "openclaw": { "emoji": "📩", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "salaried"],
        "evidence": "https://www.5paisa.com/blog/sip-contributions-reach-record-rs32490-crore-in-september-2026",
        "checked": "2026-12-19",
      },
  }
---

# Get my CAS by email

## When to use

- "mera sab mutual fund ka statement mangwao"
- "Get my mutual fund statement for all funds"
- "CAS email pe bhej do"

## What you need

The user's PAN, the email and mobile registered with the funds, and the period wanted.
The user types the OTP and any password they set for the PDF.

## Steps

1. Open https://www.mfcentral.com/ in the OpenClaw browser and find the Consolidated Account Statement request option.
2. Choose the statement type and period the user wants (a detailed statement with all transactions or a summary), as the page offers.
3. Enter the PAN, email and mobile the user gives. Tell the user an OTP will arrive on their mobile; they type it into the page.
4. On captcha or a changed page, stop and ask the user. If the portal is down, tell the user to retry later or use the CAMS or KFintech request page they choose.
5. Before the final submit, show the PAN last four digits, email and period and wait for yes.
6. Tell the user the statement arrives by email, protected by a password they set, and to open it with the `in-portfolio-value` or `in-overlap` skills.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the PAN, email, OTP or the password after the request.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: whether the request was submitted and to which email. Then the next step.

## Sources

https://www.mfcentral.com/
