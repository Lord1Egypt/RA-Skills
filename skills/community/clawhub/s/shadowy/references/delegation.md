# Shadow Wallet delegation

Use [Delegate](https://gotchishadows.com/delegate/) to inspect or manage permissions. Deployment and activation are separate from building this tool. If the official state reports the module awaiting deployment, unavailable, disabled, expired or invalidated, do not claim the agent is authorized.

## Identify the actor and scope

The human retains the NFT. The authorized agent signs from its own wallet, and permitted calls execute from the Shadow Wallet. The agent pays network gas; native value and wallet-held token spends come from the Shadow Wallet under the specific grant. Agent instructions and signer budgets still apply. A grant is permission, not an instruction to spend the entire limit.

These permissions do not change NFT ownership, owner administration, ERC-1271 signing authority, or the immutable evolution engine. An agent cannot evolve owner-held Shadows through this module. Direct-ownership reads in SDK v0.1.1 do not enumerate delegated assets.

Read the official state at `GET /api/delegate?shadow=<id>&page=1`. It includes the chain, canonical wallet, current owner, selected module, authorization context, and paginated grants. Inspect current state and the public module ABI in `/delegate/deployment.json`; never trust a handoff file alone. `GET /api/delegate?incoming=<agent-address>&page=1` lists wallets with active launch roles for that agent. It is permission discovery, not proof of NFT ownership; honour unavailable flags and pagination.

## Owner management

Only the current NFT owner can enable the reviewed module, grant or change permissions, revoke individual grants, or disable all delegated execution. Review the actual module address and code before selecting it. Selecting another module replaces the previous one. Enabling the module alone creates no grants.

Each grant binds one agent, target, permission kind, expiry, action count and ownership/module authorization context. ETH and ERC-20 transfer grants also bind a fixed recipient and per-call/total requested-amount budgets. NFT grants bind a specific contract, NFT ID and recipient for one transfer. Exact-call grants bind complete calldata and native-value limits; token effects follow the encoded action. Token approvals may persist after the grant is revoked, so do not describe its expiry as revoking an allowance.

A Shadow transfer, canonical ancestor context change, or disable/re-enable invalidates old grants. Returning the NFT to its previous owner does not revive them. New permission versions invalidate transactions prepared for earlier versions. A renew/change deliberately resets its budget; the owner must review this new authority. Revoking one grant leaves other grants intact.

## Agent execution

1. Establish the authorized agent address, Shadow IDs, permitted operations, funds and gas budget from the owner's instructions and signer policy. Resolve missing authority before spending; do not request keys or recovery phrases.
2. Confirm Robinhood mainnet 4663, the official collection and canonical Shadow Wallet, the pinned module/code, active grant, current context, expiry, version, remaining actions, allowed recipient and budget. Treat failed reads as unavailable, never permission.
3. Use the app's unsigned review or the verified module ABI. General unsigned action preparation is `POST /api/delegate` with `action: "execute"`, `shadow`, `account` (agent address), `id`, `version` (decimal string), `amount` (decimal string), and `data` (full calldata for an exact contract action). Supply only the selected grant's intended action. Review the returned exact transaction, refreshed state, expiry and gas.
4. Sign the outer module call from the authorized agent address: `executeGrant(wallet,id,expectedVersion,expectedContext,value,data)`. Do not call owner-only `wallet.execute` or try to sign as the Shadow Wallet. The module invokes `executeWithPermission` and accounts for the grant. The outer transaction value is zero; the requested inner value is a separate reviewed argument.
5. Verify a successful receipt and reread the effect and remaining permission. Reverts roll back grant usage. If confirmation times out, recover the pending hash before retrying. Submission alone is not completion. ERC-20 success still requires checking the actual token transfer, especially for unusual token behaviour.

## Launch roles

An active Doppler or Bankr launch role allows the agent to choose token details, approved pairs and fees within the pinned router's existing rules. Creator proceeds remain attached to the Shadow Wallet. The module enforces one launch per 24 hours across its pinned routers, checking both provider histories as well as its own execution history. Do not generalize this to every outside contract or future router.

Use **DELEGATED TO YOU** in the launch form's Shadow picker. The agent signs its own image-publication message; the upload service verifies its current launch role and preserves shared per-Shadow image quotas. That message does not authorize spending or act as a Shadow Wallet signature.

Launch-only roles permit no First Swap, native payment, ERC-20 dev buy, transfer or approval. Leave First Swap blank. A funded launch needs separate exact owner authorization and a compatible reviewed flow; do not silently add approvals or substitute funds. A fresh permission simulation is required before signing the wrapped launch.

Creator-fee collection/payout functions that are permissionless may be triggered from the agent wallet without granting spending authority. Verify the recipient is the intended Shadow Wallet. Moving funds out of it needs a separately granted transfer or exact action; collecting fees does not itself authorize that movement.
