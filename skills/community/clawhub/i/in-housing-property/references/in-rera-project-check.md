---
name: in-rera-project-check
description: Verify a project's RERA registration, promoter, completion date and updates on the state RERA site (RERA number, RERA registered)
homepage: https://up-rera.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["en", "hi", "mr"],
        "users": ["buyers", "first-time buyers"],
        "evidence": "https://maharera.maharashtra.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Check RERA registration of project

## When to use

- "Ye project RERA registered hai kya?"
- "RERA number check karo"
- "Check promoter and possession date of this project"

## What you need

The project name or RERA registration number, and the state. Maharashtra, Uttar Pradesh and Karnataka links are below; for other states ask for the official state RERA site.

## Steps

1. Open the state site: https://maharera.maharashtra.gov.in, https://up-rera.in or https://rera.karnataka.gov.in. Use the project search; it is public.
2. Search by registration number first, else by project name and district.
3. Read: registration number and validity, promoter name, proposed completion date, any extension, litigation or complaints shown, and the latest quarterly update.
4. Compare the number and name with what the builder's ad or agreement says. If they do not match or nothing is found, say so and ask the user to recheck the number. Do not say the project is fake.
5. If a captcha appears, ask the user to complete it. If the site is down or the layout changed, give the link and say to retry later.
6. Read only; do not submit anything.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language. First line: registered or not found, with number and completion date. Then the promoter, validity and any red flags.

## Sources

https://maharera.maharashtra.gov.in
https://up-rera.in
https://rera.karnataka.gov.in
