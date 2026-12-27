# Compliance: the rules this skill follows

This document summarises public rules that govern asking customers for
reviews. It is not legal advice. The FTC rule and Google's policy were
verified through 2026 secondary guides, not read on ftc.gov or Google's
policy pages; the summaries below are written as summaries, and a business
with a specific legal question should ask a lawyer.

## FTC Consumer Reviews and Testimonials Rule (US)

Effective October 21, 2024. The rule prohibits, among other things:

- Fake reviews, including reviews written by the business itself or by
  someone paid to write them without disclosure.
- Review suppression: hiding or removing negative reviews, or using threats
  and intimidation to stop a customer writing one.
- Incentives conditioned on a review expressing a particular sentiment:
  offering something in exchange for a positive review, or for a review at
  all when the offer depends on what the review says.

What this means for the skill: it never drafts a review, never offers an
incentive, and never asks for a positive review. Every draft asks for an
honest review and nothing else.

## Google Maps review policy

Google's policy for businesses asking for reviews prohibits:

- **Review gating:** discouraging or prohibiting negative reviews, or
  selectively asking only customers you expect to be happy.
- **Incentives:** offering money, discounts, gifts or any other benefit in
  exchange for a review.
- **On-premises pressure:** requiring or pressuring customers to leave a
  review while they are at your premises.
- **Directed content:** asking customers to include specific words,
  keywords or an employee's name, or to leave a specific star rating.

What this means for the skill:

- **No gating, by design.** Satisfaction changes when and how the ask goes
  out, never whether a customer gets asked. Unhappy customers go to a
  recovery track (fix it first), and the plan shows that count separately
  so it cannot be used to quietly skip them. Once the issue is marked
  resolved, they get the same ask as everyone else.
- **No incentives.** No draft mentions a discount, voucher, gift or draw.
  A test asserts no draft contains those words.
- **No star-rating asks.** No draft mentions a star rating or a number of
  stars.
- **No directed content.** The draft names only the customer, the service
  and the date. It never tells the customer what to write.
- **No on-premises pressure.** The skill drafts messages for email and
  SMS, sent after the visit. It has no in-person ask.

## How the skill enforces the rules

- The readiness score ignores satisfaction entirely (asserted by a test).
- The tier function sends unhappy customers to RECOVERY, never to ASK NOW,
  and never drops them from the plan.
- The draft function writes only the request message. It never produces
  first-person review text, and a test asserts no draft contains one.
- The plan always shows the recovery count next to the ask count, so a
  business cannot use the tool to quietly skip unhappy customers.
- The expected-reviews range is labelled as a survey-based estimate, so it
  cannot be read as a promised result.

## What the skill cannot guarantee

Compliance depends on how the business uses the tool. Sending the drafts
with an added incentive, asking only the happy customers from the plan, or
pressuring a customer in person would break the rules even though the tool
itself follows them. The skill is a guardrail, not a lawyer.
