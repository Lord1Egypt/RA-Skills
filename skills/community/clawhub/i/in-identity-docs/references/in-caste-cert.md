---
name: in-caste-cert
description: Apply for a caste certificate (SC, ST, OBC) on the state e-District portal with the user's login (caste certificate online, jati praman patra).
homepage: https://edistrict.up.gov.in
metadata:
  {
    "openclaw": { "emoji": "📜", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["sc/st/obc", "students"],
        "evidence": "https://edistrict.up.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Caste certificate

## When to use

- "Caste certificate online kaise banega?"
- "जाति प्रमाण पत्र के लिए ऑनलाइन आवेदन करना है"
- "Apply for my OBC caste certificate"

## What you need

The user's state, the user's portal login (or mobile number to register), and scans or photos of the documents the portal asks for. Ask for anything missing before starting.

## Steps

1. Ask which state the user lives in. The sample portal is https://edistrict.up.gov.in (Uttar Pradesh); every state has its own e-District or service portal and there is no common API. For another state, ask the user for the portal link or search for the state's official e-District page and confirm it is a .gov.in or .nic.in site before using it.
2. Open the portal in the OpenClaw browser, which is logged in as the user. If the user has no account, help them register with a mobile number; the user types the OTP.
3. Find the service: caste or jati certificate (the service may be listed under Revenue or Social Welfare). Use the portal's own service list or search box, since menu names change.
4. Fill the form from the user's documents. Typical fields are applicant name, father's name, caste and category, address and a photo; follow the portal's own document list, which differs by state.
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
First line: application submitted or not, with the reference number. Then the next action, for example how to track it with `in-cert-status`. Say the certificate is issued by the state revenue office and processing time is on the portal.

## Sources

https://edistrict.up.gov.in
