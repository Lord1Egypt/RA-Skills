---
name: in-marriage-cert
description: Register a marriage and get the marriage certificate on the state registrar or e-District portal (marriage certificate, vivah praman patra).
homepage: https://edistrict.up.gov.in
metadata:
  {
    "openclaw": { "emoji": "💍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["couples", "women"],
        "evidence": "https://edistrict.up.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Marriage certificate

## When to use

- "Marriage certificate kaise banwaye?"
- "विवाह पंजीकरण प्रमाण पत्र ऑनलाइन करना है"
- "Register my marriage online"

## What you need

The user's state, the user's portal login (or mobile number to register), and scans or photos of the documents the portal asks for. Ask for anything missing before starting.

## Steps

1. Ask which state the user lives in. The sample portal is https://edistrict.up.gov.in (Uttar Pradesh); every state has its own e-District or service portal and there is no common API. For another state, ask the user for the portal link or search for the state's official e-District page and confirm it is a .gov.in or .nic.in site before using it.
2. Open the portal in the OpenClaw browser, which is logged in as the user. If the user has no account, help them register with a mobile number; the user types the OTP.
3. Find the service: marriage registration (state registrar or Revenue services; the catalog has not verified a portal for every state). Use the portal's own service list or search box, since menu names change.
4. Fill the form from the user's documents. Typical fields are details of both spouses, date and place of marriage and witnesses; the portal may also ask for an appointment at the registrar's office. Use the portal's own checklist. The certificate is commonly asked for when changing a name on a passport or other IDs, but check the issuing office's own rules.
5. If the portal asks for an appointment, show the available slots and let the user choose.
6. Take the fields only from what the user gives or sends. If a field is unclear, ask; do not guess.
7. Upload the scans the form asks for. If a file is rejected for size or type, use the `in-doc-photo-resize` skill.
8. On a captcha or OTP, stop and ask the user to enter it. If the page is down, shows an error, or looks different from these steps, tell the user, give the portal link, and ask them to retry later or visit the nearest common service centre.
9. Review the whole form with the user, then submit only after approval. Note the application or reference number the portal shows.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: submitted or not, with the reference number and any appointment date. Then the next action.

## Sources

https://edistrict.up.gov.in
