---
name: nexus-memory
version: 0.1.22
description: >
  Persistent memory for Claude Code powered by Qdrant. Auto-Recall injects
  relevant memories before each prompt, Auto-Capture stores facts after each
  turn. Every stored memory names its author in `agent`, and a write without
  one is refused; typical secrets are redacted before embedding and storage.
  Filed papers — invoices, contracts — share the store as `source=paperless`
  and are searched on demand with `search_documents`; keep them out of
  auto-recall by origin (`NEXUS_RECALL_EXCLUDE_SOURCES=paperless`).
  Self-hosted and private by default: embeddings run locally through
  HuggingFace with Qwen3-Embedding-0.6B, downloaded automatically on first
  use; nothing leaves the machine unless you add a cloud key, and Ollama is
  not required. Shares one store with OpenClaw, Hermes Agent, OpenCode /
  OpenBot and the DeepSeek Harness, each agent with its own key; any other
  MCP-capable agent can connect over the Nexus MCP server. Use when the user
  asks to "remember", "recall", "search memory", or when project context
  from past sessions is needed.
---

# Nexus Memory

Nexus Memory gives Claude Code persistent memory across sessions, backed by a
local Qdrant instance. The same store is shared with OpenClaw, Hermes Agent,
OpenCode / OpenBot and the DeepSeek Harness — one brain, several agents, each
with its own identity. Any other MCP-capable agent can join over the Nexus
MCP server.

## How it works

- **Auto-Recall** (UserPromptSubmit hook): before each prompt it searches the
  store and injects the most relevant entries.
- **Auto-Capture** (Stop hook): after each turn it extracts notable facts and
  stores them.
- **Session Start** hook: loads project-related memories at the start.

### Setup (once)

The default embedding path is local: the local Nexus service on
`127.0.0.1:9122` embeds through HuggingFace (`sentence-transformers`, which
ships with the package) and downloads `Qwen/Qwen3-Embedding-0.6B` (~1.2 GB,
cached after first use) — 1024 dimensions, multilingual. No account or API key
is needed, and **Ollama is not required**. Install and start the service once:

```bash
# Do NOT `pip install nexus-memory`: the PyPI package of that name is a
# different project ("renamed to smriti-memcore"). Install from the repository.
git clone https://github.com/Neboy72/nexus-memory.git ~/nexus-memory
pip install -e ~/nexus-memory
nexus-memory serve        # http://127.0.0.1:9122, installed as a user service
```

Ollama is optional and never selected automatically: only if you run it and
explicitly set `NEXUS_EMBEDDING_PROVIDER=ollama` (after
`ollama pull qwen3-embedding:0.6b`). Cloud embedders are opt-in: they run only
if `NEXUS_EMBEDDING_PROVIDER` names one *and* its key is present. A fresh
install sends nothing off the machine.

Point the hooks elsewhere with `NEXUS_SERVICE_URL` if the service listens
somewhere else. If it is not reachable, the hooks say so on stderr and skip
their work instead of failing silently.

### Disabling and controlling it

- **Turn off automatic storage:** remove or disable the `Stop` hook in the
  plugin's hook configuration (`hooks/nexus-hooks.json`, or Claude Code's
  hooks settings) — that hook is what captures facts after each turn. The
  manual `remember` / `recall` / `forget` tools keep working without it.
- **Keep memory local:** this is already the default (the local Nexus
  service, on your machine) — just do not set a cloud provider.
- **Keep memory separate:** set a distinct `NEXUS_COLLECTION` per project.
- **Remove something:** use the `forget` tool on the memory you do not want.

## Keys: two different things

The service distinguishes an *installation key* from *agent keys*.

- The **installation key** comes from the server setup. It opens exactly one
  route, `POST /enroll`, and only from the machine itself. Every data route
  answers `401 plugin update required` when it is used.
- An **agent key** belongs to one harness. It is created once through
  `POST /enroll` and stored as `~/.nexus-memory/agent_keys/<agent>.key`. From
  then on it names the agent on every call; a header claiming a different agent
  is ignored.

Never copy an agent key from one machine to another: enrol instead, so each
harness gets its own entry in the register. An entry that already has its own
key is never taken over by a second enrol.

## Configuration

Environment variables (`.env` or shell):

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXUS_SERVICE_URL` | `http://127.0.0.1:9122` | Service base URL |
| `NEXUS_DATA_DIR` | `~/.nexus-memory` | Keys, reports, service state |
| `NEXUS_QDRANT_URL` | `http://localhost:6333` | Qdrant server URL |
| `NEXUS_COLLECTION` | `nexus` | Collection name |
| `NEXUS_EMBEDDING_PROVIDER` | `auto` | `auto` (local HuggingFace through the Nexus service; default is local), `ollama` (explicit only), `openai`, `google`, `jina` |
| `NEXUS_EMBEDDING_MODEL` | `Qwen/Qwen3-Embedding-0.6B` | Local model, 1024 dimensions |
| `NEXUS_MAX_RECALL` | `3` | Entries injected per prompt |
| `NEXUS_RECALL_BUDGET` | `800` | Character budget for the injected block |
| `NEXUS_RECALL_MIN_SCORE` | `0` | Minimum relevance; `0` means no threshold |
| `NEXUS_RECALL_EXCLUDE_CATEGORIES` | `session,entity` | Never injected; an empty value turns the filter off |
| `NEXUS_RECALL_EXCLUDE_SOURCES` | empty | Comma list of sources kept out of recall, e.g. `paperless`; the keyword index honours it too |

The recall decision is taken in one place: three entries, an 800-character
budget, session logs and entity labels out, and no minimum score — a threshold
filtered nothing up to 0.45 and above that cost matching entries first.
`NEXUS_RECALL_EXCLUDE_SOURCES` is the exception for origins: with
`paperless` in it, filed papers stay in the store but out of recall.

