---
name: canon-memory
description: Connect any AI agent or personal assistant to Canon's high-concurrency personal memory hub with Protocol v2 client manifest handshake, domain-aligned recall, conflict dry-runs, and idempotent durable preference updates. Use when recalling user preferences, handshaking an app or agent manifest (such as openclaw, codex, claude, cursor, antigravity, or custom assistants and apps), checking domain boundaries before writing memory, recording user-authorized durable rules, or installing Canon MCP and skills on a new machine.
homepage: https://canon.stonezhang.com
metadata:
  author: tongmd
  version: "0.2.0"
---

# Canon Memory

Canon is a single-writer, lock-free personal memory hub shared across your coding agents, personal assistants, and applications. Instead of scattering Markdown files or fighting optimistic locks, every client handshakes a **Client Manifest** declaring which memory domains it reads and writes, recalls domain-filtered snapshots in microseconds, and submits idempotent events.

- **Product Homepage & Interactive Sandbox**: <https://canon.stonezhang.com>
- **GitHub Repository & Releases**: <https://github.com/tongmd/canon>
- **npm Package (`canon-memory`)**: <https://www.npmjs.com/package/canon-memory>
- **ClawHub Skill (`canon-memory`)**: <https://clawhub.ai/skills/canon-memory>

## Quick Setup (Zero Rust Build Required)

On any machine with Node.js `>= 18.18`:

```bash
# Start a local authoritative Canon server (downloads SHA-256 verified binary automatically)
npx -y canon-memory serve --host 127.0.0.1 --port 19510

# One-command install (skill + MCP config + manifest handshake, local or remote HTTPS hub)
CANON_TOKEN="<token>" npx -y canon-memory install \
  --url http://127.0.0.1:19510 \
  --owner default \
  --client-id openclaw \
  --targets openclaw,claude,codex,antigravity,cursor

# Or run as a Stdio MCP server directly in any MCP host
CANON_URL="http://127.0.0.1:19510" \
CANON_OWNER="default" \
CANON_TOKEN="<token>" \
npx -y canon-memory mcp --client-id personal-assistant
```

Or connect directly via Streamable HTTP MCP (`2025-03-26`) without installing anything locally:
- Endpoint: `POST <CANON_URL>/mcp?owner=<OWNER>` (for example `http://127.0.0.1:19510/mcp?owner=default` or `https://canon.example.com/mcp?owner=default`)
- Header: `Authorization: Bearer <CANON_TOKEN>`

## Canonical Domains

Always align reads and writes to Canon's 10 canonical domains so apps and personal assistants never receive irrelevant benchmark, ops, or code noise:

| Domain | Scope & Audience |
| --- | --- |
| `all` | Universal identity, naming, language, and cross-surface invariants |
| `ui-taste` | Visual layout, typography, palette, presentation, and aesthetic taste |
| `personal-apps` | Product rules and user workflows for personal software and web apps |
| `personal-life` | Daily routines, schedules, alarms, rides, and personal errands |
| `communication` | Messaging, social apps, contacts, collaborator follow-ups, and assistant roles |
| `writing` | Prose style, wiki conventions, academic writing, and publicity copy |
| `coding` | Software architecture, high-concurrency invariants, git/test workflows, and agent harnesses |
| `ops` | Servers, proxies, deployment endpoints, credentials boundaries, and backup policies |
| `research` | Scientific methodology, benchmarks, paper websites, and submission rules |
| `benchmark` | Isolated evaluation fixtures (never recalled by production apps or assistants unless explicitly requested) |

Built-in client presets include `openclaw`, `antigravity`, `codex`, `claude`, `opencode`, and `qwen`, and any custom `client_id` can register its own read/write domain manifest via handshake.

## Core Agent Workflow

### 1. Handshake Your Client Manifest Once per Session / Setup
When connecting a personal assistant or app, declare its `client_id`, `kind` (`personal-agent` | `coding-agent` | `app`), `domains`, and `writable_domains`:
- **MCP**: Call `canon_align` with `{"handshake": true, "client_id": "<your-id>", "kind": "personal-agent", "domains": ["all", "personal-life", "communication", "writing"], "writable_domains": ["personal-life", "communication", "writing"]}`.
- **CLI**: `npx -y canon-memory handshake --client-id <your-id> --kind personal-agent --domains all,personal-life,communication`
- **REST**: `POST /v1/handshake?owner=<owner>`

### 2. Recall Aligned Preferences Before Acting
Before executing a user task, writing copy, configuring infra, or messaging contacts:
- **MCP**: Call `canon_recall` passing `client_id`, `query`, and optional `project` or `since_rev` (for incremental delta sync).
- **CLI**: `npx -y canon-memory recall --client-id <your-id> --query "<task keywords>"`
- **REST**: `GET /v1/memory?owner=<owner>&client_id=<your-id>&query=<q>`

Treat recalled Canon rules as authoritative standing user preferences while prioritizing explicit instructions in the current user turn.

### 3. Align & Ingest Durable Preferences Only When Authorized
Record a rule **only** when the user states a durable preference, correction, or standing workflow rule (never dump ephemeral chat logs or secrets):
1. **Optional Dry-Run**: Call `canon_align` with `{"client_id": "<your-id>", "scope": "global", "text": "<candidate rule>", "condition": "<when it applies>"}` to verify inferred domains, write-boundary permissions, and potential conflicts with existing rules.
2. **Idempotent Write**: Call `canon_ingest` with:
   - `client_id` & `agent_id`: your assistant identifier (e.g. `openclaw`, `daily-assistant`, `codex`)
   - `scope`: `global` or a project/surface scope
   - `domains`: explicit domain array (e.g. `["communication", "personal-life"]`)
   - `text`: concise, self-contained imperative rule
   - `condition`: clear trigger phrase describing when the rule applies
   - `idempotency_key`: deterministic key (e.g. `<client_id>/<topic>/<slug>`) reused across retries so network retries never duplicate writes.

### 4. Audit & Revert
- Inspect current revision, active rule count, domain catalog, and recent conflict notes via `canon_status` (`npx -y canon-memory status`).
- Undo an unwanted merge cleanly via `canon_revert` (`npx -y canon-memory revert --commit-id <uuid>`) instead of overwriting blindly.
