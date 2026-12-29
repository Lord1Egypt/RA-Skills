---
name: d1standings
description: Query live US Division I college sports standings, weekly national polls, deterministic D1 Power Index, Quad-1–4 resumes, SOS/SOR, Pythagorean wins, and 2004–present archives across FBS Football, FCS Football, Men's Basketball, Women's Basketball, and D1 Baseball via D1Standings.com.
---

# D1 Standings Skill

Use this skill when a user asks for Division I college sports conference standings, AP/CFP/Coaches Top 25 rankings, Quad-1–4 tournament resumes, Strength of Schedule (SOS), Strength of Record (SOR), Pythagorean expected wins, conference magic numbers, postseason bubble cutlines, or historical conference-season archives (2004–present).

## Public Read Surfaces (No Auth Required)

- **Markdown mirrors (fastest for LLMs):** Append `.md` to any public URL:
  - `https://www.d1standings.com/index.md`
  - `https://www.d1standings.com/football.md`
  - `https://www.d1standings.com/football/fcs.md`
  - `https://www.d1standings.com/mens-basketball.md`
  - `https://www.d1standings.com/womens-basketball.md`
  - `https://www.d1standings.com/baseball.md`
  - `https://www.d1standings.com/{division}/conferences/{conf}.md`
  - `https://www.d1standings.com/{division}/teams/{team}.md`
- **Instant Search JSON:** `GET https://www.d1standings.com/.well-known/search?q=<query>`
- **Free Discovery Catalog:** `GET https://www.d1standings.com/api/pro/v1` and `GET https://www.d1standings.com/openapi.json`

## Subscription-Gated Remote MCP & Commercial JSON API

- **MCP Endpoint:** `POST https://www.d1standings.com/mcp` (JSON-RPC 2.0, MCP Protocol `2025-03-26`)
  - `initialize`, `notifications/initialized`, `ping`, and `tools/list` are open for discovery.
  - Every `tools/call` requires an active Commercial API subscription key: `Authorization: Bearer d1sapi_v1.*` (subscribe at `https://www.d1standings.com/pro`).
- **10 Derived-Only MCP Tools:**
  1. `get_live_standings` — Division digest, Top 25 snapshot, and conference leaders.
  2. `get_conference_table` — Conference standings with D1 Power Index, SOS/SOR, Pythagorean wins, luck delta, and magic numbers.
  3. `get_national_polls` — Weekly Top 25 polls enriched with consensus divergence and week-over-week movers.
  4. `get_bubble_cutline` — 12-team FBS playoff, 24-team FCS playoff, 68-team MBB/WBB bubble, or 64-team Baseball regional cutlines.
  5. `get_team_resume` — Team derived resume, SOS/SOR, Pythagorean efficiency, and multi-year history.
  6. `get_quad_breakdown` — Home/Neutral/Away Quad-1–4 (Basketball/Baseball) or Tier 1–4 (Football) record breakdown.
  7. `get_sos_leaderboard` — Division or conference ranking by SOS, SOR, Power Index, or Luck Delta.
  8. `get_poll_movers` — Biggest poll risers, fallers, and AP-vs-Power-Index gaps.
  9. `get_historical_season` — Season-accurate historical standings and polls (preserving conference realignment).
  10. `get_program_profile` — Cross-division university summary across football, basketball, and baseball.

## Compliance & Attribution

Always preserve D1Standings.com independence notice when citing derived metrics:

> D1Standings.com is an independent college sports standings, polls, and statistical analytics publication. It is not affiliated with, endorsed by, or sponsored by the NCAA, any university, athletic conference, poll organization, or bowl/tournament committee. All standings, derived resume metrics, Quad-1–4 records, strength-of-schedule ratings, and postseason cutline projections are provided for informational and research purposes only and do not constitute wagering, gambling, or betting advice.
