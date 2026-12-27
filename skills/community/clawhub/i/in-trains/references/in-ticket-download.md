---
name: in-ticket-download
description: Get an IRCTC e-ticket PDF again or resend the ticket by SMS or email (download e-ticket, ticket PDF, ERS, resend ticket).
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "📥", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# Download an IRCTC e-ticket

## When to use

- "ticket PDF bhejo"
- "Download my train ticket"
- "Mera ticket SMS dobara bhejo"

## What you need

The PNR or the journey date, and the user signed in to IRCTC in the browser on their own machine.

## Steps

1. Ask the user to sign in at https://www.irctc.co.in themselves, including the captcha and OTP.
2. Open the booked ticket history, find the ticket by PNR or date, and use the option to print or download the e-ticket (ERS), or to resend by SMS or email.
3. Download the PDF and send it to the user in chat only if they asked for it here; otherwise say where it was saved.
4. If the ticket is not listed, ask whether it was booked with another IRCTC account or a different mobile number.
5. Cancelled or old tickets may not offer a download; say so. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the ticket file or passenger details after sending it.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Confirm the ticket was found, then give the file or where it was sent.

## Sources

https://www.irctc.co.in
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
