---
name: oo-portfolio-optimizer
description: "Portfolio Optimizer (portfoliooptimizer.io). Use this skill for ANY Portfolio Optimizer request — searching and reading data. Whenever a task involves Portfolio Optimizer, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Portfolio Optimizer"
  author: "OOMOL"
  version: "1.0.0"
  services: ["portfolio_optimizer"]
  icon: "https://static.oomol.com/logo/third-party/portfolio_optimizer.png"
---

# Portfolio Optimizer

Operate **Portfolio Optimizer** through your OOMOL-connected account. This skill calls the `portfolio_optimizer` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Portfolio Optimizer. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "portfolio_optimizer" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "portfolio_optimizer" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `equal_risk_contributions` — Compute equal risk contribution portfolio weights with optional asset weight constraints.
- `equal_weighted` — Compute equal portfolio weights for the requested number of assets.
- `inverse_variance_weighted` — Compute portfolio weights inversely proportional to asset variances.
- `inverse_volatility_weighted` — Compute portfolio weights inversely proportional to asset volatilities.
- `market_capitalization_weighted` — Compute portfolio weights proportional to asset market capitalizations.
- `minimum_variance` — Compute minimum variance portfolio weights with optional asset, group and exposure constraints.

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Portfolio Optimizer state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Portfolio Optimizer is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/portfolio_optimizer
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Portfolio Optimizer homepage: https://portfoliooptimizer.io/
- API documentation: https://docs.portfoliooptimizer.io/
