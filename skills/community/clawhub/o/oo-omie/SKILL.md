---
name: oo-omie
description: "Omie (omie.com.br). Use this skill for ANY Omie request — reading, creating, updating, and deleting data. Whenever a task involves Omie, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Omie"
  author: "OOMOL"
  version: "1.0.0"
  services: ["omie"]
  icon: "https://static.oomol.com/logo/third-party/omie.svg"
---

# Omie

Operate **Omie** through your OOMOL-connected account. This skill calls the `omie` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Omie. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "omie" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "omie" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `create_customer` — Create an Omie customer or supplier. Use tags such as Cliente or Fornecedor to classify the record. [write]
- `create_product` — Create an Omie product with a stable external integration code and SKU. [write]
- `delete_customer` — Delete an Omie customer or supplier identified by ID or integration code. [destructive]
- `delete_product` — Delete an Omie product by ID, integration code or SKU. [destructive]
- `get_customer` — Get an Omie customer or supplier by ID or integration code.
- `get_product` — Get an Omie product by ID, integration code or SKU. Use the inventory API through proxy for stock balances.
- `list_customers` — List and search Omie customers and suppliers by name, tax ID, tags or modification date, with explicit pagination.
- `list_products` — List and search the full Omie product catalog by description, SKU, family or modification date, with explicit pagination.
- `update_customer` — Update an existing Omie customer or supplier. Inactive records must first be reactivated in Omie. Integration code takes precedence when both identifiers are supplied. [write]
- `update_product` — Update an existing Omie product by ID or integration code. Send bloqueado explicitly to preserve a blocked product. This does not update inventory. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Omie state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Omie is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/omie
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Omie homepage: https://www.omie.com.br/
- API documentation: https://api.omie.com.br/docs
