---
name: in-building-permit-ksmart
description: Check a building permit or occupancy certificate application and its documents on K-SMART (Kerala, vettu number, building permit)
homepage: https://ksmart.lsgkerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "🏗️", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["builders", "shopkeepers"],
        "evidence": "https://ksmart.lsgkerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Building permit and occupancy certificate

## When to use

- "Building permit status"
- "vettu number kittan"
- "എന്റെ കെട്ടിട പെർമിറ്റ് അപേക്ഷയുടെ സ്ഥിതി എന്താണ്?"

## What you need

The user's K-SMART login (they sign in themselves), the application or file number, and the local body name. For house number help, the building details.

## Steps

1. Ask the user to confirm they want to use the OpenClaw browser, then open https://ksmart.lsgkerala.gov.in.
2. Ask the user to log in themselves. Do not read or store the password.
3. Open the application list or the file with the number the user gave. Read: application type (building permit, occupancy certificate, house number), status, current stage, pending queries from the local body, and any document marked as required.
4. For a pending query, list what the local body asked for and by when, as shown on the page.
5. For a new permit or house number, list the required documents as the portal shows them; do not list documents from memory. Say the local body decides the final list.
6. If a form must be filled or a document uploaded, show the entries to the user and follow the Approval section before submitting.
7. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the application number if the user agrees; do not keep owner ID or property document numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: application type and current status. Then pending queries or documents, then the next action.

## Sources

https://ksmart.lsgkerala.gov.in
