---
name: in-aadhaar-complaint
description: Guide an Aadhaar address or detail update and file a complaint with UIDAI (Aadhaar correction, enrolment centre complaint, 1947)
homepage: https://resident.uidai.gov.in/file-complaint
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://uidai.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Aadhaar update or complaint

## When to use

- "Aadhaar me address badlo"
- "Aadhaar enrolment centre ne paise liye, complaint kahan karun"
- "How do I correct my name on Aadhaar?"

## What you need

What the user wants to change (address, name, date of birth, mobile) or what went wrong at the centre: centre name, date, what was charged, and any receipt.
The user must be able to receive an OTP on the mobile linked to Aadhaar.

## Steps

1. Ask whether this is an update or a complaint.
2. Update: open https://uidai.gov.in/ in the browser, find the update service for the field the user named, and read out the documents and steps shown there. Do not state a fee; tell the user to read the fee on the UIDAI page.
3. Complaint: open https://resident.uidai.gov.in/file-complaint. Fill the complaint type, the centre or request details, and a short description from the user's words.
4. Show the filled form and the user's description in chat.
5. After approval, submit. Save the complaint number the page shows and give it back.
6. If a captcha or OTP appears, stop and ask the user to type it themselves. If the page is down, has changed, or a field is missing, say so, give the link, and ask the user to check the official page. The UIDAI helpline 1947 is listed on the UIDAI site for calls.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the Aadhaar number, OTP or the mobile number; show only the last four digits of the Aadhaar number.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://uidai.gov.in/
https://resident.uidai.gov.in/file-complaint
