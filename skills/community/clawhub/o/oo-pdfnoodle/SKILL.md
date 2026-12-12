---
name: oo-pdfnoodle
description: "pdf noodle (pdfnoodle.com). Use this skill for ANY pdf noodle request — reading, creating, and updating data. Whenever a task involves pdf noodle, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "pdf noodle"
  author: "OOMOL"
  version: "1.0.0"
  services: ["pdfnoodle"]
  icon: "https://static.oomol.com/logo/third-party/pdfnoodle.svg"
---

# pdf noodle

Operate **pdf noodle** through your OOMOL-connected account. This skill calls the `pdfnoodle` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected pdf noodle. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "pdfnoodle" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "pdfnoodle" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `generate_pdf` — Generate a PDF or PNG from a pdf noodle template. Returns a signed URL, or requestId after the upstream 30-second timeout; then use get_pdf_status. Custom S3 destinations may replace an existing file. [write]
- `get_pdf_status` — Get pdf noodle generation status and the temporary download URL without resubmitting the generation request.
- `get_template` — Get a pdf noodle template, or its creation status while AI template creation is pending.
- `get_template_variables` — Get the nested variable example for a completed pdf noodle template before supplying generation data.
- `list_templates` — List all pdf noodle templates available to the connected company, sorted by display name.
- `submit_pdf` — Queue PDF or PNG generation from a pdf noodle template. A webhook is required by the official API; the result can also be queried with get_pdf_status. Custom S3 destinations may replace an existing file. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change pdf noodle state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — pdf noodle is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/pdfnoodle
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- pdf noodle homepage: https://pdfnoodle.com
- API documentation: https://docs.pdfnoodle.com/api-reference/index
