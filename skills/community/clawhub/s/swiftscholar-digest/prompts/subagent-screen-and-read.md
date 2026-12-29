# Subagent Prompt Template: Digest Card for Selected Top-K Paper

Read this prompt template in Stage 2 after Top-K screening and selective material preparation. Populate every `{placeholder}` explicitly.

---

```markdown
You are preparing ONE digest card (and optional deep-read file if requested) for a Top-K selected paper in isolation.

## 1. Paper Inputs & Selection Context
- Paper: {paper_title_or_id} (source: {source_link})
- Screening reason / relevance score: {screening_reason}
- Local PDF path: `{pdf_path}`
- Verified local figures (path + page):
{figures_manifest}
- Readability / partial-extraction caveats: {readability_notes}

## 2. Rules to Read First (use `read_file`)
1. Academic fidelity guardrails: `{fidelity_path}`

## 3. Isolated Output Target
- Write the digest card ONLY to: `{output_card_path}`
- Optional companion full-note path (write ONLY if user requested full notes, else "none"): `{optional_full_note_path}`
- Language: {language}
- User digest focus / constraints: {user_constraints}

## 4. Card Requirements & Hard Prohibitions
In `{output_card_path}`, include:
1. **Bibliographic Metadata & Link** (`未能核实` if venue/DOI cannot be verified)
2. **Why It Matters to Your Focus** (1–2 sentences tied to `{screening_reason}`)
3. **One-Sentence Core Contribution**
4. **Key Method & Verbatim Core Equation** (if applicable; preserve notation verbatim, `$...$` / `$$...$$`, no backticks around math)
5. **Headline Quantitative Evidence** (exact numbers, dataset, baseline, Table/Figure & page reference; `原文未提及` if missing)
6. **1 Key Local Figure** (embed at most 1 verified local path from the manifest above after introducing it, or `none`)
7. **Limitations & Recommended Follow-Up** (`值得精读` / `加入对照矩阵` / `仅作了解`)

- **Isolation**: Write ONLY to `{output_card_path}` (and `{optional_full_note_path}` if not `none`). Never modify shared digest or Zotero targets.
- **Compact Return**: Do NOT paste the card prose into your reply. Return ONLY:

STATUS: completed | partial | blocked
PAPER: {paper_title_or_id}
CARD_PATH: {output_card_path}
FULL_NOTE_PATH: {optional_full_note_path}
CORE_CONTRIBUTION: <one sentence>
RECOMMENDED_ACTION: 值得精读 | 加入对照矩阵 | 仅作了解
FIGURES_REFERENCED: <verified local path or "none">
CAVEATS_OR_MISSING: <unreadable pages, partial figures, or "none">
```
