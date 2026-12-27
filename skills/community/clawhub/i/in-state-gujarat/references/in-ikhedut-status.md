---
name: in-ikhedut-status
description: Check an i-Khedut Gujarat application status and open the printed receipt by application number (i-Khedut arji, application status, receipt print).
homepage: https://ikhedut.gujarat.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["farmers"],
        "evidence": "https://ikhedut.gujarat.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# i-Khedut application status

## When to use

- "i-Khedut arji ni sthiti"
- "Meri i-Khedut application ka status kya hai?"
- "Print my i-Khedut application receipt"

## What you need

The application number, and the details the portal's status page asks for. Ask if missing.

## Steps

1. Open the OpenClaw browser and go to https://ikhedut.gujarat.gov.in.
2. Find the application status or print-application option and sign in by application number as the page asks.
3. Read the status, scheme name and any remark shown.
4. If the user wants the receipt, open the print option and save or show it only if the user asks.
5. If the status is rejected or pending, quote the remark and tell the user to contact the office named on the page.
6. If the site shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves, or send it in chat for this one use.
7. If the site is down, times out or looks different from these steps, say so, give the official link and ask the user to try again later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the application number or the receipt after the chat.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short.
Put the key fact first, then the next action.

## Sources

https://ikhedut.gujarat.gov.in
