---
name: in-unblock-recovered-phone
description: Unblock a recovered phone on CEIR and check a block complaint status on Sanchar Saathi (phone mil gaya, IMEI unblock, CEIR, lost phone).
homepage: https://ceir.sancharsaathi.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Unblock a recovered phone or check a CEIR ticket

## When to use

- "mera phone mil gaya, unblock kaise karun?"
- "Mera phone mil gaya hai, CEIR se block hatana hai"
- "Check my CEIR complaint status"
- The user sends the block-request SMS or a screenshot showing the request ID.

## What you need

The request ID (ticket number) the user got when the phone was blocked.
Without it, ask the user to find the SMS or screenshot from the time of the block request.
The user must be on their own machine, and must type the OTP themselves.

## Steps

1. Check that the user has the request ID.
   If not, tell them to look for the confirmation SMS or email from the block request.
2. To unblock, open https://ceir.sancharsaathi.gov.in/Request/CeirUserUnblockRequestDirect.jsp in the OpenClaw browser.
3. Enter the request ID in the field the page shows.
   Read each field label on the page and fill only what it asks for.
4. When the page asks for an OTP, stop and ask the user to enter it themselves; it goes to the mobile number given in the original request.
   If there is a captcha, ask the user to type it.
5. Show the user the filled form and follow the Approval section before submitting.
6. After submission, read the confirmation on the page and note the status shown.
7. To check the status of a block complaint, open https://ceir.sancharsaathi.gov.in/Fault/CeirPublicTicketStatus.jsp and enter the request ID.
   Read the status text shown.
8. If the portal is down, a page has moved or a field is missing, do not guess.
   Send the user to https://www.sancharsaathi.gov.in/ and ask them to find the CEIR unblock or status option there.
   If the OTP does not arrive, ask the user to check the number used at block time and retry later.
9. There is no public API; do not try other routes.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the request ID, IMEI, mobile numbers or OTP after the task.
Show the IMEI and phone number back only as the last four digits.

## Reply

Answer in the user's language, short.
First line: the status shown, for example unblock request accepted or still pending.
Then the next action, for example "It can take time; check again with the same request ID".
Do not promise a time; say to check the portal.

## Sources

https://www.sancharsaathi.gov.in/
https://ceir.sancharsaathi.gov.in
