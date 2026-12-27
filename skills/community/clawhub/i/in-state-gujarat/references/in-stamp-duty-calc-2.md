---
name: in-stamp-duty-calc-2
description: Estimate Gujarat stamp duty and registration fee for sale, gift or rent using the GARVI calculator (stamp duty, registration fee, GARVI, jantri).
homepage: https://garvi.gujarat.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏢", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["buyers", "landlords", "women"],
        "evidence": "https://garvi.gujarat.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Stamp duty and registration fee

## When to use

- "Gujarat ma 50 lakh flat nu stamp duty?"
- "Registry ka kharcha kitna lagega, flat 50 lakh ka?"
- "Gift deed ki stamp duty batao"

## What you need

The type of deed (sale, gift, rent), the property value, the buyer's gender and relation to the seller if it is a gift, and the location.
Ask for anything missing before you start.

## Steps

1. Open https://garvi.gujarat.gov.in and find the stamp duty calculator. There is no documented API.
2. Select the deed type and enter the value, the parties' details and the property location as asked.
3. Read the stamp duty and registration fee the calculator shows. Do not compute your own numbers.
4. If the property value is below the government's jantri rate, tell the user the page may use the higher value; point to the page.
5. If the user wants to start a registration, they log in themselves; follow the Approval section for any submit. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Give the stamp duty and fee first, then what they were based on.

## Sources

https://garvi.gujarat.gov.in
