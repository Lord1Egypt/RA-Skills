# Compliance: the checks before you send

This document lists the checks a business should run before sending a
win-back message. It is not legal advice. Email and SMS rules differ by
country, and the rules change. A business with a specific legal question
should ask a lawyer.

## Consent and opt-out

- Only contact customers who gave you their email or phone number for
  business contact. A customer who opted out, or who asked never to be
  contacted, is never contacted. The tool enforces this from the CSV; do
  not work around it.
- Every message must make it easy to opt out again. If you send by email,
  include an unsubscribe link. If you send by SMS, say "Reply STOP to
  opt out" or the equivalent your provider requires.
- In the EU and UK (GDPR / PECR), marketing messages need a lawful basis.
  A previous customer relationship can be one, but only for similar
  products or services, and only with a clear opt-out at every step. In
  the US (CAN-SPAM, TCPA), email needs a working opt-out and a physical
  address; SMS generally needs prior express consent. Check the rules for
  your own country before the first send.

## What the messages must not do

- **No fake urgency.** No "last chance", no countdown that is not real,
  no "only 1 left" unless it is true. The tool's drafts contain none of
  these, and a test asserts it.
- **No misleading offer.** If the follow-up carries an offer, the offer
  must be real, available, and exactly as described. Do not invent a
  discount to get a reply.
- **No pressure on a bad experience.** A customer who left over a bad
  experience gets a fix-it message, not an offer. An offer to someone
  whose problem was never fixed is not a win-back; it is an insult.
- **No third-party data.** Only contact customers from your own records.
  Do not buy a list and run it through this tool.

## Deliverability

- Do not mail a list that has sat untouched for years. Old addresses
  bounce, complaints rise, and your sender reputation falls. The tool
  lets go of anyone lapsed more than 365 days for exactly this reason.
- Send in small batches (the run cap is 50) and watch bounces and
  complaints. If the bounce rate climbs, stop and clean the list.
- One message per customer per week, at most. The tool enforces two
  touches total; do not run it daily to get around that.

## How the skill enforces the rules

- The tier function sends opted-out and moved-away customers to DO NOT
  CONTACT, and bad-experience customers to RECOVERY, before any scoring.
- The draft function writes only the message. Touch 1 never contains an
  offer (asserted by a test). The offer, when supplied, appears only on
  the follow-up touch.
- The run cap keeps one run to 50 customers, so a large list cannot become
  a blast.
- The tracking CSV records exactly who was contacted, so the next run
  never contacts the same person a third time.

## What the skill cannot guarantee

Compliance depends on how the business uses the tool. Sending the drafts
to a bought list, adding a fake offer, or contacting an opted-out customer
would break the rules even though the tool itself follows them. The skill
is a guardrail, not a lawyer.
