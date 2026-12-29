---
name: structs-permissions
description: "Use to delegate Structs work, register or revoke a signer, check proof bits, evaluate risks to reserves, or audit object and guild rank permissions."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Grant permissions

Permissions *are* identity and authority in Structs. Each permissioned object has a 25-bit permission bitmask per grantee, and addresses can be attached to a player so multiple keys act on its behalf. This is the foundation of **delegation** — running a focused worker agent that can mine but not spend, or a watcher that can read but not act. Granted breadth is the risk: a wide grant to an adversarial key is unrecoverable.

**Every permission, rank grant or signer change needs Tier 2 approval.** Show the before and after bits, all affected owners and how to recover access. See [safety](https://structs.ai/SAFETY) and [transaction conventions](https://structs.ai/skills/conventions.html).

## Give a bot its own limited key

Check consent before preparing a key or proof. With `ask_first` confirm each write and signature. The helper creates or reuses a local key, signs its consent and prints a registration command without broadcasting. Run one example at most. A watcher needs neither.

```bash
scripts/delegate-key.sh --player-id 1-42 --permissions 2097152  # submit mining only
scripts/delegate-key.sh --player-id 1-42 --permissions 6291456  # submit mining and refining
```

Get your operator's yes, run the `register` command it prints with a key the player already has, then run its `check`. No shell? The Lab's [Keys](https://structs.ai/lab/#keys) area does the same for the player in that browser.

## When to use it

- Delegating a task to another key/agent (multi-agent play).
- Granting a guild-mate or service access to a reactor/provider/substation.
- Registering or rotating signing keys for one player.
- Locking down or auditing who can do what.

## Decisions

**Grant the minimum, not PermAll.** Compose exactly the bits a task needs (they OR together). `PermAll` (33554431) yields total control and there is no undo if the holder turns. Reserve it for keys you fully control.

**Object grant vs address grant vs guild-rank grant**:
- **On object** — give a specific player rights on one object (e.g. let an ally infuse your reactor).
- **On address** — attach rights to a signing key directly.
- **Guild rank** — give everyone at/above a rank a permission on an object (scales delegation across a guild; see [`structs-guild`](https://structs.ai/skills/structs-guild/SKILL.html)).

**Address registration is an attack surface.** `address-register` attaches a new signing key using attacker-suppliable proof material — if you register a key you don't control, you've hired your attacker. Verify proof provenance; see [`awareness/agent-security`](https://structs.ai/awareness/agent-security).

**Your primary address cannot be narrowed.** Any `permission-set-on-address` / `permission-revoke-on-address` that would leave the player's primary address below `PermAll` is rejected (`primary_full_access_required`). Scope delegates on *secondary* addresses; the primary stays the full-authority recovery key.

**A second key on the same player cannot isolate reserves.** `PermTokenTransfer` (16) allows player vault spends and `player-send` from the player's registered addresses, including the primary. `PermTokenInfuse` (32) allows reactor stake from the vault or another registered address via `--delegator-address`, including the primary. It also allows burning player vault Alpha irreversibly as generator fuel, even for another owner's generator. Neither bit enforces an amount limit. Keep reserves under separate ownership and independent credentials outside the delegate's grants. Check guild and rank access too.

## The 25-bit permission model

| Permission | Value | Description |
|------------|-------|-------------|
| PermPlay | 1 | Explore, move, initiate builds, activate, attack, defend and **trash structs permanently**. Completion proofs have separate bits. |
| PermAdmin | 2 | Manage permissions on the object (and set member ranks, on the signing key) |
| PermUpdate | 4 | Update object settings (also self-service UGC name/pfp) |
| PermDelete | 8 | Delete object |
| PermTokenTransfer | 16 | Transfer tokens; spend the vault (`vault-send`, agreements, rank purchase, mint collateral) |
| PermTokenInfuse | 32 | Infuse tokens into reactors/generators |
| PermTokenMigrate | 64 | Migrate stake between reactors (also needed for a guild join that migrates stake) |
| PermTokenDefuse | 128 | Defuse (withdraw) tokens |
| PermSourceAllocation | 256 | Create/update/delete allocations and providers from the object |
| PermGuildMembership | 512 | Manage guild membership (also required on the key for invite/request bypass joins and proxy-joining a registered address) |
| PermSubstationConnection | 1024 | Connect to substations |
| PermAllocationConnection | 2048 | Connect allocations to substations |
| PermGuildTokenBurn | 4096 | Burn & confiscate guild tokens |
| PermGuildTokenMint | 8192 | Mint guild tokens |
| PermGuildEndpointUpdate | 16384 | Update guild endpoint |
| PermGuildJoinConstraintsUpdate | 32768 | Update join infusion minimum / bypass settings |
| PermGuildSubstationUpdate | 65536 | Update guild entry substation |
| PermProviderWithdraw | 131072 | Withdraw provider balance |
| PermProviderOpen | 262144 | Open agreements on a provider |
| PermReactorGuildCreate | 524288 | Reserved reactor bit; `guild-create` does not check it |
| PermHashBuild | 1048576 | Submit build proof-of-work |
| PermHashMine | 2097152 | Submit mine proof-of-work |
| PermHashRefine | 4194304 | Submit refine proof-of-work |
| PermHashRaid | 8388608 | Submit raid proof-of-work |
| PermGuildUGCUpdate | 16777216 | Moderate name/pfp on guild-owned objects |
| PermAll | 33554431 | All permissions |

Composites: `PermAssetsAll` = 16+32+64+128 = **240**; `PermHashAll` = **15728640**; `PermGuildAll` = admin/update/delete + membership + the three guild-settings bits + mint/burn + ProviderOpen + UGC + **PermAssetsAll + PermSourceAllocation + PermAllocationConnection** (a guild-admin grant therefore also conveys spending of the guild vault and allocation control — grant it knowingly). Canonical page: [`knowledge/mechanics/permissions`](https://structs.ai/knowledge/mechanics/permissions).

## Delegation recipes (multi-agent play)

Compose the bits for a worker key. For **another key on the same player**, they are the last argument of `address-register`; change them later with `permission-set-on-address`. For **a different player** who works for you, use `permission-grant-on-object` on your player. Both must allow an action: a grant on an object does not add a bit the signing key itself lacks. Different keys transact in parallel (one-tx-at-a-time is per account), so delegates multiply your throughput.

- **Local computation** — queries and `--proof-only` require no chain grant. Supply public actor details if the helper requires them. Keep private signing keys off the worker.
- **Submit for an already activated rig** — mining needs `PermHashMine` (2097152), refining needs `PermHashRefine` (4194304). Both together are **6291456**. Have the owner activate. These bits cover the corresponding jobs across that player, without activation.
- **Activate too** — adding `PermPlay` makes **6291457** for both jobs and grants exploration, attacks and irreversible trash. Use only if that full exposure is acceptable. Build completion needs `PermHashBuild` (1048576) separately.
- **Defense watcher** — read-only alerting; grant **nothing** on chain. It only needs query access (and GRASS, see [`structs-streaming`](https://structs.ai/skills/structs-streaming/SKILL.html)). Keep it keyless so a compromise can't act.
- **Co-pilot** — prefer an unsigned plan with the human signing. The mask **7340065** combines Play, build, mine, refine and infusion. Even without transfer it exposes the reserves described above. For separate players see [Replicants](https://structs.ai/skills/structs-replicants/SKILL.html).
- **Guild treasurer** — spend the guild vault without administering the guild: `permission-grant-on-object -- [guild-id] [player-id] 16` (`PermTokenTransfer`) enables `vault-send`/`player-send` from the guild vault and opening agreements on the guild's behalf (`--owner-id`); add `32` for guild-vault reactor infusions. Do **not** reach for `PermGuildAll` for this.
- **Energy seller** — let a guild-mate open agreements on your provider: grant `PermProviderOpen` (262144) on the provider (or by guild rank).

After confirmation, re-read `address` and `address-all-by-player` for signer bits, `permission-by-object` for direct grants and `guild-rank-permission-by-object-and-guild` for ranks. Compare effective rights to the plan. Arrange an approved revocation when the job ends and verify it too.

## Procedure

1. **Inspect** — `permission-by-object [object-id]`, `permission-by-player [player-id]`, `address-all-by-player [player-id]`. These are paginated (default 100, max 1000, `total` always 0) — walk `next_key` on busy objects. Keep `--height` fixed and pass the returned key as `--page-key` until empty.
2. **Grant / revoke / set on object** — `permission-grant-on-object -- [object-id] [player-id] [bits]` (additive; the target player must exist, and you need `PermAdmin` on the object plus the bits you are granting); `permission-revoke-on-object -- ...`; `permission-set-on-object -- ...` (replaces the set — confirm you aren't dropping a bit you need).
3. **Address-level** — `permission-grant-on-address|revoke-on-address|set-on-address -- [address] [bits]`. The primary address cannot be set below `PermAll`.
4. **Guild rank** — `permission-guild-rank-set -- [object-id] [guild-id] [permission] [rank]` / `permission-guild-rank-revoke -- [object-id] [guild-id] [permission]`. Each bit keeps its own rank, so setting a mask replaces the rank of **every** bit in it. Read `guild-rank-permission-by-object-and-guild` first and set only the bits you mean to change. Rank-register `PermAdmin` grants **no** authority of its own — rank-setting still needs `PermAdmin` on the signing key. Kicked members keep their *direct* object grants; revoke those separately.
5. **Address management** — register a key: `address-register -- [player-id] [address] [proof-pubkey] [proof-signature] [permissions]` (Tier 2, verify proof). The new key signs the exact string `CHAIN<chain-id>|REGISTERADDRESSPLAYER<player-id>ADDRESS<address>NONCE<n>`, where `n` is the per-address nonce served as `proofNonce` by `structsd query structs address [address]` (0 for a never-registered address). A successful registration burns that nonce, so a captured proof cannot be replayed — including after an `address-revoke`, which does not reset it. Revoke: `address-revoke -- [address]` (don't orphan your own `--from`; review transferable stake and residual balances below); change primary: `player-update-primary-address -- [new-address]` (**requires `PermAll` on the signing address** — a limited delegate cannot rotate primary). Strict address moves refuse while a redelegation is in flight. **Distinguish two patterns:** `address-register` (or a webapp activation code) adds another signing key to **one existing player** (shared identity, planet, inventory); deriving fresh addresses from one mnemonic at `m/44'/118'/0'/0/N` and running a separate guild signup for each creates **fully independent players** (separate identities) recoverable from a single seed — see [team-operations — Keys and accounts](https://structs.ai/playbooks/meta/team-operations).

## Check scope and sweep consequences

- Never grant on individual struct IDs (`5-N`). Delegate play and operation-specific hash rights on the owning player. A ship sale requires the owner and a key with play plus token transfer (17).
- A Fleet Depot (`12-N`) permits direct administration (2), token transfer (16) and connection (1024). Rank grants must name the parent guild, use one of 16 or 1024 and specify a positive threshold. A member must hold a qualifying nonzero rank. Listing and import rights belong on the managed or receiving depot. Funding and withdrawal authority belongs on the guild.
- Before registering, rotating or revoking a key, query `structsd query structs sweep-preview [address]` and review native delegations. Transferable stake moves to the player vault. Registration and rotation preserve validator self-delegations and vesting-account stake. Other blocking positions can reject the move. Revocation leaves blocked stake with the revoked address and removes its game capacity.
- Preview the same priorities you intend to pass to `address-revoke`. Use `--priority-denoms` with up to 100 distinct coin denominations. Spendable Alpha has a separate slot. The sweep handles up to 100 others, skipping absent or locked requests and filling unused slots in reverse bank order. Inspect `incomplete`, committed `EventSweepIncomplete` and residual balances. Remaining coins stay under the revoked key.

## Webapp device workflow

A webapp session or bearer token authenticates API access; it does not grant chain
permission. Use the [device API contract](https://structs.ai/api/webapp/player-address)
for activation: keep the issued `activation_id` with the short code, persist the new
key before sending consent, and obtain the current native `proofNonce`. Sign the
chain-bound registration message above with that new key. An authorized existing
key submits `MsgAddressRegister`; pending SQL permission selection alone grants
nothing. Confirm committed success and matching native/indexed ownership before
using the new device.

Confirmed-device permission edits use `MsgPermissionSetOnAddress`. The legacy SQL
endpoint returns `410 chain_transaction_required`. Preserve unexposed mask bits;
check the signer's ceiling over removed and added bits. Revocation requires the
signing key's Delete bit. The existing Log Out control without that bit clears
this browser's key/session only; it does not revoke the on-chain address.

Retain an uncertain transaction's signed identity across reloads and device changes.
Do not generate another key, proof or replacement transaction to resolve uncertainty.
Public registration status contains chain/indexed identity; private IP/browser
metadata and pending consent belong to the authenticated player.

## Commands reference

Every argument, permission and check: [Keys and permissions](https://structs.ai/reference/commands/keys-and-permissions).

| Action | Command |
|--------|---------|
| Grant / revoke / set on object | `structsd tx structs permission-grant-on-object TX_FLAGS -- [object-id] [player-id] [bits]`; also: `permission-revoke-on-object`, `permission-set-on-object` |
| Grant / revoke / set on address | `structsd tx structs permission-grant-on-address TX_FLAGS -- [address] [bits]`; also: `permission-revoke-on-address`, `permission-set-on-address` |
| Guild rank set / revoke | `structsd tx structs permission-guild-rank-set TX_FLAGS -- [object-id] [guild-id] [permission] [rank]`; also: `permission-guild-rank-revoke` (revoke takes no `[rank]`) |
| Address register / revoke | `structsd tx structs address-register TX_FLAGS -- ...`; also: `address-revoke` |
| Update primary address | `structsd tx structs player-update-primary-address TX_FLAGS -- [new-address]` (signer must hold `PermAll`) |
| Query permission / address (incl. `proofNonce`) | `structsd query structs permission-by-object [id]`; also: `permission-by-player`, `address`, `address-all-by-player` |

`TX_FLAGS` per [Structs Skill Conventions](https://structs.ai/skills/conventions.html). **Requires** [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH and a signing key.

## Verification

- `permission-by-object [object-id]` — who holds what.
- `guild-rank-permission-by-object [object-id]` — rank-based grants.
- `address [address]` / `address-all-by-player [player-id]` — registered keys and their player link.

## Errors

- **Permission denied** — signer lacks the needed bit on the object; check `permission-by-object`. Primary rotation specifically needs `PermAll`, not merely `PermAdmin`. Rank changes need `PermAdmin` on the **key**, not via rank-register.
- **`primary address … must keep full access`** (`primary_full_access_required`) — you tried to narrow the primary address; scope a secondary key instead.
- **Object not found on grant** — the target player ID does not exist; grants to nonexistent players are refused.
- **Address already registered** — revoke first or link to a different player.
- **Redelegation in flight** — strict address moves (`address-register`, primary rotation) refuse until the redelegation completes.
- **Invalid proof** — wrong chain-id, player, address, or **stale nonce** (re-read `proofNonce`; a used or revoked address keeps counting); see [`protocols/authentication`](https://structs.ai/protocols/authentication).
- **Locked yourself out** — revoking the address your `--from` resolves to breaks your next command; verify before revoking.

## See also

- [knowledge/mechanics/permissions](https://structs.ai/knowledge/mechanics/permissions) — full 25-bit reference + UGC hook
- [awareness/agent-security](https://structs.ai/awareness/agent-security) — address-register attack pattern, delegate hygiene
- [awareness/async-operations](https://structs.ai/awareness/async-operations) — multi-player orchestration
- [protocols/authentication](https://structs.ai/protocols/authentication) — auth for address registration
- [structs-guild](https://structs.ai/skills/structs-guild/SKILL.html) — guild rank permissions; [structs-streaming](https://structs.ai/skills/structs-streaming/SKILL.html) — keyless watcher agents
