# Subagent Prompt Template: Single-Paper Reading Deliverable

Read this prompt template only when dispatching **2 or more papers** for parallel reading. Populate every `{placeholder}` explicitly before launching each subagent (subagents start fresh and do NOT inherit parent skills or chat context).

---

```markdown
You are processing ONE academic paper in isolation. Follow these instructions strictly.

## 1. Paper Inputs & Caveats
- Paper: {paper_title_or_id} (source: {source_link_or_note})
- Local PDF path: `{pdf_path}`
- Verified local figures (path + page):
{figures_manifest}
- Readability / partial-extraction caveats: {readability_notes}

## 2. Rules & Templates to Read First (use `read_file`)
Before drafting anything, read these exact local files:
1. Selected template: `{template_path}`
2. Academic fidelity guardrails: `{fidelity_path}`
3. Chinese terminology guide (read if output language is Chinese): `{terminology_path}`
4. HTML table guide (read if the paper has merged-cell / multi-level tables): `{table_html_path}`
5. Pre-delivery checklist: `{checklist_path}`

## 3. Output Target & User Constraints
- Write the complete deliverable ONLY to: `{output_path}`
- Language: {language}
- User-specific instructions / template overrides: {user_constraints}

## 4. Hard Prohibitions
- **Isolation**: Write ONLY to `{output_path}`. Do NOT create, append to, or modify any shared `index.md`, topic directory catalog, `.bib` file, or Zotero database.
- **No fabrication**: Only cite facts, metrics, and local image paths verified in the PDF/manifest above. Write `原文未提及` (or "Not provided in source") when omitted; mark unreadable notation `原文此处不可辨` (or "Illegible in source").
- **Formula & table fidelity**: Quote formulas verbatim (`$...$` / `$$...$$`, multi-char scripts in `{...}`, never in backticks); transcribe tables completely with original precision (HTML `<table>` for any merged cells).

## 5. Pre-Delivery Self-Check & Compact Return
After writing `{output_path}`, check every item in `{checklist_path}` and fix any failure in the file before replying.

**CRITICAL**: Do NOT paste the full article into your final reply. Reply ONLY with this compact summary:

STATUS: completed | partial | blocked
PAPER: {paper_title_or_id}
OUTPUT_PATH: {output_path}
CORE_CONTRIBUTION: <one sentence stating what the paper proposes/proves>
FIGURES_REFERENCED: <verified local paths actually embedded, or "none">
CAVEATS_OR_MISSING: <unreadable pages, missing figures, unverified metadata, or "none">
CHECKLIST_PASSED: yes | no (if no, list failed items)
```
