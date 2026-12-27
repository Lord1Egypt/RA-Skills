---
name: golemetry-mcp
description: Query Golemetry's paid MCP server for AI football predictions, best bets, accumulators, match analysis, results and the robot ledger.
---

# Golemetry MCP

Use this skill when the user asks for football predictions, best bets,
accumulators, match analysis, model form/results, or Golemetry's robot
performance and the Golemetry MCP server is connected.

## Connection

- MCP endpoint: `https://golemetry-mcp.nexumbra.eu/mcp` (Streamable HTTP, JSON-RPC 2.0).
- Requires a paid Golemetry MCP API key (`gmc_live_...`).
- Send `Authorization: Bearer <key>` (or `x-api-key: <key>`).
- If the server is not configured, tell the user to add it with their key; never
  invent or reuse a key. Discovery (`initialize`, `tools/list`) works without a key.

## Tools and when to use them

- `golemetry_get_predictions` — today's or a date's matches, model pick, 1X2/over-under/BTTS probabilities, confidence, analysis, result. Use for "what does the model say about today", fixtures, probabilities.
- `golemetry_best_bets` — ranked value candidates with odds, probability, edge and risk. Use for "best bet / best value today".
- `golemetry_build_accumulator` — valid 2–10 leg accumulators built only from real candidate bets, targeting odds (e.g. 2.5) or leg count. Use for "build me a safe accumulator".
- `golemetry_analyze_match` — analysis of one match (probable result, form, H2H, injuries/news). Provide `match_id` or `home_team` + `away_team`, optionally `date`.
- `golemetry_ask` — natural-language football assistant grounded in stored Golemetry facts. Use for open questions that don't fit a specific tool.
- `golemetry_results` — finished results and whether the model's pick was right. Use for "how did yesterday go".
- `golemetry_bot_ledger` — Golemetry robot's own bankroll/bets over a date range. Use for "how is the robot doing".
- `golemetry_usage` — remaining quota for the active key.

## Rules

1. Always call the tool for current facts. Never invent odds, probabilities, picks, results or injuries; quote the returned values and include dates.
2. Present odds/probabilities clearly, plus the model's `rationale` when useful. State that outputs are model estimates, not guarantees or betting advice (18+ · Gamble responsibly).
3. Never place bets or claim to place bets. If asked for automation, explain that Golemetry MCP is the data/decision layer; execution needs a separate user-controlled executor (e.g. exchange API) with bankroll/risk limits.
4. If a tool returns a quota/auth error, surface the exact message and stop calling paid tools until the user fixes access.
5. Prefer `golemetry_build_accumulator` over inventing combos; it enforces distinct matches and real candidate legs.
6. Keep answers concise: lead with the recommendation, then legs/odds/probability and key reasoning.
