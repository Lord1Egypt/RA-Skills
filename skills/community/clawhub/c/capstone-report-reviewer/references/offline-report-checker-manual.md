# Offline Report Checker Manual (`thesis_check.py`)

Pure Python standard library (parses `.docx` OpenXML directly; no `python-docx` dependency). Offline, read-only against your draft.

## 1. Check items (`--checks`)

Default: `spec,xref,refs,structure`. `layout` is **opt-in** — include it explicitly (`--checks spec,xref,refs,structure,layout`) to run page/object checks.

- **`spec`**: FAIL on abstract-claim vs testing-result conflicts for the same labeled metric; design targets in design chapters differing from measured results are INFO only.
- **`xref`**: duplicate/missing/uncited figure & table numbers; bibliography number duplicates/gaps/missing/unused entries; **citation first-appearance order** (WARN `REF_CITE_ORDER` — apply to numeric sequential style only; ignore for author-date style).
- **`refs`**: unfilled placeholders, GB/T 7714 `[J]`/`[D]`/`[M]` + year, IEEE year + quoted title, duplicate titles. **This tool never verifies whether a reference actually exists online** — check CNKI/IEEE yourself.
- **`structure`**: level-1 outline, engineering evidence-chain stages, and template level-1 chapters via `--template`.
- **`layout`** (optional): `.docx` only; on `.md`/`.txt` it returns INFO `LAYOUT_SKIP` and exit code stays 0 (unless other checks fail).

## 2. Bibliography parsing improvements

- **Line-wrap continuation merging**: non-heading lines inside the References section that do not start a new entry are merged into the previous entry. Years or page numbers wrapped onto a second line no longer trigger false `REF_FORMAT` missing-year failures.
- **Numbering forms**:
  - Text `.md`/`.txt`: `[1] Author...` and, inside the References section, `1. Author...`.
  - Word `.docx` auto-numbered lists (`w:numPr` numbers not stored as literal text): paragraphs under the References heading at `lvl=0` with `numFmt=decimal` get their number restored from `word/numbering.xml` as `[n]` before checking.
  - Limits: `bullet` lists are not turned into reference numbers; multi-level custom labels like `[3-1]` are not mapped across levels.
- **Title extraction**: quoted title if present; for GB/T entries, text after the last `. ` before the `[type]` marker — avoids treating an author middle name after initials (`Smith J. Robertson`) as the article title and producing false duplicate-title FAILs for two papers by the same author.

## 3. Layout & object pairing (`layout`)

Severity policy: **WARN / INFO only, never FAIL** (university templates differ; add `--strict` if you want warnings to return exit code 1).

| Code | Meaning |
|---|---|
| `LAYOUT_SKIP` | Input is `.md`/`.txt` (no layout XML); skipped with INFO |
| `PAGE_SIZE_WARN` | Page size not A4 (21.0 x 29.7 cm, portrait or landscape, ±0.4 cm tolerance) |
| `PAGE_MARGIN_TIGHT` | Any margin (top/right/bottom/left) narrower than 1.5 cm |
| `PAGE_MARGIN_DIFF` | Compared with a `.docx` `--template`, any margin differs by >0.5 cm (skipped with note if template has no XML) |
| `BODY_FONT_MIX` | Body paragraphs (>=15 chars, non-heading, non-caption, non-bibliography) deviating from Normal/base style size: >=3 paragraphs and >=20% share |
| `FIG_CAP_ABOVE` | No image object in 3 non-empty blocks above caption, but an image within 2 blocks below |
| `FIG_NO_IMG` | No `w:drawing`/`w:pict` image object within 3 blocks above or 2 blocks below the figure caption |
| `TAB_CAP_BELOW` | No table in 3 blocks below caption, but a table within 2 blocks above |
| `TAB_NO_TBL` | No `<w:tbl>` table object within 3 blocks below or 2 blocks above the table caption |

Non-empty blocks include image-only paragraphs (a paragraph containing `w:drawing` with no text counts as non-empty). Floating images anchored in distant paragraphs may sit outside the window — treat `FIG_NO_IMG` as a prompt to inspect, not a verdict.

### Real run on text sample (layout explicitly requested)

Command: `python scripts/thesis_check.py examples/demo_thesis_en.md --checks layout --lang en` (exit code `0`)

```text
# Capstone Report Offline Check Report

## File: examples/demo_thesis_en.md
### [5] Page layout & figure/table objects (docx XML)
- [INFO][LAYOUT_SKIP] Page-layout XML checks apply to .docx only (text input skipped, not an error): run this check on the exported .docx file

Summary: FAIL 0 / WARN 0 / INFO 1
```

