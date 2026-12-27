---
name: in-welfare-crop-insurance
description: Guide a PM Fasal Bima Yojana crop loss intimation and claim in Maharashtra (pik vima, PMFBY, crop insurance claim, 72 hours, farmer).
homepage: https://pmfby.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🌱",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-maharashtra",
      "access": "browser_login",
      "languages": [
        "mr",
        "hi",
        "en"
      ],
      "users": [
        "farmers"
      ],
      "evidence": "https://pmfby.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# PM Fasal Bima crop loss claim in Maharashtra

## When to use

- "Pik vima claim kasa karaycha?"
- "Fasal kharab ho gayi, bima claim kaise karun?"
- "72 taas madhe takrar kuthe karaychi?"

## What you need

The policy or application number, the crop, the survey number, the date and cause of loss, and photos of the damage.

## Steps

1. Tell the user at once that crop loss must be reported within 72 hours of the event; the policy documents and the portal give the exact way and the channel.
2. Open https://pmfby.gov.in in the OpenClaw browser. The portal returned a 403 or timeout to automated fetches on 2026-12-19, so it may block; if so, tell the user to open it themselves.
3. Use the crop loss intimation option and fill the policy number, crop, date, cause and survey number from what the user gave you.
4. Upload photos only if the user sends them.
5. Show the summary, then follow the Approval section before submit.
6. After submit, read out the intimation or ticket number.
7. If the site is down, times out, blocks the browser or looks different from these steps, stop, say so, link the official page and ask the user to check it or retry later; do not guess a field or a button.
   If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep OTPs, passwords or uploaded documents after the task; keep only the application or reference number if the user agrees.

## Reply

Reply in the user's language, short, with the key fact first (status, amount, due date or answer), then the next action.
If the official page could not be read or does not say something, state that and link it; do not fill the gap.

## Sources

https://pmfby.gov.in
