---
name: in-cancel-ticket
description: Cancel a booked IRCTC ticket and estimate the refund and cancellation charge by the clerkage rules (cancel ticket, TDR, refund, waitlist cancel)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "❌", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://contents.irctc.co.in/en/RefundCancellationRules.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Cancel a train ticket and estimate refund

## When to use

- "meri ticket cancel kar do, kitna refund milega"
- "Cancel PNR ticket and tell me the charge"
- "Ticket cancel karne pe kitna katega?"

## What you need

The PNR or the IRCTC login, and which passengers to cancel (all or some).

## Steps

1. Open https://www.irctc.co.in in the OpenClaw browser and ask the user to sign in. IRCTC has no public API for individuals, so use the OpenClaw browser, logged in as the user on their own machine.
2. Open the user's booked ticket history, pick the ticket by PNR, and read train, date, class, status and each passenger.
3. Read the rules in https://contents.irctc.co.in/en/RefundCancellationRules.pdf. Use the class, status (confirmed, RAC or waitlist) and time left before departure to find the charge. Quote the numbers from that PDF only; if unsure, say to check the PDF.
4. Show the user the estimate: fare paid, charge, expected refund. Say that this is an estimate and the final amount is on IRCTC.
5. Open Cancel Ticket for that PNR and select only the passengers the user named. Stop before the final cancel button.
6. If the train has been cancelled or charted late, the rules differ: point to the PDF and the IRCTC page, and mention the TDR route if the page offers it.
7. After cancel, read the confirmation and tell the user when the refund goes to the source account, as shown on the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.

## Reply

First line: estimated refund and charge. Then what will be cancelled and ask for the yes. After cancelling: confirmation and refund note.

## Sources

https://contents.irctc.co.in/en/RefundCancellationRules.pdf
https://www.irctc.co.in
