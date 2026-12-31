---
name: signallens
slug: signallens
displayName: SignalLens
description: Query verified competitor pain points, pricing cliffs, and real user switching triggers across 6 public dossiers (272 primary citations from Hacker News, GitHub Issues, official developer forums, official pricing pages, and 1-3 star customer reviews) via the SignalLens zero-key Streamable HTTP MCP server. Use before writing product specs, landing pages, battlecards, or positioning copy for AI coding tools, B2B SaaS, or consumer hardware.
summary: Verified competitor pain points, pricing cliffs, and switching triggers across public evidence dossiers via zero-key MCP.
version: "1.0.0"
license: "MIT"
homepage: "https://lens.lewiszhou.dev/agents"
tags: [competitive-intelligence, customer-research, positioning, battlecards, pricing, mcp]
metadata:
  author: "Lewis Zhou"
  mcp_endpoint: "https://lens.lewiszhou.dev/mcp"
  docs_url: "https://lens.lewiszhou.dev/agents"
  category: "competitive-intelligence"
---

# SignalLens

Query verified, source-linked competitor pain points, pricing cliffs, and real switching triggers across **6 published public competitor dossiers** (**272 verified primary citations** spanning Hacker News, GitHub Issues, official developer forums such as the Official Cursor Forum, official pricing pages, and verified 1-3 star customer reviews) via a zero-key Streamable HTTP MCP server.

## When to Use

Activate this skill when the user asks to:
- Ground a product spec, PRD, landing page, or positioning wedge in real, cited competitor friction instead of generic claims.
- Inspect developer or buyer switching triggers across AI coding agents/IDEs (`Claude Code`, `Cursor`, `OpenAI Codex CLI`, `Windsurf`, `GitHub Copilot`, `Zed`), B2B SaaS (`Crayon`, `Loopio`, `Gamma`), or cross-border ecommerce hardware (`Anker MagGo`).
- Build a sales battlecard with severity-ranked pain-point clusters, pricing cliffs, and verbatim source-linked evidence (`EV_ID` + `source_url`).
- Compare overlapping switching triggers and underserved buyer jobs across 2 to 4 competitor categories.

## Remote MCP Connection

- **Endpoint**: `https://lens.lewiszhou.dev/mcp`
- **Transport**: Stateless Streamable HTTP (JSON-RPC 2.0, MCP protocol `2025-11-25` / `2025-06-18` / `2025-03-26`)
- **Auth**: None required (strictly read-only public dossiers; private workspaces are isolated; `<= 16 KiB` response cap)

### Claude Code
```bash
claude mcp add --transport http signallens https://lens.lewiszhou.dev/mcp
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "signallens": {
      "url": "https://lens.lewiszhou.dev/mcp"
    }
  }
}
```

### Codex CLI
```bash
codex mcp add signallens --url https://lens.lewiszhou.dev/mcp
```

## Live-Verified MCP Tools (3 Public Read-Only Tools)

| Tool | Purpose | Key Parameters |
|---|---|---|
| `list_competitor_dossiers` | List all verified public competitor teardowns with citation counts, tracked competitors, categories, and canonical dossier URLs | `track` (`ai_saas_overseas` \| `cross_border_ecom`) |
| `get_competitor_pain_points` | Return structured pain-point clusters, severity scores, positioning wedges, pricing cliffs, and verbatim source-linked quotes from public forums, issues, pricing docs, and reviews | `slug` (required), `theme`, `max_quotes_per_theme` |
| `compare_switching_triggers` | Compare recurring switching triggers, underserved buyer jobs, and overlapping friction categories across 2 to 4 public dossiers | `slugs` (required array of 2-4 dossier slugs) |

## Currently Published Public Dossiers (6)

- `claude-code-alternatives`: Claude Code Alternatives & Real Developer Switching Triggers (41 verified citations: GitHub Issues, Hacker News, official pricing)
- `cursor-alternatives`: Cursor Alternatives & Real Developer Switching Triggers (41 verified citations: Official Cursor Forum, Hacker News, GitHub Issues, official pricing)
- `crayon-alternatives`: Crayon Alternatives & Real 1-3 Star User Complaints (48 verified citations)
- `loopio-alternatives`: Loopio Alternatives & Real 1-3 Star User Complaints (47 verified citations)
- `anker-magsafe-power-bank-reviews`: Anker MagGo Alternatives & Real 1-3 Star Buyer Complaints (47 verified citations)
- `gamma-app-alternatives`: Gamma App Alternatives & Real 1-3 Star User Complaints (48 verified citations)

## Usage Examples

### 1. Pull Developer Switching Triggers for AI Coding Tools
1. Call `list_competitor_dossiers` with `track: "ai_saas_overseas"` to confirm current dossier slugs and verification dates.
2. Call `get_competitor_pain_points` with `slug: "cursor-alternatives"` or `slug: "claude-code-alternatives"`.
3. Extract top severity-ranked clusters (for example, pricing predictability or reliability friction) with exact `EV_ID` and `source_url` citations.

### 2. Cross-Dossier Positioning & Battlecard Comparison
1. Call `compare_switching_triggers` with `slugs: ["claude-code-alternatives", "cursor-alternatives"]`.
2. Synthesize shared buyer friction vs. differentiated positioning wedges for landing page copy or sales battlecards.

## Evidence Honesty Rules

1. **Preserve every citation**: Always include the returned `EV_ID` and `source_url` when quoting customer or developer evidence.
2. **Respect source diversity**: Public dossiers combine multiple primary evidence channels depending on track (Hacker News, GitHub Issues, official product forums, official pricing documentation, and verified 1-3 star customer reviews). Never mislabel developer-forum or GitHub Issue evidence as star-rated reviews when `rated_low_star_quotes` is `0`.
3. **Never fabricate unavailable metrics**: Never invent star ratings, review percentages, or competitor prices marked `not_available`.

## Custom Research Workspace

- Need a custom competitor dossier not yet in the public library? Run a free 4-competitor pre-flight or unlock full evidence workspaces at [https://lens.lewiszhou.dev/agents](https://lens.lewiszhou.dev/agents) (or [https://lens.lewiszhou.dev/en](https://lens.lewiszhou.dev/en)).
