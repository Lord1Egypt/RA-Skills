---
name: swiftscholar-read
description: Deep-read academic papers into structured Markdown notes, quick-skim triage briefs, topic-folder archives, or on-demand section/bilingual/formula verifications. Use when the user asks for 精读, 深度解析, 逐节拆解, 速览初筛, 按课题目录归档精读, or 核对某节原文/双语/公式/表格 (deep read, paper breakdown, quick brief, local topic archive, targeted section verification). Do NOT use for Zotero library writes (use swiftscholar-zotero), cross-paper synthesis/comparison matrices (use swiftscholar-compare), feed screening/Paper Daily (use swiftscholar-digest), or course exam revision plans / practice & mock exam authoring (use swiftscholar-exam).
license: MIT
---

# SwiftScholar Read（论文精读与本地课题归档）

Turn single or batched papers into verified, figure-grounded Markdown notes organized by topic folder, or run targeted on-demand section checks. Respond in the user's language (default Simplified Chinese for Chinese requests).

## Required CLIs & Install

- **`vowbook-paper-fetch`** (*Required for remote URLs/DOIs; optional when reading local PDFs*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and original figures from 226+ academic sources with one-time browser login reuse.
  - Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* · [Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **Runtime check & `--help` rule**: For remote links/DOIs, check `command -v vowbook-paper-fetch`; if missing, install directly via `npm install -g @psychoscales/vowbook-paper-fetch` (retry with `--registry=https://registry.npmjs.org` on 404; fall back to `npx --yes @psychoscales/vowbook-paper-fetch@latest` on permission errors), pausing with the install command & link above only if Node/npm is unavailable or install fails. Run `vowbook-paper-fetch --help` at runtime rather than assuming flags or output schemas. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run or surface its update command (`npm i -g <pkg>@latest`) afterward. For local PDFs/prepared materials, read directly and verify text, equations, tables, and captions extract cleanly (explicitly recording scanned, garbled, or `partial` figure gaps).

## Template & Progressive Disclosure Routing

1. **Check custom user templates first**: Look under `~/Documents/vowbook/swiftscholar/`. If the user already has a matching template there (or explicitly supplies one), follow it without overwriting or rearranging their files, while keeping [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md).
2. **Otherwise load ONLY the single matching built-in template**:
   - **Deep read / 精读 / 逐节拆解** (default when full reading requested) → [`templates/deep-read-7ch.md`](templates/deep-read-7ch.md)
   - **Quick skim / 速览 / 初筛** → [`templates/quick-brief.md`](templates/quick-brief.md)
   - **On-demand original / bilingual / formula / table check (核对某节原文或双语)** → [`templates/section-verify.md`](templates/section-verify.md). **Do NOT run full-paper translation by default**; verify only the requested passage, equation, table, or figure.
3. **Load references on demand**:
   - Always apply [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md).
   - Outputs in Chinese → also read [`references/terminology.md`](references/terminology.md).
   - Encountering tables with `rowspan`/`colspan` → also read [`references/table-html.md`](references/table-html.md).
   - Before final delivery → verify against [`references/checklist.md`](references/checklist.md).

## Single-Paper vs. Batch Subagent Execution

- **Single paper**: Read the selected template and references directly, write the output Markdown to the user's target path (or `<topic-folder>/<paper-slug>.md`), verify with [`references/checklist.md`](references/checklist.md), and report completion plus any unreadable/missing items.
- **Multiple papers (≥ 2)**:
  1. Prepare/verify all materials upfront (skip `failed` items cleanly while keeping them in the final report).
  2. Read [`prompts/subagent-deep-read.md`](prompts/subagent-deep-read.md) and assign **1 subagent per independent paper** (3–5 concurrent per wave), each writing to its own non-overlapping `<paper-slug>.md` path.
  3. Subagents do NOT inherit this skill — pass absolute L3 paths (`template`, `fidelity-guardrails.md`, `terminology.md`, `table-html.md`, `checklist.md`) so each subagent reads only what it needs and returns ONLY a compact summary.
  4. Parent reviews returned statuses, repairs/re-runs non-compliant outputs, and **serially updates any shared topic index (`index.md`)** once all subagents finish.
