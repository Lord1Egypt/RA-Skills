---
name: structs-building
description: "Builds and manages structs. Use when choosing a build, checking a timed opening, activating, moving a Command Ship, assigning defense, using stealth or infusing a generator."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Build and activate

Allocate power and charge to a build, complete its timed work and verify the resulting status. Producers finish offline. Other completed structs go online.

Use [transaction and work conventions](https://structs.ai/skills/conventions.html) for `TX_FLAGS`, approvals and the shared player charge bar. With `ask_first` confirm each write, including the first build and signed completion.

## When to use it

- You have power headroom (and Alpha to infuse if you need more capacity) and want more infrastructure or military.
- Starting out and need the first base (Command Ship → extractor → refinery → power).
- Adding defense (shields, defenders, PDC) ahead of a refine window or a threat.
- Repositioning the Command Ship, assigning defenders, or stealthing a unit.
- Converting Alpha to power via generator infusion.

## Decisions

**Build-order by phase (beginner default):**

1. **Command Ship** (if you don't have one online) — needed to start a planetary build and to keep your shields up at home. Build in fleet, not on the planet.
2. **Ore Extractor → Ore Refinery** — start the production pipeline ([`structs-production`](https://structs.ai/skills/structs-production/SKILL.html)).
3. **Power** — a Reactor infusion or a Field Generator so the above stays online ([`structs-energy`](https://structs.ai/skills/structs-energy/SKILL.html)).
4. **Defense before your first big refine** — at least one shield struct; keep the Command Ship online.
5. **Expand** — more defense (Ore Bunkers/OSGs are unlimited), then military.

**Pre-check power.** Initiation needs headroom for `BuildDraw`. Completion releases it. A nonproducer immediately takes `PassiveDraw`. An extractor or refinery takes its passive draw when you activate a job. Use `scripts/power-budget.sh [player-id] --type [struct-type-id]` for stored power diagnostics, then check current supply and action eligibility.

**One free slot.** If you have an Extractor but no Refinery, a legal Refinery site lets you turn stored Ore into Alpha. An eligible shield structure can buy protection when raiders are near. Check terrain, range, build time, reserved draw and the deadline for using the rig. Offer the [player](https://structs.ai/skills/structs-collaboration/SKILL.html) the choice to protect Ore, start refining or hold the slot. Cancelling loses progress permanently and the wreck occupies the slot until the sweep.

**Advanced considerations**
- **Defense scaling**: Orbital Shield Generator and Ore Bunker are **unlimited per player** — stack them (power permitting) to drive your planetary shield well past a single set. Other planetary types and the Command Ship are limited to one each.
- **What to build to kill what**: the Battleship is the armour-piercing answer to Tanks and to armoured power generators; planetary structs are tough (6/8/10 HP). Match builds to the threat — see [`structs-combat`](https://structs.ai/skills/structs-combat/SKILL.html).
- Decisions live in [`playbooks/phases/early-game`](https://structs.ai/playbooks/phases/early-game) and [`playbooks/meta/economy-of-force`](https://structs.ai/playbooks/meta/economy-of-force).

## Procedure

1. **Pre-check** — player online (usable capacity covers load); BuildDraw headroom; valid open slot (0-3 per ambit, correct ambit for the type); for planet builds: Command Ship online and fleet `onStation`. Use `scripts/power-budget.sh` for stored power diagnostics, then verify native action eligibility.
2. **Initiate** (CLI prompts — review type, ambit, slot; builds cost charge + power, not Alpha). `[operating-ambit]` is a lowercase string `space`/`air`/`land`/`water`, not a bitmask:
   ```
   structsd tx structs struct-build-initiate TX_FLAGS -- [player-id] [struct-type-id] [operating-ambit] [slot]
   ```
3. **Inspect the opening.** Confirm initiation committed and identify the new struct in the selected slot. Query `structsd query structs build-work [struct-id]`. Save its challenge, proof version, start height and first legal height. The helper can run while `waiting` and handles the live target. If `closed` or `invalid`, check the struct and opening before proceeding.
4. **Complete construction.** Use the helper below for a separate review and submission. For automatic submission, omit `--proof-only` only with approval for this build, key and power effect. Serialize submissions by signing account.

   ```
   structsd tx structs struct-build-compute --proof-only --from [key] --gas auto -- [struct-id]
   structsd tx structs struct-build-complete TX_FLAGS -- [struct-id] [proof] [nonce]
   ```

5. **Check the result.** Confirm committed success and full health. Activate a built extractor or refinery only when ready for its [production step](https://structs.ai/skills/structs-production/SKILL.html). Move or assign defenses to eligible online ships as needed.

## Struct catalog (the numbers that drive decisions)

Full table: [knowledge/entities/struct-types](https://structs.ai/knowledge/entities/struct-types). Key current values:

| Group | HP | Build limit / player | Notes |
|-------|----|----|-------|
| Command Ship | 6 | 1 | movable; required for planet ops; build in fleet |
| Other fleet combat (IDs 2-13) | 3 | unlimited | ambit-locked; Battleship primary is armour-piercing |
| Ore Extractor / Refinery | 6 | 1 each | the production pipeline |
| Orbital Shield Generator | 6 | **unlimited** | shield-only → stack it |
| Ore Bunker | 6 | **unlimited** | raises planetary shield (raid PoW); does **not** vault ore; `canDefend: false` |
| Jamming Satellite / PDC | 6 | 1 each | When the owner is online, the satellite can jam guided volleys and the cannon can fire after counterable attacks on planetary structs. Neither protects fleet targets. |
| Field Generator | 8 | 1 | `armour` (DR 1); 2 kW/g |
| Continental Power Plant | 10 | 1 | `armour` (DR 1); 5 kW/g |
| World Engine | 10 | 1 | `armour` (DR 1); 10 kW/g |

Charge costs (from your **per-player** bar): build-initiate 1, trash 1, activate 2, defense-change 1, Command Ship move 3, stealth activate or deactivate 2. Deactivating a struct (single or batch) is free and works even while offline. Charge is the cheap part of building; the ante still allows only one charge-consuming message per player per block, so a batch of initiations goes one per block (about 1.5 s apart). Power headroom and slots are the real constraints. Charge table and build requirements: [knowledge/mechanics/building](https://structs.ai/knowledge/mechanics/building).

### Build ranges

| Struct | Type ID | Work range |
|--------|---------|------------|
| Ore Extractor | 14 | 10 |
| Command Ship | 1 | 160 |
| Starfighter | 3 | 250 |
| Ore Refinery | 15 | 700 |
| PDC | 19 | 2,880 |
| Ore Bunker | 18 | 3,600 |
| World Engine | 22 | 5,000 |

The range sets how work changes over blocks. Use `firstLegalHeight` to schedule the first possible inclusion. Check the live `status` and `limit` before manual submission. The optional `-D 3` delays computation until at most 12 required bits. It does not define when the opening becomes eligible.

## Manage existing structs

- **Move (Command Ship only — it's the one movable struct):** `struct-move TX_FLAGS -- [cmd-ship-id] [location-type] [new-ambit] [new-slot]` (location type `fleet` keeps it in your fleet; slot is optional). The chain rejects `struct-move` on any other struct.
- **Defense assignment:** `struct-defense-set TX_FLAGS -- [defender-id] [protected-id]` / `struct-defense-clear TX_FLAGS -- [defender-id]` (1 charge). Only fleet types (`canDefend: true`) can be assigned, and a struct cannot be assigned to defend itself (`self_defense`).
- **Stealth (Stealth Bomber, Submersible):** `struct-stealth-activate` / `struct-stealth-deactivate` (2 charge each).
- **Deactivate / re-activate:** `struct-deactivate` frees its power (free, and works even while you're offline — a recovery lever); `struct-activate` brings it back (2 charge, requires you online). Deactivate many at once with `struct-deactivate-batch -- [id1,id2,...]` (up to 65). Taking a producer offline cancels its current challenge and releases its draw. Previous credits remain subject to the consecutive-window rule.
- **Trash (Tier 2, IRREVERSIBLE):** `struct-trash TX_FLAGS -- [struct-id]` permanently destroys a struct you own, built or not, to free its slot (costs 1 charge, same as building it, and counts as the block's one charge message). The slot stays occupied until the destruction sweep, normally five blocks later. Generator fuel is lost. For an **unfinished** build, `struct-build-cancel` also requires Tier 2 approval. It costs no charge and releases the draw at once. The build is lost permanently and the same slot delay applies.
- **Generator infuse (Tier 2, IRREVERSIBLE):** `struct-generator-infuse TX_FLAGS -- [struct-id] [amount]ualpha` (one coin; paid from your **player vault**, never your key). Alpha Matter is annihilated into energy — no defusion, and a generator destroyed in combat loses its fuel (a raid itself takes only stored ore). Always escalate; confirm the generator's defense posture first. See [`structs-energy`](https://structs.ai/skills/structs-energy/SKILL.html).

## Commands reference

Every argument, permission and check: [Build and run structs](https://structs.ai/reference/commands/build).

| Action | CLI Command |
|--------|-------------|
| Initiate | `structsd tx structs struct-build-initiate TX_FLAGS -- [player-id] [type-id] [ambit] [slot]` |
| Compute and submit after approval | `structsd tx structs struct-build-compute -D 3 TX_FLAGS_APPROVED -- [struct-id]` |
| Complete (manual, rare) | `structsd tx structs struct-build-complete TX_FLAGS -- [struct-id] [proof] [nonce]` |
| Cancel | `structsd tx structs struct-build-cancel TX_FLAGS -- [struct-id]` |
| Activate / Deactivate | `structsd tx structs struct-activate TX_FLAGS -- [struct-id]`; also: `struct-deactivate` |
| Deactivate (batch, ≤65) | `structsd tx structs struct-deactivate-batch TX_FLAGS -- [id1,id2,...]` |
| Trash (destroy built struct, IRREVERSIBLE) | `structsd tx structs struct-trash TX_FLAGS -- [struct-id]` |
| Move (CMD ship) | `structsd tx structs struct-move TX_FLAGS -- [cmd-ship-id] fleet [ambit] [slot]` |
| Defense set / clear | `structsd tx structs struct-defense-set TX_FLAGS -- [defender-id] [protected-id]`; to clear: `struct-defense-clear TX_FLAGS -- [defender-id]` |
| Stealth on / off | `structsd tx structs struct-stealth-activate TX_FLAGS -- [struct-id]`; also: `struct-stealth-deactivate` |
| Generator infuse (Tier 2) | `structsd tx structs struct-generator-infuse TX_FLAGS -- [struct-id] [amount]ualpha` |

`TX_FLAGS` / `TX_FLAGS_APPROVED` per [Structs Skill Conventions](https://structs.ai/skills/conventions.html). **Requires** [`structsd`](https://structs.ai/skills/structsd-install/SKILL.html) on PATH and a signing key.

## Verification

- Check `structsd query structs struct [id]` and its status attribute. Verify Built, full health and the expected Online bit. Producers finish offline.
- Struct appears in the planet/fleet struct list.
- After generator infuse: player `capacity` rises; broadcast ≠ success, so query to confirm.

## Errors

| Error | Cause | Fix |
|-------|-------|-----|
| "required charge of X for …, but player (…) only had Y" | Per-player charge bar too low | Wait; space actions by their cost (see conventions) |
| "already used their charge action this block" / "has zero charge this block" | Two charge-consuming actions from one player in one block (or one tx) | One per block; wait for the next block |
| "cannot be assigned as its own defender" | Defender and protected struct are the same | Pick a different protected struct |
| "cannot handle new load requirements" (`capacity_exceeded`) | BuildDraw or PassiveDraw won't fit, or, when both numbers are tiny, the per-player build limit | Infuse / deactivate / wait ([structs-energy](https://structs.ai/skills/structs-energy/SKILL.html)) |
| "is building but must be built" | The struct is not finished | Finish it, or drop it with `struct-build-cancel` |
| "already has a command struct" | A destroyed Command Ship's place is not cleared yet | Send it again after about five blocks |
| `not_open until height N` | The build is waiting | Wait until N and check `build-work` for `eligible` and the live limit |
| `no_open_job` | No usable build opening | Check the struct ID, build status and opening before doing more work |
| `proof_rejected` | Proof or nonce failed verification | Read `build-work` again. Check the challenge, lowercase hex proof, decimal nonce and current score limit. Use a matching valid solution or recompute. |
| "is offline due to power" | Load is above capacity | Raise capacity or deactivate something ([structs-energy](https://structs.ai/skills/structs-energy/SKILL.html)) |
| "cannot build while away" | Fleet away | Recall via `fleet-move` |
| "needs a command struct" / "needs an online command struct before deploy" | CMD ship offline/missing | Build or re-activate it first |
| "already has a struct on that slot" / "doesn't have that slot available" / ambit errors | Slot taken or wrong ambit | Slots 0-3 per ambit; check the type's `possibleAmbit` |

## See also

- [knowledge/entities/struct-types](https://structs.ai/knowledge/entities/struct-types) — full catalog (HP, charge, limits, weapons)
- [knowledge/mechanics/building](https://structs.ai/knowledge/mechanics/building) — timed builds, charge table
- [knowledge/mechanics/hashing](https://structs.ai/knowledge/mechanics/hashing) — work queries, challenges, eligibility
- [playbooks/phases/early-game](https://structs.ai/playbooks/phases/early-game) / [playbooks/meta/economy-of-force](https://structs.ai/playbooks/meta/economy-of-force) — build priorities
- [structs-energy](https://structs.ai/skills/structs-energy/SKILL.html) — power for builds; [structs-combat](https://structs.ai/skills/structs-combat/SKILL.html) — what to build vs threats
- [awareness/async-operations](https://structs.ai/awareness/async-operations) — background PoW
