---
name: affiliate-tracking-audit
description: Find out why referred sales are missing or credited to nobody. Traces the referral code through the codebase from the landing page to the payment provider's webhook and reports each place where it gets lost, with file and line. Works with Rewardful, Tolt, FirstPromoter, Refgrow, Dub or a home-made referral system on Stripe, Paddle, Lemon Squeezy, Polar, Dodo Payments or Creem. Use when affiliate or referral tracking is broken, a partner says a sale is missing, or before launching an affiliate program. Read only until the user asks for a fix.
metadata:
  author: refgrow
  openclaw:
    homepage: https://github.com/refgrow/skills
---

# Affiliate tracking audit

A referred sale is credited only if one value survives five steps:

1. **Land.** The visitor opens a page with the partner's code in the address.
2. **Store.** A script saves the code in the browser.
3. **Carry.** Checkout sends the code to the payment provider.
4. **Return.** The provider's webhook reaches the affiliate tool.
5. **Match.** The tool finds the partner by the code, now and at every renewal.

Follow one code through all five. Report what you can prove from the code. Do not change files until the user asks.

## 1. Find out what is used

- **The affiliate tool.** Look for its script in the base layout and for its name in the code and package files.
- **The payment provider and every way to pay.** Search for `checkout.sessions.create`, `buy.stripe.com`, `paymentIntents.create`, `subscriptions.create`, `Paddle.Checkout.open`, `lemonsqueezy`, `checkouts.create`, `polar`, `dodopayments`, `creem`. Upgrades, annual plans, pricing tables and in-app purchases are separate ways to pay. List them all.
- **Where the pages live.** The marketing site and the app may be two repositories or two domains.

Then read the tool's own setup guide for this provider and write down two things: where the script keeps the code, and which field of the checkout it reads. Do not work from memory, the field names differ.

| Tool | In the browser | On a Stripe Checkout Session | Guide |
|---|---|---|---|
| Rewardful | `Rewardful.referral` | `client_reference_id`, left out when empty. One-time payments also need `customer_creation: "always"` | [Server-side checkout](https://help.rewardful.com/en/articles/9014067-stripe-server-side-checkout) |
| Tolt | `window.tolt_referral` | `metadata.tolt_referral`. One-time payments also need `customer_creation: "always"` | [Stripe Checkout](https://help.tolt.io/en/articles/6843411-how-to-set-up-stripe-checkout-with-tolt) |
| Refgrow | cookie `refgrow_ref_code_<PROJECT_ID>` | `metadata.referral_code`, or `client_reference_id` if it is free | [Stripe](https://refgrow.com/docs/stripe) |
| Any other tool | read its guide | read its guide | ask the user if the guide is behind a login |

Payment Links, pricing tables and embedded checkouts have their own setup, often an extra script, class or attribute on the link, and sometimes a setting in the provider's dashboard. Find that page in the tool's guide too.

## 2. Check each step

**Land and store**
- The script is on every public page, not only on the home page or pricing. Partners link to blog posts and docs.
- A Content Security Policy allows the script and its requests.
- A consent banner does not hold the script back for visitors who ignore the banner. If it does, say so. It is a choice for the user, not a bug to remove.
- Redirects keep the query string. Check middleware, `www` and locale redirects, and short links.
- The landing domain and the checkout domain share a root domain. A cookie set on `example.com` is not visible on `example.app`.

**Carry**
- Every way to pay from step 1 sends the code. One forgotten path is the most common cause.
- The code is read at the moment of payment, not when the page is built. A static page or a server component cannot see a value that only the browser has.
- The server gets the value from the browser or from the cookie, and both sides use the same name.
- An empty value is left out. Stripe refuses an empty `client_reference_id`.
- `client_reference_id` is not already used for a user id. If it is, use metadata.
- A plain payment link such as `<a href="https://buy.stripe.com/...">` carries the code only if it is set up the way the tool's guide says. Do not assume the script handles it.
- A payment link opened by code (`window.open`, `location.href`) carries the code too. A script that rewrites links on click never sees it.

**Return**
- The provider sends payment, renewal and refund events to the tool. Compare the event list with the tool's guide.
- The keys belong to the same mode and account as the checkout. Test keys on one side and live keys on the other give silence, not an error.
- No test link is left in the source, for example `buy.stripe.com/test_`.

**Match**
- Renewals reach the partner. Metadata on a Checkout Session is not copied to the subscription by Stripe. Either the tool keeps the link by customer, or the code must also go to `subscription_data.metadata`.
- Someone who signs up today and pays in two weeks is still credited. Look for a signup call that ties the email to the code.
- Refunds take the commission back.
- The code never changes a price and never unlocks anything. It is a label that anyone can edit in the address bar.

## 3. Prove it

If the user has test keys and agrees, run one test sale: open the app with a real partner code in the address, pay with a test card, then read the created session in the provider's test dashboard or CLI. The code is either in the expected field or not. That settles more than reading the source.

Never ask for live keys in the chat and never print a secret you find.

## 4. Report

Start with one sentence: where the code gets lost, in one place or in several, or that you found no break. If you saw something that stops people from paying at all, such as a test link in production or a checkout that fails without a partner, put it right after that sentence. It costs more than a missing partner.

Then a table:

| Step | Status | Where | What happens to a referred buyer |
|---|---|---|---|
| Carry | broken | `app/api/checkout/route.ts:42` | annual plan starts without the code, the sale has no partner |

- `ok` means you saw the line that does it. `partly` means it works in some cases, name them. `broken` means you saw the line that loses it. `not checked` means you could not see it, for example settings in a dashboard. Say what the user should look at.
- Order the breaks by how many sales they can lose. The code does not show that alone, so ask which plans sell most and which links the partner shares.
- Offer the smallest fix for each one. Apply fixes only after a yes, and run the test sale again afterwards.
- Sales already lost can usually be credited by hand in the affiliate tool. Name the period to check.
