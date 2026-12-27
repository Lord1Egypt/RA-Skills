---
name: in-ews-cert
description: Apply for an EWS certificate for admissions and jobs on the state e-District portal with the user's login (EWS certificate, Economically Weaker Section).
homepage: https://edistrict.up.gov.in
metadata:
  {
    "openclaw": { "emoji": "🎓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["low-literacy users", "parents", "rural", "students"],
        "evidence": "https://edistrict.up.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# EWS certificate

## When to use

- "EWS certificate kaise banta hai?"
- "ईडब्ल्यूएस प्रमाण पत्र का आवेदन करना है"
- "Apply for EWS certificate for college admission"

## What you need

The user's state, the user's portal login (or mobile number to register), and scans or photos of the documents the portal asks for. Ask for anything missing before starting.

## Steps

1. Ask which state the user lives in. The sample portal is https://edistrict.up.gov.in (Uttar Pradesh); every state has its own e-District or service portal and there is no common API. For another state, ask the user for the portal link or search for the state's official e-District page and confirm it is a .gov.in or .nic.in site before using it.
2. Open the portal in the OpenClaw browser, which is logged in as the user. If the user has no account, help them register with a mobile number; the user types the OTP.
3. Find the service: EWS (Economically Weaker Section) certificate; also look for it under the income or revenue services. Use the portal's own service list or search box, since menu names change.
4. Fill the form from the user's documents. Typical fields cover family income and property details and the financial year; read the portal's eligibility note to the user and let the user confirm each answer. Do not judge eligibility for them.
5. Take the fields only from what the user gives or sends. If a field is unclear, ask; do not guess.
6. Upload the scans the form asks for. If a file is rejected for size or type, use the `in-doc-photo-resize` skill.
7. On a captcha or OTP, stop and ask the user to enter it. If the page is down, shows an error, or looks different from these steps, tell the user, give the portal link, and ask them to retry later or visit the nearest common service centre.
8. Review the whole form with the user, then submit only after approval. Note the application or reference number the portal shows.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
Plain and short, in Hindi if the user wrote Hindi. First line: submitted or not, with the reference number. Then the next action. Remind the user that an EWS certificate is checked by the admission or job body, so they should check the validity period it asks for.

## Sources

https://edistrict.up.gov.in
