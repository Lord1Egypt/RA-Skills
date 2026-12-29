---
name: swiftscholar-zotero
description: Bidirectional Zotero academic paper workflow with deep-read child notes. Use when the user asks to 精读进 Zotero, 批量导入 Zotero 并生成精读笔记, 把某 Zotero 集合/目录里未精读的论文补齐笔记, or save URLs/DOIs/local PDFs into a Zotero collection with structured child notes. Do NOT use for standalone local Markdown reading without Zotero (use swiftscholar-read) or cross-paper synthesis/comparison matrices (use swiftscholar-compare).
license: MIT
---

# SwiftScholar Zotero（双向 Zotero 精读流）

Connect paper acquisition and deep reading directly to the user's Zotero library — both ingesting new papers into Zotero and backfilling deep-read child notes for unread items already inside a Zotero collection. Respond in the user's language (default Simplified Chinese for Chinese requests).

## Required CLIs & Install

- **`vowbook-paper-fetch`** (*Required for remote URLs/DOIs & missing-PDF backfill; optional for local PDFs*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and native figures from 226+ academic sources with reusable browser login sessions.
  - Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* · [Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **Zotero CLI / MCP** (*Required; external third-party companion*) — Any user-installed Zotero CLI or MCP server in the current environment (Zotero is a third-party companion not affiliated with Psychoscales).
- **Runtime check & `--help` rule**: Check availability first — if `vowbook-paper-fetch` is needed for remote URLs/DOIs or missing-PDF backfill and missing, install directly via `npm install -g @psychoscales/vowbook-paper-fetch` (retry with `--registry=https://registry.npmjs.org` on 404; fall back to `npx --yes @psychoscales/vowbook-paper-fetch@latest` on permission errors), pausing with the install command & link above only if Node/npm is unavailable or install fails; if no Zotero CLI/MCP is available, ask which Zotero tool to use or offer standalone HTML note export. Always inspect each CLI's `--help` (or MCP schema) at runtime; never hardcode flags, subcommands, schemas, or Zotero backend internals. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run or surface its update command (`npm i -g <pkg>@latest`) afterward.

## Single-Writer Iron Rule

- **Subagents NEVER read/write Zotero databases directly.** Subagents only read isolated PDF/figure inputs and write standalone HTML note files (plus optional local Markdown mirrors) and image manifests.
- **Only the parent agent writes to Zotero**, strictly **serially**, after subagents finish and pass checks.

## Two Primary Workflows

### Flow A: New Papers → Zotero Collection + Child Note
1. **Prepare & pre-check materials**: Reuse supplied local PDFs directly; fetch remote URLs/DOIs via the installed paper-material CLI (`--help`). Record any `partial` figures or unreadable pages.
2. **Generate deep-read HTML child notes**:
   - **1 paper**: Read [`templates/zotero-note.md`](templates/zotero-note.md), [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md), [`references/terminology.md`](references/terminology.md) (if Chinese), and [`references/table-html.md`](references/table-html.md) (if merged-cell tables), then write the note directly.
   - **≥ 2 papers**: Read [`prompts/subagent-zotero-note.md`](prompts/subagent-zotero-note.md) and dispatch **1 subagent per paper** (3–5 concurrent per wave) writing to isolated per-paper HTML paths.
3. **Serial Zotero write**: Read [`references/zotero-write-rules.md`](references/zotero-write-rules.md). Parent serially deduplicates items, places them in the target Collection, attaches PDFs, handles note images safely, attaches child notes + tags, and verifies writes.

### Flow B: Existing Zotero Collection Backfill (补齐存量集合精读)
1. **Scan target collection**: Query the target Zotero Collection via the installed Zotero CLI (`--help`), listing each item's metadata, PDF attachment path/availability, and existing child notes.
2. **Triage items**:
   - Has readable PDF + lacks deep-read note → queue for note generation.
   - Already has a deep-read child note → skip unless the user explicitly asked to overwrite/add a new version (never silently overwrite existing user notes).
   - Missing PDF attachment → attempt fetch via paper-material CLI if DOI/URL exists, or flag as blocked in final inventory.
3. **Generate & attach serially**: Dispatch queued items via [`prompts/subagent-zotero-note.md`](prompts/subagent-zotero-note.md) (or direct if 1 item), then follow [`references/zotero-write-rules.md`](references/zotero-write-rules.md) in the parent agent to attach child notes and images serially.

## Progressive Disclosure Pointers

- Always follow [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md) and verify with [`references/checklist.md`](references/checklist.md).
- Read [`prompts/subagent-zotero-note.md`](prompts/subagent-zotero-note.md) only when generating notes for ≥ 2 papers.
- Read [`references/zotero-write-rules.md`](references/zotero-write-rules.md) only when entering the parent's Zotero write phase.
