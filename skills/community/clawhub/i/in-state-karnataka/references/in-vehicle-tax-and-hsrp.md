---
name: in-vehicle-tax-and-hsrp
description: Explain the HSRP number plate deadline, booking and fake-site warnings for Karnataka vehicles (HSRP, number plate, vehicle tax).
homepage: https://transport.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔢", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["vehicle owners"],
        "evidence": "https://transport.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# HSRP number plate help

## When to use

- "HSRP booking Karnataka"
- "number plate kadde maadabeku"
- "Meri gaadi par HSRP lagwana hai, kaise book karun?"

## What you need

The vehicle registration number and vehicle type. The user signs in or fills the booking form themselves.

## Steps

1. Open https://transport.karnataka.gov.in in the OpenClaw browser and find the HSRP notice. Read the deadline, who must fit it and the booking link the page gives. Quote the deadline only as the page shows it.
2. The booking portal is linked from the transport page and from https://www.siam.in. Use only the link on the official transport page; there is no API.
3. Warn the user about fake sites: pay only on the official booking page reached from the transport department link, and never share an OTP or UPI PIN with a caller or an unknown link.
4. Fill the booking only from the user's facts, show all values, and wait for a yes before payment.
5. If the page is down or has changed, say to check the linked official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://transport.karnataka.gov.in
https://www.siam.in
