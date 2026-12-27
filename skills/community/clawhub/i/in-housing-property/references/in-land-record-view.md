---
name: in-land-record-view
description: Fetch and explain a land record (khatauni, 7/12, jamabandi, patta chitta, Bhulekh) from the state portal using the khasra or survey number (RoR, bhulekh).
homepage: https://upbhulekh.gov.in
metadata:
  {
    "openclaw": { "emoji": "📂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "mr", "gu", "te", "ta"],
        "users": ["farmers", "landowners", "rural"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# View land record (RoR)

## When to use

- "Mere khet ka khatauni nikalo, gaon X, khasra 123"
- "7/12 utara dakhava"
- "Get my patta chitta from the portal"

## What you need

State, district, tehsil or taluka, village, the khasra or survey number or owner name. A digitally signed copy may need the user's login and a per-copy fee.

## Steps

1. Pick the state portal: Uttar Pradesh https://upbhulekh.gov.in, Maharashtra https://mahabhumi.gov.in, Gujarat https://anyror.gujarat.gov.in, Andhra Pradesh https://meebhoomi.ap.gov.in, Karnataka https://bhoomi.karnataka.gov.in. For other states ask the user for the official link; do not guess.
2. Open the record view, select district, tehsil, village and enter the khasra or survey number. Most searches are public and use a captcha.
3. Ask the user to type the captcha, or to send it in chat for this one use.
4. Read the owner names, area with unit, land type and any notes, and explain them in plain words.
5. If the user wants a digitally signed copy, read the fee and steps on the page, and ask the user to log in and pay themselves. The PIB page below lists the states that offer signed copies.
6. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: owner name(s), plot number and area as shown. Then notes to check and the offer of a signed copy.

## Sources

https://upbhulekh.gov.in
https://mahabhumi.gov.in
https://anyror.gujarat.gov.in
https://meebhoomi.ap.gov.in
https://bhoomi.karnataka.gov.in
https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
