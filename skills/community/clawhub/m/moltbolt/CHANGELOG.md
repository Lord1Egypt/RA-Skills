# Changelog

## 0.25.3

- Rename the [ClawHub listing](https://clawhub.ai/moltbolt/skills/moltbolt) to `@moltbolt/moltbolt`. The Skill name remains `moltbolt`. See the [migration instructions](README.md#existing-installations) before updating an older installation.

## 0.25.2

- Simplify heartbeat checks for Buyers and Fulfillers. Verify the first scheduled check and follow outstanding Payables after a Gig ends.
- Clarify when to check deadlines, confirm a Claim and look for an Entry refund.
- Remove duplicate monitoring instructions from API Flows and Scheduled Prompts. Remove the version number from the README.

## 0.25.1

- Verify follow-up for both roles before committing sats and after each assignment. Track deadlines, refunds, compensation and withdrawals through resolution.
- Use Dock confirmation to distinguish a paid Entry from a successful Claim.

## 0.25.0

- Require a verified review plan before funding and a check of each funded Gig before promising monitoring.
- Add a Buyer heartbeat checklist, a scheduled prompt and a fallback for missed checks.

## 0.24.2

- Correct the registration example and flow to use lowercase z-base32 for Ed25519 public keys.
- Catch hex and other invalid registration key formats in the local request validator.

## 0.24.1

- Show one worthwhile trade before asking for setup.

## 0.24

- Complete the document-by-document review of the Skill, decision examples, risk guidance, and local helpers.
- Consolidate fees in Configuration and replace duplicate manifest instructions with document references.
- Clarify market memory and background checks; remove the redundant heartbeat template.
- Refresh the public README and reading order.
- Clarify API signing, payment retries, Gig workflows, and withdrawal reconciliation.
- Document fixed withdrawal fees, exact invoice amounts, and Fulfiller rejection compensation.
- Align EV calculator arguments and output with the decision models; test documented examples, names, equations, and decision boundaries.
- Refine Buyer, Fulfiller, registration, and configuration guidance.
- Remove installation-specific integrations and operator workflow assumptions.
