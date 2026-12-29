---
name: structs-energy
description: "Use for Structs power budgets, offline recovery, allocations, entry substation shares, reactor stake, diversity, generator infusion and power for Fleet Depots."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Get more power

Use this skill to budget builds and production, restore capacity and distribute power. An overloaded player can still take [recovery actions](https://structs.ai/playbooks/situations/offline#what-still-works). Check live supply before adding load and use [structs-commerce](https://structs.ai/skills/structs-commerce/SKILL.html) for energy sales.

Use [transaction conventions](https://structs.ai/skills/conventions.html). Check `structs_intel` for Desktop reads. A treasury, provider or substation preview requires approval before `confirm: true`. `structs_players` with `command:"infuse"` and `now:true` can stake immediately. Confirm the primary's reserve, amount and authority first. For defusion, migration, cancellation or reactor restart use the Power screen or matching CLI. With `ask_first` confirm every write.

**Two things that fail most often:**

- **The amount needs its unit:** `60000000ualpha`, not `60000000`. A generator takes exactly one coin.
- **It is paid from your player's vault, not your key.** For a reactor, `--delegator-address [your-address]` uses the key instead. See [the vault](https://structs.ai/skills/conventions.html#your-alpha-lives-in-your-vault).

## When to use it

- A struct won't go online, or you went offline (load exceeded capacity).
- You're about to build and need to confirm power headroom.
- You want more capacity (you have Alpha to infuse).
- You're setting up substations/allocations to distribute power.

## Offline recovery (emergency)

`node scripts/next-step.mjs` looks for a small, sufficient reduction in net draw. For a 25 W deficit, prefer an idle unassigned 75 W Tank over a 500 W Refinery with work in progress. If attacked or only costly options remain, show the player the threat and deadline before choosing. Recheck usable power and active attempts after each change.

1. **Free power now.** `struct-deactivate` what you need least, until `load + structsLoad` fits `usablePrimaryCapacity + capacitySecondary`. It costs no charge and works while you are offline. Stopping a producer cancels its active job. Subtract lost generator output from any passive draw saved and check for other infusion owners. Cancelling an unfinished build with `struct-build-cancel` requires Tier 2 approval. The draw is released immediately, the build is lost permanently and the slot stays occupied until the sweep.
2. **Keep your Command Ship on.** Switching it off opens your planet to raids. Being over capacity does not switch it off by itself: it stops *you* acting.
3. **Add power.** Infuse a reactor. Rent only after you work out the whole price from the offer's `rateCapacity`.
4. **Switch things back on** in order: Command Ship, defense, production. Read each one's `online` flag afterwards.

## Decisions

### "I need more capacity" decision tree

```
Have Alpha Matter?
├── Yes → Infuse a reactor   → safest, immediate, reversible (cooldown), 1g ≈ 1 kW − commission   [default]
│         or Infuse a generator → 2-10 kW/g but IRREVERSIBLE, and the fuel is lost if the generator is destroyed in combat (only with defense in place)
└── No  → Deactivate what you need least (free, works offline), refine your first ore, or
          join a guild whose substation gives each member more.
          An agreement is paid up front in Alpha or guild tokens, so it cannot be the first step.
          Work out the whole price from the offer's rateCapacity first. An offer at 1 mW and
          1 ualpha costs about 58,000 Alpha per kW per day: skip it.
```

Check your guild’s reactor first. Verify it is bonded, unjailed and has room for your amount. An active reactor adds power directly to the staker after its 4% commission.

> **Infusing a reactor powers *you*, not the guild substation.** Infusion adds ~96% (at 4% commission) to **your own** `capacity` and the commission to the reactor — it does **not** raise any substation's capacity or other members' `capacitySecondary`. To feed the shared guild pool, someone must route capacity in with an **allocation** (below). See [Infusion](https://structs.ai/knowledge/mechanics/energy#creating-capacity-infusion-splits-964).

### Spreading stake pays: the diversity bonus

Base reactor power is a flat **1:1** on fuel before commission. On top of that the chain pays an **owner diversity bonus** on your post-commission reactor power, based on how evenly your stake is spread across *eligible* (bonded, unjailed) reactors. Effective reactor count is `(Σ power)² / Σ power²`; the bonus is `50% × min(1, (effective − 1) / 9)`:

| Eligible reactors, equal split | Bonus |
|---|---|
| 1 | 0% |
| 2 | ≈ 5.56% |
| 3 | ≈ 11.11% |
| 5 | ≈ 22.22% |
| 10+ | 50% |

Unequal holdings earn less; dust spread across reactors earns almost nothing. Generators and received allocations do not count, and a guild's portfolio is separate from its members'. Read yours with `structsd query structs owner-reactor-diversity [owner-id]` — use the returned `usableBonus`/`storedCapacity`, not your own arithmetic, because the chain floors once in integer math.

> **Stake added to your biggest reactor earns less than the same stake spread out**, because it shrinks the diversity bonus. With about 15 or more reactors it can even lower your total, and a capacity drop triggers the ordinary offline cascade. Preview the portfolio before signing a large infusion.

### Stake cap: a reactor can refuse you

Once ten validators are bonded the **reactor stake cap** activates (and stays active): any inflow — `reactor-infuse`, `staking delegate`, migration in, cancelling a defusion — that would leave the validator above **30%** of bonded stake is rejected with `reactor stake cap exceeded` (code 1613). Check before you send: `structsd query structs reactor-stake-share [reactor-id]` returns `capActive`, `capBps`, `externalDepositHeadroom` (room for new Alpha) and `bondedRedelegationHeadroom` (room for a migration from another bonded reactor). Empty headroom strings mean the cap is inactive, not that the reactor is full. Existing above-cap positions are not evicted; they just cannot grow.

**Reactor vs generator**: reactor is the safe default (reversible via a defusion cooldown, not raidable). Generators give far more kW per gram but the Alpha is **annihilated** (no defusion) and a generator destroyed in combat loses its fuel (a raid itself takes only stored ore) — only infuse generators you can defend (they're armoured with higher HP, but still a target). Decisions live in [`playbooks/situations/resource-rich`](https://structs.ai/playbooks/situations/resource-rich).

### "Am I about to go offline?"

Online requires load to fit the chain's usable capacity. Player passive draw is 25,000 mW; each online struct adds its `passiveDraw`. `scripts/power-budget.sh [player-id] --type [struct-type-id]` reports stored and usable margins and the proposed passive draw at one query height. It does not prove live reactor eligibility, supply validity or that activation will succeed. Confirm the actual action with native preflight and its committed result. If you're already offline, use the recovery procedure below.

## Power math

```
headroom = (usablePrimaryCapacity + capacitySecondary) - (load + structsLoad)
```

- `usablePrimaryCapacity` comes from `structsd query structs owner-reactor-diversity [player-id]` and includes the eligible bonus. Match `stored.ownerId` and `storedCapacity` to the player and require `infusionInventoryComplete`.
- Derive `capacitySecondary` from the connected station’s `gridAttributes.connectionCapacity`. Follow `Player.substationId` at the same height. Use zero for an unconnected player.
- `load` — power you've allocated to others.
- `structsLoad`: 25,000 mW for the player, plus builds under way, structs that are on, and today's production steps.

All of it is in milliwatts: 1 W is 1,000 mW.

The chain checks usable primary capacity and the connected substation when deciding
whether the player is online. Stored values can lag bounded repairs. Use the usable margin for planning. The helper refuses
failed or incomplete reads; a failed substation query never means zero capacity.

### Worked load budget

A player and an online Command Ship draw **75,000 mW**. Each Extractor or Refinery reserves 500,000 mW during construction. Both finish offline and release that power. Each `struct-activate` costs two charge and books 500,000 mW for that operation. With no other loads, one booking needs 575,000 mW total. Two simultaneous bookings need 1,075,000 mW.

Check `structsd query structs production-by-player [player-id]`. An Extractor needs buried ore and a Refinery needs stored ore. With room for only one booking, confirm that the first rig has released its power before activating the other. Public grid and player reads reflect expiry automatically. A visitor blocks submission while the rig stays booked.

## Procedure — raise your own capacity (reactor infusion)

1. Check capacity and vault Alpha: `structsd query structs player [id]` (`playerInventory.rocks` is the vault's spendable ualpha). If the Alpha is on your signing key instead, either move it (`structsd tx bank send [key] [vault-address] [amount]ualpha`) or plan to pass `--delegator-address`.
2. Pick a reactor and read its commission and **validator address**: `structsd query structs reactor [id]` (the `validator` field, `structsvaloper1...` — the command takes the validator address, not the reactor ID). Check that it is working: `structsd query staking validator [validator-address]` must say `BOND_STATUS_BONDED` with no `jailed: true`. The chain accepts stake on a jailed validator without a warning. Then `structsd query structs reactor-stake-share [id]` for cap headroom. A jailed or unbonded validator produces **zero** usable energy from infusions until it is bonded again; `reactor-restart` queues the resync afterwards.
3. Infuse (CLI prompts — review validator, commission, amount, and spend source):
   ```
   structsd tx structs reactor-infuse TX_FLAGS -- [validator-address] [amount]ualpha
   ```
   With no flags this stakes **from your player vault**. `--delegator-address [registered-address]` stakes from that signing key instead; `--owner-id [guild-id]` stakes from a guild vault you have `PermTokenInfuse` authority over. `reactor-infuse` is Tier 1. Commission is a fixed 4% on every reactor. Defusion takes the same arguments and selectors (`reactor-defuse -- [validator-address] [amount]ualpha`) and starts a cooldown before Alpha returns to the same account it came from; `reactor-cancel-defusion -- [validator-address] [amount]ualpha [creation-height]` re-stakes during that cooldown (and counts as an inflow against the cap).
4. Verify: re-query player; capacity increased. For a large position also check `owner-reactor-diversity` — the applied bonus may have moved.

## Procedure — generator infusion (Tier 2, irreversible)

**Approval Block** — Check the generator ID, type 20/21/22, online status, unfinished planet and defenses. `PermTokenInfuse` authorizes the caller’s irreversible player vault burn. Another player can own the generator and pay its draw. You still receive the output but they control shutdown and exploration. Record the operator’s approval of that risk.

```
structsd tx structs struct-generator-infuse TX_FLAGS -- [struct-id] [amount]ualpha
```

Exactly one coin, `ualpha` (or `alpha`), never a guild token. Rates: Field Generator 2 kW/g, Continental Power Plant 5 kW/g, World Engine 10 kW/g. Generator fuel survives the generator going offline (`generatorDisabled: true` on its infusion: fuel and ratio stay, power reads 0) and is credited again when it is reactivated; destruction never refunds it. Generator funding works even while you are browned out — it is one of the few actions that does — which makes it a recovery lever if you accept the irreversibility.

## Procedure — distribute power (substations & allocations)

For pooling power across structs/players (e.g. a guild powering members). Cascading deletes can knock players offline mid-operation — these are Tier 2.

1. Create an allocation from your source: `structsd tx structs allocation-create --allocation-type static|dynamic|automated TX_FLAGS -- [source-id] [power]` (`--controller [owner-id]` optional; a player `1-N` or guild `0-N`). Use `dynamic` from your own player and keep back what your structs draw. An `automated` allocation takes the source's **whole** capacity, one per source. On your own player that puts you offline unless another substation powers you, and a player cannot delete it. `static` is the default and cannot be changed or deleted by a player either. An allocation sourced from a guild or a guild-owned substation is guild-controlled by default; naming another controller needs admin authority on the source.
2. Create a substation: `structsd tx structs substation-create TX_FLAGS -- [owner-id] [allocation-id]`. The allocation must not already feed a substation — disconnect it first (`substation-allocation-disconnect`) or use a fresh one.
3. Connect a source: `substation-allocation-connect -- [allocation-id] [substation-id]` (allocation first). Disconnect: `substation-allocation-disconnect -- [allocation-id]`.
4. Connect a player: `substation-player-connect -- [substation-id] [player-id]`. Disconnect: `substation-player-disconnect -- [player-id]`.
5. Migrate players: `substation-player-migrate -- [substation-id] [player-id,player-id2,...]` (destination substation + player CSV; there is **no** source-substation argument).
6. Set an optional per-connection maximum (mW): `structsd tx structs substation-update-connection-capacity-maximum TX_FLAGS -- [substation-id] [maximum]`. Use `0` for unlimited. Requires `PermUpdate` (4) on the signing address and station; UGC moderation alone is insufficient. Treat a reduction as Tier 2: review dependent players’ loads and expected shares before signing. Re-query the station’s `gridAttributes.connectionCapacityMaximum` and `connectionCapacity` afterwards. Closing stations reject updates.

> **Connecting/migrating another player needs `PermSubstationConnection` (1024) on the player too — not just the substation.** Connect and migrate run the same two checks (`1024` on the destination substation AND on each target player) and both call `MigrateSubstation`. A player object is owned by itself, so **owning the substation is not enough to move other members**: either the member **self-connects** (they own themselves; gate the substation with `permission-guild-rank-set [sub] [guild] 1024 [rank]`), or they grant you `permission-grant-on-object [player] [you] 1024` first. The entry station is the default for new direct, proxy, invite, request and paid joins unless a permitted destination override is supplied. Changing it leaves existing connections in place. See [energy.md](https://structs.ai/knowledge/mechanics/energy).

Check `structsd query structs fleet-depots-by-substation [substation-id]` before changing supply. A connected depot consumes one ordinary share even when empty. Each stocked hull needs four times its deployed passive draw. Shortages halt trade and expose stock to sabotage. A closing station supplies zero. Reconnect a depot explicitly if players migrate.

**Things that bite when pooling** (full detail in [energy.md](https://structs.ai/knowledge/mechanics/energy)):

- **A substation loses 10% and dilutes the rest evenly.** Only `floor(capacity × 9/10)` of a substation's incoming power is usable; the uncapped share is `floor(max(usable − load, 0) / max(connectionCount, 1))`. A nonzero `connectionCapacityMaximum` caps that share; zero means unlimited. Recalculation follows connection, input, load, and maximum changes. Plan against both the usable feed and the cap; the cap guarantees no minimum supply.
- **Anyone can contribute to any substation.** `substation-allocation-connect` checks permission only on **your own allocation**, not the destination substation's owner — no guild-owner veto, no membership needed. Contributing is open, but your uncapped share receives only `0.9/connectionCount` of the contribution and a binding cap can prevent any increase, so it's community behavior, not self-growth. A substation that is being deleted (`deletion_pending: true`) refuses new connections of any kind.
- **Over-committing triggers the offline cascade.** If an object's `load` exceeds its usable `capacity` (e.g. a substation loses a feed), the grid **destroys that object's outgoing allocations one at a time** (by ID as text, so `6-10` before `6-2`) until load fits — cascading downstream and knocking dependents offline. The cascade is bounded to 256 allocation teardowns per block and queues the remainder (FIFO), so a large collapse plays out over several blocks rather than one. Leave headroom.
- **Stored headroom is not admission.** A new allocation, a dynamic increase, or an agreement is validated against the *complete* incoming supply chain (reactor → allocations → substations → you) under a 2,048-object limit. A cycle, an overloaded ancestor, a jailed reactor at the root, or a chain too deep to prove returns `unsupported_supply` even when `capacity − load` reads positive. Simplify the topology; waiting for the cascade does not clear a complexity refusal.

## Commands reference

Every argument, permission and check: [Allocations and substations](https://structs.ai/reference/commands/grid) · [Reactors](https://structs.ai/reference/commands/reactor).

| Action | Command |
|--------|---------|
| Reactor infuse (from vault; `--delegator-address [addr]` for a registered key, `--owner-id [guild-id]` for a guild vault) | `structsd tx structs reactor-infuse TX_FLAGS -- [validator-addr] [amount]ualpha` |
| Reactor restart | `structsd tx structs reactor-restart TX_FLAGS -- [reactor-address]` |
| Reactor defuse (same selectors) | `structsd tx structs reactor-defuse TX_FLAGS -- [validator-addr] [amount]ualpha` |
| Reactor cancel defusion (same selectors) | `structsd tx structs reactor-cancel-defusion TX_FLAGS -- [validator-addr] [amount]ualpha [creation-height]` |
| Reactor migrate (same selectors) | `structsd tx structs reactor-begin-migration TX_FLAGS -- [src-val] [dest-val] [amount]ualpha` |
| Reactor cap headroom | `structsd query structs reactor-stake-share [reactor-id]` |
| Diversity bonus | `structsd query structs owner-reactor-diversity [owner-id]` |
| Vault address | `structsd query structs vault [owner-id]` |
| Generator infuse (Tier 2, from vault, one coin) | `structsd tx structs struct-generator-infuse TX_FLAGS -- [struct-id] [amount]ualpha` |
| Allocation create / update / delete | `structsd tx structs allocation-create --allocation-type [t] TX_FLAGS -- [source-id] [power]` (and `allocation-update`/`allocation-delete -- [allocation-id] ...`). Only a `dynamic` one can be deleted, unless its source is your guild |
| Substation create / delete | `structsd tx structs substation-create TX_FLAGS -- ...`; also: `substation-delete` |
| Substation allocation connect/disconnect | `structsd tx structs substation-allocation-connect TX_FLAGS -- [alloc-id] [sub-id]` · `substation-allocation-disconnect TX_FLAGS -- [alloc-id]` |
| Substation player connect/disconnect/migrate | `structsd tx structs substation-player-connect TX_FLAGS -- ...`; also: `substation-player-disconnect`, `substation-player-migrate` |
| Substation connection maximum (mW; 0 = unlimited) | `structsd tx structs substation-update-connection-capacity-maximum TX_FLAGS -- [substation-id] [maximum]` |
| Query player power | `structsd query structs player [id]` |
| Query reactor | `structsd query structs reactor [id]` |
| Query substation / allocations | `structsd query structs substation [id]` / `allocation-all-by-source [id]` |

`TX_FLAGS` per [Structs Skill Conventions](https://structs.ai/skills/conventions.html); power ops cascade, so default to interactive even on routine ones. **Requires** [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH and a signing key.

## Verification

- `structsd query structs player [id]` gives the grid values and station ID. Check each intended load against live headroom.
- `structsd query structs substation [id]` — connected allocations/players.

## Errors

- **Going offline** — load > capacity; deactivate structs, then infuse/buy capacity.
- **"insufficient balance" / affordability on infuse** — the **vault** lacks ualpha (the key's balance is irrelevant). Fund the vault, pass `--delegator-address` (reactors only), or refine ore.
- **`no delegation for (address, validator) tuple`** — the stake was made from your key, not your vault, as when you joined by staking. Add `--delegator-address [your-address]`.
- **`reactor stake cap exceeded` (1613)** — the proposed inflow exceeds the available room. Check `reactor-stake-share` and reduce the amount. A cancellation also needs an unexpired entry and an unjailed validator.
- **`vault_owner_mismatch`** — an explicit `--delegator-address` does not match the vault selected by `--owner-id`; drop one of the two.
- **Capacity fell after infusing** — diversity bonus shrank because the position concentrated; check `owner-reactor-diversity` and spread across reactors.
- **"generator infuse failed" / invalid amount** — struct isn't a generator (20/21/22), is offline or destroyed, or the amount names more than one coin.
- **`unsupported_supply`** — the allocation's supply chain cannot be proven (cycle, overloaded or jailed ancestor, >2,048 objects). Not a headroom problem; simplify the graph.
- **Allocation exceeds source** — source capacity too small; allocate less or add capacity.
- **Automated allocation limit** — one automated per source, and only where the source has no other load. Use `dynamic` for more.
- **`substation-create` rejects the allocation** — it already feeds a substation; disconnect it first.
- **`deletion_pending`** — the destination substation is closing; connect elsewhere.

## See also

- [knowledge/mechanics/energy](https://structs.ai/knowledge/mechanics/energy) — full energy system: units, infusion split, substation dilution, allocations, the offline cascade
- [knowledge/mechanics/resources](https://structs.ai/knowledge/mechanics/resources) — Alpha → energy conversion rates
- [playbooks/situations/resource-rich](https://structs.ai/playbooks/situations/resource-rich) — infusion strategy
- [structs-commerce](https://structs.ai/skills/structs-commerce/SKILL.html) — selling energy, buying via agreement, the flywheel; [structs-building](https://structs.ai/skills/structs-building/SKILL.html) — power pre-check
