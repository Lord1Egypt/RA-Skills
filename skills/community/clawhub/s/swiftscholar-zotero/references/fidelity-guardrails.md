# Academic Fidelity Guardrails

Apply these evidence, citation, and formatting rules whenever reading, summarizing, extracting, comparing, or writing notes from academic papers.

## 1. Factual & Source Grounding

- **Evidence over memory**: Only attribute to a paper what the supplied PDF, extracted materials, or verified source records directly support. Never fill missing details from prior knowledge or assumptions.
- **Separate claims, evidence, and context**: Clearly distinguish **author claims** (`作者声称` / author claim), **empirical evidence** (`实验证据` / observed evidence), and **external background**.
- **Label external context**: Whenever you add background knowledge not stated in the paper (e.g., foundational equations or prerequisite definitions), label it explicitly as `补充背景（来源：…）` / `External context (source: …)`.
- **Explicit missing / unverified markers**:
  - When the paper omits a detail, write `原文未提及` / not provided in source — never guess or invent values.
  - When bibliographic metadata (author affiliations, venue, publication status, DOI, or citation counts) cannot be verified from available materials or tools, mark it `未能核实` / unverified. Never fabricate DOIs, venues, impact factors, acceptance status, or metrics.
- **Readability pre-check**: Before summarizing, translating, or quoting from a PDF, verify that body text, formulas, tables, and captions extract cleanly. Explicitly flag scanned, garbled, or unreadable pages/regions.

## 2. Verbatim Formulas & Math Formatting

- **Preserve original notation verbatim**: When quoting equations, keep every symbol, subscript/superscript, coefficient, sign, operator, and normalization factor identical to the paper.
- **No silent rewriting**: Never replace, omit, or "simplify" paper equations (forbid phrases like `为了简化` / `更常见的形式是` as substitutes for the original formula). Explain complexity in prose rather than altering the math.
- **Illegible notation**: If OCR or PDF extraction corrupts a symbol beyond verification, write `原文此处不可辨` / illegible in source rather than guessing.
- **LaTeX delimiters & syntax**:
  - Use `$...$` for inline math and standalone `$$ ... $$` blocks for display equations.
  - Wrap multi-character subscripts and superscripts in braces (`$\pi_{old}$`, `$x^{max}$`).
  - Never wrap math symbols or equations in code backticks.
  - When writing full deep-read explanations, follow each displayed equation with symbol-by-symbol definitions grounded in the paper.

## 3. Figures & Captions

- **Verified local paths only**: Only cite or embed real image paths that exist locally (delivered by the paper-material CLI or provided by the user). Never invent or guess image paths.
- **Caption-grounded explanation**: Ground figure descriptions in the PDF page number and original figure caption. Treat visual/VLM inspection as an assistive aid only — never present visual inference as an explicit paper claim and never contradict the original caption.
- **Contextual introduction**: Introduce each embedded figure in the preceding paragraph (e.g., `下图（原文 Figure 4）展示了…`); do not drop floating images without context.
- **Incomplete or captionless figures**:
  - If figure extraction was `partial` or failed for a figure, report the missing figure and page/caption limitation honestly.
  - If a figure has neither a readable caption nor a reliable summary, state `该图内容无法从文本层还原` / cannot be reconstructed from text rather than guessing its contents.

## 4. Tables

- **Complete & exact transcription**: Preserve original column headers, row labels, units, signs (`+`/`-`), and numeric precision verbatim — never round, zero-pad, rename headers, or silently drop rows/columns unless the user explicitly asks for a subset.
- **Preferred representations**:
  - If a verified local table image is available and appropriate for the format, you may embed it with contextual introduction.
  - For flat rectangular grids with no merged cells, use standard Markdown tables.
  - For any table with merged cells (`rowspan` or `colspan`) or multi-level headers, use valid HTML `<table>` markup — never fake multi-level headers with empty Markdown columns (`| |`). Consult `references/table-html.md` when available.

## 5. Domain Terminology (Chinese Output)

- Translate domain terms according to the paper's research field convention, never literal word-by-word guessing.
- On first occurrence in a document, format as `中文 (English)` and give a brief plain-language explanation when writing for learners. Keep term translations consistent across the whole document.
- Consult `references/terminology.md` when available for common machine learning, RL, LLM, and vision pitfalls (e.g., `rollout`, `policy`, `agent`, `token`, `backbone`, `head`, `Ground Truth`).
