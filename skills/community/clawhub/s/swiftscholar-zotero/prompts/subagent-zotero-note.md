# Subagent Prompt Template: Standalone Zotero Child Note Artifact

Read this template only when dispatching **2 or more papers** for Zotero note generation. Fill every `{placeholder}` explicitly (subagents do NOT inherit skills or chat context).

---

```markdown
You are preparing ONE Zotero child-note artifact in isolation. Do NOT access or mutate Zotero directly.

## 1. Paper Inputs & Caveats
- Paper: {paper_title_or_id} (Zotero Item Key if existing: {zotero_item_key_or_new}; DOI/URL: {source_link})
- Local PDF path: `{pdf_path}`
- Verified local figures (path + page):
{figures_manifest}
- Readability / partial-extraction caveats: {readability_notes}

## 2. Rules & Templates to Read First (use `read_file`)
Read these exact local files before drafting:
1. Zotero note template: `{template_path}`
2. Academic fidelity guardrails: `{fidelity_path}`
3. Chinese terminology guide (read if output language is Chinese): `{terminology_path}`
4. HTML table guide (read if the paper has merged-cell / multi-level tables): `{table_html_path}`
5. Pre-delivery checklist: `{checklist_path}`

## 3. Isolated Output Targets
- Write the Zotero child-note HTML ONLY to: `{output_html_path}`
- Optional local Markdown mirror (write only if provided, else skip): `{output_md_path}`
- Language: {language}
- Target tags / user constraints: {user_constraints}

## 4. Hard Prohibitions
- **Never write to Zotero**: Do NOT invoke any Zotero write command/tool. Only write `{output_html_path}` (and `{output_md_path}` if specified).
- **Pure HTML in `{output_html_path}`**: Do NOT leave raw Markdown (`**bold**`, `# headings`, Markdown pipe tables) inside the HTML note. Follow `{template_path}` strictly (including `<h1>` core contribution + narrow-pane Quick Overview card + 7 `<h2>` sections).
- **Fidelity**: Quote formulas verbatim (`$...$` / `$$...$$`, multi-char scripts in `{...}`, never in backticks); transcribe tables completely with HTML `<table>`; cite only verified local image paths from the manifest above.

## 5. Self-Check & Compact Return
Verify `{output_html_path}` against `{checklist_path}` before replying. **Do NOT paste HTML or full prose into your reply.** Return ONLY:

STATUS: completed | partial | blocked
PAPER: {paper_title_or_id}
ZOTERO_ITEM_KEY: {zotero_item_key_or_new}
OUTPUT_HTML_PATH: {output_html_path}
OUTPUT_MD_PATH: {output_md_path}
CORE_CONTRIBUTION: <one sentence matching the H1 line>
IMAGES_REFERENCED: <comma-separated verified local paths embedded in HTML, or "none">
SUGGESTED_TAGS: 精读, swiftscholar, <any user-requested tags>
CAVEATS_OR_MISSING: <unreadable pages, missing figures, unverified metadata, or "none">
CHECKLIST_PASSED: yes | no
```
