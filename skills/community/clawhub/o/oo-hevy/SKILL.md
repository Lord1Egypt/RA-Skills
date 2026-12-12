---
name: oo-hevy
description: "Hevy (hevyapp.com). Use this skill for ANY Hevy request — reading, creating, and updating data. Whenever a task involves Hevy, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Hevy"
  author: "OOMOL"
  version: "1.0.0"
  services: ["hevy"]
  icon: "https://static.oomol.com/logo/third-party/hevy.svg"
---

# Hevy

Operate **Hevy** through your OOMOL-connected account. This skill calls the `hevy` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Hevy. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "hevy" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "hevy" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `create_body_measurement` — Record body measurements for a date. Fails when that date already has an entry. [write]
- `create_exercise_template` — Create a custom exercise. Hevy limits the number of custom exercises per account. [write]
- `create_routine` — Create a workout routine. Hevy limits the number of routines on free accounts. [write]
- `create_routine_folder` — Create a routine folder. The new folder is placed first and existing folders shift down. [write]
- `create_workout` — Log a completed workout with its exercises and sets. Weights are always in kilograms. [write]
- `get_body_measurement` — Get the body measurement entry for one date.
- `get_exercise_history` — List every logged set of one exercise across workouts, optionally within a date range.
- `get_exercise_template` — Get one exercise template by ID.
- `get_routine` — Get one routine with its planned exercises and sets.
- `get_routine_folder` — Get one routine folder by ID.
- `get_user_info` — Get the Hevy account's profile, preferred units, and Pro subscription status.
- `get_workout` — Get one workout with its exercises, sets, and media.
- `get_workout_count` — Get the total number of workouts logged on the account.
- `list_body_measurements` — List body measurement entries such as weight, body fat, and circumferences.
- `list_exercise_templates` — List built-in and custom exercises available on the account, to find the exercise template IDs workouts and routines need.
- `list_routine_folders` — List routine folders in display order.
- `list_routines` — List saved workout routines with their planned exercises and sets.
- `list_workout_events` — List workouts updated or deleted since a timestamp, newest first, to keep a local copy of the workout log in sync.
- `list_workouts` — List logged workouts, newest first, with their exercises and sets.
- `update_body_measurement` — Replace the body measurement entry for a date. Omitted measurements are cleared. [write]
- `update_routine` — Replace a routine's title, notes, folder, and planned exercises. [write]
- `update_workout` — Replace a logged workout's details, exercises, and sets. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Hevy state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Hevy is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/hevy
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Hevy homepage: https://www.hevyapp.com/
- API documentation: https://developers.hevy.com/docs
