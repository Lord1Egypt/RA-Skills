---
name: in-return-eligibility
description: Check the return window and policy for an Amazon or Flipkart order from the invoice or order page (return policy, refund, replace, kya return ho sakta hai).
homepage: https://www.amazon.in/gp/help/customer/display.html?nodeId=GKM69DUUYKQWKWWX
metadata:
  {
    "openclaw": { "emoji": "↩️" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban-shoppers"],
        "evidence": "https://newsonair.gov.in/national-consumer-helpline-facilitates-refunds-of-more-than-105-cr-rupees-at-pre-litigation-stage/",
        "checked": "2026-12-19",
      },
  }
---

# Check if you can return an order

## When to use

- "kya main ye return kar sakta hoon"
- "Return policy of this order"
- The user sends an order email, an invoice or a screenshot of an order page and asks about return or refund.

## What you need

The order email, invoice or a screenshot of the order page showing the seller, product, order date and delivery date.
Ask for the delivery date if it is not visible.

## Steps

1. Read the document and pull out: platform (Amazon, Flipkart or other), seller, product name, order date, delivery date and any "return window" or "return by" line.
2. Open the platform's official return policy: Amazon https://www.amazon.in/gp/help/customer/display.html?nodeId=GKM69DUUYKQWKWWX or Flipkart https://www.flipkart.com/pages/returnpolicy. Use `web_fetch`.
3. Match the product type to the policy. Policies differ by category, so quote the rule that applies and say which category you matched.
4. If the order page already shows a return-by date, trust that date over the general policy and say so.
5. If the policy page fails to load, is blocked or has changed, do not guess. Give the link and ask the user to read the product's own "Return policy" line on the order page.
6. For any other platform, ask the user for the policy link or screenshot; do not invent its rules.
7. If the window has passed or the seller refuses, point to the National Consumer Helpline (https://consumerhelpline.gov.in is the official site; confirm details there) and offer the `in-service-center-complaint` approach of writing a dated complaint.

## Privacy

Do not keep the delivery address, phone number or payment details from the order. Keep only the product, platform and return-by date if the user wants a reminder.

## Reply

Answer in the user's language.
First line: yes, no or unclear, with the return-by date.
Then the rule you matched and how to start the return.
End with the next action, for example "Want me to open the return page?" (see `in-start-return-or-replace`).

## Sources

https://www.amazon.in/gp/help/customer/display.html?nodeId=GKM69DUUYKQWKWWX
https://www.flipkart.com/pages/returnpolicy
https://consumerhelpline.gov.in
