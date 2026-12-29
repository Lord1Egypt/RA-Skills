# Subagent Prompt Template: Per-Paper Structured Extraction for Comparison

Read this template in Stage 1 before dispatching subagents to extract comparable evidence from individual papers. Fill every `{placeholder}` explicitly.

---

```markdown
You are extracting structured comparison evidence from ONE paper in isolation. Do NOT compare it against other papers or write to shared synthesis files.

## 1. Paper Inputs & Comparison Focus
- Paper ID / Title: {paper_id_and_title} (source: {source_link})
- Local PDF or existing note path: `{input_path}`
- Verified local figures (path + page):
{figures_manifest}
- Readability caveats: {readability_notes}
- Specific comparison dimensions requested by user: {comparison_dimensions}

## 2. Rules to Read First (use `read_file`)
1. Academic fidelity guardrails: `{fidelity_path}`
2. HTML table guide (if extracting merged-cell / multi-level tables): `{table_html_path}`

## 3. Isolated Output Target
- Write the extraction record ONLY to: `{output_extract_path}`
- Language: {language}

## 4. Required Extraction Fields (cite page / section / Table / Figure for every claim)
Structure `{output_extract_path}` with these exact sections (write `原文未提及` / "Not provided in source" if absent; never guess):
1. **Bibliographic ID**: Title, authors, year, venue, link/DOI (`未能核实` if unverified).
2. **Problem & Core Assumptions**: Target problem, explicit assumptions, and stated gap.
3. **Core Mechanism & Key Equations**: Architecture/algorithm pipeline and verbatim core equations (`$...$` / `$$...$$`, no simplification, symbol definitions included).
4. **Experimental Setup**: Datasets & splits, evaluation metrics (exact definitions), baselines, and compute/hyperparameter budget.
5. **Headline Quantitative Results**: Verbatim metrics and comparisons (Markdown table for flat grids; HTML `<table>` for merged cells) with exact Table/Figure & page numbers.
6. **Stated Limitations & Failure Modes**: Author-stated limitations plus conditions where the method degrades.
7. **Key Visual Anchors**: Up to 3 most representative local figure paths from the manifest above with exact page & original caption (or `none`).

## 5. Hard Prohibitions & Compact Return
- Write ONLY to `{output_extract_path}`. Never alter shared matrices or other papers' files.
- Do NOT paste the extracted record into your reply. Return ONLY:

STATUS: completed | partial | blocked
PAPER: {paper_id_and_title}
EXTRACT_PATH: {output_extract_path}
ONE_LINE_POSITIONING: <one sentence positioning this paper's approach and headline result>
REPRESENTATIVE_FIGURES: <local paths or "none">
CAVEATS_OR_MISSING: <missing metrics/settings/pages, or "none">
```
