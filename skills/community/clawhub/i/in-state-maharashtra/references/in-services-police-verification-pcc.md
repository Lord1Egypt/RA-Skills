---
name: in-services-police-verification-pcc
description: Guide a Maharashtra police clearance certificate (PCC) application via Aaple Sarkar, for jobs or abroad (PCC, police verification)
homepage: https://aaplesarkar.mahaonline.gov.in
metadata:
  {
    "openclaw": { "emoji": "🛂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["jobseekers", "nris"],
        "evidence": "https://aaplesarkar.mahaonline.gov.in/en",
        "checked": "2026-12-19",
      },
  }
---

# Police clearance certificate

## When to use

- "PCC kasa milato"
- "Police clearance certificate kaise banega"
- "How do I apply for a PCC in Maharashtra?"

## What you need

The purpose (job, visa, emigration), passport details if asked, address history, and the user's Aaple Sarkar login. Documents the form asks for.

## Steps

1. Explain that the portal lists police clearance under the Home department on Aaple Sarkar. citizen.mahapolice.gov.in did not respond when last checked, so start from Aaple Sarkar.
2. Open https://aaplesarkar.mahaonline.gov.in/en in the OpenClaw browser and ask the user to log in. Ask the user to type the OTP and captcha themselves. Do not guess or retry them more than twice.
3. Find the police clearance service under Home department. Read the required documents and fields; tell the user which to send. If it is not listed, say so.
4. Fill fields only from the user's documents. Ask for anything missing. Never guess passport or address details.
5. Show the summary. Any fee is paid by the user; stop at the payment page. After approval, submit and note the application ID.
6. For tenant verification, use the in-services-tenant-verification skill. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://aaplesarkar.mahaonline.gov.in/en
https://aaplesarkar.mahaonline.gov.in
