---
name: model-inventory
description: >-
  Find out which AI coding CLIs (claude, codex, gemini, copilot, opencode, qwen, ollama) are installed on this machine, whether each account is active, and which models are usable right now, cached in ~/.claude/model-inventory.json with role-to-model routing chains (planner/coder/scout/reviewer/fixer) that goal-runner, autopilot, task-executor and coordinator read when they assign models to sub-agents. Use this skill whenever the user says "scan available models", "which models can I use", "what AI CLIs are installed", "refresh the model inventory", "is fable available", "check my model access", or "/model-inventory" — even if they don't name the skill. Not for picking a model mid-task (consumers read the cached file, they don't rescan).
---

# Model Inventory

Finds the AI CLIs on this machine and the models each can use right now, and writes a role-to-model routing table that other skills read when they spawn sub-agents.

## Evidence tiers

| Tier | How | Cost | Proves |
|---|---|---|---|
| 1 `installed` | `scripts/scan.sh`: `command -v` + `--version` | zero tokens | the binary exists |
| 2 `likely-authenticated` | scan.sh credential heuristics (file/env *names*, never values) | zero tokens | credentials exist, not that the account is active or the plan covers a model |
| 3 `verified` | one live probe per model ([references/cli-registry.md](references/cli-registry.md)) | a few tokens per model | account active and model on the plan |

A model status not observed from a live probe is `unverified`, because an expired subscription or a model missing from the plan looks fine until tier 3. Record the evidence with the status: `fable: verified — probe replied "ok"`, or `fable: unavailable — "Error: model not available on your plan"`.

## Workflow

1. **Scan (tiers 1–2).** Run `scripts/scan.sh` (bash; Git Bash, macOS, Linux) and show the per-CLI result.
2. **Probe (tier 3),** unless the user said "quick scan". For each installed CLI, run the registry's probe command once per seed model (claude: all four aliases; other CLIs: `default` only) and classify it with the table there as `verified` / `unavailable` / `blocked-by-auth` / `quota-exhausted` / `unknown`.
   - A login error sets the CLI's `auth.status` to `unauthenticated` and all its models to `blocked-by-auth`, with the error line quoted.
   - A timeout is `unknown`, not `unavailable`, so a flaky network doesn't delete a model from every chain.
   - Retry once, only after changing one named thing. After a second failure, record `unknown` with the quoted error and move on.
   - Ollama needs no probe; `ollama list` already verified its models.
3. **Build the routing table** from the probe results, using the rules below.
4. **Write `~/.claude/model-inventory.json`** and report a per-CLI table (version, auth status, each model's status with evidence), what was probed and what was assumed, and the probe cost if the CLIs reported it. With zero usable CLIs, write the file anyway, so consumers can tell an empty result from a missing one.

Never write a credential value into the evidence or the report; name the signal ("env OPENAI_API_KEY is set"). Never run a login flow. Report the inactive account and the command that would restore it, and leave the login to the user.

## Routing rules

`routing.agent_tool` holds fallback chains of claude aliases only (haiku/sonnet/opus/fable), because sub-agents spawned with the Agent tool use the current session's auth and dated model ids go stale. Start from these chains and delete any alias whose probe said `unavailable` or `blocked-by-auth`; never reorder:

```json
{
  "planner":         ["fable", "opus", "sonnet"],
  "coder":           ["sonnet"],
  "coder_high_risk": ["fable", "opus", "sonnet"],
  "scout":           ["haiku", "sonnet"],
  "reviewer":        ["opus", "sonnet"],
  "fixer":           ["sonnet"]
}
```

The strongest model is kept for planning, high-risk coding and review rather than mechanical work. `routing.bash_workers` lists the non-claude CLIs whose `default` probe verified, plus Ollama models with their evidence. These are candidates for shell-invoked delegation, not Agent-tool spawns, and the consumer decides whether a local model is good enough.

## Consumption contract

**File:** `~/.claude/model-inventory.json`. Top level: `schema`, `generated_at` (UTC ISO), `platform`, `probed` (bool), `clis[]` (name, installed, path, version, `auth{status,evidence}`, invocation, optional `default_model{id,evidence}` from the CLI's local config, `models[]{id,status,evidence}` where a `default` entry carries `resolved_id` when the probe banner showed what ran), `routing{agent_tool, bash_workers}`.

**Consumers:**

- Take the first entry of a role's chain not marked `unavailable`/`blocked-by-auth`/`quota-exhausted` and pass it as the Agent tool's `model`. Pass bare aliases only and skip any other value.
- Treat the file as absent when it is missing, unparseable, older than 7 days by `generated_at`, or has `probed: false`: spawn with no model override and optionally suggest rerunning this skill. A stale inventory never blocks work.
- May invoke this skill once at kickoff to rebuild a missing or stale file, and may rerun `scripts/scan.sh` at any time. They never probe mid-run (a model failure there is handled by the chain) and never write the file themselves.

To cover another CLI, follow "Adding a CLI" in [references/cli-registry.md](references/cli-registry.md).