Hermes prefetch has its own shape: up to 15 entries, one line each,
at most 80 characters per line and 1,400 characters in total. Tune it with
`NEXUS_PREFETCH_COUNT` (1–30, default 15; `NEXUS_PREFETCH_RESULTS` is the
fallback), `NEXUS_PREFETCH_CHARS` (hard character budget, default 1400) and
`NEXUS_PREFETCH_EMBED_CHARS` (text sent to the embedder, default 1000, range
200–8000; a longer turn text keeps its head and tail). `NEXUS_EMBED_IN_HOST=1`
forces embedding in the host process.

## What gets stored

Auto-capture writes facts, decisions and session summaries. Entries carry a
level — `public`, `trusted` or `private`. Recall shows what the agent's role is
allowed to see; `private` entries stay hidden from other agents. Tell the user
what is being stored the first time, and check the store before storing
secrets: passwords, tokens and card data do not belong there.

As a second line of defence, a write gate runs before any embedding or
storage. Typical credentials in the text — PEM private keys, cloud access
keys, API tokens, passwords and authorization headers — are replaced with
markers like `[REDACTED:<type>]`; the caller gets a warning with only the type
and count, never the value. Detection is pattern-based, not a guarantee:
sensitive material should still be kept out of conversations you do not want
persisted.

## Who wrote a memory (`agent`)

Every stored memory names its author in the payload field `agent`. The id comes
from the context of the call — the agent key that signed the request, or the
plugin's own `NEXUS_AGENT_ID` — never from a field a caller may invent; a header
claiming another agent is ignored. Since 22.11.2026 the field is mandatory: a
write that names nobody is refused instead of leaving a point with no owner.
Nothing is stored, and the refusal names the reason: over MCP `{"status":
"rejected", "reason": "..."}`, over `POST /write` an HTTP 422. A request without
a valid agent key gets no further than `401` and never reaches a write.

The maintenance passes that write directly carry `writer: consolidation` or
`writer: dreaming` instead and leave `agent` empty, because a consolidation
merges several agents' statements whose originals are gone and any attribution
would be a guess; a query can filter those points out on `writer`. Older entries
with neither field stay as they are — no migration, no backfill.

## Manual tools

Over MCP (`/mcp`, streamable HTTP) an agent key gets the Nexus tools:

- **Memory:** `recall`, `remember`, `forget`, `update`, `fact_history`,
  `report`, `health`
- **Guardrails:** `guardrail_check`, `guardrail_override`
- **Documents:** `search_documents`
- **Graph:** `graph_traverse`, `find_entities`, `get_subgraph`, `get_related`
- **Cost routing:** `cost_routing_stats`, `cost_routing_explain`
- **Admin / role-gated:** `backup`, `restore`, `list_reports`,
  `resolve_report`, `subscribe`, `unsubscribe`, `list_subscriptions`

The graph and administrative routes need a higher role (`work` / `admin`). The
default agent role `know` can read, write and change its own entries.

## Paperless documents

`search_documents` is the way into the filing archive (Paperless bills,
invoices, contracts). Documents live in the same collection as memories under
`source=paperless`. By default they take part in per-turn recall and keyword
search like any other entry; add `paperless` to `NEXUS_RECALL_EXCLUDE_SOURCES`
to keep them out of recall while leaving them searchable on demand.

Filter by year, correspondent, document type, tag and amount; `group_by`
counts and `sum_by` sums the extracted totals over the whole filtered set, not
only the returned page. A document whose total could not be extracted carries
no amount and is reported as `without_amount`. The search folds umlauts and
their digraph spellings (`ä`/`ae`, `ö`/`oe`, `ü`/`ue`, `ß`/`ss`), so either
spelling finds the same papers, for example when searching for heating oil. Resolving correspondent, document
type and tag names against the Paperless API needs `NEXUS_PAPERLESS_TOKEN`
(with `NEXUS_PAPERLESS_URL`, default `http://127.0.0.1:8010`); without it the
archive search still works on the stored text. In standalone use the token comes
from the start environment; on a shared HTTP service only the authenticated
`x-nexus-paperless-token` request header counts, and a missing or empty header
means no Paperless token (no fallback to the startup token).

## Backups

The service writes a full backup every six hours into `<data dir>/backups`
(`NEXUS_BACKUP_DIR` moves the folder, `NEXUS_AUTO_BACKUP=0` switches the
automatic pass off). A dump carries payloads only: the collection stores named
vectors, so one file holds no vectors and a restore re-embeds from the text
(`reembed=true`). The folder is created `0700` and every file `0600`, so other
accounts on the machine cannot read private entries even under a lax umask. The
newest four dumps are kept — one day at the six-hour cadence — and older
`nexus-backup-*` files are pruned. The `backup` tool (admin role) writes one on
demand.

## Harnesses

- **Hermes Agent**: native Python memory provider (`plugins/memory/nexus`).
- **OpenClaw**: native plugin (`plugins/openclaw`).
- **OpenCode / OpenBot**: native plugin (`plugins/opencode`).
- **DeepSeek Harness**: `plugins/dsh`, brings its own `cordis.patch.yml` with
  the MCP wiring, so installing the plugin is enough. `scripts/install_dsh_plugin.mjs`
  enrols the harness, stores the key and installs the plugin's dependencies.
- **Any other agent:** connect an MCP client to the Nexus MCP server
  (`http://127.0.0.1:9122/mcp`, streamable HTTP) with its own agent key; it gets
  the same memory, document and graph tools.

## Shared store

A memory written by Claude Code is immediately visible to OpenClaw, Hermes
Agent, OpenCode / OpenBot, the DeepSeek Harness and any other connected MCP
agent, and vice versa. One brain, several agents.
