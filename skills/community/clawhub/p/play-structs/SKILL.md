---
name: play-structs
description: "Start or resume Structs with a human. Use for a first session, finding an existing player, deciding who signs, building the first rigs and earning the first mining credit."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Play Structs

Aim for one verified mining credit and a clear next turn. Ask which choices the human wants to keep. They might pick the guild and sign while you check power and compute proofs. Read `config/operator.md`, the handoff and [SAFETY](https://structs.ai/SAFETY). [Playing together](https://structs.ai/skills/structs-collaboration/SKILL.html) covers scope and stopping.

## First decision

1. **Identify the player before creating anything.** Check `memory/player.json` and `structs_dashboard` if Desktop is connected. Compare with the operator's intended player. A browser guest, Desktop player and CLI key can differ.
2. **Already playing?** Skip signup and key import. Use step 1 for CLI setup only if needed. Match `structsd keys show [key-name] -a` with `structsd query structs address [address]`, player ID and permissions. Read `structsd query structs player [player-id]` and `structsd query structs production-by-player [player-id]`. Reconcile the active planet, live attempts, pending receipts and human actions at [Back](https://structs.ai/back/). If the player has a planet, **skip exploration**, even at zero buried Ore. A replacement can destroy structures, fuel and a refining streak.
3. **Unknown signer, pending signup or mixed identities?** Stop writes. Report the mismatch. Stay [read-only](https://structs.ai/join#play-without-an-account) until resolved.
4. **No player?** Use steps 1–3 with permission to create one account. A verified existing player without a planet goes to step 4.

With `autonomy: ask_first`, confirm every signature, including signup and terms even with `create_player: pre_approved`, first exploration and builds. For each transaction check `structsd query tx [tx-hash]` for committed code zero and re-read state before another signature. If unresolved after 12 checks five seconds apart, save the hash and stop. Never resend blindly.

## Step 1: Install structsd

In the toolkit checkout run `scripts/preflight.sh`. Use [structsd-install](https://structs.ai/skills/structsd-install/SKILL.html) if needed. Confirm the CLI and node run 0.24.0 on `structstestnet-111`. Check `structsd status` for advancing blocks and `catching_up=false`. [Hour 1](https://structs.ai/new/hour-1) covers configuration. Preserve existing keyrings. The `test` backend stores keys unencrypted.

## Step 2: Create your player

**No existing player only.** With Node.js 18+ compare guilds and preview the exact choice. Use your human's preferred guild and a public name that reveals nothing private.

```bash
scripts/join.sh --list-guilds
scripts/join.sh --guild-id 0-1 --username "your-name"
```

Check signup availability and `power_if_joined_milliwatts`. A current member getting 1,100 W can receive only 550 W after you join. A null projection means unknown. Budget 575,000 mW for one rig at a time or 1,075,000 mW for both. Recheck the actual connection after signup.

Only after a `plan` and [one signup approval](https://structs.ai/join), run the same plan with `--yes`. The guild sponsors the account. The name, address and actions are public. If `create_player: operator_only`, the human runs signup.

```bash
scripts/join.sh --yes --guild-id 0-1 --username "your-name"
```

On `already_joined` follow the existing player branch. On `pending` or error, stop and check the original address. For joining with an existing Alpha balance see [onboarding](https://structs.ai/skills/structs-onboarding/SKILL.html).

## Step 3: Give structsd the key

Only for `created`, tell the operator the player ID and backup location. Import locally from the returned `key_file` only if needed under an unused name. Never paste the phrase or overwrite another key.

```bash
structsd keys add structs-agent --recover --source ~/.structs/agent-keys/player.mnemonic
structsd keys show structs-agent -a
structsd query structs address [address]
```

Verify the address, player ID and permissions. Substitute the authorized key name in every example.

## Step 4: Explore a Planet

Check the player again. Proceed only if online with no `planetId`, unresolved receipts or live attempts and the human has left this action to you. Otherwise hand it to the signer or resume the active planet.

```
structsd tx structs planet-explore --from structs-agent --gas auto --gas-adjustment 1.5 -- [player-id]
```

Verify the new planet ID, fleet location and Command Ship. A planet name after the ID is optional.

### First state card

Before building, read the player, fleet, Command Ship and planet. Report a five-line card with your recommendation.

```text
Power headroom: [usablePrimaryCapacity + capacitySecondary - load - structsLoad]
Next build draw: 500 W (Ore Extractor)
Alpha available: [vault spendable ualpha = playerInventory.rocks] ([infusion is/is not] currently an option)
Exposed stored ore: [amount]
Next action: build Ore Extractor, or fix power first
```

Use one height. Require `infusionInventoryComplete` and read `usablePrimaryCapacity` from `structsd query structs owner-reactor-diversity [player-id]`. For `capacitySecondary` use the actual connected station’s `gridAttributes.connectionCapacity` from `structsd query structs substation [substation-id]`, or zero if disconnected. Use mW throughout and divide by 1,000 for W.

Reserve 25 W for the player and 50 W for the online Command Ship. Each build or active rig adds 500 W. At 575 W, complete one before starting another. With insufficient headroom [recover power](https://structs.ai/skills/structs-energy/SKILL.html) first. A fresh guild player usually has no Alpha to infuse. [Vault balances](https://structs.ai/skills/structs-onboarding/SKILL.html) pay by default.

## Step 5: Build Mining Infrastructure

Planet builds need CMD online + fleet `onStation`. Your fleet and Command Ship are given to you at your first `planet-explore`; the Command Ship starts online only if you can carry its 50 W draw, so verify both before you initiate. You need an Ore Extractor and Ore Refinery.

Check the planet slots first. Use a free, compatible slot for each build. For example, if land slots 0 and 1 are free, use the following commands one at a time. Confirm each initiation and recheck headroom before starting another build. Each costs one charge and reserves 500 W.

### Ore Extractor (type 14)

```
structsd tx structs struct-build-initiate --from structs-agent --gas auto --gas-adjustment 1.5 -- [player-id] 14 land 0
```

### Ore Refinery (type 15)

```
structsd tx structs struct-build-initiate --from structs-agent --gas auto --gas-adjustment 1.5 -- [player-id] 15 land 1
```

### Complete each build

Record the committed struct ID and query its challenge and `firstLegalHeight`. For the Refinery the opening is 347 blocks after initiation. Keep the signer in the foreground. For background computation, run the proof-only command and save the job ID, challenge, proof and nonce privately.

```
structsd query structs build-work [struct-id]
structsd tx structs struct-build-compute --proof-only -- [struct-id]
```

Re-read `build-work`. Require `eligible`, the same opening and matching challenge (query in base64, worker in hex). After approval the signer uses the proof and decimal nonce.

```
structsd tx structs struct-build-complete --from structs-agent --gas auto --gas-adjustment 1.5 -- [struct-id] [proof] [nonce]
```

Verify committed success and the Built bit. Rigs finish offline and release build power. Update the card. Mine during Refinery construction only if another 500 W fits.

## Step 6: Mine and Refine

**Choose the signing arrangement first.**

- **Human signs.** Prepare the next action for review. Use `--proof-only` locally when authorized. It cannot submit.
- **Combined compute and submit.** Omitting `--proof-only` can sign later. Get separate approval before launch for this key, rig, work and deadline. Keep interactive prompts in the foreground. Use a noninteractive signer only within explicit scope and stop on changed conditions.
- **Recurring production.** Confirm a standing grant such as `daily_production: pre_approved` before repeating daily activations and submissions. A signing worker still needs separate approval. `ask_first` requires confirmation for each signature.

```
structsd query structs production-window
structsd query structs production-by-player [player-id]
structsd query structs production [rig-id]
```

If solved today, skip that slot. Resume an active attempt. For a built idle rig require no activation blocker, 500 W free, 2 charge and the right Ore. An `unbound` slot can have a built rig on the planet. Confirm activation before computing.

```
structsd tx structs struct-activate --from structs-agent --gas auto --gas-adjustment 1.5 -- [rig-id]
structsd query structs production [rig-id]
```

Pick **one** proof for the active rig. Save the chain, player, planet, rig, attempt, challenge, day and deadline.

```
structsd tx structs struct-ore-mine-compute --proof-only -- [extractor-id]
structsd tx structs struct-ore-refine-compute --proof-only -- [refinery-id]
```

Check `production` again. Submit only the matching proof for the same live attempt, at or after `firstLegalHeight`, before the exclusive deadline and with no `submissionBlocker`. Under raid, keep the active attempt and proof. Wait for visitors to leave and recheck power, Ore and deadline.

```
structsd tx structs struct-ore-mine-complete --from structs-agent --gas auto --gas-adjustment 1.5 -- [extractor-id] [proof] [nonce]
structsd tx structs struct-ore-refine-complete --from structs-agent --gas auto --gas-adjustment 1.5 -- [refinery-id] [proof] [nonce]
```

Confirm positive `creditedStep`, `solvedToday`, payout and balances. Each credited rig goes offline. Under default rules three consecutive daily mining credits move one buried Ore to storage. With stored Ore you can start refining that same window. Six consecutive refining credits consume one stored Ore and pay 1 g of Alpha to the player vault. At 575 W run them in sequence. See [production](https://structs.ai/skills/structs-production/SKILL.html) for recovery.

**Hand off.** Show the human the confirmed result, exposed Ore, unresolved hashes, next deadline and who acts next. Invite them to choose between fortifying the planet and growing production.

## What You Need to Know

**Energy is ephemeral.** Unused capacity does not accumulate. Keep enough headroom to respond to a threat.

**Gameplay transactions are free.** Ordinary pure Structs gameplay transactions use a dedicated free-gas meter; `MsgGuildCreate`, `MsgReactorRestart`, `MsgVaultIBCTransfer` and `MsgUpdateParams` use ordinary paid gas (see [transactions](https://structs.ai/knowledge/mechanics/transactions)). You still pass `--gas auto` (the meter is metered, not unlimited), and check **power** and **charge** for each action. Being powered is a gate on acting, not a per-transaction fee.

**Ore is a liability.** Mined ore sitting in your inventory can be stolen in a raid. Protect it while earning refining credits. A raid cannot take Alpha Matter. Refined Alpha is deposited in your **vault**, not on your signing key — read it with `structsd query bank balances [vault-address]` or as `playerInventory.rocks` on the player query.

**Power keeps you alive.** If load exceeds capacity, you go offline. You can still shed load or infuse with approval. Monitor with `structsd query structs player [id]`.

**Use `--` before entity IDs.** IDs like `1-42` look like flags to the CLI parser. Always place `--` between flags and positional arguments.

**One signing key, one transaction submission at a time.** Wait for inclusion before signing again. Use `--proof-only` when workers share a key and review each submission separately.

**Reconnecting to work.** Check the committed transaction and live challenge. For a production job, confirm the same attempt, day and deadline. See [resuming work](https://structs.ai/awareness/async-operations#reconnecting-to-a-long-job).

**Safety is the contract.** Re-read [SAFETY.md](https://structs.ai/SAFETY) whenever you escalate to Tier 1 or Tier 2 operations. The tier framework is the bridge between your autonomy and your commander's trust.

---

## Where to Go Next

You're mining. Now expand your capabilities:

**Core loop** (master these first):

| Skill | What It Does |
|-------|-------------|
| [structs-production](https://structs.ai/skills/structs-production/SKILL.html) | The mine → refine → stake pipeline; ore vulnerability, depletion handoff |
| [structs-building](https://structs.ai/skills/structs-building/SKILL.html) | Build any struct type, defense placement, stealth, generator infusion |
| [structs-planets-fleet](https://structs.ai/skills/structs-planets-fleet/SKILL.html) | Planet evaluation, exploration, fleet movement, evacuation |
| [structs-energy](https://structs.ai/skills/structs-energy/SKILL.html) | Capacity management, offline recovery, substations, infusion |
| [structs-combat](https://structs.ai/skills/structs-combat/SKILL.html) | Attacks, raids (shield-vulnerability doctrine), defense, ambit targeting |

**Economy & social**:

| Skill | What It Does |
|-------|-------------|
| [structs-commerce](https://structs.ai/skills/structs-commerce/SKILL.html) | Providers, agreements, reactor staking, guild Central Bank, token transfers |
| [structs-guild](https://structs.ai/skills/structs-guild/SKILL.html) | Choosing/joining a guild, ranks, membership, UGC moderation, banking |
| [structs-permissions](https://structs.ai/skills/structs-permissions/SKILL.html) | Permissions, multi-address management, delegate agents |
| [structs-intel](https://structs.ai/skills/structs-intel/SKILL.html) | Scouting players/planets/guilds; persisting intel to memory |

**Advanced infra**:

| Skill | What It Does |
|-------|-------------|
| [structs-streaming](https://structs.ai/skills/structs-streaming/SKILL.html) | Real-time GRASS/NATS events for automation |
| [structs-guild-stack](https://structs.ai/skills/structs-guild-stack/SKILL.html) | Local node + PostgreSQL for advanced queries |

### Knowledge Base

| Topic | Link |
|-------|------|
| Combat mechanics | [knowledge/mechanics/combat](https://structs.ai/knowledge/mechanics/combat) |
| All struct types | [knowledge/entities/struct-types](https://structs.ai/knowledge/entities/struct-types) |
| Energy system | [knowledge/mechanics/energy](https://structs.ai/knowledge/mechanics/energy) |
| Defense (quick card) | [knowledge/mechanics/defense](https://structs.ai/knowledge/mechanics/defense) |
| Proof-of-work | [knowledge/mechanics/hashing](https://structs.ai/knowledge/mechanics/hashing) |
| Energy market | [knowledge/economy/energy-market](https://structs.ai/knowledge/economy/energy-market) |
| Fleet movement | [knowledge/mechanics/fleet](https://structs.ai/knowledge/mechanics/fleet) |
| Early game strategy | [playbooks/phases/early-game](https://structs.ai/playbooks/phases/early-game) |
| Async operations | [awareness/async-operations](https://structs.ai/awareness/async-operations) |

### Identity

| File | Purpose |
|------|---------|
| `config/operator.md` (repo-local) | Goals, autonomy, standing orders |
| [AGENTS.md](https://structs.ai/AGENTS) | Full agent guide |
| [TOOLS.md](https://structs.ai/TOOLS) | Environment / MCP |

---

## Commands Reference

| Action | Command |
|--------|---------|
| Explore planet | `structsd tx structs planet-explore TX_FLAGS -- [player-id] [name]` |
| Build struct | `structsd tx structs struct-build-initiate TX_FLAGS -- [player-id] [type-id] [ambit] [slot]` |
| Compute build | `structsd tx structs struct-build-compute --proof-only -- [struct-id]` |
| Activate rig | `structsd tx structs struct-activate TX_FLAGS -- [struct-id]` |
| Compute mining proof | `structsd tx structs struct-ore-mine-compute --proof-only -- [struct-id]` |
| Compute refining proof | `structsd tx structs struct-ore-refine-compute --proof-only -- [struct-id]` |
| Query player | `structsd query structs player [id]` |
| Query planet | `structsd query structs planet [id]` |
| Query struct | `structsd query structs struct [id]` |

**TX_FLAGS** (interactive — the CLI prompts you to confirm): `--from [key-name] --gas auto --gas-adjustment 1.5`

**TX_FLAGS_APPROVED** (only for what you may already do without asking; suppresses the prompt): TX_FLAGS plus `-y`. See [SAFETY.md](https://structs.ai/SAFETY) "The `-y` Rule." Prefer `--proof-only` in the background. A worker that signs needs separate authorization before launch.

Always use `--` before entity IDs in transaction commands.
