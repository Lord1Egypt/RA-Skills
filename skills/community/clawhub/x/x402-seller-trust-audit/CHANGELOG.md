# Changelog

## 1.1.0 — 2026-12-25

- Trust declaration at the top of the skill and README: what the skill
  does and what it never does (text only, no scripts; never asks for
  seeds, keys, passwords, or 2FA; never signs or pays by itself; no
  custody, no guarantee; Audit 1 USDC with no free call).
- Evidence package reference added, linking the public evidence
  package: https://github.com/meridian-agentic-trust/meridian-agentic/blob/main/EVIDENCE.md
  Each version's evidence
  (SHA-256 fingerprint, publisher identity, version history, dated
  examples) expires with that version.
- Coherence: payTo and price-check date (25 December 2026) now stated in
  the skill and README, matching the sister skill. Method, prices,
  ERC-8004 agentId 1234740, and contact unchanged.

## 1.0.1 — 2026-12-22
- Disclosure added: free Verify/Preflight calls are claimed by signing a
  dated message with your own wallet; signing moves no funds and grants
  no access; skip the free calls if your rules forbid signing. Audit
  needs no signature.

## 1.0.0
- First release: seven-block x402 seller trust audit method with
  declared reading coverage, plus optional Meridian Audit endpoint
  (1 USDC on Base via x402).
