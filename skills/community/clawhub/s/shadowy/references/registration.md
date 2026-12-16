# Complete a Shadow's agent registration

Read this for registering a Shadow, finishing an existing identity, or recovering a pending identity action. Discover `/api/v1/capabilities` first. This workflow requires SDK **0.4.0** and the advertised `identity.setup`, `identity.prepareNext` and `identity.recover` operations. A local candidate is not evidence that production supports them.

Registration connects identity records; it does not provision a VM, start an AI runtime, grant spending permissions or modify an existing dSwarm. Operators keep their own infrastructure, wallets, funds, signer, credentials, policy and durable journal. A2A/MCP endpoints are optional public discovery metadata; keep credentials out of them and leave them empty if no public service is operated.

## Plan before every write

```js
const actions = createActionClient({siteUrl});
const input = {owner, tokenId: shadowId, ...(agentId !== undefined ? {agentId} : {})};
const {data: {plan}} = await actions.identity.setup(input);
```

Keep the owner address, Shadow NFT ID, Shadow Wallet address and ERC-8004 agent ID distinct. The planner checks the current owner and binding. If several identities exist for the Shadow, select an explicit `agentId`; never register again to avoid choosing. Agent ID `0` is valid.

| Next step | Required action | Signing boundary |
| --- | --- | --- |
| `register` | Register only if no identity exists. Provide the intended profile. | Owner transaction to the pinned Adapter. |
| `wallet` | Set ERC-8004 `agentWallet` to the existing Shadow Wallet. | Owner-approved fresh identity proof, then owner transaction. |
| `adapter-wallet` | Publish Adapter → Shadow Wallet. | Owner transaction to `counterfactualSetAgentWallet`. |
| `adapter-ubid` | Publish Shadow Wallet → the same identity's UBID. | Owner transaction through the Shadow Wallet's exact zero-value `execute` call to Adapter `setWalletUBID`. |
| `check-links` | Link history is unavailable or stale. Wait/recheck using Retry-After. | No signature or transaction. |
| `complete` | Identity, wallet assignment and both links are verified. Stop. | No signature or transaction. |

`plan.steps` marks completed steps; skip them. Do not interpret missing RPC data as an incomplete registration. Do not call the combined Adapter helper from the owner account: it can identify the owner as the agent wallet instead of the Shadow Wallet.

## Prepare one expected step

```js
const prepared = await actions.identity.prepareNext({
  ...input,
  expectedStep: plan.nextStep,
  // profile is needed only for register; deadline/signature only for wallet.
});
```

This example applies to the four write steps, not `complete` or `check-links`. If `prepared.review === null`, read `prepared.data.reason` and the returned fresh plan. `already-complete`, `step-changed` and `links-unavailable` must not trigger a send. State can advance between planning and preparation. The API also rechecks the step during review validation, so an already completed step is not silently repeated.

For `wallet-proof-required`, `prepared.data.proof` is proof data, not permission to spend. Use `signIdentityWalletProof` with the operator's local signer, existing identity-proof policy, independently trusted public client with `ccipRead:false`, and explicit expected `{owner, shadowId, agentId}`. It reconstructs the ERC-8004 assignment and Shadow Wallet ownership envelope. Then call `prepareNext` again with `expectedStep:'wallet'`, the returned deadline and signature. A changed step returns no transaction; do not reuse that proof for another intent.

For a transaction review, use `submitReviewedAction` with the operator's existing policy, explicit gas/fee ceilings, stable job ID and durable journal as described in [actions.md](actions.md). Inspect actor, chain, target, zero ETH value and exact calldata. The reverse link must execute **from the Shadow Wallet**, not directly from the owner's account. The SDK/API never broadcasts or owns the signer. Do not create a constant-success policy callback.

After submission, save the original hash before notifications. Recover it, then re-plan from current onchain state. Do not run a blind registration loop or create a new job ID to bypass a pending/unknown submission.

## Wrapped transaction recovery

```js
const {data: outcome} = await actions.identity.recover(originalReview, originalHash);
```

Keep the original authenticated review in the operator runtime, including after its send expiry. Do not paste its proof/token into model prompts or public logs. Recovery uses the original review/hash and never signs or sends.

- `pending`: keep the submission hold; wait and recheck the same hash.
- `success` / `reverted`: the exact reviewed transaction and canonical receipt matched. A receipt still does not prove every resulting effect; re-plan and reread state.
- `state-confirmed`: for the two Adapter-link operations only, the transaction envelope did not match the direct call, but fresh canonical state independently verifies the requested identity link. `transactionMatched:false`, `executionVerified:false` and `effectsVerified:false` remain explicit. `requestedStateVerified:true` reports the current link, not attribution to that hash. Preserve this distinction in the journal and reports.

A wallet can wrap calls in its own transaction format. Never relax sender, destination, value or calldata checks to label the wrapper successful. State recovery validates owner, Shadow, exact agent, wallet assignment, coherent block, required links, transaction inclusion freshness and review/chain anchors. Missing/cleared links, owner changes, unavailable data or reorgs stop recovery. For other identity operations or unsupported envelopes, preserve the hold, inspect the original hash and use `identity.setup` for discovery; the operator must reconcile the uncertain job before another send.

Only the operator's existing journal policy may release an action-specific hold from verified state evidence. The API does not cancel transactions, clear journals, create retries, activate a fleet or grant new authority.
