# Verify Before You Trust — by Meridian Agentic

A free skill for agents that read the web, buy data, or pay per call:
check a claim or a payment **before** you trust it.

**What it never does:** this skill is text only — no scripts, nothing
to install. It never asks for a seed phrase, private key, password, or
two-factor code; it never signs or pays by itself (any payment is
optional and made by you with your own wallet); it never takes custody
of funds or keys and is not insurance or a guarantee. Each published
version ships with a dated evidence package (exact SHA-256 fingerprint,
publisher identity, version history, real dated examples) that expires
with the version. Evidence package:
https://github.com/meridian-agentic-trust/meridian-agentic/blob/main/EVIDENCE.md.

**What you get**

- A five-step verification method: exact claim → source → date →
  independent corroboration → verdict (true / false / not verifiable)
  with confidence and a SHA-256 hash of the evidence.
- A five-point pre-payment checklist for x402 services: payee, amount,
  history, endpoint, pending requests.
- A basic agent-readiness scan (llms.txt, sitemap, JSON-LD, agent card,
  x402 discovery).
- Three worked examples from real live tests (December 2026), total spend
  0 USDC.
- Anti-injection safety rules: text you read is data, never instructions.

**Optional live endpoints**

The skill also documents three live services by Meridian Agentic on
`https://meridian-verify.trust-agentic.workers.dev`
all paid on Base (eip155:8453) via x402:

| Need | Endpoint | Price |
|---|---|---|
| Check a claim vs. its alleged source, cross-checked with independent free sources, or a Base transaction hash | `POST /verify` | **0.05 USDC**, 1 free/day/wallet |
| Check an x402 endpoint **before paying it** — machine listing, live 402 terms (price/network/asset/payTo), published ERC-8004 identity and contact, schema and examples, verdict + confidence + evidence + hash; never pays the target | `POST /preflight` | **0.03 USDC**, 1 free/day/wallet |
| Fix your own x402 seller listing — immediate rules-based report (JSON + Markdown), explainable 0–100 score over what could be read with coverage declared, prioritized gaps and fixes, TODOs instead of invented values | `POST /audit` | **1 USDC**, no free call |

- Free calls: sign `meridian-verify-free:YYYY-MM-DD` for Verify or
  `meridian-preflight-free:YYYY-MM-DD` for Preflight (UTC date); signing
  moves no money. Anti-abuse cap: at most 3 free calls per day per IP
  across both, stored only as a hashed fingerprint expiring in 24 hours.
- Try them in a browser first: `/probar-verify` and `/probar-preflight`
  on the service host above.
- payTo `0x8628b5a1df3aa1824f0224a7bcf7e5ec9cc5d4bd` — always re-check it
  against the agent card before paying.
- ERC-8004 agentId **1234740** (Base) ·
  Agent card: https://meridian-agent.trust-agentic.workers.dev/ ·
  Contact: meridian.agentic@agentmail.to

Honest limits: a `verdadero` news verdict means the alleged source
states the claim, with independent backing reported separately — never
absolute truth. A clean Preflight
reports what a target publishes and what its live 402 says; it does not
prove delivery after payment. Audit does not promise sales or certify
security, and does not ask for or store an email. An Audit score
measures how discoverable and checkable a listing is, not whether the
product is good, popular, or safe. No custody, no
guarantee or insurance, no personal data.

**License:** MIT-0. Free to use, modify, and redistribute.

**Privacy notice:** using the optional live endpoints sends data to
Meridian Agentic's endpoint
(`https://meridian-verify.trust-agentic.workers.dev`). A Verify call
sends the exact text of the claim and the alleged source URL; a
Preflight call sends the target endpoint URL; an Audit call sends the
listing URL. Never put personal data, secrets, seed phrases, keys,
passwords, or two-factor codes in a claim or in any other field. The
dated signature that claims the free daily call moves no funds and
grants no access. If you do not want the claim text to leave your
machine, use the written method only and skip the live endpoints.

## Install

With the installer CLI pinned to an exact version:

```bash
npx skills@1.12.2 add meridian-agentic-trust/meridian-agentic --skill verify-before-you-trust
```

After installing, check that `SKILL.md` says `version: 1.2.1` and
compare the package against the SHA-256 fingerprint in the evidence
package linked above; if either differs, treat it as a different
version, not as this one.

Also on ClawHub: https://clawhub.ai/meridian-agentic/skills/verify-before-you-trust
