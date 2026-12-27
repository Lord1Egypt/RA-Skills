---
name: in-block-lost-phone
description: Block a lost or stolen phone on the CEIR Sanchar Saathi portal using IMEI and FIR, and unblock it if found (phone kho gaya, IMEI block).
homepage: https://ceir.sancharsaathi.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔒", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "bn"],
        "users": ["everyone", "students", "women"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Block a lost or stolen phone

## When to use

- "mera phone kho gaya, block karo"
- "Phone chori ho gaya, IMEI kaise block karun"
- "My phone was stolen, how do I block it and the SIM?"

## What you need

The phone's 15-digit IMEI (find it on the phone box, the purchase bill, or the Google or Apple account page of the lost phone), the police complaint or FIR copy, the lost date and place, a working mobile number for OTP, and ID proof details.
If the IMEI is missing, help the user find it in the box or bill.

## Steps

1. Tell the user to first file a police complaint and keep the copy, and to ask the operator to block the SIM.
2. Open the CEIR block form at https://ceir.sancharsaathi.gov.in/Request/CeirUserBlockRequestDirect.jsp in the OpenClaw browser, logged in as the user.
3. Fill: IMEI numbers, phone make and model, lost date, place, police complaint number and the uploaded copy, owner details and an alternate number. Enter exactly what the user gave.
4. Show the filled form to the user for approval before submitting. The portal sends an OTP to the mobile; the user types it.
5. Save the request ID the portal gives. To check progress later open https://ceir.sancharsaathi.gov.in/Fault/CeirPublicTicketStatus.jsp with the request ID.
6. If the phone is found, use the unblock option on the same portal with the request ID. If the portal is down, a captcha fails or the page has changed, ask the user to retry later and check https://www.sancharsaathi.gov.in/.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the request ID, and only if the user agrees. Do not keep the IMEI list, police complaint copy or ID numbers. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: whether the block request was filed and its request ID. Then what happens next and the unblock route.

## Sources

https://ceir.sancharsaathi.gov.in
https://ceir.sancharsaathi.gov.in/Request/CeirUserBlockRequestDirect.jsp
https://ceir.sancharsaathi.gov.in/Fault/CeirPublicTicketStatus.jsp
https://www.sancharsaathi.gov.in/
