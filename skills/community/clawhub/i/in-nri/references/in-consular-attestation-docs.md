---
name: in-consular-attestation-docs
description: Explain attestation, apostille and embassy legalisation for Indian documents and link the MEA pages (apostille, attestation, degree attestation, MEA).
homepage: https://www.mea.gov.in
metadata:
  {
    "openclaw": { "emoji": "📜", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi", "ml"],
        "users": ["workers", "nris", "students"],
        "evidence": "https://www.mea.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Document attestation and apostille helper

## When to use

- "How to apostille my degree?"
- "Degree apostille kaise karwayein?"
- "എന്റെ ഡിഗ്രി അപ്പോസ്റ്റില്ല ചെയ്യാൻ എന്ത് വേണം?"

## What you need

The document type (degree, marriage certificate, police clearance), the country it will be used in, and who issued it. Ask whether the destination country is a Hague Apostille member or asks for embassy legalisation.

## Steps

1. Ask the document and the destination country. A document from a state authority usually needs the state's attestation first; say to confirm with the issuing office.
2. Open https://www.mea.gov.in in the OpenClaw browser and find the attestation and apostille information. The old page https://www.mea.gov.in/apostille.htm gave an error when checked, so search the MEA site instead of using it.
3. Read the page and tell the user the order of steps: issuer or state attestation, then MEA apostille or attestation, then the embassy step if the country asks for it.
4. If the user is at the portal login, let them sign in and enter their details. Read out the fields and fill only what they confirm. Follow the Approval section before any submit or payment.
5. Tell the user the destination country's embassy or mission website decides its own rules and to check it for the legalisation step.
6. If the portal shows a captcha, an error or a changed layout, stop and give the MEA home page link to check the current process.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store document numbers, passport numbers or application references after the task.

## Reply

Reply in the user's language. First line: whether the destination country needs an apostille or full legalisation (or "check with the embassy"). Then the steps in order.

## Sources

https://www.mea.gov.in
