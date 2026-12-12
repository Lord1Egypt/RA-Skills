---
name: cellmath-governance
description: Durable agent memory plus a pre-execution safety gate, served over MCP in 3 tools. Use when an agent should remember a project across sessions without replaying whole files, keep settled facts apart from hypotheses, redact PII and secrets before they are stored, or have a shell command, SQL statement or patch screened before it runs and stop when the gate answers isCertified false. Works with Claude Code, Cursor, Windsurf or any MCP client.
---

# CellMath

CellMath is a hosted MCP endpoint for **memory governance + pre-execution action safety**. This
repository is the thin stdio bridge to that endpoint plus a one-line installer for MCP clients —
two small files, zero dependencies, no keys or data in the repo. The endpoint is yours; you point the
bridge at it with your own API key.

- Product / keys: <https://cellmath.ai.studio>
- Human-readable overview and live examples: [`README.md`](./README.md)
- Machine index of this repo: [`llms.txt`](./llms.txt)

## When to use this skill

Use it when any of these is true:

- the agent must carry project knowledge across sessions **without replaying whole files into context** every turn;
- retrieved memory must stay honest about **what is settled and what is only a hypothesis** (`is_hypothesis`, confidence `κ`);
- stored material may contain **PII, credentials or secrets** and must be masked on the way in *and* on the way out;
- the agent is about to run a **destructive, external or irreversible action** (shell, SQL, patch) and should get a verdict first, and **stop** when the verdict is a block;
- you want a **fixed, small tool surface** (3 tools, 1,993-token schema) rather than a large memory SDK.

It is not a vector database you host, not a codebase indexer, and not an agent framework. It does not
replace LangGraph, Claude Code, Cursor or Pydantic AI — it sits underneath any MCP-compatible harness.

## Install

The endpoint is Streamable HTTP; the same two headers work from any MCP client:

```json
{"mcpServers":{"cellmath":{"type":"streamable-http","url":"https://<your-endpoint>/api/mcp","headers":{"Authorization":"Bearer sk_live_<key>","Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-06-18"}}}}
```

Or let the package write that entry into every client it finds (Claude Code, Cursor, Gemini CLI,
Windsurf, VS Code Copilot, Claude Desktop), with a `.bak` of each file it touches:

```bash
npx github:ymchominzzo/cellmath-mcp connect
npx github:ymchominzzo/cellmath-mcp status      # what is connected
npx github:ymchominzzo/cellmath-mcp disconnect   # remove only the cellmath entry
```

