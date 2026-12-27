---
name: in-fir-online-and-status
description: File a police complaint online, download an FIR copy or check complaint status with Kerala Police (Thuna, Pol-App, FIR copy)
homepage: https://thuna.keralapolice.gov.in
metadata:
  {
    "openclaw": {"emoji": "🚓", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["everyone", "women"],
        "evidence": "https://keralapolice.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# File complaint / FIR copy / case status

## When to use

- "FIR copy download"
- "Police complaint online"
- "പോലീസ് പരാതി ഓൺലൈനായി നൽകണം"

## What you need

What happened, date, place, the user's contact details, any evidence, and for status the complaint or FIR number.

## Steps

1. For an emergency, tell the user to contact the police right away on the number shown on https://keralapolice.gov.in, not through this skill.
2. Open https://thuna.keralapolice.gov.in in the OpenClaw browser for complaints and FIR copies. https://keralapolice.gov.in links to other services; the Pol-App is another official route.
3. To file: read the form's fields and fill them only from what the user told you. Do not change or embellish the user's account.
4. To download an FIR or check status: enter the number the user gave and the other detail the page asks for, then read the result.
5. Show the full complaint text to the user and follow the Approval section before submitting.
6. After submission, give the complaint number the page shows. Explain that an online complaint may still need a visit to the station.
7. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep complaint text, names of other people or evidence after the task unless the user asks. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: complaint filed with its number, FIR status, or what is blocked. Then the next action.

## Sources

https://thuna.keralapolice.gov.in
https://keralapolice.gov.in
