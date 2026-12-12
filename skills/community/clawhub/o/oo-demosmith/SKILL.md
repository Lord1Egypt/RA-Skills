---
name: oo-demosmith
description: "Demosmith (demosmith.ai). Use this skill for ANY Demosmith request — reading, creating, updating, and deleting data. Whenever a task involves Demosmith, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Demosmith"
  author: "OOMOL"
  version: "1.0.0"
  services: ["demosmith"]
  icon: "https://static.oomol.com/logo/third-party/demosmith.png"
---

# Demosmith

Operate **Demosmith** through your OOMOL-connected account. This skill calls the `demosmith` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Demosmith. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "demosmith" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "demosmith" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `answer_demo_question` — Answer the question a demo is waiting on (status input_required), using demo.input_request.id as request_id. Answers are single use. For login and verification_code requests, prefer sending a person the input_request.answer_url so the secret is typed into Demosmith directly. [write]
- `cancel_demo` — Cancel a demo that has not finished yet. [destructive]
- `check_demo_prompt` — Check a URL and task before creating a demo. It is free and creates nothing. Returns ready, needs_answers with questions, or not_feasible. Answer the questions by calling it again with check_id and answers, then pass check_id to create_demo.
- `create_demo` — Create and start a narrated demo video of a web product. Returns at once with status queued; the video usually takes 5 to 20 minutes, longer for long demos. The finished length uses the plan's AI minutes. The workspace Brand Kit is applied automatically. Fails with needs_answers or not_feasible when the task is unclear; run check_demo_prompt first to resolve that for free. [write]
- `create_webhook` — Add a webhook endpoint that receives signed demo events. Events are signed with the organization's signing secret, which is shown only on the Developers page. [write]
- `delete_webhook` — Delete a webhook endpoint. Its pending retries are dropped. [destructive]
- `get_account` — Get who the API key belongs to and what the plan has left, such as remaining AI minutes. Useful before creating several demos.
- `get_demo` — Get a demo's status, progress, any pending question and, once completed, fresh video links that expire after 2 hours.
- `get_webhook` — Get a webhook endpoint, including whether it was turned off after repeated failures.
- `list_demo_deliveries` — List the last 100 webhook deliveries of one demo's events, to webhook endpoints and to its callback_url, newest first.
- `list_demo_options` — List the languages, voices, tones, background music tracks and resolutions accepted by create_demo.
- `list_demos` — List the organization's demos, newest first.
- `list_webhook_deliveries` — List the last 100 deliveries to a webhook endpoint, newest first.
- `list_webhooks` — List the organization's webhook endpoints.
- `test_webhook` — Send a signed ping event to a webhook endpoint now and report how it answered. [write]
- `update_webhook` — Change a webhook endpoint's URL, events or description, or pause or turn it back on. [write]
- `wait_for_demo` — Poll a demo until it completes, fails, is canceled or needs an answer, or until the timeout. Polls at the pace Demosmith asks for. A whole demo usually takes longer than one call can wait, so call it again while timed_out is true.

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Demosmith state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Demosmith is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/demosmith
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Demosmith homepage: https://demosmith.ai
- API documentation: https://developers.demosmith.ai
