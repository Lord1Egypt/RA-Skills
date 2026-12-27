---
name: in-pan-apply-new
description: Apply for a new PAN, including a minor's PAN through a parent, via Instant e-PAN or the NSDL or UTIITSL portals (naya PAN card, e-PAN).
homepage: https://onlineservices.nsdl.com/paam/endUserRegisterContact.html
metadata:
  {
    "openclaw": { "emoji": "🆔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["first-job", "homemakers", "students"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Apply for a new PAN

## When to use

- "Naya PAN card banwana hai"
- "मेरे बेटे का पैन कार्ड बनवाना है"
- "PAN for my 18 year old"

## What you need

The applicant's name, date of birth, address, mobile, email, and Aadhaar details; for a minor, the parent's details and the child's proof of birth. The user types OTPs and makes any payment.

## Steps

1. Ask whether the user already has a PAN. If yes, stop: a person must not hold two (see `in-pan-duplicate-merge`).
2. For an Aadhaar-based quick route, open https://www.incometax.gov.in and look for 'Instant e-PAN' (Aadhaar OTP, the user types it). Check the page for who is eligible.
3. Otherwise use the NSDL page https://onlineservices.nsdl.com/paam/endUserRegisterContact.html. The catalog could not reach this page from its checker, so confirm it opens and, if it does not, ask the user to find it through the NSDL link on the income tax site. The UTIITSL site is https://www.pan.utiitsl.com.
4. Fill the form from the user's documents. For a minor, the parent applies and the form asks for the parent's details; follow the form's wording.
5. Show the fee the portal displays; do not state a fee yourself. The user pays on the portal's own payment page.
6. On a captcha, OTP, outage or a changed page, stop, tell the user, and give the link.
7. After submission, note the acknowledgment number and tell the user to keep it to track the application.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: submitted or not, with the acknowledgment number. Then the next action.

## Sources

https://www.incometax.gov.in
https://onlineservices.nsdl.com/paam/endUserRegisterContact.html
https://www.pan.utiitsl.com
