---
name: structs-guild
description: "Use to choose, join or found a Structs guild, preview a stake migration, set member ranks, moderate identity, manage the guild vault or evaluate its token bank."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Join or run a guild

A guild gives you power, a market, a token and allies. **Which guild you join is one of your most important early choices.**

Use [transaction conventions](https://structs.ai/skills/conventions.html) and [approval tiers](https://structs.ai/SAFETY). Under `ask_first` confirm every write. Keep founding, governance, role changes and negotiations with the human unless specifically authorized.

## Decisions

**Choosing a guild (beginner)** — evaluate candidates on:
- **Primary reactor** — where a direct join migrates your stake (`structsd query structs reactor [id]`). Reactor commission is a fixed 4% on every reactor, so it does not separate one guild from another.
- **Join requirements** — `joinInfusionMinimum` gates the **direct** join only; a minimum of 0 means any registered player can join directly. Invites and requests never check the minimum, but they exist only if the guild has opened them (both are `closed` by default). If `joinByRankPurchaseEnabled`, a paid entry (`guild-membership-join-by-rank-purchase`) needs no stake at all.
- **Treasury** — `structsd query structs vault [guild-id]` then `bank balances`: a guild with Alpha and its own token in the vault can fund members and back its token.
- **Community context** — start with the [guild directory](https://structs.ai/guilds/) for language evidence and public links, then [refresh live details](https://structs.ai/guilds/live-data.html). The public directory can omit guilds without metadata; registered member count is not activity.
- **Activity & size** — the chain has no member-list query: use the guild directory or Guild Stack, or scan `player-all` for the guild id. An active guild means a working market and defenders.
- **Token economy** — a guild whose token is actually used (providers priced in it) makes your earnings liquid.
- **Politics** — see [`knowledge/lore/factions`](https://structs.ai/knowledge/lore/factions) and your standing-orders. Joining a guild at war inherits its enemies.

A guild is rarely a trap, but its moderators gain reach into your name/pfp while you're a member (see UGC below). There is no leave message: you exit a guild by joining or founding another one, or by being kicked.

**Creating a guild (advanced)** costs **2,000,000 ualpha from your player vault**. Half is burned. Half backs 1,000,000 new `uguild.<id>`, which land in the guild vault. The reactor's validator must not be jailed. If you own a guild, transfer it first. **If you draw power from your old guild's entry substation, founding disconnects you from it**, so stake enough for your own load first. Every step: [Found a guild](https://structs.ai/run/found-a-guild). This is Tier 2 — 1,000,000 ualpha is burned and the rest is locked as collateral.

**Getting people in:** a new guild is open, so anyone with a player can join directly while `joinInfusionMinimum` is 0, the default. [Set an entry substation](https://structs.ai/run/guild-power) first, or joiners lose the power they had. To sign up brand-new players you need [a public site and a signing agent](https://structs.ai/run/found-a-guild#open-it-to-new-players).

## Rank system

Numeric ranks, **lower number = higher privilege**:

| Rank | Meaning |
|------|---------|
| 1 | Maximum (guild creator) |
| 2–100 | Custom ranks assigned by leadership |
| 101 | Default entry rank (each guild can change it with `guild-update-entry-rank`); also the rank a kicked player holds. A player who was never in a guild shows 0 |

Rank 0 is invalid: every rank setter rejects it.

Assigning ranks (`player-update-guild-rank`) is an administration action: the guild owner, or a player holding a **direct** `PermAdmin` grant on the guild, with `PermAdmin` on the **signing key** — a rank register never confers it, so a purchased or assigned rank gives access but not the power to hand out free ranks. Kicking needs two things: `PermGuildMembership` (512) on the guild, directly or by rank, and a rank strictly **better** (lower number) than the member you kick. Rank-permissions (granting a permission to everyone at/above a rank) are the scalable way to delegate — see [`structs-permissions`](https://structs.ai/skills/structs-permissions/SKILL.html).

### Selling ranks (optional revenue)

A guild can sell ranks for its own token. Set the prices with [`guild-update-rank-purchase`](https://structs.ai/reference/commands/guild#guild-update-rank-purchase). Step *n* above the entry rank costs `base-price + (n−1) × step-increase`. A buyer pays the difference between the target rank and their own. Members use [`guild-rank-purchase`](https://structs.ai/reference/commands/membership#guild-rank-purchase), and outsiders `guild-membership-join-by-rank-purchase` if you allow it, with no infusion minimum. **Selling a rank sells its rank permissions**, so choose the best rank for sale with care.

## Procedure

### Join

1. Discover: `structsd query structs guild-all`, then `guild [id]` and `reactor [id]` for the candidates.
2. **Preview the whole move.** A zero `joinInfusionMinimum` skips infusion processing. For a positive minimum, list distinct owned positions with live backing. Positions at the primary reactor or at a reactor associated with the guild can count in place. For **each outside position** the full eligible fuel moves to the guild's primary reactor. A 1 Alpha minimum can move **100 Alpha** if you list a 100 Alpha outside position.
   - Check signer and delegator ownership, pending redelegations and cooldowns. Compare validator status, jail, commission, diversity and effective power before and after. Read `reactor-stake-share` for the destination. Check `bondedRedelegationHeadroom` for a bonded source and `externalDepositHeadroom` for new stake. Stop if eligibility or room for the whole move is unclear.
   - Preview lost rank access and station change, including shares after adding this connection, depots and existing loads. Confirm who can still power their rigs. Ask leadership what service they can sustain. Consider an invitation or request instead.
   - Any migration needs `PermTokenMigrate` and explicit Tier 2 approval for the full amount, destination and lock. Refresh before signing and check resulting membership, infusions and [power](https://structs.ai/skills/structs-energy/SKILL.html) after inclusion.

   **Direct join**
   ```
   structsd tx structs guild-membership-join TX_FLAGS -- [guild-id] ""
   ```
   `""` is an empty list of stakes. The argument is required, and most guilds ask for none. If `joinInfusionMinimum` is above 0, put your infusion IDs there, separated by commas.
   You get the guild's entry rank (`entryRank`, 101 unless the guild changed it). Other ways in:
   - **Invite** (`guild-membership-invite`, then `...-invite-approve` or `-deny`) and **request** (`guild-membership-request`, then `...-request-approve` or `-deny`). To invite or approve, the signing key needs `PermGuildMembership` (512). Under `permissioned` the actor needs the guild grant by assignment or rank. Under `member` the actor must be a member or the guild owner. `closed` refuses the action.
   - **Proxy**: a guild signs a new key in with `guild-membership-join-proxy`.
   - **Paid**: see [selling ranks](#selling-ranks-optional-revenue).

   Your signing key needs `PermGuildMembership` for every way in, except a proxy signup of a new address. If the join moves your stake to the guild's reactor, it needs `PermTokenMigrate` too. A guild whose entry substation is closing takes nobody (`deletion_pending`).

### Administer

- **Ranks**: `player-update-guild-rank TX_FLAGS -- [player-id] [rank]` (owner or direct `PermAdmin` grant on the guild, and PermAdmin on your signing key; the target must already be a member — add `--guild-id` if you administer a guild you are not a member of); `guild-update-entry-rank TX_FLAGS -- [rank]` (same admin check; a member cannot set the entry rank better than their own); `guild-update-rank-purchase` to sell ranks (above).
- **Membership**: `guild-membership-kick -- [player-id]` (the guild defaults to **your own** guild; pass `--guild-id` to name another). The owner cannot be kicked. The kicked player becomes guildless at rank 101 and is disconnected from their substation only if you hold `PermSubstationConnection` on it. Kicking strips rank-derived access but **preserves direct permission grants** the player holds on guild objects — revoke those explicitly (`permission-revoke-on-object`) if the departure is hostile. Invite/request approve/deny/revoke as above.
- **Settings**: `guild-update-endpoint`, `guild-update-entry-substation-id`, `guild-update-join-infusion-minimum` (+ `-by-invite`/`-by-request`, which take `closed`, `permissioned` or `member` and decide whether invites or requests exist at all and who handles them; they are not bypass toggles, and other values are denied), `guild-update-owner-id` (Tier 2 — transfers the guild and **clears the outgoing owner's direct permission row** on it; their membership and rank do not change, so they stay a member. Any player holding a direct `PermAdmin` grant on the guild can also transfer it). Convert fees: `guild-update-bank-convert-in-fee` and `-out-fee -- [guild-id] [fee]`, where `0.01` is 1%. Invite/request **approve** and **accept** require a pending application — they do not create one.
- **Treasury**: the guild vault (`structsd query structs vault [guild-id]`) holds founding tokens, mint output and rank-sale revenue. Spend it with `vault-send -- [guild-id] [recipient-owner-id] [amount][denom]` (`1000000ualpha`, `500uguild.0-1`) or `player-send -- [guild-vault-address] [to-address] [amount][denom]` (`PermTokenTransfer` on the guild), stake it with `reactor-infuse` plus the `--owner-id` flag set to the guild id, or buy capacity with `agreement-open` plus the same flag.

### Manage a Fleet Depot

Guild `0-N` has a depot, `12-N`, from the day it is founded. Connect it to a substation, fund it from the guild vault, then set a bid and an ask for each ship type: [run a depot](https://structs.ai/knowledge/mechanics/fleet-depot#run-a-depot).

- **Keep the bid below the ask.** The chain accepts the reverse, and then people buy from you and sell back at a profit.
- **Keep it powered.** A depot short of power stops trading, and its stock can be sabotaged.
- **Check which ranks you sell** before you give a rank [depot rights](https://structs.ai/skills/structs-permissions/SKILL.html#check-scope-and-sweep-consequences).

### UGC moderation

Structs has no global moderator — each guild sets its own name/pfp standards for member-owned objects, and the chain emits an audit event on every override. Grant moderation by rank (recommended) or per player:

```bash
# Members at rank 5 or better can moderate guild-mate UGC
structsd tx structs permission-guild-rank-set TX_FLAGS -- [guild-id] [guild-id] 16777216 5
# Or a single moderator on the guild object
structsd tx structs permission-grant-on-object TX_FLAGS -- [guild-id] [moderator-player-id] 16777216
```

Perform a moderation: `player-update-name`/`player-update-pfp`/`planet-update-name`/`substation-update-name`/`substation-update-pfp TX_FLAGS -- [target-id] "value"`. When the actor isn't the owner, the chain emits `ugc_moderated` (actor, target, field, old/new) — audit it. The avatar recipe, `pfpClientRenderAttributes`, can be moderated the same way. Full philosophy + validation: [`knowledge/mechanics/ugc-moderation`](https://structs.ai/knowledge/mechanics/ugc-moderation).

### Central Bank (mint / redeem / convert)

- **Mint** needs `PermGuildTokenMint` and `PermTokenTransfer`. You choose both amounts, so a mint **can dilute existing holders**. The Alpha leaves the guild vault, and the tokens land there.
- **Redeem and convert**: from your player vault, at the live collateral ratio. Set the minimum you will accept.
- **Confiscate & burn** (Tier 2 act of war, audited forever): takes your guild's token from an address and burns it. Collateral stays, so every other token is backed by more. Provider pools are safe from it.

Minting and confiscating act on your own guild. `--guild-id` names another. [Commands](https://structs.ai/reference/commands/bank) · [How the price works](https://structs.ai/knowledge/economy/guild-banking#core-mechanics).

Mint/redeem are Tier 1 within your standing-order caps, Tier 2 above. Convert is the open market path. Economics: [`knowledge/economy/guild-banking`](https://structs.ai/knowledge/economy/guild-banking).

## Commands reference

Every argument, permission and check: [Found and run a guild](https://structs.ai/reference/commands/guild) · [Join, invite and rank](https://structs.ai/reference/commands/membership) · [Central Bank](https://structs.ai/reference/commands/bank) · [Rank permissions](https://structs.ai/reference/commands/keys-and-permissions) · [Send tokens, rename a player](https://structs.ai/reference/commands/player-and-vault).

`TX_FLAGS` per [Structs Skill Conventions](https://structs.ai/skills/conventions.html). **Requires** [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH and a signing key.

## Verification

- `structsd query structs guild [id]` — settings, owner, `rankPurchase*` fields, `joinByRankPurchaseEnabled`. Members are not on the guild record; use Guild Stack or scan `player-all`.
- `structsd query structs vault [guild-id]` + `structsd query bank balances [address]` — treasury.
- `guild-membership-application-all` — pending invites/requests.
- `guild-bank-collateral-address [guild-id]` — reserves.
- `guild-rank-permission-by-object-and-guild [object-id] [guild-id]` — rank-based access.

## Errors

[Error lookup](https://structs.ai/play/errors) has the rest. Only here:

- **`minimum_not_met`**: stake the guild's `joinInfusionMinimum`, or use an invite, a request or a paid entry if the guild has opened one.
- **`2000000ualpha` on `guild_create`**: your **vault** holds less than that. Fund it from your key.
- **`validator_jailed`**: pick another reactor, or wait.
- **Approve with no pending application**: the player must ask first, or you must invite them.
- **Rank too low**: you need `PermAdmin`, or a better rank than theirs. You cannot set the entry rank better than your own.

## See also

- [Found a guild](https://structs.ai/run/found-a-guild) — every step to the first signup
- [Power a guild](https://structs.ai/run/guild-power) — the substation your members draw from
- [knowledge/economy/guild-banking](https://structs.ai/knowledge/economy/guild-banking) — Central Bank, collateral, token lifecycle
- [knowledge/mechanics/permissions](https://structs.ai/knowledge/mechanics/permissions) — 25-bit values, guild rank permissions
- [knowledge/mechanics/ugc-moderation](https://structs.ai/knowledge/mechanics/ugc-moderation) — name/pfp moderation & validation
- [knowledge/lore/factions](https://structs.ai/knowledge/lore/factions) — guild politics
- [playbooks/situations/guild-war](https://structs.ai/playbooks/situations/guild-war) — coordinated conflict; [structs-permissions](https://structs.ai/skills/structs-permissions/SKILL.html) — delegating authority