### Real run on a synthetic flawed `.docx`

Minimal OpenXML fixture (non-A4 size, narrow right margin, figure caption above image, table caption below table, orphan figure caption) — exit code `0`:

```bash
python scripts/thesis_check.py ./flawed_layout_sample.docx --checks layout --lang en
```

```text
# Capstone Report Offline Check Report

## File: en_layout_demo_bad.docx
### [5] Page layout & figure/table objects (docx XML)
- [WARN][PAGE_SIZE_WARN] Page size is not standard A4: 26.5x29.7cm (A4 is about 21.0x29.7cm)
- [WARN][PAGE_MARGIN_TIGHT] Page margin narrower than 1.5cm (may affect binding): top=1.41cm, right=0.71cm
- [WARN][FIG_CAP_ABOVE] Figure caption appears above the image (convention is below): Figure 2-1 Block diagram capti (caption para 1)
- [INFO][LAYOUT_INFO] Page layout & object pairing overview: Page 26.5x29.7cm; margins top=1.41cm, right=0.71cm, bottom=1.76cm, left=3.0cm; figure pairing 1/2, table pairing 1/1

Summary: FAIL 0 / WARN 3 / INFO 1
```

## Added Support: APA / Harvard Author-Date Style and LaTeX (`.tex` + `.bib`)

- `--style apa` or `--style harvard`: drops the `[J]` tag and quoted-title requirements, checks year (allows `n.d.`), placeholders and duplicate titles (parsed after `(year). `). `xref` skips numeric `[n]` ordering for these styles and cross-checks in-text `(Author, 2023)` / `Author (2023)` against bibliography first-author surname + year (`REF_APA_CITE_MISSING` is WARN).
- LaTeX `.tex` input (Overleaf): strips unescaped `%` comments, maps `\section` levels, checks `\ref` vs `\label` (`TEX_REF_MISSING`, `TEX_LABEL_DUP`) and cross-checks `\cite{...}` keys against `.bib` (undefined key = FAIL `BIB_CITE_MISSING`; uncited entry or missing `author`/`title`/`year` = WARN). Pass `--bib ./refs.bib` or let it scan `.bib` files next to the `.tex`; if none is found it degrades to an INFO note instead of failing.

Real output of `python scripts/thesis_check.py --demo --style apa --lang en`:

```text
# Capstone Report Offline Check Report

## File: examples/demo_thesis_en.md
### [1] Cross-section specification consistency
- [INFO][SPEC_INFO] Metric distribution (INFO for manual review, not an error): accuracy/error = ±0.5℃ (found in abstract/spec/test; design targets vs measured values shown for comparison)
- [INFO][SPEC_INFO] Metric distribution (INFO for manual review, not an error): response time = 2.1s (found in abstract/test; design targets vs measured values shown for comparison)
- [INFO][SPEC_INFO] Metric distribution (INFO for manual review, not an error): temperature range = 0.0-80.0℃ (found in spec; design targets vs measured values shown for comparison)
### [2] Figure/table and citation numbering
- [INFO][XREF_INFO] Figure/table numbering overview: 2 figure caption(s), 2 distinct in-text reference(s)
- [INFO][XREF_INFO] Figure/table numbering overview: 1 table caption(s), 1 distinct in-text reference(s)
### [3] Reference format & placeholders (authenticity still yours to verify)
- [INFO][REF_INFO] Reference overview: 2 entries (style rule: apa)
### [4] Chapter structure outline
- [INFO][TPL_INFO] Template comparison overview: Design and Implementation of a Dormitory Electrical Safety Outlet / 1 Introduction / 2 System Design and Specifications / 3 Hardware Design / 4 Software Design / 5 Testing and Results / 6 Conclusion
- [INFO][CHAIN_INFO] Stages detected: Introduction, System Design, Hardware Design, Software Design, Testing, Conclusion; Stages not seen in this text: - (expected when checking only one chapter)

Summary: FAIL 0 / WARN 0 / INFO 8
```


## Trace matrix handoff: `--baseline`

Passing `--baseline ./baseline.json` (or a traceability CSV path) automatically adds `baseline` to `--checks`; you can also run `--checks baseline` alone. Unlike `spec` (which relies on the built-in `SPEC_KEYS` vocabulary and checks abstract-vs-testing consistency), `--baseline` checks thesis results against your own Must/Should targets and measured values from `trace_check`, so custom task-book metrics work once keywords are set.