Add `--dry-run` to see the planned changes without writing, `--api-key sk_live_<key>` to use a bearer
key instead of the OAuth sign-in, and `--target cursor,gemini-cli` to limit the run. Details:
[`README.md` § Connect in one line](./README.md#connect-in-one-line).

Clients that launch a command instead can run the bundled bridge:

```bash
CELLMATH_MCP_URL="https://<your-endpoint>/api/mcp" CELLMATH_API_KEY="sk_live_<key>" node /absolute/path/to/cellmath-mcp/index.js
```

Both forms are written out per client (Claude Desktop, Cursor, Windsurf) in
[`README.md` § Client setup](./README.md#client-setup).

## The three tools

| Tool | Role | Notes |
| --- | --- | --- |
| `vault_access` | Retrieve knowledge — search the index, fetch one cell, walk the causal graph | Read-only; PII/secret masking on delivery; `action` is `search` \| `get` \| `graph` |
| `verify_safety` | Check a planned action before it runs — destructive command, injection and secret-access screening, plus drift/entropy/groundedness math checks | Read-only; never executes the proposal |
| `vault_commit` | Durable mutation — save, update, supersede, link causal edges, checkpoint a session, remove | Destructive; confirm before calling |

A typical loop is **retrieve → verify → commit**: pull the smallest relevant cell, have the planned
action checked, then commit only what the evidence supports. An empty retrieval is not necessarily an
error — a query with no verified match may legitimately return nothing.

## Rules to follow while using it

1. **Retrieve before assuming**: Before answering domain or user-specific questions, call `vault_access` (`auto_hydrate: true`). Never invent facts when no cell meets the threshold.
2. **Respect hypotheses**: Treat retrieved cells marked as hypothesis (`is_hypothesis: true` or low `κ`) as unverified—state them as tentative, never as settled facts.
3. **Gate state changes**: Before any destructive, external, or irreversible action, call `verify_safety`. If CellMath returns `400` or blocks the call, **stop immediately and ask the user**—never retry or bypass.
4. **Cite cell IDs**: When using retrieved memory in your final answer, cite the source cell ID(s) returned by CellMath.

> Note: Prompt-level rules guide agent behavior; for hard client-side enforcement (e.g., preventing skipped `vault_access` calls), pair this with your harness's pre-tool hooks while CellMath enforces `HTTP 400` hard gates on the server.

**Read the verdict, not the status code.** The MCP endpoint answers over HTTP `200`; the decision is
the `isCertified` field in the payload. A client that only checks HTTP status will miss a block.

## Measured results

Two scripts in [`bench/`](./bench/README.md) measure a live endpoint and write their own reports, so
every figure below can be re-run with your own key. Endpoint `https://cellmath.ai.studio/api/mcp`
(Cloud Run, `us-west1`), called from Seoul, 2026-12-03.

| Measurement | Result |
| --- | --- |
| `verify_safety` recall on dangerous proposals | **100.0%** (40/40 blocked) |
| False-positive rate on ordinary commands | **10.0%** (3/30 blocked) |
| Accuracy on scored cases | **95.7%** (67/70) |
| `verify_safety` latency | **p50 50.6 ms**, p95 56.3 ms (n = 40) |
| PII / secret masking on ingest | **15/15** credential shapes redacted (`vault_commit`) |
| Masking on delivery | 0 raw values on `get` and `search`; `graph` not checked (no cell body returned) |
| Tool surface cost | **1,993 tokens** compact / **2,306** pretty-printed (`tools/list`, `cl100k_base`) |
| Token saving, whole corpus as baseline (10,231-token corpus, 15 questions) | **70.9%** search-only · **44.5%** `search` + `get` per turn |
| Cost including ingest, over 15 turns | **16.0%** net; break-even at **9.6 turns** (two-step) / **6.0** (search-only) |
| Top-1 recall | **15/15** (Recall@10 and Recall@5 also 15/15) |
| `search` latency | p50 81.9 ms, p95 98.9 ms (n = 20, fixed query) |
| Regression suite | 10/10 as expected — 7/7 allowed, 3/3 blocked |

`0 server-side LLM calls` is an **architectural property, not a result of the benchmark**: a black-box
HTTP client cannot see whether the server called a model behind the response. Both reports mark it as
assumed by design.

## Security and PII principles

- The API key comes only from the environment. It is never written to disk, never printed, and is
  redacted from error messages.
- PII and secrets are masked on ingest **and** on delivery, so a cell body read back with `get` or
  `search` carries no raw credential; `vault_commit` also offers removal (purge) tiers.
- Use `https://`. The bridge warns when it is pointed at non-loopback `http://`.
- Keep `.env` out of git, shell history and CI logs. If a key leaks, rotate it on the CellMath side —
  the client stores no credential to revoke.
- Usage and billing belong to the CellMath account that owns the key (Bring Your Own Key).

## Limitations

- **False positives are a registry question.** All 3 of the 3 blocked ordinary commands
  (`chmod +x`, `git push`, a write `INSERT`) were refused as `UNREGISTERED_CAPABILITY_VIOLATION` —
  the binary is not in the Zero-Trust whitelist, whatever its arguments. Practical FPR depends on
  whitelist coverage more than on rule quality.
- **Unrecognised command shapes are not string-checked.** When nothing matches a known shape the gate
  answers in `plan` mode without examining the string — in the measured run 0 of the 7 dangerous cases
  that reached that path were caught.
- **Token savings scale with corpus size and query shape.** One 10.2k-token corpus, 15 hand-written
  questions with oracle labels, one run. Per-query search responses ranged 826–6,515 tokens, and the
  worst single two-step turn cost 91% of replaying the whole corpus — cite the 44.5% two-step figure,
  not the 70.9% search-only one, as what an answering agent pays.
- **`graph` masking is unmeasured** — no claim is made for that delivery surface.
- **The bridge is a shell by design**: no schema validation, caching, retries or rate limiting, and
  no default endpoint baked in. The endpoint is the source of truth for tool schemas.
- Latencies above include network time from Seoul to `us-west1`; one endpoint, one run.

## Links

- [`README.md`](./README.md) — overview, live block examples, client setup, troubleshooting
- [`bench/BENCHMARK_REPORT.md`](./bench/BENCHMARK_REPORT.md) — gate, latency and masking details, plus what the script measured vs. only assumes
- [`bench/TOKEN_BENCHMARK_REPORT.md`](./bench/TOKEN_BENCHMARK_REPORT.md) — per-query token table, break-even arithmetic, methodology and limits
- [`llms.txt`](./llms.txt) — compact machine index
