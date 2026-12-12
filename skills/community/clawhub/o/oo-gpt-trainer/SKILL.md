---
name: oo-gpt-trainer
description: "GPT-trainer (gpt-trainer.com). Use this skill for ANY GPT-trainer request — reading, creating, updating, and deleting data. Whenever a task involves GPT-trainer, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "GPT-trainer"
  author: "OOMOL"
  version: "1.0.0"
  services: ["gpt_trainer"]
  icon: "https://static.oomol.com/logo/third-party/gpt_trainer.svg"
---

# GPT-trainer

Operate **GPT-trainer** through your OOMOL-connected account. This skill calls the `gpt_trainer` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected GPT-trainer. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "gpt_trainer" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "gpt_trainer" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `create_session` — Create a conversation session for an existing chatbot, optionally supplying initial variables. [write]
- `delete_session` — Delete a conversation session by UUID. [destructive]
- `get_chatbot` — Fetch one chatbot by UUID.
- `get_session` — Fetch one conversation session by UUID.
- `get_session_history` — Fetch a session's conversation history as a plain-text transcript.
- `list_chatbots` — List the chatbots belonging to the authenticated user.
- `list_messages` — List stored messages and citations in a conversation session.
- `list_sessions` — List a chatbot's sessions, optionally filtered by inclusive creation timestamps.
- `send_message` — Send a query to a session and collect the streamed reply as text. Use list_messages afterward for stored message details and citations. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change GPT-trainer state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — GPT-trainer is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/gpt_trainer
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- GPT-trainer homepage: https://gpt-trainer.com
- API documentation: https://guide.gpt-trainer.com/api-reference/api-key-setup
