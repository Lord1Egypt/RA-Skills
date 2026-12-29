---
name: structs-intel
description: "Use for Structs reconnaissance, scouting players and planets, assessing raid targets, visitor queues, guild rosters and current fleet defenses with queries or SQL."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Scout a target

Give your commander a **read-only** report with a block height, what you verified, what remains unknown and the next decision. Keep moves, attacks and signatures with the [agreed actor](https://structs.ai/skills/structs-collaboration/SKILL.html). For a scout working with other accounts, see [Replicants](https://structs.ai/skills/structs-replicants/SKILL.html).

## When to use it

- Evaluating a raid/attack target's defenses and shield status.
- Profiling an opponent's playstyle, growth, and guild ties.
- Surveying the galaxy for opportunities or threats.
- Refreshing standing intel before a strategic decision.

## Decisions

1. **Target.** Read the owner's `gridAttributes.ore` for stored ore. Planet ore is buried. Refined Alpha is safe from theft. A live online Command Ship on station blocks completion. A missing, destroyed or offline ship or an away fleet exposes the ore. Shield strength affects work. An idle owner can keep guarding and an overloaded owner can shed load to recover.
2. **Entry.** Check the active planet matches the owner's `planetId`. A new visitor needs `Planet.locationListCount < 1 + Planet.locationListExtra`. Home recall is exempt. An exposed planet holding four ore with one visitor and zero extra slots is **full**. Report it and watch for a departure.
3. **Proof.** Only the front visitor (`Planet.locationListStart`) can complete. After arrival, query `structsd query structs raid-work [your-fleet-id]`. Stop on `queued`, `invalid` or `closed`. You can compute while `waiting`. Submission needs `eligible` and a valid proof for your fleet's current challenge. Recheck on promotion.
4. **Decision.** Weigh defenses, reachable guards, likely counterfire and what you leave exposed at home. Show the player the alternative of waiting or securing your own ore first. Verify the order and signer separately before any action. See [combat](https://structs.ai/skills/structs-combat/SKILL.html).

**Read playstyle, then counter it.** Map observations to an archetype with [`playbooks/meta/reading-opponents`](https://structs.ai/playbooks/meta/reading-opponents) and pick a response from [`playbooks/meta/counter-strategies`](https://structs.ai/playbooks/meta/counter-strategies).

**Freshness matters.** Power and fleet positions change from block to block. Re-scout immediately before moving.

## Procedure

### 1. Target a player/planet

```bash
structsd query structs player [player-id]
structsd query structs planet [planet-id]
structsd query structs fleet [fleet-id]                   # owner's fleet: commandStruct id + on-station/away
structsd query structs struct [commandStruct-id]          # Command Ship status/ambit (from the fleet's commandStruct)
```

Use one synced node and the same `--height` for all reads. [scout.sh](https://github.com/playstructs/structs-ai/blob/main/scripts/scout.sh) bundles target and entry checks. `node scripts/open-planets.mjs` helps find candidates. Recheck before any decision.

### 2. Profile a guild

```bash
structsd query structs guild [guild-id]
structsd query structs reactor [reactor-id]               # commission, total infusion = strength
structsd query structs reactor-stake-share [reactor-id]   # at the 30% cap? (new stake into it will be refused)
structsd query structs vault [guild-id]                   # treasury address → `structsd query bank balances`
structsd query structs guild-membership-application-all   # pending applications only, all guilds
```

Read guild membership on the player or use the [roster query](#advanced-guild-stack-postgresql).

### 3. Survey the galaxy

```bash
structsd query structs planet-all
structsd query structs guild-all
structsd query structs reactor-all
structsd query structs provider-all                       # market pricing/supply
```

### 4. Persist to memory

Save observations to `memory/intel/targets/<player-id>.json` and label any inference separately.

```json
{
  "playerId": "1-42",
  "scoutedAtBlock": 5000000,
  "commandShipOnline": false,
  "shieldsVulnerable": true,
  "defenders": [{ "id": "5-310", "type": "Planetary Defense Cannon", "hp": 6 }],
  "orePresent": 3,
  "guildId": "0-7",
  "observedVisitors": 1,
  "extraSlots": 0,
  "notes": "Exposed, visitor slots full. Watch for a departure. No move authorized."
}
```
Keep a `memory/intel/galaxy.json` for guild/market snapshots and `memory/intel/targets/` per-target files. Record the block height with every reading so staleness is obvious. Memory schema conventions: [`awareness/continuity`](https://structs.ai/awareness/continuity).

## Advanced: Guild Stack (PostgreSQL)

Use an authorized read-only [Guild Stack](https://structs.ai/skills/structs-guild-stack/SKILL.html) connection. At planet `2-105`, include installations and hulls in every fleet currently there. Compare owners and exclude wrecks. Check build status, power and reach separately before counting defenders.

```sql
SELECT s.id, s.owner, s.type, s.operating_ambit, s.location_id
FROM structs.struct s
WHERE s.is_destroyed = false
  AND ((s.location_type = 'planet' AND s.location_id = '2-105')
    OR (s.location_type = 'fleet' AND s.location_id IN (
        SELECT f.id FROM structs.fleet f WHERE f.location_id = '2-105'
    )))
ORDER BY s.id;
```

For a guild roster, preserve members who have no ore row.

```sql
SELECT p.id, p.guild_rank, COALESCE(g.val, 0) AS stored_ore
FROM structs.player p
LEFT JOIN structs.grid g ON g.object_id = p.id AND g.attribute_type = 'ore'
WHERE p.guild_id = '0-7'
ORDER BY p.id;
```

**If the mirror is behind or access is denied**, switch to pinned chain reads. Trace occupied slots on the planet and each fleet, including the separate `commandStruct`. Follow the visitor queue from `locationListStart` via `locationListBackward`. Stop on a missing record, cycle or count mismatch. Treat incomplete coverage as unknown. [Schema guide](https://structs.ai/knowledge/infrastructure/database-schema)

## Structs Desktop curated reads

Two current `structs_intel` reads replace common hand-built queries:

- `raid_readiness {player?, only_gaps?, limit?}` audits each roster player's own fleet
  against every ambit a Command Ship can occupy and returns READY/PARTIAL/BLIND. The
  default roster sweep is bounded to 25; pass one player for an exact audit.
- `battle_log {planet_id?, category?, struct_id?, limit?}` pulls the full Guild API
  planet-activity records. It defaults to `struct_attack`; pass `category:"all"` (or
  `"*"`) for all categories. Use this after a GRASS attack stub to recover full results.

`structs_system perception` reports the shared snapshot's freshness and object counts;
`{set:{refresh:true}}` forces a refresh. The snapshot is a fast planning source, not a
substitute for chain verification before Tier 2 actions.

## Query catalog (read-only)

| Target | Command |
|--------|---------|
| Player | `structsd query structs player [id]` — returns `gridAttributes` (capacity, load, structsLoad, `lastAction`) and `playerInventory` (`rocks` = spendable ualpha in the player's **vault**, i.e. their refined, unraidable Alpha). Stealable `storedOre` is a grid attribute on the player, not an inventory field |
| Vault (player `1-N` or guild `0-N`) | `structsd query structs vault [owner-id]` → `address`; then `structsd query bank balances [address]` for every denom the owner holds (Alpha, guild tokens) |
| Reactor cap headroom | `structsd query structs reactor-stake-share [reactor-id]` — `capActive`, `capBps`, `externalDepositHeadroom`, `bondedRedelegationHeadroom` |
| Owner reactor portfolio | `structsd query structs owner-reactor-diversity [owner-id]` — how spread an owner's stake is and the diversity bonus they earn; a 1-reactor profile means a single jailing zeroes their power |
| Player charge | `max(0, height - gridAttributes.lastAction)`. Pin the player query at the synced height from `structsd status`. An omitted zero on an otherwise valid grid is zero |
| Planet | `structsd query structs planet [id]` / `planet-all` |
| Structs on a planet | [Installations and present fleets](#advanced-guild-stack-postgresql) |
| Struct detail | `structsd query structs struct [id]` |
| Guild | `structsd query structs guild [id]` / `guild-all` |
| Guild members | [Roster with stored ore](#advanced-guild-stack-postgresql) |
| Pending guild applications | `structsd query structs guild-membership-application [guild-id] [player-id]` / `guild-membership-application-all` |
| Reactor | `structsd query structs reactor [id]` / `reactor-all` |
| Provider / market | `structsd query structs provider [id]` / `provider-all` |
| Fleet | `structsd query structs fleet [id]` |
| Substation / power | `structsd query structs substation [id]` — usable capacity is `floor(capacity × 9/10)`; `deletionPending` marks one that is closing |
| Address (incl. `proofNonce`) | `structsd query structs address [address]` |

**Requires** [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH (no key needed for queries). Collection queries default to 100 rows, clamp `--limit` to 1000, and always report `pagination.total: 0` — page with `next_key`, and never conclude "that's everyone" from a single page of `planet-all`/`reactor-all`/`provider-all`.

## Verification

Repeat the target, entry and work checks at a fresh height. Mark any difference from `scoutedAtBlock` and tell the player which choice it changes. A returning fleet can close an opening before your transaction lands.

## Errors

- **Empty/old results** — the public RPC may lag; re-query or use a Guild Stack mirror for consistency.
- **Entity not found** — wrong ID format; use `--` before IDs and confirm with an `-all` query.
- **Stale read** — power/fleet changed since you scouted; re-scout before committing PoW.

## See also

- [structs-combat](https://structs.ai/skills/structs-combat/SKILL.html) — turn intel into raids/attacks (shield-vulnerability doctrine)
- [structs-streaming](https://structs.ai/skills/structs-streaming/SKILL.html) — live events vs. polling
- [structs-guild-stack](https://structs.ai/skills/structs-guild-stack/SKILL.html) + [knowledge/infrastructure/database-schema](https://structs.ai/knowledge/infrastructure/database-schema) — fast bulk intel
- [playbooks/meta/reading-opponents](https://structs.ai/playbooks/meta/reading-opponents) · [playbooks/meta/counter-strategies](https://structs.ai/playbooks/meta/counter-strategies)
- [awareness/threat-detection](https://structs.ai/awareness/threat-detection) — turning intel into early warning
