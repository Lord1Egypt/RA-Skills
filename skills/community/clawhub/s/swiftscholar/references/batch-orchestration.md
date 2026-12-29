# Multi-Paper Batch Orchestration

Read this reference only when handling **2 or more papers** in a single request.

## 1. Upfront Inventory (Before Any Downstream Work)

Build a single tracking table keyed by stable item ID (`P1`, `P2`, ...) before dispatching subagents:

- Input source (URL, DOI, local PDF path, or existing workspace path)
- Material status (`ready` | `partial` | `failed` | `needs_auth`)
- Assigned isolated output path (must never overlap across items)
- Readability pre-check notes (scanned pages, garbled math, missing figure extractions)

Never silently drop a paper from the inventory if preparation fails or pauses.

## 2. Batch Material Preparation & Pre-Check

1. **Batch remote fetch first**: Prepare all remote links/DOIs upfront using the installed paper-material CLI (inspect its `--help` at runtime for batch invocation). Reuse local PDFs directly without fetching.
2. **Parse delivery status carefully**: Do not assume process exit code `0` means every figure and page succeeded. Inspect each item's delivered PDF path, extracted figure list, and `partial`/`failed` status.
3. **Run PDF readability pre-check**: Spot-check text extractability, equations, tables, and figure captions for each delivered PDF. Record any scanned/unreadable pages or missing figures in the inventory so subagents flag limitations instead of hallucinating from memory.
4. **Pause cleanly on auth walls**: If items require user sign-in or verification, deliver or queue what is unblocked (unless the user requires the full set atomically), explain which items need user action, and resume the same inventory once verified.

## 3. Subagent Concurrency & Grouping

- **One independent paper per subagent**: Keep contexts clean by isolating each independent paper in its own subagent.
- **Keep dependent papers together**: Only group multiple papers into the same subagent when they are explicit companion papers, follow-up errata, or shared-dataset series requiring line-by-line cross-reference during single-paper extraction.
- **Concurrency budget**: Dispatch **3–5 parallel subagents per wave** to avoid upstream LLM rate-limits, heavy PDF IO contention, and burst failures on large batches.
- **Skip `failed` items**: Do not dispatch a subagent for a `failed` or completely unreadable PDF; carry its failure status directly to the final report.

## 4. Path Isolation & Single-Writer Iron Rule

- **Non-overlapping per-paper paths**: Every subagent writes ONLY to its assigned isolated file path (e.g., `<paper-dir>/deep-read.md` or `<paper-dir>/zotero-note.html`).
- **Parent-only shared writes**: Never let parallel subagents append to or mutate shared targets concurrently:
  - Topic folder `index.md` / `README.md`
  - Cross-paper comparison matrices or Related Work drafts
  - Shared `.bib` files
  - Zotero library items, collections, attachments, tags, or child notes
- **Review before integrating**: After a wave finishes, verify each subagent's compact return status and spot-check output compliance before running the parent's serial integration step.
