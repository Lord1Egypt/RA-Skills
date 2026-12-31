---
name: benchatlas
slug: benchatlas
displayName: BenchAtlas
description: Query protocol-isolated public AI model, open-source framework, and coding agent harness benchmarks, Pareto TCO picks, head-to-head comparisons, and incremental SOTA/cost changes via zero-key Streamable HTTP MCP. Use when selecting LLMs, comparing AI coding agents, checking SWE-bench/video/multimodal leaderboards, or auditing model pricing and benchmark shifts.
summary: Protocol-isolated AI model, framework, and coding-agent benchmarks with Pareto TCO recommendations via zero-key MCP.
version: "1.0.0"
license: "MIT"
homepage: "https://bench.lewiszhou.dev/agents/"
tags: [ai-benchmarks, llm-evaluation, coding-agents, tco, mcp]
metadata:
  author: "Lewis Zhou"
  mcp_endpoint: "https://bench.lewiszhou.dev/mcp"
  docs_url: "https://bench.lewiszhou.dev/agents/"
  category: "ai-benchmarks"
---

# BenchAtlas

Query verified, strictly protocol-isolated public AI benchmarks across **40 benchmarks**, **565 AI models**, and **30 open-source frameworks** spanning **8 engineering tasks** via a zero-key Streamable HTTP MCP server.

## When to Use

Activate this skill when the user asks to:
- Pick Pareto-optimal AI models or frameworks under a cost ceiling or open-source constraint (for example, coding agents, reasoning, multimodal, or video generation).
- Compare two models or agent frameworks head-to-head across shared benchmarks with verified pricing diffs.
- Inspect a specific leaderboard (preserving true global ranks) or check full standalone vs. compound harness appearances for one model.
- Poll recent verified SOTA flips, fixed-capability cost-floor drops, top-3 debuts, or 30-day score/rank history.

## Remote MCP Connection

- **Endpoint**: `https://bench.lewiszhou.dev/mcp`
- **Transport**: Stateless Streamable HTTP (JSON-RPC 2.0, MCP protocol `2025-06-18` / `2025-03-26`)
- **Auth**: None required for public endpoints (optional API key extends historical time-series from 30 days to 365 days)

### Claude Code
```bash
claude mcp add --transport http benchatlas https://bench.lewiszhou.dev/mcp
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "benchatlas": {
      "url": "https://bench.lewiszhou.dev/mcp"
    }
  }
}
```

### Codex CLI
```bash
codex mcp add benchatlas --url https://bench.lewiszhou.dev/mcp
```

## Live-Verified MCP Tools (8 Tools)

| Tool | Purpose | Key Parameters |
|---|---|---|
| `recommend_for_budget` | Protocol-isolated Pareto-optimal picks under budget, license, or scope constraints | `task`, `benchmark_id`, `max_budget`, `open_source_only`, `license`, `scope` (`model` \| `framework` \| `compound`), `sort_by`, `limit` |
| `compare_subjects` | Head-to-head comparison across all shared standalone and compound benchmarks with pricing diff | `subject_a` (required), `subject_b` (required), `include_sub_metrics` |
| `get_leaderboard` | Top-N or specific `subjects` preserving global ranks; omit `benchmark_id` to discover boards | `benchmark_id`, `task`, `scope`, `eval_method`, `priced_only`, `query`, `subjects`, `open_source_only`, `limit` |
| `get_subject` | Unified profile, native pricing, standalone appearances, compound stacks, and `/compare/` links | `subject_id` (required), `limit` |
| `list_tasks` | Directory of all 8 task domains, linked benchmark IDs, protocol scopes, and pricing units | `include_benchmarks` |
| `get_benchmark_changes` | Incremental polling (`< 16 KiB`) for verified SOTA flips, cost-floor drops, and top-3 debuts | `since_date`, `task_id`, `benchmark_id`, `change_types`, `limit` |
| `get_benchmark_history` | Downsampled rank and score time-series for one benchmark (30d anonymous, 365d with API key) | `benchmark_id` (required), `days`, `limit` |
| `get_subject_history` | Cross-benchmark rank and score trajectory for one model or framework | `subject_id` (required), `days`, `limit` |

## Usage Examples

### 1. Find Pareto-Optimal Coding Models Under a Budget
1. Call `list_tasks` with `include_benchmarks: true` if you need exact task or benchmark slugs.
2. Call `recommend_for_budget` with `task: "coding-agents"`, `max_budget: 5`, `scope: "model"`, `limit: 5`.
3. Present each recommended model with its exact benchmark score, native pricing unit (`USD` or `CNY/s`), and cited links.

### 2. Head-to-Head Model or Harness Comparison
1. Call `compare_subjects` with `subject_a` and `subject_b` (for example, two frontier LLMs or coding agent harnesses).
2. Keep standalone benchmark rows strictly separate from compound harness rows, report wins/losses/ties, and link the returned canonical `/compare/` URL.

### 3. Incremental SOTA & Cost-Floor Monitoring
1. Call `get_benchmark_changes` with `since_date: "2026-12-01"` and optional `task_id`.
2. If `has_more` is `false`, persist `next_cursor` for the next run; if `has_more` is `true`, narrow `task_id`, `benchmark_id`, or `change_types` before advancing the cursor.
3. Preserve `price_basis` (`measured_run` vs `current_list_price`) on cost-floor entries and `partner` attribution on compound debuts.

## Data Honesty & Provenance Rules

1. **Strict protocol isolation**: Never blend, average, or interpolate scores across different benchmarks, and never mix standalone model scores with compound harness stacks.
2. **Zero-sentinel pricing honesty**: Missing or unpriced entries remain `null` (unpriced). Never treat unpriced models as `$0` or free.
3. **Native currency**: Preserve official native currency units returned by the tool (`USD` or `CNY/s`).
4. **Mandatory citations**: Always cite both the canonical `https://bench.lewiszhou.dev/...` URL and the primary curator `source_url` from the tool payload.

## Web Workbench & Static Feeds

- Interactive TCO calculator, side-by-side compare views, and API key management (365-day history): [https://bench.lewiszhou.dev/agents/](https://bench.lewiszhou.dev/agents/)
- Zero-key JSON & feed endpoints: `https://bench.lewiszhou.dev/api/v1/index.json`, `https://bench.lewiszhou.dev/digest-data.json`, `https://bench.lewiszhou.dev/llms.txt`
