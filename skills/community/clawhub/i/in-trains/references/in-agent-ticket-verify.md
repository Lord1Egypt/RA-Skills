---
name: in-agent-ticket-verify
description: Check an agent-bought train ticket: match PNR status with names, train and date (agent ticket, PNR check, fake ticket, dalal)
homepage: https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html
metadata:
  {
    "openclaw": { "emoji": "🔎" },
    "india":
      {
        "area": "trains",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "migrant workers", "rural"],
        "evidence": "https://www.business-standard.com/india-news/irctc-blocks-25-million-user-ids-reason-ticket-fraud-prevention-125072600601_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Check a ticket bought through an agent

## When to use

- "agent ne ticket diya, sahi hai?"
- "Is this PNR real? Agent gave me this ticket"
- "Mere gaon ke bhai ne agent se ticket li, check kar do"

## What you need

The ticket as a photo, PDF or SMS text, with the PNR. Ask for the names and travel date the user expected.

## Steps

1. Read the ticket and note PNR (10 digits), train number, date, boarding station, class and passenger names.
2. Open https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html with web_fetch. If it needs a captcha, ask the user to open the page and read you the result, or send a screenshot. Do not try to bypass the captcha.
3. Compare the page result with the ticket: train, date, class, boarding station, number of passengers and status. Names may be hidden on the public page; if so, say so.
4. If the PNR is not found, or train or date differs, tell the user plainly that the ticket may be fake or wrong and not to travel on it before checking at a railway counter or on IRCTC.
5. Suggest the user ask the agent for the IRCTC user ID used, and check the booking in their own IRCTC account if they have one. Do not accuse the agent; state only what the match shows.
6. If the page is down, ask the user to try later or call the official helpline listed on the linked page.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: matches or does not match. Then list each difference. End with what to do next. Reply in the user's language.

## Sources

https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html
https://www.business-standard.com/india-news/irctc-blocks-25-million-user-ids-reason-ticket-fraud-prevention-125072600601_1.html
