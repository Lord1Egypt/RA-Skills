---
name: in-death-cert-apply
description: Guide and file a death registration and certificate on the CRS portal or a municipal portal with the user's login (death certificate, mrityu praman patra).
homepage: https://crsorgi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🕊️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["en", "hi", "mr"],
        "users": ["families"],
        "evidence": "https://crsorgi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Death certificate

## When to use

- "Death certificate kaise banaye?"
- "पिताजी का मृत्यु प्रमाण पत्र बनवाना है"
- "How do I register a death and get the certificate?"

## What you need

Details of the person who died (name, date, place and cause as in the hospital paper), the informant's details, and the hospital or doctor's paperwork if there is any. Also the user's login on the CRS portal or the local municipal portal. Ask what is missing.

## Steps

1. Say what the process is: a death is registered with the local registrar of births and deaths, and the certificate is issued after registration. Link: https://crsorgi.gov.in/. Municipal portals exist in some places (for example in Maharashtra); ask the user's city and use that municipality's official site.
2. Ask for the place and date of death. Check the portal's own page for the time limit and for any late-registration rule; do not state a deadline or fee from memory.
3. Open https://crsorgi.gov.in/ in the OpenClaw browser and find the death registration or application option. Sign in with the user (OTP typed by the user) or register them.
4. Fill the form from the documents the user sends: name, sex, date and place of death, parents or spouse names, address. Ask when unsure; never guess a date.
5. Upload the scans the portal asks for (such as the hospital or doctor's notice). If a file is rejected, use `in-doc-photo-resize`.
6. On a captcha, OTP, outage or changed page, stop, tell the user, and give the link; they can also go to the local registrar's office.
7. Show the full form to the user and submit only after approval. Note the registration number.
8. After issue, suggest `in-death-cert-uses` for what to do next.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.
Treat the details of the person who died as private; do not keep them after the task.

## Reply

Answer in the user's language, short, with the key fact first.
Be gentle and brief. First line: where the application stands (submitted or not, reference number). Then the next action.

## Sources

https://crsorgi.gov.in/
