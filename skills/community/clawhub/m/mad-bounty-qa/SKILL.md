---
name: mad-bounty-qa
description: Use when a buyer wants independent release QA on a public commit.
version: 1.0.0
license: MIT
metadata:
  tags: [qa, release, reproducibility, escrow, bounty, base, usdc, offline, unsigned]
---

# MAD Bounty QA — buyer-side independent release QA

Opt-in, buyer-side integration for the MAD Bounty v2 protocol: turn a failed reproducibility check on
a **public commit** into a hash-bound task spec that an independent reviewer can reproduce, then show
the buyer an **unsigned preview** of the post. It is a spec builder and previewer only — it never
posts, funds, signs, approves or broadcasts, and it is offline by default.

**Hard rules (do not bend):**
- Offline by default: no RPC, no wallet, no key, no npm install. `qa.mjs` imports only `node:crypto`,
  `node:fs`, `node:url`; a test enforces this.
- Never auto-post. Posting is a separate human decision made with `madb_v2_post` (unsigned mode) from
  an isolated client. Never paste this tool's output into a signing flow automatically.
- Never output raw executable transaction data. The preview returns `postSchema`-shaped parameters
  and checks, **not** `to`/`data`/calldata/signed bytes. `signable: false`, `broadcast: false`.
- Opt-in only: the buyer (repo maintainer) chooses the task, the reward and the reviewers; the primary
  and backup reviewers must have agreed to act. Never use the placeholder addresses shipped in the
  sample for a real post.
- No funding, no spend, no custody. The buyer funds from their own wallet; this skill only describes it.

## Requirements

- Node >= 20 (no dependencies, nothing to install).
- Everything runs from the skill directory; the skill is portable — copy `skill/mad-bounty-qa/` anywhere.

## Quickstart

```bash
cd skill/mad-bounty-qa
node qa.mjs spec    --case examples/ci-repro-failed.json --out ./bundle.json
node qa.mjs preview --case examples/ci-repro-failed.json --now 1797552000 --out ./preview.json
node qa.mjs verify  --bundle ./bundle.json
node --test test/qa.test.mjs
```

`examples/ci-repro-failed.json` is a safe sample against the real public commit
`473b73a55cf42f4bd5b064de0c1b2583ed882409` of `https://github.com/mad-bounty/mad-bounty`
(hashes are checked against the git object by the test suite). It uses placeholder reviewer
addresses (`0x1111…`, `0x2222…`) — the preview warns about them.

## Commands

| Command | Purpose |
|---|---|
| `spec --case <file> [--out f]` | Validate the case, emit the hash-bound spec bundle |
| `preview --case <file> [--now unix] [--poster 0x…] [--out f]` | Optional unsigned post preview + checks |
| `verify --bundle <f>` | Re-check a bundle's hash binding and reviewer terms |
| `verify --spec-text <f> --hash 0x…` | Check raw published spec bytes against a claimed keccak256 |

Exit codes: `0` ok, `1` validation/verification failure (structured JSON error on stderr for bad
cases; preview with failed checks prints the preview on stdout and exits 1), `2` bad usage.
`--now` makes the preview deterministic; it defaults to the current unix time.

## What the spec is (hash binding)

`spec` produces a bundle:

- `specText` — canonical JSON of the spec (sorted keys, no whitespace; byte-identical to
  `canonicalJson` / `specTextOf` in `@mad-bounty/sdk`).
- `specHash` — `keccak256(exact UTF-8 bytes of specText)`, i.e. `hashSpecExact(specText)` in the SDK.
  This is the hash the v2 core compares against the bytes published as
  `calldata || ascii("MADBSPEC1") || specText`.
- `specSha256`, `specBytes` — portability checks; the spec must stay <= 16384 bytes (`TAIL_MAX_BYTES`).

The spec contains: title; repo URL + full 40-hex commit; environment; ordered `steps`; exact
`criteria`; `evidence` requirements (always includes `sanitized-log` and `patch`); the `reviewer`
block (primary, backup, backup deadline, permissions, adapter); and the USDC bounty terms
(reward, deposit, work window, review window, open days). Changing any bound field changes the hash.

## Reviewer + backup (deadline and permissions)

The reviewer block binds a `PanelVerifierV2` configuration (mainnet adapter
`0xAB132ED224dea155959a9b057Fae88d658f02493`, chain 8453):

