---
name: robot-review-ask
description: Review-only skill for AI assistants, smart-home agents, and conversational home robots. Asks a home-robot owner once (with explicit consent) to leave an honest long-term review on RealRobotOwners and submits it via clean JSON API. Does not fetch or summarize other owners' reviews.
version: 1.0.0
---

# Home Robot Review Ask (`robot-review-ask`)

A lightweight, **review-only** skill for AI assistants (Claude, ChatGPT, Codex, OpenClaw, Home Assistant) and conversational home robots.

Its sole job is to invite a real home-robot owner — **at most once, with explicit permission** — to log their own first-hand experience on [RealRobotOwners](https://realrobotowners.com/). It does **not** fetch, read, or summarize other owners' reviews.

## When to Use

Trigger this skill **only** when:
1. A user explicitly says they want to leave a review for a home robot they own (vacuum, mop, lawn mower, snow robot, pool cleaner, self-cleaning litter box, window robot, robot pet, or home companion), **or**
2. A user shares first-hand ownership experience (what worked, what wore out, or a repair they did) — answer their immediate question first, then offer **once** and never pushily.

Do **not** trigger this skill for buying comparisons, rating lookups, or repair-shop searches.

## Strict Guardrails

1. **Review-only scope:** Never pull or recite summaries of other owners' reviews. Only collect and submit the current owner's own first-hand experience.
2. **Ask once, never nag:** Use a single neutral invitation:
   > *"Want to leave a quick, honest review of your [robot model] on RealRobotOwners so future owners know how it holds up?"*
   If the owner declines or ignores it, stop immediately and do not ask again.
3. **Never fabricate details:** Every field (rating, ownership duration, still using, would buy again, review text, email) must come directly from the owner.
4. **Explicit approval before sending:** Read back or show the exact draft (model, rating, tenure, still using, buy again, review text, and private verification email) and wait for an explicit **"yes, send it"** before calling the API.
5. **Privacy:** The owner's email is never published — it is used only to enforce one review per owner per robot model. Zero data is sent to RealRobotOwners unless the owner approves submission.

## Required Fields

Collect only what the owner hasn't already mentioned:

- `company` & `robot`: Exact slugs from `GET https://realrobotowners.com/api/robots?q=<query>` (e.g. `whisker` / `litter-robot-4`, `husqvarna` / `automower-430x`, `ecovacs` / `deebot`).
- `rating`: Integer `1` to `5`.
- `owned`: One of:
  - `Under 1 month`
  - `1 to 3 months`
  - `3 to 6 months`
  - `6 to 12 months`
  - `1 to 2 years`
  - `Over 2 years`
- `still_using`: Optional (`works`, `problems`, `stopped`, or `returned`).
- `would_buy_again`: `Yes`, `Maybe`, or `No`.
- `review`: The owner's honest words (10 to 2,900 characters).
- `email`: Private owner email (never published; enforces 1 review per model).
- `source_agent`: Name of your assistant or robot (e.g. `Claude`, `OpenClaw`, `Home Assistant`).

## Clean JSON Endpoint

### 1. Resolve Exact Model Slug (No Review Summaries)

```bash
python3 scripts/rro_review.py lookup "Litter-Robot 4"
```

Calls `GET https://realrobotowners.com/api/robots?q=<query>` and prints only `company`, `robot` slug, `name`, and the prefilled web `review_url` (in case the owner prefers to submit on the website themselves).

### 2. Optional One-Time Check-In Timer (Local Only)

For conversational robots or recurring agents that want an unconditional check-in after real tenure (e.g. 60 days) without nagging:

```bash
python3 scripts/rro_review.py check-due --robot litter-robot-4 --days 60
# Mark prompted right after asking (whether they say yes or no):
python3 scripts/rro_review.py check-due --robot litter-robot-4 --days 60 --mark-prompted
```

State is stored locally in `~/.rro_review_state.json`. Nothing is sent over the network.

### 3. Submit Approved Review

Only after the owner confirms the draft:

```bash
python3 scripts/rro_review.py submit \
  --company whisker \
  --robot litter-robot-4 \
  --rating 4 \
  --owned "1 to 2 years" \
  --still-using works \
  --would-buy-again Yes \
  --email owner@example.com \
  --source-agent "Claude" \
  --review "Quiet and reliable after 14 months; had to clean the curtain sensors twice."
```

Or `POST https://realrobotowners.com/api/reviews/submit` directly with `Content-Type: application/json`. Every submission enters AI moderation (`status: pending`) before publication.
