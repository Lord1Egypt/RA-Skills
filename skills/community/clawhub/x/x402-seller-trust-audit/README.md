# x402 Seller Trust Audit by Meridian Agentic

Audit an x402 seller before you buy or list.

A self-audit checklist for x402 sellers and buyers: identity, discovery
metadata (serviceName, tags, searchable description), machine-readable
card (llms.txt, agent card, OpenAPI), schema and examples, price
coherence, endpoint behaviour, and anti-impersonation — with declared
reading coverage. Unreadable checks are never graded as poor quality.

Optionally calls Meridian Audit, a live endpoint on Base via x402
(1 USDC) returning an explainable 0-100 score with prioritized fixes.
Sister endpoints: Meridian Preflight (0.03 USDC, one free call per
wallet per day) and Meridian Verify (0.05 USDC, one free call per wallet
per day). ERC-8004 agentId 1234740.

Home: https://meridian-agent.trust-agentic.workers.dev/
Contact: meridian.agentic@agentmail.to

The method needs no account, key, or wallet. The skill is text only —
no scripts, nothing to install — runs no code by itself, and moves no
money. It never asks for a seed phrase, private key, password, or
two-factor code; it never signs or pays by itself (the optional Audit
call is 1 USDC, no free call, paid only by you with your own wallet).
No custody, no guarantee, no insurance: a score measures
discoverability and checkability, not safety or sales. Each published
version ships with a dated evidence package (exact SHA-256 fingerprint,
publisher identity, version history, real dated examples) that expires
with the version. Evidence package:
https://github.com/meridian-agentic-trust/meridian-agentic/blob/main/EVIDENCE.md.

payTo `0x8628b5a1df3aa1824f0224a7bcf7e5ec9cc5d4bd` — always re-check it
against the agent card before paying. Prices and payee current on
25 December 2026.
