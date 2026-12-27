---
name: in-fake-review-check
description: Flag suspicious review patterns on a product page and sum up real complaints (reviews fake hain kya, is this seller reliable, fake rating)
homepage: https://www.bis.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban shoppers"],
        "evidence": "https://www.deccanherald.com/business/designed-to-deceive-hidden-traps-of-the-internet-economy-3650310",
        "checked": "2026-12-19",
      },
  }
---

# Are these reviews trustworthy

## When to use

- "reviews fake hain kya"
- "is this seller reliable"
- "Check the reviews on this product for me"

## What you need

The product page link, which the user opens in the browser.
Ask the user to be signed in only if the shop needs it.

## Steps

1. Open the product page in the browser. Read the rating split, the number of ratings, and sort reviews by lowest rating and by most recent.
2. Look for patterns: many reviews on the same day, very short or repeated text, praise that does not name the product, reviews that are about a different product, and verified-purchase marks.
3. Read the low-star reviews for real problems: defects, delivery, fit, battery. Summarise the top recurring complaints.
4. Check the seller page: seller rating and the number of ratings.
5. Say the result is a judgment, not proof. Do not claim a review is fake. For platform review rules, the BIS page https://www.bis.gov.in is the reference for IS 19000:2022; say to check it.
6. On captcha or a changed layout, stop and ask the user to paste the review text.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep reviewer names or the user's account details.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: looks trustworthy, mixed or doubtful.
Then the pattern points and the main complaints.

## Sources

https://www.bis.gov.in/
