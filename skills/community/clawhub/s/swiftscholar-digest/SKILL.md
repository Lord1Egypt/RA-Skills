---
name: swiftscholar-digest
description: Curate Paper Daily or weekly literature digests via a two-stage filter-before-fetch pipeline. Use when the user asks to 追踪最新论文, 筛选今日 arXiv/顶会列表, 生成 Paper Daily / 科研日报 / 周报, or screen a candidate list by relevance before selectively deep-reading Top K papers. Do NOT use for reading an already-chosen paper (use swiftscholar-read), saving into Zotero directly (use swiftscholar-zotero), or deep multi-paper synthesis (use swiftscholar-compare).
license: MIT
---

# SwiftScholar Digest（追新筛选与 Paper Daily）

Screen candidate paper lists on title + abstract **before** fetching full PDFs, so only high-signal Top K papers incur full download and reading cost. Respond in the user's language unless specified otherwise.

## Required CLIs & Install

- **`vowbook-rss`** (*Recommended for ongoing journal/preprint tracking; optional if using a pasted list or another search/feed CLI*) — SwiftScholar Paper Feed CLI: subscribes to journals and preprints (arXiv, Nature, etc.) and pulls only newly published unread entries for agent screening.
  - Install: `npm install -g @psychoscales/vowbook-rss` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* · [Product](https://www.psychoscales.com/en/vowbook/rss) | [中文](https://www.psychoscales.com/zh/vowbook/rss) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-rss) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)
- **`vowbook-paper-fetch`** (*Required for Stage 2 Top-K PDFs & figures*) — SwiftScholar Paper Fetch CLI: downloads local PDFs and native figures from 226+ academic sources for the selected Top K picks only.
  - Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* · [Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch)
- **Runtime check & `--help` rule**: Check `command -v vowbook-rss` and `command -v vowbook-paper-fetch` first. When needed for the current task (e.g., `vowbook-rss` for feed tracking unless the user already supplied a pasted candidate list / other search CLI, and `vowbook-paper-fetch` for Stage 2 Top-K downloads), install any missing CLI directly via `npm install -g @psychoscales/vowbook-...` (retrying with `--registry=https://registry.npmjs.org` on mirror 404, or falling back to `npx --yes @psychoscales/vowbook-...@latest` on permission errors); only stop to show install commands & links if Node/npm is unavailable or installation fails. Always inspect each CLI via `--help` at runtime; never hardcode flags, subcommands, or output schemas. On `VOWBOOK_INTERACTION` `update_available`, finish the task first and upgrade or surface `npm i -g <pkg>@latest` afterward.

## Two-Stage Cost-Control Pipeline

**Hard rule: NEVER blindly fetch PDFs or run deep reading for an entire unfiltered feed.** Always screen first, fetch selectively.

### Stage 1: Collect Candidates & Relevance Screening (Metadata / Abstracts Only)
1. Gather the candidate list from the user's supplied list, conference/arXiv feed, or installed search CLI (`--help`).
2. Score and rank every candidate on **title + abstract** against the user's research focus (include criteria such as topic match, methodological novelty, dataset/setting relevance, or exclusion keywords).
3. Partition into:
   - **Top K picks** (default K = 3–5 unless the user specifies otherwise)
   - **Watchlist** (worth 1-line awareness without PDF fetch)
   - **Filtered out**
4. If the user wants confirmation before downloading PDFs (or the list is ambiguous), show the ranked shortlist first and wait for confirmation; otherwise proceed to Stage 2 for Top K.

### Stage 2: Selective Prep, Parallel Read & Digest Assembly
1. Fetch PDFs and native figures **ONLY for the selected Top K** via the installed paper-material CLI (`--help`). Keep any `partial` or `failed` Top-K items visible.
2. Read [`prompts/subagent-screen-and-read.md`](prompts/subagent-screen-and-read.md) and dispatch **1 subagent per ready Top-K paper** (3–5 concurrent per wave) to write an isolated digest card (following [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md)).
3. Parent agent inspects returned summaries and compiles the final digest using [`templates/daily-digest.md`](templates/daily-digest.md) (or the user's custom digest template).
4. **Optional downstream handoff**: If the user also wants full 7-chapter notes or Zotero archiving for the Top K picks, hand off only those verified Top-K items to `swiftscholar-read` or `swiftscholar-zotero`.

## Progressive Disclosure Pointers

- Always follow [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md).
- Read [`prompts/subagent-screen-and-read.md`](prompts/subagent-screen-and-read.md) and [`templates/daily-digest.md`](templates/daily-digest.md) only after Stage 1 identifies Top K.
