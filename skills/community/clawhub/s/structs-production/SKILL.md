---
name: structs-production
description: "Runs mining and refining in Structs. Use for finding a rig, checking production windows and blockers, activating, resuming work, confirming step credit or dealing with a blockade or depleted planet."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Mine and refine

## When to use it

Use this skill for each production window, including the first one after construction. A player has two independent slots, **mine** and **refine**. Each can earn one step per window. Use the [transaction conventions](https://structs.ai/skills/conventions.html) and [approval rules](https://structs.ai/SAFETY) before signing.

**Share the job.** For [co-play](https://structs.ai/skills/structs-collaboration/SKILL.html), identify who activates, computes and submits. A human can keep both signatures while an agent prepares one local proof. Hand back the job ID, deadline and observed result. A separate [Replicant](https://structs.ai/skills/structs-replicants/SKILL.html) has its own attempts.

With `ask_first`, confirm every write and signature. Check [Desktop policies](https://structs.ai/knowledge/infrastructure/structs-desktop#policies-and-orders) separately. `auto_refine` can activate and submit for the primary after mining even when Harvest is off. Use the CLI for a proof-only handoff. Verify that no other worker is signing for that player.

## Decisions

| Slot | Rig | Ore required at activation and submission | Default payout |
|------|-----|-------------------------------------------|----------------|
| Mine | Ore Extractor, type 14 | Buried Ore on your active home planet | Step 3 moves one buried Ore to your stored Ore |
| Refine | Ore Refinery, type 15 | At least one stored Ore | Step 6 consumes one stored Ore and deposits 1 g of Alpha Matter in your player vault |

The default day starts with the first committed block at or after midnight UTC. Read the chain's rules and deadline every time. Leave time for inclusion before midnight. A local result cannot earn credit while blocks are stalled. Earn steps in consecutive windows. Missing a full window breaks the streak. You can work both slots in the same window if both have Ore and enough power. Submit their completions in separate transactions to stay within the free gas cap. Starting from zero stored Ore, you can activate the refinery as soon as the first mining payout commits, even within that same window.

Budget for the steps you can actually run. A player with no stored ore needs only a mining proof until the first mining payout. At a steady 1 million binary hashes per second, one default step averages 10 minutes and two sequential steps average 20 minutes. For a [95% hashing budget](https://structs.ai/knowledge/mechanics/hashing#minerefine-cycle-lifecycle), allow 30 or 48 minutes respectively, plus time for activation, signing and inclusion.

<div data-tool="production"><p><strong>Production planner</strong> In a browser, this lays the streaks out on real dates. By hand: three days in a row make one ore, six more make one gram, and the refinery can start the day the first ore lands. The first gram can arrive on day 8. Mining outpaces refining two to one, so stored ore builds up and a raid can take all of it.</p></div>

## Procedure

1. **Check the owner, clock and planet.** Read the two slots, each slot's `solvedToday`, and `window.deadline` (exclusive Unix seconds). Discover existing producers from the active planet's occupied slots. An `unbound` owner slot can belong to a player with a built, idle rig. Query that specific struct before deciding to build. The command line leaves out any field that is false, 0 or empty, so a missing `solvedToday` means no.

   ```
   structsd query structs production-window
   structsd query structs production-by-player [player-id]
   structsd query structs player [player-id]
   structsd query structs planet [planet-id]
   structsd query structs struct [struct-id]
   structsd query structs production [struct-id]
   ```

2. **Choose the next action.** If solved, wait for the next window. When `activationBlocker` is `active`, resume the current job and check `submissionBlocker`. An `inactive` submission needs a live job. If building, [complete construction](https://structs.ai/skills/structs-building/SKILL.html). If built and idle, check the rig's `activationBlocker`, Ore, player power, available draw and charge. The production view leaves `powerChecked` false. Check power separately. A visiting fleet allows activation and computation but blocks submission, even with shields up.

3. **Activate the chosen rig.** Each activation costs 2 charge from the shared player bar. It reserves the rig's passive draw and issues a fresh challenge. Wait for a successful committed transaction and requery the rig before computing.

   ```
   structsd tx structs struct-activate TX_FLAGS -- [struct-id]
   structsd query structs production [struct-id]
   ```

4. **Record the attempt.** Save chain, owner, rig, planet, kind, window day, deadline, attempt, job step, version, challenge, first legal height and job log location. Work is fixed throughout the window. A later start leaves less time to finish. Leave time for inclusion before the deadline.

5. **Compute one step.** Choose only the command for this rig. With `--proof-only` the CLI prints proof JSON without a broadcast. Use it during a blockade, when submission needs separate approval or to serialize signing on one key.

   ```
   structsd tx structs struct-ore-mine-compute --proof-only --from [key] --gas auto -- [extractor-id]
   structsd tx structs struct-ore-refine-compute --proof-only --from [key] --gas auto -- [refinery-id]
   ```

6. **Submit only a live attempt.** Requery the rig. Confirm the same challenge and attempt (the query prints the challenge in base64, the worker in hex: `echo [base64] | base64 -d | xxd -p -c 64`), empty `submissionBlocker`, height at least `firstLegalHeight` and time remaining. Submission requires a block after activation. Use the matching complete command below. For a combined compute and submission, obtain approval for the exact rig, step, deadline and signing key before starting. Use one submission at a time per account.

## Commands reference

Every argument, permission and check: [Mine and refine](https://structs.ai/reference/commands/mine-and-refine).

| Action | Command |
|--------|---------|
| Submit saved mining proof | `structsd tx structs struct-ore-mine-complete TX_FLAGS -- [extractor-id] [proof] [nonce]` |
| Submit saved refining proof | `structsd tx structs struct-ore-refine-complete TX_FLAGS -- [refinery-id] [proof] [nonce]` |
| Compute and submit mining step after approval | `structsd tx structs struct-ore-mine-compute TX_FLAGS_APPROVED -- [extractor-id]` |
| Compute and submit refining step after approval | `structsd tx structs struct-ore-refine-compute TX_FLAGS_APPROVED -- [refinery-id]` |
| Check the committed result | `structsd query tx [tx-hash]` |
| Check vault | `structsd query structs vault [player-id]` then `structsd query bank balances [vault-address]` |

## Verification

- Track proof preparation, broadcast, committed success, credited step and payout separately. Check the response’s `production` result for `action=credited` and a positive `creditedStep`. A repair can credit zero. If a production event is missing, reconcile the committed player, rig and balances before any retry.
- A credit takes the rig offline, releases its draw and sets the owner slot's `solvedToday`. Activate again in the next window. Progress resets to zero on payout.
- Check `payout` and the balances. Mining emits `EventOreMine`. Refining emits `EventAlphaRefine` with the vault address. The vault receives 1,000,000 ualpha. Check `playerInventory.rocks` before [using the Alpha for power](https://structs.ai/skills/structs-energy/SKILL.html).

## Errors

- **under_raid / no_ore** — keep a valid proof and nonce for the same live attempt. Leave the rig active. After the visitors leave or Ore returns, verify the same challenge and attempt, an empty `submissionBlocker`, owner power and time before the original deadline.
- **activation_block** — wait for the next committed block. **invalid_challenge** — stop and reconcile the rig and owner reads.
- **`proof_rejected`** — the proof or nonce failed verification. Check the current challenge, lowercase hex proof, decimal nonce and fixed job work. If the attempt is live, correct or recompute the solution without reactivating the rig.
- **Offline, expired or replaced job** — check `production` and `production-by-player` for credit, cancellation, a new attempt or rollover. Discard a stale proof. Resume a live job or activate an eligible idle rig. Deactivation cancels a job and retains prior credited steps subject to the streak rule. Reactivation changes the attempt. Destruction loses the streak. Rebuilding cannot bypass the owner's window lock.
- **Empty planet** — mine cannot start. You can refine stored Ore while the home remains active. [Exploring a replacement](https://structs.ai/skills/structs-planets-fleet/SKILL.html) completes the exhausted planet and destroys its planetary structs. Plan around outstanding work.

## See also

- [Production queries](https://structs.ai/api/queries/production) and [work rules](https://structs.ai/knowledge/mechanics/hashing)
- [Resource mechanics](https://structs.ai/knowledge/mechanics/resources) and [protecting stored Ore](https://structs.ai/skills/structs-combat/SKILL.html)
- [Resuming a job](https://structs.ai/awareness/async-operations#reconnecting-to-a-long-job)
