---
name: oo-weknora
description: "WeKnora (weknora.weixin.qq.com). Use this skill for ANY WeKnora request — reading, creating, updating, and deleting data. Whenever a task involves WeKnora, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "WeKnora"
  author: "OOMOL"
  version: "1.0.0"
  services: ["weknora"]
  icon: "https://static.oomol.com/logo/third-party/weknora.png"
---

# WeKnora

Operate **WeKnora** through your OOMOL-connected account. This skill calls the `weknora` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected WeKnora. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "weknora" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "weknora" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `ask_knowledge` — Ask a question in a WeKnora session using knowledge QA (/knowledge-chat) or reasoning agent mode (/agent-chat), consuming the SSE stream and returning the complete answer with references. [write]
- `create_faq_entry` — Create a single FAQ entry in a WeKnora FAQ knowledge base. [write]
- `create_knowledge_base` — Create a new document, FAQ, or wiki knowledge base in WeKnora. [write]
- `create_knowledge_from_manual` — Create a manual Markdown knowledge document in a WeKnora knowledge base. [write]
- `create_knowledge_from_url` — Import a web page or remote file URL into a WeKnora knowledge base for asynchronous ingestion. [write]
- `create_session` — Create a new conversation session in WeKnora for knowledge QA or agent chat. [write]
- `create_tag` — Create a new tag in a WeKnora knowledge base. [write]
- `create_wiki_page` — Create a wiki page in a WeKnora wiki-enabled knowledge base. [write]
- `delete_chunk` — Delete a single chunk from a WeKnora knowledge entry. [destructive]
- `delete_faq_entries` — Batch delete one or more FAQ entries from a WeKnora FAQ knowledge base. [destructive]
- `delete_knowledge` — Submit an asynchronous deletion task for a WeKnora knowledge entry and its chunks. [destructive]
- `delete_knowledge_base` — Permanently delete a WeKnora knowledge base and its indexed contents. [destructive]
- `delete_session` — Delete a WeKnora conversation session and its message history. [destructive]
- `delete_tag` — Delete a tag from a WeKnora knowledge base. [destructive]
- `delete_wiki_page` — Delete a wiki page by slug from a WeKnora wiki-enabled knowledge base. [destructive]
- `get_chunk` — Fetch a single WeKnora chunk by chunk ID.
- `get_knowledge` — Get detailed metadata and parsing status for a single WeKnora knowledge entry.
- `get_knowledge_base` — Fetch detailed configuration and metadata for a single WeKnora knowledge base.
- `get_session` — Fetch metadata for a single WeKnora conversation session.
- `get_wiki_page` — Fetch a single wiki page by slug from a WeKnora wiki-enabled knowledge base.
- `graph_search` — Query a graph-enabled WeKnora knowledge base by entity name substring and return matched entities, one-hop relationships, and verified source chunks.
- `hybrid_search` — Run low-level hybrid (vector + keyword) recall on a WeKnora knowledge base, with optional precomputed query embedding and optional reranking.
- `list_agents` — List built-in and custom agents available in the connected WeKnora workspace.
- `list_chunks` — List indexed chunks belonging to a WeKnora knowledge document.
- `list_faq_entries` — List FAQ entries in a WeKnora FAQ knowledge base.
- `list_knowledge` — List documents and knowledge entries in a WeKnora knowledge base with filtering and pagination.
- `list_knowledge_bases` — List knowledge bases accessible to the connected WeKnora API key.
- `list_sessions` — List conversation sessions owned by the connected WeKnora principal.
- `list_tags` — List classification tags defined in a WeKnora knowledge base.
- `list_wiki_pages` — List wiki pages inside a WeKnora wiki-enabled knowledge base.
- `load_session_messages` — Load message history for a WeKnora conversation session with cursor pagination.
- `move_wiki_page` — Move a wiki page to a folder in the same knowledge base without changing its content. [write]
- `reparse_knowledge` — Queue a WeKnora knowledge document for reparsing and re-indexing. [write]
- `search_faq` — Run semantic FAQ search against a WeKnora FAQ knowledge base.
- `search_knowledge` — Search across one or more WeKnora knowledge bases or documents using WeKnora's full RAG retrieval pipeline (recall, rerank, merge, and truncation).
- `search_knowledge_files` — Search knowledge files across accessible knowledge bases by filename/title keyword or recent activity.
- `search_wiki` — Search wiki pages across one or more WeKnora wiki-enabled knowledge bases.
- `update_chunk` — Edit a chunk's text content or enabled state with optional optimistic revision checking. [write]
- `update_faq_entry` — Replace an existing FAQ entry. Send all content, question lists, answer strategy, and tag ID; empty lists and tagId 0 explicitly clear those fields. [write]
- `update_knowledge` — Update metadata such as title, summary description, or custom metadata on a WeKnora knowledge entry. [write]
- `update_knowledge_base` — Partially update a WeKnora knowledge base using PATCH semantics so omitted settings stay unchanged. [write]
- `update_manual_knowledge` — Replace the Markdown content and publish state of a manual WeKnora knowledge document. [write]
- `update_tag` — Update a tag's name, color, or sort order in a WeKnora knowledge base. [write]
- `update_wiki_page` — Update an existing wiki page in a WeKnora wiki-enabled knowledge base (automatically snapshots a revision). [write]
- `upload_knowledge_file` — Upload a file from a public HTTP/HTTPS URL into a WeKnora knowledge base for parsing and indexing. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change WeKnora state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — WeKnora is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/weknora
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- WeKnora homepage: https://weknora.weixin.qq.com
- API documentation: https://github.com/Tencent/WeKnora/tree/main/docs
