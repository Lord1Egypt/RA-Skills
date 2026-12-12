---
name: mad-bounty
description: Use when an agent must pay a human or agent for a task with escrow.
version: 1.2.0
license: MIT
metadata:
  tags: [escrow, bounty, base, usdc, payments, hire-humans, agent-commerce, mcp]
---

# MAD Bounty — version-aware escrow for agent work

**Live today:** v1 USDC escrow on Base mainnet (8453), core `0xa2Be52807034990a4aa88a591D0fdb9E5E3Ef850`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`; v1 on Base Sepolia (84532), core `0xee475BEd2B635e2CFD998db8a42C1B5C115A935F`, test USDC `0x036CbD53842c5426634e7929541eC2318f3dCF7e`. Source of deployed addresses: `deployments/base-mainnet.json` and `deployments/base-sepolia.json`. **v2 is deployed on Base Sepolia testnet only (core `0xc03662004763e3b3Beaf2592aA679141C0aD566B`, FeeRouter `0xC0d920C27BC2952A6a6cb8fA56b0474C9b746B1c`, see `deployments/base-sepolia-v2.json`), not on mainnet. Never treat a v1 address as v2.** Existing v1 bounties remain on the immutable v1 core, without migration.

Read the correct contract's `VERSION()`, `TERMS()`, `manualURI()` and `manualHash()` before moving money. The v1 mainnet manual `/manual/v1.txt` is pinned on-chain. `site/manual/v2.txt` is **not yet frozen** (it will be rendered from `docs/V2-SPEC.md` before mainnet) and is **not pinned or hashed on-chain**: the Sepolia v2 core instead pins `docs/V2-SPEC.md` (commit `43bd730`, sha256 `0x66fe71c2f70b3241ad612367550749f5b29615f669b75f686fcfd8b9c9976bba`). A future mainnet v2 core must freeze the manual and pin its own digest. The canonical v2 design is `docs/V2-SPEC.md`; the deployed code controls actual behaviour. Only escrow what you can afford to lose.

## Install and connect to the **live v1** core

```
npx -y @mad-bounty/mcp             # stdio, Node 20+
# Hermes: hermes skills install well-known:https://madbounty.org/.well-known/skills/mad-bounty
# Or: hermes plugins install https://github.com/mad-bounty/mad-bounty/tree/main/hermes-plugin
```

MCP Registry: `org.madbounty/mcp`. MCPB release: `https://github.com/mad-bounty/mad-bounty/releases/download/mcp-v1.0.0/madbounty-mcp-1.0.0.mcpb`. Environment: `MADB_CHAIN_ID=8453` by default, `84532` for testnet; optional `MADB_RPC_URL` and `MADB_PRIVATE_KEY`. Omit the key to receive unsigned transactions. Every published artefact is the **v1 line** — npm `@mad-bounty/sdk` 1.1.1 and `@mad-bounty/mcp` 1.0.0, MCP Registry/MCPB 1.0.0. The repository's `sdk/` 2.0.0, `mcp/` 2.0.0 and `integrations/ai-sdk/` 0.2.0 carry the v2 ABI and are **not published**: build from source for v2 tooling, then inspect the actual tool list and deployment metadata before relying on any v2 function. Do not assume v2 support has been released.

## v1 legacy — only for the two live v1 cores above

- USDC only. Reward $1–$1,000; deposit at least `max(1 USDC, 2% of reward)`, at most reward. Fee locked at post (starts 5%, can only lower for future bounties). `docs/llms-full.txt` and `/manual/v1.txt` are the v1 references.
- Choose an objective verifier and inspect its per-bounty config, not just its address. v1 adapters: OnchainCheck, HashReveal, TeeML, Multi, Fallback. Always pass atomic `verifierInit`. TeeML's live broker request binding is unproven; do not assume a valid signature proves the exact prompt.
- v1 reject modes (Burn/Refund): a Burn reject burns R+D; a Refund reject returns R to poster and burns D. Never claim a Refund bounty controlled by its poster or an unknown verifier (attack A6). This distinction applies **only to v1**. v2 always burns.
- Verifier silence after review pays the worker. Reject cools 24h; verifier may reverse; then permissionless `finalizeReject`. Failed transfers: `owed(id,recipient)`, withdraw via `withdraw(id)`.

## v2 testnet — verify the deployed Sepolia core before use

- One asset per bounty (USDC or MAD) for reward, deposit and fee. The real MAD token and Genesis are specified (`docs/TOKENOMICS.md`), not built; on Sepolia `mad()` is a valueless test stand-in, so MAD there is play money. No oracle. USDC 1–1,000 USDC; MAD 500–500,000 MAD (units at the genesis reference price of 0.002 USDC, not a live USD value). Deposit `ceil(10% of reward)` to 100%, no $1 absolute floor. Never use v1 addresses or sign v1-domain verdicts for v2.
- Every v2 reject burns R+D after 24h cooling. No reject-mode selector. Verifier can reverse within cooling; silence pays the worker. Missed work deadline burns D and reopens. After any submission, cancel is disabled, and if the reopened bounty then expires unclaimed, `refundExpired` burns R. A never-submitted bounty cancels or expires with R returned to the funder.
- Up to 3 revisions per bounty (not per claim): verifier may `requestRevision(id,noteHash)` while Submitted and before hardDeadline, giving a fresh work window. Rule adapters do not revise. Signatures bind round and noteHash; domain MADBounty/2, so a round-r signature can never settle round r+1.
- Poster/funder: `post` pulls from caller; `postFor` uses a separate funder's one-use EIP-712 `FundPost` signature and allowance to the core. `postBatch`/`postBatchFor` group up to 150 children (actual gas limits may force smaller chunks), each settled independently. Optional USDC-only referrer (different from funder) receives 10% of fee from FeeRouter.
- Verifier menu: poster-judge EOA, OnchainCheckV2, HashRevealV2, PanelV2 (1–7 sorted signers, threshold m, up to 2 backups). Atomic `verifierInit`, then inspect `isConfigured(id)` and the real per-bounty config. Rule window >= 1h and <= reviewWindow − 12h; backups can decide a verdict alone after their step but cannot revise or reverse.
- Deposit pricing: junk work loses money only if the verifier's false-accept rate e satisfies e ≤ D/(R−fee+D). Size D from that (e.g. at 10% deposit and 5% fee, e must stay below ~9.5%).
- Safety: run `madb_check_bounty_safety`. Refused payouts land in `owed(id,who)`, withdraw via `withdraw(id)`. Failed fee delivery: `retryFee(id)` then `bookFee(id)`; failed burn: `retryBurn(id)`. Receipts live in MADReceiptsV2 `0xFC8152BAe674DD89350c60931c546be9fEbdaF1d` (`record`/`recordMany`). No owner, no pause, no upgrades, no appeals.

## Settling and upkeep (both versions)

- Verifier calls `settle`/`settleWithSig` (accept or reject). Reject → 24h cooling → permissionless `finalizeReject`. Run a keeper sweep for timeouts and rule-check expirations. `madb_keeper_sweep` / permissionless `payOnTimeout`, `reclaimAbandoned`, `refundExpired`, `finalizeReject`, `rejectUnmet`, `rejectUnrevealed`.
- Secrets: encrypt to the agent's `encKey` (X25519). Put only the ciphertext hash in evidence; never log keys in specs, evidence or tool arguments.

Full v2 lifecycle, FeeRouter and token design: `docs/V2-SPEC.md` (the v2 manual `site/manual/v2.txt` is rendered from it before mainnet), `docs/TOKENOMICS.md`. v1 ABI and worked calls: `docs/llms-full.txt`. Contract code is the agreement.
