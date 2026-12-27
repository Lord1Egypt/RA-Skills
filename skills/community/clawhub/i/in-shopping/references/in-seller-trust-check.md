---
name: in-seller-trust-check
description: Check if a shopping site or Instagram seller is genuine: domain age, GST registration, reviews, scam reports (fake website, GST check, is this site legit).
homepage: https://services.gst.gov.in/services/searchtp
metadata:
  {
    "openclaw": { "emoji": "🕵️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "students", "women"],
        "evidence": "https://cybercrime.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check an online seller or website

## When to use

- "Is this site legit?"
- "Instagram seller pe bharosa kare?"
- "Is this website safe to order from?"

## What you need

The website address or the seller's Instagram or WhatsApp page link, and the product and price offered.
If the seller shares a GSTIN, ask for it. Ask the user for the business name as shown.

## Steps

1. Note the site address and read it carefully for look-alike spellings of known brands.
2. Domain age: open https://rdap.org with the domain in the OpenClaw browser and read the registration date. A domain a few weeks old selling at a deep discount is a strong warning. RDAP shows no seller data, so say that.
3. GST: if the site or seller shows a GSTIN, open https://services.gst.gov.in/services/searchtp and enter it. Read the legal name, trade name, status and state. The user types the captcha. Compare the name with the site's business name.
4. Look for: a physical address, working contact details, return and refund terms, and a payment page that accepts only UPI transfers to a personal name.
5. Search the site name with words like "scam" or "fake" and read what comes up; also check Scamadviser if it loads. Treat these as hints, not proof.
6. If a lookup page is down, has a changed form or blocks you, skip it, say which check you could not do, and give its link.
7. Advise paying by cash on delivery or a card with protection for a first order. If the user has been cheated, point to https://cybercrime.gov.in/.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's UPI id, card or login details. Keep only the site address and the findings for this check. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: looks genuine, doubtful or likely fake, with the main reason.
Then each check and what it showed, and which could not be done.
End with the next action.

## Sources

https://rdap.org
https://services.gst.gov.in/services/searchtp
https://cybercrime.gov.in/
