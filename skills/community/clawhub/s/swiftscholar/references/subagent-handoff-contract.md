# Subagent Handoff Contract

Read this reference whenever dispatching paper tasks to subagents.

> **Critical constraint**: Subagents start with a fresh context — they **do NOT inherit** parent skills, parent conversation history, or implicit rules unless explicitly passed or instructed to read them.

## Mandatory 6-Slot Dispatch Contract

Every subagent prompt MUST populate all 6 slots:

1. **Paper Identity & Verified Inputs**
   - Paper ID / title / original URL or DOI
   - Verified local PDF path (and existing note path, if updating)
   - Verified local figure manifest (path + page number/caption status)
   - Readability & `partial` caveats from pre-check (missing figures, scanned/garbled pages)
2. **Explicit L3 Rule Paths (`read_file` upfront)**
   - Instruct the subagent to read the exact local template and reference files (absolute paths) before generating output, rather than pasting multi-thousand-word guides into the prompt.
3. **Isolated Output Target**
   - Exact single-paper output file path (e.g., `/abs/path/to/paper-xxx/output.md` or `zotero-note.html`).
4. **Task Goal, Language & User Constraints**
   - Exact requested output language, tone, audience, and any custom user template or constraints.
5. **Hard Prohibitions**
   - Write ONLY to the assigned isolated output file; **never** write to shared indexes, comparison docs, `.bib` files, or Zotero.
   - Never fabricate citations, DOIs, venues, metrics, or figure paths; mark missing items `原文未提及` / not provided and unreadable notation `原文此处不可辨` / illegible.
   - Preserve formulas verbatim (no simplification/rewriting) and transcribe tables completely (HTML `<table>` for merged cells).
6. **Compact Return Contract**
   - **Never paste full generated prose back into the reply** (returning 5,000+ words per subagent floods the parent context).

## Compact Return Schema (Max ~10 Lines)

Require every subagent to end with only this structured summary:

```text
STATUS: completed | partial | blocked
PAPER: <title or id>
OUTPUT_PATH: <absolute path written>
CORE_CONTRIBUTION: <one sentence summarizing what the paper proposes/proves>
FIGURES_REFERENCED: <comma-separated verified local paths, or "none">
CAVEATS_OR_MISSING: <unreadable pages, partial missing figures, unverified metadata, or "none">
CHECKLIST_PASSED: yes | no (list any failed item)
```

## Parent Post-Dispatch Checklist

- If `STATUS` is `blocked` or `CHECKLIST_PASSED` is `no`, inspect the output file and either re-prompt that single subagent to fix or surface the gap honestly to the user.
- Integrate shared artifacts (Zotero writes, topic folder index, cross-paper synthesis) serially in the parent agent only after subagents complete.
