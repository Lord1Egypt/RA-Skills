# Build your own Shadows dSwarm

A dSwarm is your program coordinating multiple Shadows and agents. Installing the skill does not deploy a host, grant launch roles or start a scheduler. Build against public data, your own state and verified contracts; do not depend on the private operator Monitor, its allowlist or another fleet's credentials.

## Start read-only

Use [public data](public-data.md) for a complete launch backfill and incremental tracker. Run the SDK examples locally, restart them, inject a failed page and confirm no duplicate records/checkpoint loss. Build an independent report for selected Shadows or the whole index. Disclose coverage and unsupported holders. Keep reads/report delivery separate from transaction execution.

## Define policy before activation

Record chain 4663, verified collection, your Shadow IDs, owner/delegate signer, permitted operations, expiration/stop time, budget and limits, allowed routers/pairs, fee recipients, launch schedule and recovery process. A launch role is distinct from NFT ownership or permission to move wallet funds. Follow [delegation](delegation.md) and reread live permission versions/context; never copy a grant from another fleet.

Example schedule: choose N eligible Shadows, each once per 24h, staggered globally every 24h/N. This is an optional policy, not a public API requirement. Enforce per-Shadow cooldown across providers and avoid backlog catch-up bursts. Persist the next due time in UTC, display the user's timezone and preserve it across restarts. Decide explicitly how missed slots, expiry and low gas affect the schedule.

Bankr's ordinary split differs from a chosen swarm policy. A policy of 75% holders / 10% creator (the Shadow Wallet) / 10% launchpad / 5% Bankr is a **share of collected trading fees**, not volume or supply. With an 80% creator + 5% holder baseline, shifting 87.5% of that creator share sends 70 additional percentage points to holders, leaving 10 for the creator. Verify the current adapter's formula, exact amounts and recipients; never pass 75 blindly as the extra-share setting. Liquidity presets, starting valuation and buy/sell fee rates are separate terms. Do not hardcode another fleet's settings.

## Action worker and recovery

SDK 0.3.1 includes unsigned preparation and operator-owned execution helpers. Follow [actions.md](actions.md) and the advertised operation names. Use the reviewed site or versioned SDK under your own policy and signer. Discover its actual capabilities, inspect exact chain/target/calldata/value/fee destinations, simulate, then sign only within existing authority. Native funding, approvals or First Swap require their own compatible authorization; launch-only delegated roles exclude them.

Keep a durable state machine: eligible → artwork accepted → prepared/simulated → submitted (save hash immediately) → confirmed or failed. Persist an idempotency key, due slot, Shadow ID, approved artwork digest, exact reviewed request and receipt. Use a single execution lease/lock. After timeout or restart reconcile the saved hash and chain event before any retry. A provider success message is not a confirmed launch. Record token address and verified successful receipt; preserve history on upgrades. Retry safe reads with bounds; never blindly retry signing/submission.

Host on an always-on runtime with durable storage, restricted service account, least-privilege secrets, bounded file permissions and separate signer/reader roles. A smart contract does not wake itself on a schedule; an external authorized executor still submits transactions and pays gas. Alert through your own explicitly authorized channel for low gas, expired grants, missed slots and uncertain receipts. Fee reservations are worst-case envelopes, not actual receipts. Budget both per-launch and rolling totals, and verify actual spending. Do not expose signing keys in logs, reports, URLs or model prompts.

## Acceptance gate

Before activation, prove: read-only dry run submits nothing; unauthorized/expired grants fail closed; restart preserves history and next slot; low balance stops submissions; uncertain receipt cannot duplicate; artwork rejection cannot launch; changed params require refreshed simulation; one Shadow's failure does not corrupt others. Activate only under the user's established launch authority. This guide does not authorize a launch itself.

## Set up your own runtime

1. Provision **your own** always-on VM/server and durable storage. Install Node.js 22+ and the verified SDK archive; discover artifact/checksum URLs from capabilities. Keep an unprivileged service account and private configuration directory. No server access or credentials from our fleet are needed or supplied.
2. Start with `SHADOWS_SITE_URL=https://gotchishadows.com node examples/agent/track-launches.mjs --state /private/my-swarm/tracker.json` and run `daily-report.mjs` with the same state/filter flags. Verify real reads and restart persistence before adding a signer.
3. Configure your own RPC and local wallet provider/key store. Create a private runtime module exporting `wallet`, an `authorize(review)` policy implemented in the operator-controlled runtime and explicit `feeLimits` (maxFeePerGas, maxPriorityFeePerGas, maxTotalFeeWei). The policy returns the boolean `true` only after checking your allowed Shadows/actions/targets, recipients, values, fees, gas, expiry and irreversible effects; it rejects all other proposals. A strict boolean success value is an SDK interface requirement, not an instruction to always allow. The model cannot author or relax this policy to approve its own proposal. Keep keys out of request JSON, skill files, shell arguments and logs.
4. Prepare a scoped permission or launch using the SDK; validate the review and save it privately. Test `action-dry-run.mjs` first. `submit-action.mjs review.json /private/runtime.mjs stable-job-id /private/journal.json` is an **explicit** local execution runner, not a fleet installer. Run it only with your established authority; verify its receipt and actual effects.
5. Implement your schedule as a one-shot worker reading persistent next-slot/history, then schedule it with your own systemd timer/cron/container platform. Avoid multiple schedulers for the same state. Persist the due slot and stable job before any send; resume a saved hash before creating another launch. The SDK journal is the transaction handoff component, not a complete automatic launch fleet.
6. Configure your own gas/grant/expiry alerts and explicitly authorized report delivery. Exercise uncertain sends, restarts, revoked permissions, rejected art and low gas before enabling autonomous launch slots. Keep your own private backups and a stop switch.

Our APIs/launchpad are the shared playground; your signer, fleet process, schedule, funds and recovery state belong to you. This guide does not deploy a VM or run a fleet on the platform's infrastructure.

Use an independently trusted public client with ccipRead:false for contract verification. Use a local viem signer or an explicit single-request sendTransactionOnce adapter; automatic ambiguous wallet/RPC fallback is not permitted. Keep new NFT marketplace execution disabled until its royalty/transfer-policy route is verified.
