---
name: swiftscholar-compare
description: Compare 2 or more academic papers across methods, assumptions, experimental setups, and metrics; draft Related Work syntheses; or prepare group-meeting presentation briefs (多篇对比矩阵、横向对比、文献综述、Related Work、组会汇报) from URLs, a local topic folder, existing notes, or a Zotero collection. Do NOT use for single-paper deep reading (use swiftscholar-read), Zotero note ingestion/backfill (use swiftscholar-zotero), or feed screening/Paper Daily (use swiftscholar-digest).
license: MIT
---

# SwiftScholar Compare（多篇横向对比与组会综述）

Turn 2+ papers (from a topic folder, Zotero collection, existing notes, or links/PDFs) into evidence-grounded cross-paper comparison matrices, Related Work drafts, or group-meeting briefings. Respond in the user's language unless specified otherwise.

## Required CLIs & Install

- **`vowbook-paper-fetch`** (*Required for remote URLs/DOIs; optional when comparing local PDFs or existing notes*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and native figures from 226+ academic sources with reusable browser login sessions.
  - Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* · [Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **Zotero CLI / MCP** (*Optional; external third-party companion*) — Only needed when reading papers directly from a Zotero collection.
- **Runtime check & `--help` rule**: If `vowbook-paper-fetch` is needed for remote URLs/DOIs and missing, install directly via `npm install -g @psychoscales/vowbook-paper-fetch` (retry with `--registry=https://registry.npmjs.org` on 404; fall back to `npx --yes @psychoscales/vowbook-paper-fetch@latest` on permission errors), pausing with the install command & link above only if Node/npm is unavailable or install fails. Always inspect installed CLIs via `--help` at runtime; never hardcode flags, subcommands, or schemas. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run or surface its update command (`npm i -g <pkg>@latest`) afterward.

## 2-Stage Pipeline (Extract Per Paper → Parent Synthesizes)

Never synthesize directly in a single pass across raw multi-paper PDFs without per-paper evidence isolation — that mixes numbers across papers and drops caveats.

### Stage 0: Inventory & Material Readiness
1. Build a unified paper inventory (`P1`…`Pn`) from the user's links, local PDFs, topic folder Markdowns, or Zotero collection.
2. Prepare missing remote PDFs upfront via the installed paper-material CLI (`--help`); keep `failed` or unreadable items in the inventory and visibly mark their scope impact.

### Stage 1: Parallel Per-Paper Evidence Extraction
1. **Reuse check**: If structured per-paper deep-read notes already contain ALL required comparison dimensions, you may skip full PDF re-reading — **unless** exact numeric tables/equations need verification against the source PDF.
2. Otherwise, read [`prompts/subagent-extract.md`](prompts/subagent-extract.md) and dispatch **1 subagent per paper** (3–5 concurrent per wave) to write an isolated extraction file (`<work-dir>/extract-<id>.md`).
3. Every subagent follows [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md) and returns ONLY a compact path + status summary.

### Stage 2: Parent-Only Cross-Paper Synthesis
1. Parent agent reads all verified per-paper extraction files (plus user-specified comparison dimensions).
2. Load ONLY the matching output template (unless the user supplied a custom format):
   - **Method / experiment comparison matrix or Related Work** → [`templates/compare-matrix.md`](templates/compare-matrix.md)
   - **Group-meeting presentation / 组会汇报** → [`templates/group-meeting.md`](templates/group-meeting.md)
3. Consult [`references/table-html.md`](references/table-html.md) whenever comparison matrices require grouped headers or merged cells (`rowspan`/`colspan`).
4. Flag **apples-to-apples caveats** explicitly whenever papers differ in datasets, splits, metrics, prompt templates, or compute budgets — never silently normalize incompatible numbers.

## Progressive Disclosure Pointers

- Always apply [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md).
- Read [`prompts/subagent-extract.md`](prompts/subagent-extract.md) only when Stage 1 extraction is needed.
- Read only ONE template (`templates/compare-matrix.md` or `templates/group-meeting.md`) for Stage 2.