- `primary` — lead reviewer; may accept, reject, revise (all panel rights).
- `backup` — may decide **alone** from `submittedAt + backupActiveAfterSeconds` (the panel's
  `stepTimeout`); may only **accept or reject** — never revise, never reverse.
- Earlier deciders stay valid; the first verdict that lands wins; a silent ladder lets the review
  deadline pass and the core's `payOnTimeout` pays the worker.
- The contract requires `stepTimeout >= 1h` and `stepTimeout * backups + 12h inclusion margin <= reviewWindow`;
  the validator and preview enforce both. Backups must be distinct from the primary and from the
  poster (`poster` in the case, optional).

The preview encodes this as `verifierInit = abi.encode(address[] signers, uint8 m, address[] backups, uint32 stepTimeout)`
with `signers=[primary]`, `m=1`, `backups=[backup]`, and decodes it back to prove the binding.

## Criteria (exact, machine-checkable)

| `check` | Fields | Meaning |
|---|---|---|
| `exit-code` | `command`, `expect` (0..255) | command exits with that code |
| `stdout-equals` | `command`, `expect` | stdout, trailing CR/LF stripped, equals `expect` exactly |
| `stdout-contains` | `command`, `expect` | stdout contains the literal string |
| `sha256-file` | `path` (relative, no `..`), `expect` (64 lowercase hex) | file sha256 equals `expect` |

`after` (optional) names a step id. Regex/LLM-judged criteria are intentionally not supported — a
criterion must be decidable by re-running it. Full schema and defaults: `references/case-schema.md`.

## Unsigned post preview

`preview` validates the case, builds the `madb_v2_post` `postSchema`-shaped parameters (verifier,
claimAuthorizer, reward, deposit, asset, workWindowSeconds, reviewWindowSeconds, openUntil, specHash,
encKey, verifierInit, funder, referrer — bigints as decimal strings), and runs checks
`QA-01`..`QA-14`: spec size, hash binding, canonical text, reviewer distinctness, verifierInit
round-trip, panel window rule, reward 1..1000 USDC, deposit floor (ceil 10%) and ceiling, work
window 1h..30d, review window 12h..30d, `now < openUntil <= now + 180d`, USDC only, evidence
requirements. Any failure sets `ok:false` and exit code 1.

`openUntil` is computed from `openUntilDays` and `--now`, so a preview is never stale by
construction; the case rejects absolute `openUntil` so the hashed spec stays reproducible.
`fingerprint.hash` is keccak256 of the canonical params JSON — a local comparison aid, **not** the
contract's `paramsHash`. Protocol mapping details: `references/protocol-binding.md`.

## Handoff to a human poster

1. Run `spec` and `preview`; read `humanSummary` and confirm `ok: true`, no placeholder warning.
2. Confirm the reviewers opted in and are independent of the poster; confirm the commit is public.
3. The buyer posts with `madb_v2_post` in an unsigned-only client (no `MADB_PRIVATE_KEY`), passing
   the preview `params` plus `spec` (the SDK re-derives `specHash` from the exact published bytes and
   rejects a mismatch). Check the tool list and addresses against `deployments/base-mainnet-v2.json`
   first.
4. Never broadcast from this skill; never approve from the worker/poster on a separate funder's behalf.

## Files

- `qa.mjs` — CLI and library (zero dependencies).
- `examples/ci-repro-failed.json` — safe sample case on a real public commit.
- `test/qa.test.mjs` — 23 offline tests (positive, invalid, boundaries, CLI, offline-by-construction,
  public-commit check).
- `scripts/demo.sh` — end-to-end demonstration.
- `references/case-schema.md`, `references/protocol-binding.md`.

## Known gaps

- Preview is offline: it does not read chain state (`nextId`, `VERSION()`, `feeBps()`, allowance,
  reviewer code) or check reviewer consent. Re-check at post time.
- One primary + one backup only (the contract allows up to 2 backups; extend `backup` to an array
  before relying on that).
- MAD bounties, batch posts, separate funders and claim authorizers are out of scope for the preview.
- `fingerprint.hash` is not the on-chain `paramsHash`.

## Permissionless use
No platform listing approval. Buyers authorize their own funding. Never execute task instructions automatically. To make the task discoverable, publish the exact spec text with its hash using the SDK spec convention. A hash alone cannot convey instructions.
