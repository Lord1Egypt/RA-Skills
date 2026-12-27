---
name: in-explain-spam-sender-header
description: Judge whether an SMS sender such as AX-HDFCBK or a 10-digit or +92 number is genuine and what to do (fake SMS, sender ID, 1930, Chakshu).
homepage: https://www.sancharsaathi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✉️" },
    "india":
      {
        "area": "telecom",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "everyone", "women"],
        "evidence": "https://www.business-standard.com/india-news/90-respondents-getting-pesky-calls-despite-being-in-dnd-list-localcircles-124021800429_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Genuine or scam SMS sender

## When to use

- "ye link wala msg asli hai kya?"
- "is this SMS from my bank real?"
- The user sends a screenshot of a message from "AX-HDFCBK".

## What you need

The SMS text or screenshot with the sender header, any link and the claimed company.

## Steps

1. Read the sender. A header looks like two letters, a hyphen and a short name, as in AX-HDFCBK. Such headers come from registered senders, but a header alone is not proof; text can still be a scam.
2. A plain 10-digit number or a number starting with +92 or another foreign code claiming to be a bank is a red flag.
3. Read the message: a link that is not the company's own site, a request for OTP, KYC, an app install or an urgent payment are red flags. Do not open the link.
4. The DLT registry is run by operators and has no open API, so do not claim to look a header up.
5. To check, ask the user to open the company's own app or site. To report, point to Chakshu on https://www.sancharsaathi.gov.in/. If money was lost, use `in-fraud-call-1930`.

## Privacy

Do not keep the message, links or numbers after the answer.

## Reply

Answer in the user's language, short, with the key fact first.
First line: looks genuine, suspicious or scam, with the reason. Then what to do.

## Sources

https://www.sancharsaathi.gov.in/
https://www.business-standard.com/india-news/90-respondents-getting-pesky-calls-despite-being-in-dnd-list-localcircles-124021800429_1.html
