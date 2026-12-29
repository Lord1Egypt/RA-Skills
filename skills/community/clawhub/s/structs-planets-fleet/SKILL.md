---
name: structs-planets-fleet
description: "Use for Structs planet evaluation, depletion, replacement and exploration, evacuation, visitor queues, fleet movement, home recall and abandoning a raid."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Explore and move

Your planet holds buried ore and infrastructure. Your fleet carries the Command Ship and other combat units. Check both locations before building, exploring, trading or raiding. See [production](https://structs.ai/skills/structs-production/SKILL.html) for the daily operations and [combat](https://structs.ai/skills/structs-combat/SKILL.html) for attacks and raid work.

Follow [transaction conventions](https://structs.ai/skills/conventions.html) and [Safety](https://structs.ai/SAFETY). With `ask_first` confirm every write, including a first exploration or home recall.

## When to use it

- Brand-new player who needs a first planet.
- Current planet is running low / depleted (`gridAttributes.ore` near 0).
- You want to move the fleet (raid staging, repositioning, recall).
- Deciding fleet composition (which combat structs, which ambits).
- Assessing the loss of planetary infrastructure before relocation.

## Decisions

Explore to establish a first home. Check the current planet’s `gridAttributes.ore` for buried ore. The player's `gridAttributes.ore` is stored ore and remains vulnerable to theft. A depleted planet stays active until exploration completes it.

Subsequent exploration is a **Tier 1** decision. It destroys planetary structs and their production progress. Fleet ships travel with you. Planetary units cannot be evacuated by `struct-move`. Confirm a zero buried balance, an on-station fleet and the loss of each installation before requesting approval.

**Advanced considerations**:
- **Fleet composition** = ambit coverage. Each combat struct is locked to its ambit; only the Command Ship can change ambits. Build a spread that can both threaten and defend across space/air/land/water. See the threat matrix in [`structs-combat`](https://structs.ai/skills/structs-combat/SKILL.html).
- **Fleet position drives your shields.** Your Command Ship defends your home planet's shields only while your fleet is `onStation`. The moment your fleet goes `away` — including when you send it off to raid — your planet's shields are vulnerable and it can be raided, even with the Command Ship online. So offense and home defense compete for the same fleet: plan to refine stored ore before you leave, and keep raids short.
- Decisions live in [`playbooks/phases/mid-game`](https://structs.ai/playbooks/phases/mid-game) (when to expand) and [`playbooks/situations/under-attack`](https://structs.ai/playbooks/situations/under-attack) (evacuation).

## Fleet status cheat-sheet

| Operation | onStation | away |
|-----------|-----------|------|
| Initiate a planet or fleet build | Yes, with Command Ship online except to rebuild it | No |
| Activate existing production | With power, charge, an available slot and ore | Same |
| Submit mine or refine proof | Requires a clear home visitor queue | Same |
| Buy or sell fleet units | Requires an active home with no visitors | No |
| Explore (existing player) | When buried ore is zero | No |
| Raid another planet | No | Front visitor only |

A `fleet-move` takes effect on commitment and needs an online player and Command Ship. A raid success, defeat by Command Ship destruction or completion of the target planet returns the fleet automatically. Otherwise recall it explicitly. Use the canonical fleet ID from the player, e.g. `9-7` for `1-7`.

## Procedure

### Explore (first time — brand-new player, Tier 0 routine)

Verify the player ID, online status, no current planet and no pending exploration receipt. If a planet exists, resume there. Check [who decides and signs](https://structs.ai/skills/structs-collaboration/SKILL.html) before accepting any prompt, including a routine first exploration.

```
structsd tx structs planet-explore TX_FLAGS -- [player-id] [name]
```

Optional `[name]` sets the planet's display name at creation (validated like `MsgPlanetUpdateName`; omit for the default). New planet: 5 ore, 4 slots per ambit, fleet lands there.

### Explore (subsequent — Tier 1, destroys old planet)

1. **Verify depletion** — `structsd query structs planet [id]` shows `gridAttributes.ore == 0`.
2. **Check the fleet's location.** An omitted zero status can mean `onStation`. Confirm `locationId` matches the player's current planet. For an away fleet, review the [recall decision](#move-the-fleet) first.
   ```
   structsd tx structs fleet-move TX_FLAGS -- [fleet-id] [current-planet-id]
   ```
3. **Inventory losses.** Check planetary slots, generator fuel, bookings and refinement progress. A missed step or destroyed producer can cost the streak.
4. **Approval Block** — confirm zero buried ore, the home fleet, the value of the lost infrastructure and fresh commander approval.
5. Explore (default to interactive so the CLI prompt is your last gate):
   ```
   structsd tx structs planet-explore TX_FLAGS -- [player-id] [name]
   ```

### Move the fleet

Confirm the destination is active and matches its owner's current planet. A depleted planet can still be active. If the fleet is already there, refresh its state and skip the move. Otherwise check the owner's power, a live online Command Ship and the signer's Play permission.

- **Foreign planet.** A new visitor needs `locationListCount < 1 + locationListExtra`. With one visitor and zero extra slots, stop. Even an exposed target with stored ore rejects entry with `queue_full`. An open slot behind another fleet puts you in line.
- **Home recall is exempt from visitor capacity.** Moving home abandons your own raid position and any work tied to it. If three stored ore are exposed, read `raid-work` for the front hostile fleet (`Planet.locationListStart`) immediately. Show the commander the race between recall and theft. A committed return with a live online Command Ship can close the opening. It cannot reverse a theft already executed.

Confirm the commander authorized this move, its risks and the signer. Leave the decision or signature with the human if reserved. A recall grants no authority to attack.

```
structsd tx structs fleet-move TX_FLAGS -- [fleet-id] [destination-location-id]
```

After commitment check the execution code, fleet location and status, Command Ship, stored ore, visitor queue and front fleet's `raid-work`. Returning home leaves visitors in place. They can still block production submissions. Defense links can persist out of range. Verify who can act here.

While away, stop on `queued`, `closed` or `invalid`. After promotion recheck the new front fleet's own challenge. See [raid procedure](https://structs.ai/skills/structs-combat/SKILL.html) for `waiting` and `eligible`.

### Chart / evaluate

```
structsd query structs planet [id]
structsd query structs grid [attribute-id]
structsd query structs planet-attribute [planet-id] [attribute-type]
```

## Commands reference

Every argument, permission and check: [Explore and move](https://structs.ai/reference/commands/planet-and-fleet).

| Action | CLI Command |
|--------|-------------|
| Explore planet | `structsd tx structs planet-explore TX_FLAGS -- [player-id] [name]` |
| Move fleet | `structsd tx structs fleet-move TX_FLAGS -- [fleet-id] [destination-location-id]` |
| Query planet | `structsd query structs planet [id]` |
| List player planets (paginated by `next_key`) | `structsd query structs planet-all-by-player [player-id]` |
| Query raid work | `structsd query structs raid-work [fleet-id]` |
| Query fleet | `structsd query structs fleet [id]` |
| Query grid | `structsd query structs grid [attribute-id]` |
| Planet attribute | `structsd query structs planet-attribute [planet-id] [attribute-type]` |

`TX_FLAGS` per [Structs Skill Conventions](https://structs.ai/skills/conventions.html). Subsequent `planet-explore` is destructive — keep it interactive.

**Requires**: [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH and a configured signing key.

## Verification

- Verify the new `Planet.id`, `Planet.maxOre`, `gridAttributes.ore` and available slots. Confirm that the previous planet is complete.
- `planet-all-by-player` reflects the new planet.
- `query fleet` shows the expected `locationId`, and `status: away` only while the fleet is out.

## Errors

- **"new planet cannot be explored while current planet"** — deplete ore to 0 before exploring.
- **"cannot explore while away"** — recall the fleet home first; the chain blocks explore until that move has committed (new players don't hit this).
- **"cannot build while away"** — move the fleet home explicitly; it does not return on its own except after a raid ends.
- **"planet (…) not found"** — there is no planet with that ID. Check it and its current owner.
- **"cannot move while not_active"** — that planet is mined out and closed; pick a live one.
- **Fleet id rejected** — you padded it (`9-01`); use the canonical `9-1`.

## See also

- [knowledge/mechanics/planet](https://structs.ai/knowledge/mechanics/planet) — planet lifecycle, depletion, raid vulnerability
- [knowledge/mechanics/fleet](https://structs.ai/knowledge/mechanics/fleet) — status, movement, Command Ship rules
- [playbooks/phases/mid-game](https://structs.ai/playbooks/phases/mid-game) — when to expand; [playbooks/situations/under-attack](https://structs.ai/playbooks/situations/under-attack) — evacuation
- [structs-production](https://structs.ai/skills/structs-production/SKILL.html) — mining the planet; [structs-combat](https://structs.ai/skills/structs-combat/SKILL.html) — fleet offense/defense
