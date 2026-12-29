---
name: structs-replicants
description: "Use for Structs Replicants, player-run NPCs, multi-player teams, Desktop Orders, per-player automation, delegation, Sweep, Replicate, stopping workers and handing control back."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Run a Replicant team

Replicants are players run by people or their software outside the chain. They follow the same power, charge, proof and combat rules as everyone else. Each player has a separate ID, planet status, fleet and charge. Another address on one player shares that player's state.

**Start with existing players and advice only.** Agree [who plays which turn](https://structs.ai/skills/structs-collaboration/SKILL.html). A public lookout can use [GRASS](https://structs.ai/skills/structs-streaming/SKILL.html) and queries without a player, key or grant. A second player makes sense when you want a second participant on the board. Under `ask_first` confirm every write and signature, including a change to Orders.

## Drill with two players

| Player | Task | Evidence and boundary |
|---|---|---|
| `1-41`, lookout | Observe home and flag incoming fleets | Verify each alert on chain. Leave movement, combat and messages to the human. No writes. |
| `1-42`, producer | Check a mining attempt and prepare one local proof | Check Ore, power, window, deadline, rig and attempt. Keep signing with the human. Confirm committed credit before reporting success. |

Write down the chain, owners, signer access, allowed actions, protected targets, resource limits, deadline and stop signal per ID. Check pending transactions and existing Orders first. **This drill requires no new accounts or Orders.** Use [production](https://structs.ai/skills/structs-production/SKILL.html) with `--proof-only`. If a visitor arrives, verify location and work eligibility, tell the player what is at risk and let them decide whether to defend. Do not turn an alert into an attack. To swap roles, stop and reconcile both jobs, then agree fresh limits.

## Inspect Desktop before delegating

1. Use `structs_players` with `command:"list"` to identify players. Treat `roster` as cached. Refresh `state` for each player and compare IDs with the human's choices. Desktop derives Replicants at separate indices of the same recovery phrase. Seed access reaches the whole set. Creation includes broad `PermAll` delegation to the primary, and Delegation can add missing grants. Check [actual permissions](https://structs.ai/skills/structs-permissions/SKILL.html).
2. Read `structs_policy` with `{command:"orders",config:{action:"show"}}`, then `status` and `players` as the action. Inspect global switches, per-player exclusions, holds and active loops. A `players` call with `change` **writes**. Present the affected IDs and settings for approval first.
3. Per-player controls cover `harvest`, `build`, `sweep`, `defend`, `response`, `raid`, `patrol` and `rebuild_losses`. A player hold leaves Defend, Response and Rebuild losses available. To keep a lookout read-only, check exclusions for **all eight**, global activity and independent signers. Enabling a group can enable an Order globally and exclude other current players. Re-read all players after any approved change.
4. Infuse, Replicate, Cluster and System have account-wide scope. Inspect `structs_policy` with `command:"list"` for separate policies too. `auto_refine` can sign for the primary after a mining completion even with Harvest off. Verify `include_primary` and disable `auto_explore` in any proposed production-only mandate. If you cannot prove isolation, stay supervised. A preset may arm several Orders. A transaction count per hour cannot cap spend by denomination.

Get separate approval for each new player and its terms, delegation, Sweep to the primary, staking, spending, Cluster signing, combat and communication with other people. Confirm the source, recipient, exact asset, maximum total, reserve and end condition for transfers. Never infer permission from a role or preview. See [standing grants](https://structs.ai/SAFETY#standing-automation-grants).

## Stop and verify

For an authorized stop use `structs_policy` with `{command:"orders",config:{action:"hold",scope:"stand_down"}}` for Defend, Response, Raid, Patrol, Build and Rebuild losses. For **all Orders** use `{command:"orders",config:{action:"halt"}}`. Verify status. A raid abort can still send the fleet home. Verify its actual location. Check separate workers and policies too. The human can use **Pause signer** to stop new signing in Desktop. Holds leave grants in place and cannot undo broadcasts. Check receipts and fresh state per ID before any retry or agreed restart.

[Hand back](https://structs.ai/awareness/continuity) each player's result, anything pending, any remaining automation and the next human choice. For larger groups see [team operations](https://structs.ai/playbooks/meta/team-operations) and the [Desktop guide](https://structs.ai/knowledge/infrastructure/structs-desktop).
