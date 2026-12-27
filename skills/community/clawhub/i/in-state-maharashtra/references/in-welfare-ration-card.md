---
name: in-welfare-ration-card
description: Track a Maharashtra ration card application, add a family member and check the shop stock (ration card, RCMS, mahafood, PDS, naav ghalna).
homepage: https://rcms.mahafood.gov.in
metadata:
  {
    "openclaw": { "emoji": "🍚",
    "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["households"],
        "evidence": "https://mahafood.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Ration card services

## When to use

- "ration card madhe naav ghalna"
- "Mera ration card application ka status batao"
- "How do I add my newborn to the ration card?"

## What you need

What the user wants: status, adding or removing a name, or shop stock.
The application number or ration card number, and the user's own login if the portal asks for it.

## Steps

1. Open https://mahafood.gov.in in the OpenClaw browser, then the ration card management and status tool at https://rcms.mahafood.gov.in.
2. For status, enter the application number or ration card number the user gives and read the status and any remark.
3. To add a member, find the online option for a change in the card. Read the list of documents it asks for (for example the person's identity proof and birth proof) and the fields to fill. Do not guess the document list; read it from the page.
4. For shop stock, look for the shop or stock information on the same portal and read the entries for the user's shop.
5. If a login, OTP or captcha appears, ask the user to do it themselves.
6. If the portal is down or has changed, say so and link the official pages. Do not invent a helpline number.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full ration card, Aadhaar or mobile numbers. Show only the last four digits back.

## Reply

Reply in the user's language.
First line: the status, or what is needed to add the name. Then the documents list and the next action.

## Sources

https://mahafood.gov.in
https://rcms.mahafood.gov.in
