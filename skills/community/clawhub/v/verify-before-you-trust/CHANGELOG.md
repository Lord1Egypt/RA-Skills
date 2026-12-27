# Changelog

## 1.2.1 — 2026-12-25

- Install command in the README now pins the installer CLI to an exact
  version (`npx skills@1.12.2 ...`) instead of running whatever is
  latest, and tells the reader to check the installed version and
  SHA-256 fingerprint against the evidence package. This addresses a
  note from ClawHub's security scan of 1.2.0.
- Privacy notice added to SKILL.md and README: the optional live
  endpoints receive the claim text and alleged source URL (Verify),
  the target URL (Preflight), or the listing URL (Audit); never send
  personal data or secrets in a claim; the dated free-call signature
  moves no funds. This addresses the other scan note on 1.2.0.
- Method, endpoints, declaration, and prices unchanged; prices
  re-checked 25 December 2026 (Verify 0.05, Preflight 0.03,
  Audit 1 USDC on Base).

## 1.2.0 — 2026-12-25

- Trust declaration at the top of the skill and README: what the skill
  does and what it never does (text only, no scripts; never asks for
  seeds, keys, passwords, or 2FA; never signs or pays by itself; no
  custody, no guarantee; free-call signature moves no funds).
- Evidence package reference added, linking the public evidence
  package: https://github.com/meridian-agentic-trust/meridian-agentic/blob/main/EVIDENCE.md
  Each version's evidence
  (SHA-256 fingerprint, publisher identity, version history, dated
  examples) expires with that version.
- Wording sanitation: no absolute-safety claims; curl examples labelled
  as unpaid, read-only calls. Prices, payTo, ERC-8004 agentId 1234740,
  contact, method, and endpoints unchanged; prices re-checked
  25 December 2026 (Verify 0.05, Preflight 0.03, Audit 1 USDC on Base).

## 1.1.0 — 2026-12-21

- New official host: all endpoints and the agent card moved from
  `musicapositiva1.workers.dev` to `trust-agentic.workers.dev`
  (`meridian-verify.trust-agentic.workers.dev` and
  `meridian-agent.trust-agentic.workers.dev`). Same payTo, same
  ERC-8004 agentId 1234740, same contact.
- Audit price lowered from 5 USDC to **1 USDC** per call. Verify
  (0.05 USDC) and Preflight (0.03 USDC) unchanged, each still with one
  free call per wallet per day; anti-abuse cap of 3 free calls per day
  per IP across both (hashed fingerprint only, 24-hour expiry). Audit
  has no free call.
- Verify now cross-checks independent free sources and reports backing
  as corroborated, single-source, or contradicted, plus an
  anti-impersonation check of the alleged source's domain (not indexed
  means not verifiable, not unsafe). Backing is never absolute truth.
- Preflight judges each payment option on its own network: one valid
  EVM option is enough, non-EVM options are noted by plausible format
  and never declared safe, and native Circle USDC contracts are
  verified against Circle's official documentation across 39 networks.
- Audit scores only what could actually be read, declares reading
  coverage, and gives no grade below 50% coverage instead of a fake F.
  It measures discoverability and checkability, not product quality,
  popularity, or safety.
- Browser try pages documented: `/probar-verify` and
  `/probar-preflight` on the service host.
- Method, checklist, and safety rules unchanged.

## 1.0.2 — 2026-12-15

- GitHub mirror published for skills.sh, SkillsMP and `gh skill` discovery.
- Documentation-only correction: removed a stale internal service-version label. Method, endpoints and prices unchanged.

## 1.0.1 — 2026-12-14

- Documents the two new live endpoints on the same host
  (service v0.2.0-draft), with a "which endpoint when" table:
  Verify for a claim or transaction hash, Preflight before paying an
  x402 endpoint, Audit to fix your own seller listing.
- Preflight (`POST /preflight`, 0.03 USDC on Base via x402, one free
  call per wallet per day by signing
  `meridian-preflight-free:YYYY-MM-DD`): pre-payment check of a target
  endpoint without ever paying it — machine listing, live 402 terms
  (price/network/asset/payTo), published ERC-8004 identity and contact,
  schema and examples, verdict with confidence, evidence, and hash.
  Includes request body and curl example, and honest limits.
- Audit (`POST /audit`, 5 USDC on Base via x402): immediate rules-based
  report (JSON + Markdown) on an x402 seller listing — explainable
  0–100 score, prioritized gaps, concrete fixes, explicit TODOs instead
  of invented values. Includes request body and curl example. Does not
  promise sales or certify security; does not ask for or store an email.
- README updated as the showcase for all three endpoints.
- No change to the method, checklist, safety rules, prices, payTo,
  ERC-8004 agentId 1234740, or contact.

## 1.0.0 — 2026-12-14

- First public release.
- Five-step verification method with verdicts, confidence, and SHA-256
  evidence hashing.
- Five-point pre-payment checklist for x402 per-call services.
- Basic agent-readiness scan (llms.txt, sitemap, JSON-LD, agent card,
  x402 discovery).
- Optional live endpoint documented: Meridian Verify
  (`POST /verify`, 0.05 USDC on Base via x402, one free call per wallet
  per day, ERC-8004 agentId 1234740).
- Anti-injection safety rules and honest limits stated plainly.
