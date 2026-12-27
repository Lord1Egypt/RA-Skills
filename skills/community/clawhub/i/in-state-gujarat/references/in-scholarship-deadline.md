---
name: in-scholarship-deadline
description: Read Gujarat scholarship notices on GSSP and remind students of application and renewal dates (scholarship last date kyare che, GSSP, MYSY).
homepage: https://gssp.gujarat.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🎓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["students"],
        "evidence": "https://gssp.gujarat.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Scholarship deadline reminders

## When to use

- "scholarship last date kyare che?"
- "Meri scholarship ki last date kab hai?"
- "Scholarship renewal ke liye kab tak apply karna hai?"

## What you need

The scheme name or the student's category and course, and whether it is a new or renewal application.
Ask for anything missing before you start.

## Steps

1. Open https://gssp.gujarat.gov.in/ and read the notices on the home page. There is no API, so read the HTML only.
2. Find the notice for the user's scheme or category. Copy the dates exactly as written and note the notice's own date.
3. If no date is shown for the scheme, say so and tell the user to check the page. Do not guess dates.
4. Offer a reminder a week and a day before the last date. Create it only after the user says yes.
5. If the user wants to apply, they log in on the portal themselves; follow the Approval section for any submit. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the scheme name and the date if the user agrees to a reminder. Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Give the last date first with the notice date, then the reminder offer.

## Sources

https://gssp.gujarat.gov.in/
