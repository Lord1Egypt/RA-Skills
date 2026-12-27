---
name: vapor-trail
description: Price local Claude Code, Codex, and Antigravity JSONL transcripts across prompt-cache tiers in cents (fuel) and forecast 5-hour or weekly quota runway with the `trail` CLI.
---

# Vapor Trail

Use `trail` to price fresh input, cache reads, cache writes, and output without storing new prompt text in the index. The MIT-licensed binary runs on macOS and Linux.

## Core commands

1. **Sync local transcripts incrementally.** The default index at `$XDG_DATA_HOME/vapor-trail/trail.sqlite3` uses `0600` permissions. This command records metadata only for new exchanges. Text you saved earlier can persist.
   ```bash
   trail sync
   trail status --json
   ```

2. **Inspect priced fuel and monthly subscription multiples.** Trail uses `1 fuel = $0.01` at the bundled `models.dev` standard text rates.
   Replace `work` with your payer alias, `2026-12` with the month, and `200` with your monthly fee in US dollars.
   ```bash
   trail fuel
   trail list --since 2026-12-01 --limit 10
   trail fuel --account work --month 2026-12 --fee 200
   ```

3. **Group related exchanges and estimate the fuel for similar work.** Replace `EXCHANGE_ID` with an ID from `trail list`.
   ```bash
   trail task auth-refactor --kind feature --budget 150 --exchange EXCHANGE_ID
   trail task auth-refactor --outcome accepted --evidence https://github.com/ORG/REPO/pull/42
   trail estimate --kind feature --budget 150
   ```

4. **Forecast whether a planned run fits before a 5-hour or weekly quota reset.**
   The first command shows which quota windows have observations. Use `trail baseline` for published measurements. Replace `work` with your payer alias.
   ```bash
   trail accounts
   trail baseline
   trail forecast --account work --model claude-opus-5-5 --fuel 120
   ```

## Privacy and safety

- Never commit `trail.sqlite3` or `trail export --format exchanges` files into shared Git repositories or worktrees.
- Keep default metadata-only indexing with `trail sync`. Use `trail show EXCHANGE_ID --include-text` only when the local owner asks to inspect a specific exchange. The command can display previously saved text or read the local transcript on demand.
- Reference docs and interactive calculators: `https://vapor.town/blog/measuring-ai-subscription-subsidies` and `https://vapor.town/tools/agent-cost-calculator`.
