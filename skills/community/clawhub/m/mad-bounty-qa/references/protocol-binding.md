# Protocol binding — what the preview maps to

Sources (read-only references in this repository):
`deployments/base-mainnet-v2.json`, `mcp/src/v2Tools.ts` (`postSchema`), `mcp/src/v2.ts` (`buildV2Params`,
`v2PostTransactions`), `src/v2/MADBountyCoreV2.sol` (`Params`, `_checkParams`, constants),
`periphery/src/v2/PanelVerifierV2.sol`, `periphery/src/v2/AdapterBaseV2.sol`,
`app/src/model/postFormV2.ts` (`encodeVerifierInitV2`), `sdk/src/specCalldata.ts`, `sdk/src/spec.ts`.

## Addresses (Base mainnet, chainId 8453)

| Name | Address | Source |
|---|---|---|
| v2 core | `0x787ef56F3Ae4B2d4f02b83830b15aDdf06DA848b` | `deployments/base-mainnet-v2.json` |
| PanelVerifierV2 | `0xAB132ED224dea155959a9b057Fae88d658f02493` | same |
| USDC | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` | `deployments/base-mainnet.json` |

`qa.mjs` hardcodes these constants and never contacts an RPC. Re-check them (and `VERSION()`,
`TERMS()`, `manualHash()`) before a real post.

## `madb_v2_post` field mapping

| Preview `params` key | `postSchema` field | Notes |
|---|---|---|
| `verifier` | `verifier` | PanelVerifierV2 address |
| `claimAuthorizer` | `claimAuthorizer` | zero = open to anyone |
| `reward` | `reward` | base units (6 decimals) as decimal string, 1e6..1e9 |
| `deposit` | `deposit` | base units, `minDeposit <= deposit <= reward` |
| `asset` | `asset` | `"USDC"` |
| `workWindowSeconds` | `workWindowSeconds` | 3600..2592000 |
| `reviewWindowSeconds` | `reviewWindowSeconds` | 43200..2592000 |
| `openUntil` | `openUntil` | unix seconds = `now + openUntilDays*86400`; `now < openUntil <= now + 180d` |
| `specHash` | `specHash` | `keccak256(specText)`; or pass `spec` and let the SDK derive it |
| `encKey` | `encKey` | `0x` (no encryption) |
| `verifierInit` | `verifierInit` | Panel encoding below |
| `funder` | `funder` | zero = poster pays (separate funder is out of scope) |
| `referrer` | `referrer` | zero |

The preview deliberately omits the two transactions `madb_v2_post` would build (USDC `approve` to the
core, then `post`/`postFor` with `MADBSPEC1 || specText` appended) and any calldata. Its
`fingerprint.hash` is `keccak256(canonicalJson(params))` — a local comparison aid, **not** the
contract's `paramsHash(Params)`.

## Panel verifierInit

`PanelVerifierV2._configure` decodes `abi.encode(address[] signers, uint8 m, address[] backups, uint32 stepTimeout)`:

- `signers` strictly ascending, 1..7, `1 <= m <= n`; here `signers=[primary]`, `m=1`.
- `backups` 1..2, non-zero, distinct; here `[backup]`.
- `stepTimeout >= MIN_WINDOW (1h)` and `stepTimeout * k + INCLUSION_MARGIN (12h) <= reviewWindow`.

Backup `i` (0-based) may decide alone from `submittedAt + (i+1)*stepTimeout` (`backupActiveFrom`).
`Verdict` (accept/reject) may carry `m` panel signatures or one active backup signature; `Revise` and
`Reverse` require `m` panel signatures only — backups exist for liveness, not to steer the work or
undo a panel reject. Earlier deciders stay valid; the first verdict that lands wins. If every
signer and backup stays silent, the core's timeout pays the worker.

## Core v2 bounds checked by the preview

`MIN_REWARD=1e6`, `MAX_REWARD=1000e6`, `MIN_WORK=1h`, `MAX_WORK=30d`, `MIN_REVIEW=12h`,
`MAX_REVIEW=30d`, `MAX_OPEN=180d`, `minDeposit = ceil(10% of reward)` and `<= reward`. A final
reject burns reward and deposit (24h cooling, verifier may reverse); silence after the review
deadline pays the worker. Up to 3 revisions per bounty, hard-deadline capped.

## Spec publication

`post(Params)` calldata may carry trailing bytes: `calldata || ascii("MADBSPEC1") || specText`, with
`specHash = keccak256(specText)` and `specText <= 16384` bytes. Readers try every marker occurrence
from the end until the hash matches, so a spec that quotes the marker is fine.
