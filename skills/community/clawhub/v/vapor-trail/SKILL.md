---
name: vapor-trail
description: Price local Claude Code, Codex, and Antigravity JSONL transcripts across prompt-cache tiers in cents (fuel) and forecast 5-hour or weekly quota runway with the `trail` CLI.
---

# vapor-trail (Local Agent Usage & Quota Forecasts)

Use the `trail` CLI (`vaportown/vapor-trail`, Python 3.9+, zero third-party packages, MIT) to measure local Claude Code, OpenAI Codex CLI, and Google Antigravity token spend across fresh input, cache reads, cache writes, and output without storing prompt text on disk.

## Core Commands

1. **Sync local transcripts incrementally** (writes metadata only to `$XDG_DATA_HOME/vapor-trail/trail.sqlite3` with `0600` owner-only permissions; prompts and answers remain `NULL` on disk):
   ```bash
   trail sync
   trail status --json
   ```
2. **Inspect priced fuel (`1 fuel = $0.01` at pinned `models.dev` standard text rates) and monthly subscription subsidy multiples:**
   ```bash
   trail fuel
   trail list --since 2026-12-01 --limit 10
   trail fuel --account work --month 2026-12 --fee 200
   ```
3. **Group exchanges into tasks and estimate similar future tasks:**
   ```bash
   trail task auth-refactor --kind feature --budget 150 --exchange <exchange-id>
   trail task auth-refactor --outcome accepted --evidence https://github.com/ORG/REPO/pull/42
   trail estimate --kind feature --budget 150
   ```
4. **Forecast whether a planned run fits before a 5-hour or weekly quota reset:**
   ```bash
   trail accounts
   trail baseline
   trail forecast --account work --model claude-opus-5-5 --fuel 120
   ```

## Privacy & Safety Rules

- Never commit `trail.sqlite3` or `trail export --format exchanges` files into shared Git repositories or worktrees.
- Keep default metadata-only indexing (`trail sync` without `--include-text`); use `trail show <exchange-id> --include-text` only when the local owner explicitly asks to inspect a specific exchange on demand.
- Reference docs and interactive calculators: `https://vapor.town/blog/measuring-ai-subscription-subsidies` and `https://vapor.town/tools/agent-cost-calculator`.
