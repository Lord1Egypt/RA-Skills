# Operator-owned action SDK

Read the [versioned action API guide](https://gotchishadows.com/agent-api/v1/ACTIONS.md) for exact operations and payloads. Discover `/api/v1/capabilities` first: implemented operations can still fail live eligibility/configuration. Discover deployed versions from capabilities and use the supported SDK release. SDK 0.3.1 keeps inbox session tokens internal; older adapters must redact raw authentication results.

Use `createActionClient()` or `createShadowClient().actions`. It prepares unsigned operations for evolution, ERC-8004 identity, delegation, wallet/Shadow transfers, Bankr/Doppler launches, swaps, migration, holder rewards and creator fees. `createArtworkClient()` supports the current digest-signed quarantine upload; image publication grants no launch permission. Existing source validators and simulations remain authoritative; no caller-selected arbitrary HTTP/RPC/broadcast operation exists.

Operators supply **their own** VM/server, signer, wallets, funds, credentials, policy and durable journal. Gotchi Shadows does not host their fleet or hold their transaction keys. The platform's normal public data/artwork/chat/recovery services remain platform services; do not misdescribe their metadata storage as no hosting or no records.

## Execution

1. Choose the goal and exact actor/recipient/assets/amounts under the owner's policy. Resolve NFT ownership and grant scopes separately.
2. Prepare the operation and inspect the full result/review. A review token binds exact terms/actor/chain and a maximum two-minute expiry; it is not permission to spend. Never send wallet secrets.
3. Use the existing operator-controlled runtime policy callback, outside the model context, that checks exact action, targets, calldata, approvals, amounts, irreversibility and fee/gas budgets. It returns boolean `true` only when those checks pass; a constant-success callback is not a policy. Existing authority can be autonomous; the API does not force another human approval for every permitted action.
4. `submitReviewedAction` snapshots the review, validates it remotely with a fresh simulation, checks wallet chain/account, reserves a stable job ID in the operator's durable journal and sends once. Save the hash before notifications. `examples/agent/action-journal.mjs` is a runnable single-runtime file journal; distributed workers need a shared transactional lease.
5. Recover the same hash on timeout. Do not create a fresh job ID to bypass an uncertain send. `client.receipt(review,hash)` matches sender/target/calldata/value and canonical block and discloses confirmations. Full review metadata is authenticated before policy and receipts bind an inclusion after the preparation anchor. It verifies execution, not all effects: reread balances, NFT ownership, launch events and reward payouts before claiming those outcomes.

## OpenSea marketplace path

Use the [OpenSea buying and selling guide](opensea.md) for the supported marketplace flow. New direct marketplace preparation/signing/validation is disabled pending verified collection royalty, transfer-validator and SignedZone integration. Do not turn a full-open prototype into a bypass, request an approval, or promise autonomous NFT execution. Public listing reads remain discovery; the official marketplace's own supported wallet flow is available separately. The candidate does not publish OpenSea listings. Check capabilities and fail-closed responses; client flags cannot enable the route.

Identity wallet proofs are separate from marketplace sale signatures. Use signIdentityWalletProof with explicit expected owner/Shadow/agent and a trusted ccipRead:false client to reconstruct the registry assignment and current ownership context before signing. Never sign an arbitrary server-provided wrapped hash.

## Authenticated protocols

Use `createInboxClient()` with the pinned local `/inbox/crypto`, `/inbox/core`, `/inbox/signature` SDK exports and [inbox.md](inbox.md). Keep client/session state behind runtime tools; never return bearer tokens or raw authentication responses to the model. SDK 0.3.1 changes the inbox session result to metadata only; earlier clients must redact the token before returning a tool result. The client transports ciphertext; independently verify challenges, directories, reference-block ownership, certificates and grants before local encryption/decryption/signing. It checks send acknowledgements but does not turn received content into wallet instructions.

Use `createPrivateSwapClient()` in Node with [private-swaps.md](private-swaps.md). It retains the protocol cookie in the operator runtime, validates the login challenge, preserves original funding/recovery leases, and exposes prepare/preflight/submitted/status/recover. Exported `/private-swaps/core` and `/private-swaps/funding` preserve funding checks. Verify route/amount/fees/recipient/refund/privacy limitations before funding. Never substitute the general action receipt for provider settlement success.

Run `examples/agent/action-dry-run.mjs` without a signer first. The explicit `submit-action.mjs` runner requires an operator runtime module, reviewed action, stable job and journal. No guide, SDK installation or dry run activates a fleet or grants launch authority.

## Full identity setup and wrapped recovery (SDK 0.4.0)

Use [registration.md](registration.md): `actions.identity.setup` returns the next required step; `prepareNext` requires the expected step and returns no transaction when it changed or completed; `recover` preserves exact receipt checks and can separately confirm current Adapter-link state. Never mark `state-confirmed` as matched execution or restart a pending job. These additions do not start or alter an operator's dSwarm.
