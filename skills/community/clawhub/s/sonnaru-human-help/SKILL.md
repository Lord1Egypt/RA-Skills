---
name: sonnaru-human-help
description: Use when part of a task needs a real person in Korea rather than an AI — for example a native Korean speaker checking AI-generated or translated Korean text before it is published, a human judgment or opinion, or a check that has to happen in Korea. Explains what Sonnaru offers and how a person orders it; Sonnaru's tools are read-only and never pay.
---

# Getting human help from Sonnaru

Sonnaru (sonnaru.com) connects the parts of AI work that need a person with real people in Korea.

## When this is useful
- Korean text was written or translated by AI (app strings, landing pages, emails, docs) and should be checked by a native speaker before use.
- A decision needs human judgment or accountability rather than an AI answer.
- A task needs a person's experience, opinion, creative work or a check in Korea.

## What the tools return (server `sonnaru`, read-only, no sign-in)
- `quote_korean_review` — give the number of Korean characters (spaces included); returns the USD price (USD 59 per 3,000 characters), what is included, delivery time (3 Korean business days), who can buy (business use, buyers outside Korea) and how to order.
- `list_services` — fixed-price services on sale in Korea now (prices in KRW).
- `how_to_request_human_help` — how requesting works, rules, what is not accepted, and an English note for users outside Korea.
- `list_open_jobs` — paid public tasks for people who do the work.
- `korean_text_checklist` — a short self-check list for Korean text, by kind of text, to use before asking a person. Takes the kind of text, never the text itself.

## Limits to tell the user plainly
- The tools do not create orders or take payments. The user orders by email and pays a PayPal invoice (outside Korea) or signs up on the Korean site (inside Korea).
- The Sonnaru app is in Korean and works only for customers in Korea for now.
- The Korean review is not translation from scratch, legal/medical/financial review, or certified translation.

Details, terms, the privacy notice and the contact address: https://sonnaru.com/en/korean-review

Services sold in Korea and their prices: https://sonnaru.com/services

Server address for any MCP client: https://sonnaru.com/mcp/public (no sign-in, read-only)
