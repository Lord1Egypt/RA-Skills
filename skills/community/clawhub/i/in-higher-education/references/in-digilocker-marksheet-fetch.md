---
name: in-digilocker-marksheet-fetch
description: Fetch CBSE, state board or university marksheets and ABC records from your own DigiLocker for admission forms (DigiLocker, 10th, 12th marksheet).
homepage: https://www.digilocker.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🗂️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students"],
        "evidence": "https://www.digilocker.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Fetch marksheets from DigiLocker and ABC

## When to use

- "Meri 12th marksheet digilocker se nikalo"
- "Download my CBSE class 10 certificate from DigiLocker"
- "DigiLocker mein marksheet nahi dikh rahi, kya karun?"

## What you need

The user's own DigiLocker account on their machine, which document is wanted, the board or university, the year and the roll number.

## Steps

1. Open https://www.digilocker.gov.in/ in the OpenClaw browser and ask the user to sign in with their mobile number and OTP, or their Aadhaar, typing the OTP themselves.
2. Open Issued Documents first. If the marksheet is there, open it and let the user save the PDF.
3. If not, open the search or Pull Documents option, pick the board or university, and enter the roll number and year. Show the fields before searching.
4. Tell the user that issued documents from DigiLocker are accepted as digital originals by many institutions, and to check the admission notice if unsure.
5. If the board does not list the user's year, tell them to contact the board or the school; do not guess.
6. If the user's mobile is not linked to Aadhaar, say so and tell them to check the help page on the DigiLocker site.
7. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves. Do not solve or bypass it.
8. If the site is down, slow or shows an error, say so, try at most twice more, and suggest the user try later.
9. If the page looks different from these steps, describe what you see and point the user to the linked official page. Do not guess field names.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the downloaded files or roll numbers in memory.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://www.digilocker.gov.in/
