---
name: in-rbi-ombudsman
description: Prepare and track an RBI Ombudsman complaint after a bank does not resolve your issue in 30 days (RBI ombudsman, bank complaint, CMS, loan recovery).
homepage: https://cms.rbi.org.in/
metadata:
  {
    "openclaw": { "emoji": "🏦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["borrowers", "salaried"],
        "evidence": "https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx",
        "checked": "2026-12-19",
      },
  }
---

# File RBI Ombudsman complaint

## When to use

- "Bank ne 30 din me jawab nahi diya"
- "Loan recovery harassment complaint"
- "How do I complain to RBI about my bank?"

## What you need

The bank's name, the date the user first complained to the bank, the bank's complaint reference, its reply if any, the amount involved and what the user wants. Ask for any missing item.

## Steps

1. Check the order: the user must first complain to the bank and wait 30 days or get a rejection. If the user has not, say so and help write the complaint to the bank first.
2. Draft the RBI complaint: the bank, the issue, the dates, the bank reference and reply, the loss, and the relief sought. Keep it factual and short.
3. Open https://cms.rbi.org.in/ in the OpenClaw browser and ask the user to sign in or register. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
4. Fill the complaint form with the approved text and attach only the documents the user sends, such as the bank's reply.
5. After filing, read out the complaint number. For help, the toll-free number 14448 is listed on the RBI site; tell the user to check the page for details.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://cms.rbi.org.in/
