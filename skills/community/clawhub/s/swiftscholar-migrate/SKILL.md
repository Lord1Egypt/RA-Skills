---
name: swiftscholar-migrate
description: Migrate a SwiftScholar Web user data export archive (aipaper-export-*.zip, manifest.json, papers/canonical-index.json) into a local Markdown/Obsidian topic library, a Zotero library, or both, while activating CLI + Skill workflows (迁移文枢学术导出包、从网页版过渡到本地课题库或 Zotero、无损接管旧精读资产). Do NOT use for reading fresh papers from scratch (use swiftscholar-read), direct new Zotero ingestion (use swiftscholar-zotero), cross-paper comparison (use swiftscholar-compare), or feed screening (use swiftscholar-digest).
license: MIT
---

# SwiftScholar Migrate（导出包无损迁移与新工作流激活）

Smoothly transition existing Web export archives (`aipaper-export-*.zip`) into local topic libraries and/or Zotero without wasting tokens re-reading papers that already have completed analyses. Respond in the user's language unless specified otherwise.

## Iron Rules

1. **Zero-Re-Read Lossless Migration**: Existing exported analyses (`private-analysis.*` / `analysis.*`), PDFs, BibTeX, favorite notes, and images MUST be migrated directly without re-running LLM deep reading, unless the user explicitly asks to upgrade or regenerate specific papers.
2. **Runtime CLI Discovery**: Inspect any installed Zotero, import, or paper-material CLI via its built-in `--help` at runtime. Never hardcode CLI flags, subcommands, or output schemas.
3. **Scale Guardrail (> 20 papers)**: Never read hundreds of individual paper files into LLM context during inventory or bulk moves. Read only top-level index files for inventory, and execute bulk file reorganization or HTML conversion deterministically via local scripts or installed CLI commands.

## Required CLIs & Install

- Core inventory and local Markdown/Obsidian library migration need **no extra CLI**.
- **`vowbook-paper-fetch`** (*Optional; required to recover `recoverablePapers` failed/missing Web PDFs*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and native figures from 226+ academic sources. Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* ([Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)).
- **`vowbook-rss`** (*Optional; to convert exported `rss/subscriptions.opml` into ongoing paper tracking*) — SwiftScholar Paper Feed CLI. Install: `npm install -g @psychoscales/vowbook-rss` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* ([Product](https://www.psychoscales.com/en/vowbook/rss) | [中文](https://www.psychoscales.com/zh/vowbook/rss) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-rss) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)).
- **Zotero CLI / MCP** (*Optional; external third-party companion*) — Required only when migrating into a Zotero library.
- Before invoking any needed CLI above, verify availability first: if missing, install directly via `npm install -g @psychoscales/vowbook-...` (retry with `--registry=https://registry.npmjs.org` on 404; fall back to `npx --yes @psychoscales/vowbook-...@latest` on permission errors), pausing with manual instructions/links only if Node/npm is unavailable or install fails. Inspect `--help` at runtime. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run or surface its update command (`npm i -g <pkg>@latest`) afterward.

## 4-Step Transition Workflow

### Step 1: Unpack & Fast Inventory (Indexes Only)
1. If given a `.zip` archive, extract it cleanly to a working directory; if given an unpacked directory, verify `manifest.json` exists.
2. **Read [`references/export-schema-map.md`](references/export-schema-map.md)**.
3. Inspect ONLY top-level index files (`manifest.json`, `papers/canonical-index.json` [or fallback `papers/owned/index.json` + `favorites/folders.json` + `favorites/items.json`], `rss/subscriptions.json`, `notes/index.json`).
4. Present one concise **Migration Health Table** summarizing:
   - Deduplicated independent papers (with existing analyses vs. with local PDFs vs. analysis-only)
   - Topic folder tree (highlighting the 2–3 richest folders)
   - **Recoverable items**: remote URLs from `manifest.migration.recoverablePapers` (e.g., Web `failed_parse`, `missing_pdf`, or `binary_excluded`)
   - Secondary assets: RSS feeds (`rss/subscriptions.opml`), standalone `notes/`, and archive-only scopes (`study/`, `chats/`, `activity/`, `account/`).

### Step 2: Confirm Target Once
Ask the user once to confirm:
1. Destination: **Local Markdown/Obsidian topic library**, **Zotero library**, or **Both** (recommended for Agent workflows + reading).
2. Whether to convert `rss/subscriptions.opml` into a topic watchlist for `swiftscholar-digest`.
3. Confirm parking non-paper scopes (`study/`, `chats/`, `activity/`, `account/`, `records/`) safely under `archive/`.

### Step 3: Execute Lossless Migration
- **Local library target** → read [`references/target-local-library.md`](references/target-local-library.md). Preserve relative `images/` links, `bibtex.bib`, `favorite-note.md`, `paper.pdf`, and preferred analysis; build root and per-topic `index.md` files.
- **Zotero target** → read [`references/target-zotero-import.md`](references/target-zotero-import.md). Build nested Collections, deduplicate items, attach PDFs, convert preferred analyses deterministically to HTML child notes, handle images safely, and execute all Zotero writes **serially in the parent agent**.
- Always respect `restricted: true` / `accessible: false` redactions and never silently overwrite existing user files or handwritten Zotero notes.

### Step 4: Report Ledger & Activate CLI + Skill Next Steps
Deliver a clear migrated / skipped / recoverable ledger, then suggest 3 immediate high-value next actions:
1. **Recover failed or missing Web PDFs**: If `recoverablePapers` is non-empty, offer to fetch and deep-read them via `swiftscholar` + `swiftscholar-read` / `swiftscholar-zotero`.
2. **Unlock cross-paper synthesis**: Point out the richest migrated topic folder and offer `swiftscholar-compare` to generate a method/experiment matrix or group-meeting brief from the already-migrated analyses.
3. **Upgrade RSS tracking**: Offer to route `rss/subscriptions.opml` topics through `swiftscholar-digest` (screen abstracts first, read only Top K).

## Progressive Disclosure Pointers

- Always follow [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md) when formatting or converting notes/tables.
- Load [`references/export-schema-map.md`](references/export-schema-map.md) in Step 1.
- Load [`references/target-local-library.md`](references/target-local-library.md) and/or [`references/target-zotero-import.md`](references/target-zotero-import.md) only for the user's chosen destination(s) in Step 3.
