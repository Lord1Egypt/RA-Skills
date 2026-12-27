---
name: in-serial-number-authenticity
description: Verify a phone's IMEI, a product serial number, brand QR or hologram and BIS licence before or after buying (original phone, IMEI check, ISI mark, BIS).
homepage: https://sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban-shoppers"],
        "evidence": "https://www.bis.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check product authenticity

## When to use

- "Ye phone original hai?"
- "IMEI check karo"
- "Is this charger BIS certified?"

## What you need

For a phone: the 15-digit IMEI from *#06# or the box.
For other products: the serial number, the brand name, and a photo of the label showing any BIS or licence number.
Ask for what is missing.

## Steps

1. Ask what is being checked: a phone, an electrical item or another branded product.
2. Phone: open https://sancharsaathi.gov.in/ in the OpenClaw browser and go to the CEIR IMEI check. Enter the IMEI the user gives; the user types any captcha or OTP. Read the status shown (for example valid or blocked) and report it as shown. If the page asks for a mobile number OTP, the user must enter it.
3. Compare the IMEI printed on the box, the phone settings and the invoice. If they differ, say so.
4. BIS licence: read the licence or registration number from the photo. The BIS Care app can look up a licence; ask the user to check it there or on https://www.bis.gov.in/. Do not claim a licence is valid unless you saw it on the official lookup.
5. Brand serial: open the brand's own warranty or support page and ask the user for the serial there. If you do not know the brand's page, ask the user for the link rather than guessing.
6. If any site is down, shows a changed form or blocks you, stop that check, say which one, and give the link.
7. Note that a passed check on one number does not prove the whole product is genuine; mention the seller and invoice too.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the IMEI or serial after the check. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: what each check showed, in a few words.
Then the mismatches to ask the seller about.
End with the next action.

## Sources

https://sancharsaathi.gov.in/
https://www.bis.gov.in/
