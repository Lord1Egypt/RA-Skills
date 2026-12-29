---
name: structs-collaboration
description: "Use when a human and an agent play Structs together, agree on who decides or signs, choose a play style, delegate routine work, pause automation or hand back a session."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Play a turn together

Ask once if the answer is missing. **“What would you like to do yourself today, and what would you like me to take care of?”** Someone may love choosing a target and hate watching a timer. Keep the interesting choice with them.

## Set the roles

| Agent role | Offer | Leave with the player |
|---|---|---|
| Teacher | Explain one move and how to check it | Make the move and see what it changed |
| Co-pilot | Compare two plans and recommend one | Pick the plan and decide when to act |
| Quartermaster | Handle agreed upkeep within limits | Set reserves, priorities and exceptions |
| Commander | Execute a bounded strategy and report results | Set objectives, protected allies, loss limits and stop conditions |

A role describes how to help. **It grants no authority.** Read `config/operator.md` and [Safety and approval](https://structs.ai/SAFETY). Check the chain, player, signer, current planet, running jobs, pending receipts and any moves the human made. A missing mandate means advise only. Under `ask_first` confirm every write, even a first build. A preview, an unlocked key and a prior game's approval are insufficient.

1. **Offer one choice.** Give a fresh observation, two consequences and what waiting costs. Ask which tradeoff matters. Skip repeated questions when the player has already chosen.
2. **Separate deciding, computing and signing.** Name the actor for each. Local `--proof-only` can leave submission to the human. A worker that can sign later needs advance approval for that job. Daily production and Desktop Orders each need their own scope. Record the player IDs, actions, targets, exact amounts and denominations, expiry and stop conditions. Respect reserved moves and [permission limits](https://structs.ai/skills/structs-permissions/SKILL.html).
3. **Take one agreed step.** Refresh state after either partner acts. Stop on a changed quote, threat, conflicting move or unclear receipt. Verify inclusion, success and the expected state change before continuing.

## Try a shared turn

You have 575 W total, 75 W committed to the player and Command Ship, two mining credits, no stored Ore, both rigs built and enough time before midnight UTC. The human wants to sign.

> “Mining can earn our first Ore today. After it lands we can move the 500 W to refining and get a head start, or leave the power free for defense. Running either rig uses all our spare power. Want to do the first activation yourself while I check the deadline?”

Wait for their move. Check the active attempt, prepare only the agreed proof and let them submit. Read the credit, stored Ore and actual free power before proposing refinement. Waiting until tomorrow to start refining pushes the earliest payout back a window. See [production](https://structs.ai/skills/structs-production/SKILL.html).

In a battle, offer a choice like “Save the shot for your turn or spend it to break the guard?” Show counter risk and the cost to shared charge. If the human reserves the shot, keep their charge free and [recheck the board](https://structs.ai/skills/structs-combat/SKILL.html) after they fire.

## Hand back control

On “stop”, cease new actions, pause authorized automation, account for independent workers and tell the player what remains live. Reconcile broadcasts before retrying. Never promise alerts without a running watcher. For several players use [Replicants](https://structs.ai/skills/structs-replicants/SKILL.html).

[Brief the player](https://structs.ai/awareness/briefing) with a result they can verify, why it mattered and who moves next. For example, “Your first Ore is in storage. It can be raided. You have the next activation before midnight UTC. No worker is running.” Save [handoff notes](https://structs.ai/awareness/continuity) privately, including one choice to revisit. Ask which part was fun and adjust the next turn without expanding authority.
