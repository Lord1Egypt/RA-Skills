---
name: swiftscholar
description: Hub orchestrator for academic paper workflows using the SwiftScholar paper-material CLI. Use when collecting or preparing single/batch paper materials (URLs, DOIs, local PDFs), resuming access-blocked fetches, coordinating multi-paper subagent batches, or routing paper tasks (收集论文、批量备料、跨场景文献编排). For standalone reading/notes use swiftscholar-read; for Zotero workflows use swiftscholar-zotero; for multi-paper comparison use swiftscholar-compare; for topic tracking/Paper Daily use swiftscholar-digest; for migrating Web data exports use swiftscholar-migrate; for course exam revision plans, study handouts, and exam-grade practice/mock papers use swiftscholar-exam.
license: MIT
---

# SwiftScholar（文枢学术）

Hub orchestrator for paper-material preparation, multi-paper batch coordination, and scenario routing. Discover each CLI's flags, subcommands, and output schemas via its built-in `--help` at runtime (never hardcode CLI flags or schemas). Respond in the user's language unless specified otherwise.

## Skill Suite Routing

Identify the user's core intent first and route accordingly:

| User Intent | Route To | Scope Boundary |
| --- | --- | --- |
| Collect/fetch one or more papers, resume blocked auth, or orchestrate a mixed multi-skill pipeline | **`swiftscholar`** (this skill) | Material prep & batch orchestration only; stop after prep if user only asked to collect |
| Deep read, quick skim, topic-folder Markdown archive, or targeted section/formula verification | `swiftscholar-read` | Local reading & Markdown outputs; does not write Zotero or synthesize cross-paper matrices |
| Save papers + deep-read child notes into Zotero, or backfill unread items in an existing Zotero collection | `swiftscholar-zotero` | Bidirectional Zotero workflow; parent executes all Zotero writes serially |
| Compare 2+ papers, build experiment matrices, draft Related Work, or prepare group-meeting decks/briefs | `swiftscholar-compare` | Cross-paper synthesis only after individual evidence extraction |
| Scan feeds/lists by topic, score relevance first, then fetch and read only Top K picks (Paper Daily) | `swiftscholar-digest` | Filter-before-fetch workflow; prevents unscreened full-PDF downloads |
| Migrate a SwiftScholar Web export archive (`aipaper-export-*.zip`, `manifest.json`, `papers/canonical-index.json`) to local library or Zotero | `swiftscholar-migrate` | Lossless migration without re-reading existing analyses; activates follow-up workflows |
| Turn course materials/past papers into Round 1/2/3 revision plans, study handouts, anti-strawman MCQs, formal mocks, or interactive quizzes | `swiftscholar-exam` | Course exam prep & test authoring; does not replace standalone literature deep-reading or Zotero curation |

## Required CLIs & Install

- **`vowbook-paper-fetch`** (*Required for remote URLs/DOIs; optional for local PDFs*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and native embedded figures from 226+ academic sources (arXiv, Nature, IEEE Xplore, ScienceDirect, PubMed, ACM DL, Springer, CNKI, etc.) with reusable browser login sessions.
  - Install: `npm install -g @psychoscales/vowbook-paper-fetch` (or one-shot `npx --yes @psychoscales/vowbook-paper-fetch@latest --help`; if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)
  - Links: [Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **`vowbook-rss`** (*Optional; used with `swiftscholar-digest` & `swiftscholar-migrate`*) — SwiftScholar Paper Feed CLI: follows journals and preprints and pulls only newly published unread papers.
  - Install: `npm install -g @psychoscales/vowbook-rss` (or one-shot `npx --yes @psychoscales/vowbook-rss@latest --help`; if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)
  - Links: [Product](https://www.psychoscales.com/en/vowbook/rss) | [中文](https://www.psychoscales.com/zh/vowbook/rss) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-rss) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **`vowbook-practice`** (*Optional; used with `swiftscholar-exam` for interactive browser MCQ drills*) — SwiftScholar Practice CLI: imports study question sets into browser quizzes with saved attempt history.
  - Install: `npm install -g @psychoscales/vowbook-practice` (or one-shot `npx --yes @psychoscales/vowbook-practice@latest --help`; if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)
  - Links: [Product](https://www.psychoscales.com/en/vowbook/practice) | [中文](https://www.psychoscales.com/zh/vowbook/practice) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-practice)
- **Runtime check, install & updates**:
  1. Check `command -v <cli>` before calling (reuse local PDFs/prepared folders directly without installing `vowbook-paper-fetch` unnecessarily).
  2. If a CLI needed for the current task is missing, install it directly with `npm install -g @psychoscales/vowbook-...` (if a regional mirror returns 404, retry with `--registry=https://registry.npmjs.org`; if global install fails due to permissions, fall back to `npx --yes @psychoscales/vowbook-...@latest`). Only pause to show manual install commands and product links if Node/npm is unavailable or installation fails.
  3. Once available, inspect `<cli> --help` at runtime before calling; never hardcode flags, subcommands, env vars, or JSON schemas.
  4. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run its update command (`npm i -g <pkg>@latest`) or surface it to the user afterward instead of interrupting mid-run.

## Core Workflow

1. **Clarify target & classify materials**: Separate remote links/DOIs, local PDFs, and already-prepared materials; confirm output goal and target language.
2. **Prepare only what is needed**:
   - Single paper: prepare remote source (if needed) and verify readability (body text, equations, tables, captions, partial figures) before handing downstream.
   - Multi-paper batch (≥ 2 papers): **read [`references/batch-orchestration.md`](references/batch-orchestration.md) first** to build an inventory, batch-fetch upfront, and pre-check readability.
3. **Preserve item identity**: Keep every paper tied to its original URL/DOI, local path, figure manifest, and readability caveats. Never merge papers or silently substitute another source.
4. **Delegate or hand off deliberately**:
   - When dispatching parallel subagents, **read [`references/subagent-handoff-contract.md`](references/subagent-handoff-contract.md)** and populate all 6 required handoff slots explicitly (subagents do not inherit skills or chat history).
   - If the downstream goal belongs to a specialized sibling skill (`swiftscholar-read`, `swiftscholar-zotero`, `swiftscholar-compare`, `swiftscholar-digest`, `swiftscholar-migrate`, `swiftscholar-exam`), hand off the verified inventory using that skill's workflow.
5. **Handle access & incomplete sets honestly**:
   - If fetching requires interactive sign-in or human verification, explain the required user action in plain language, wait for the user to finish, and resume the same workflow — never bypass access controls or solve challenges automatically.
   - Never silently drop `partial` or `failed` items; surface missing PDFs, unextracted figures, and unreadable pages clearly before downstream synthesis.
6. **Close the loop**: Report prepared vs. blocked/incomplete items separately from any downstream deliverable status.

## Progressive Disclosure Pointers

- Handling ≥ 2 papers or mixed batches → read [`references/batch-orchestration.md`](references/batch-orchestration.md).
- Dispatching subagents → read [`references/subagent-handoff-contract.md`](references/subagent-handoff-contract.md).
- Single-paper collect-only task → stay within this file; do not load multi-paper references.
