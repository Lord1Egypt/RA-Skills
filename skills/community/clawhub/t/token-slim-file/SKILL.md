---
version: 1.0.1
name: "Token Slim File"
display_name: "Token Slim File"
display_name_en: "Token Slim File"
description: "When an AI reads your files, the tokens it saves are visible and verifiable. Token Slim File feeds only the sections, rows, tables and conclusions relevant to the current question, instead of stuffing the entire file into context; across 10 real samples, the 9 valid samples cut fed tokens by 55.38% on average (99.99% on a large spreadsheet by pulling matching rows), with 100.0% key-information retention. Covers 8 common file formats (Word, PowerPoint, Markdown, plain text, PDF, CSV, JSON, HTML), for anyone using an AI assistant to read quotations, reports, decks and other files. Actual savings depend on file type and redundancy; before editing any file, the full original is fetched and validated as usual."
description_zh: "AI 读文件，省下的 Token 看得见、核得过。省Token文件只取当前问题用得上的章节、行列、表格与结论，不再把整份文件一股脑塞进上下文；10 份真实样张中 9 份有效样张平均省 55.38% 投喂 token，大表格按问题取行省 99.99%，关键信息保留 100.0%。覆盖 8 种常见文件格式（文字文档、演示稿、标记文档、文本、PDF、表格、配置与网页文件），适合用 AI 助手读报价单、报表、演示稿和各类文件的人。实际省幅随材料类型与冗余度而定，改文件前现取完整原件并照常校验。"
description_en: "When an AI reads your files, the tokens it saves are visible and verifiable. Token Slim File feeds only the sections, rows, tables and conclusions relevant to the current question, instead of stuffing the entire file into context; across 10 real samples, the 9 valid samples cut fed tokens by 55.38% on average (99.99% on a large spreadsheet by pulling matching rows), with 100.0% key-information retention. Covers 8 common file formats (Word, PowerPoint, Markdown, plain text, PDF, CSV, JSON, HTML), for anyone using an AI assistant to read quotations, reports, decks and other files. Actual savings depend on file type and redundancy; before editing any file, the full original is fetched and validated as usual."
summary: "AI reads only the file sections that matter — 55.38% fewer tokens on average, visible and verifiable"
tags: ["document slimming", "token savings"]
capabilities: ["document parsing", "token optimization"]
examples_en:
  - "What are the unit price, quantity and settlement terms of BETRCG79 in this quotation?"
  - "Pull the rows for Huaxiang Shares from this spreadsheet: shareholder name, changed shares and announcement date only."
  - "What are the four deliverables across the stages in this deck?"
examples_zh:
  - "这份报价单里 BETRCG79 的单价、数量和结算条款是什么？"
  - "把这份表格里华翔股份的减持行挑出来，只给我股东名称、变动数量和公告日。"
  - "这份演示稿里四个阶段的可交付分别是什么？"
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_file", "document_optimization"]
---

## Delivery case | Quotation (Word) — unit price and quantity

### Real input (question and source excerpt)

What are the unit price, quantity and settlement terms of BETRCG79 in this quotation?

Source excerpt: MATERIAL CODE: BETRCG79

### Real output (kept excerpt)

No.=001; MATERIAL CODE=BETRCG79; DESCRIPTION OF PRODUCTS=Rubber Belt EP100 1200mmW x4PLY x8mmt x3mmtx50ML Black Edge; QTY (PC)=1; UNIT PRICE (USD/PC)=3590.00; SUB-TOTAL (USD)=3590.00; settlement terms: full T/T within 30 days from B/L date.

Measured: 1,676 -> 426 tokens, 74.58% reduction, 100.0% key-information retention.

## Why it stands out

1. **Question-first, never whole-file dumps**: Keep only the sections, rows, tables and conclusions that matter, ranked by relevance; one-click converters and layout rebuilders feed the whole document.
2. **Visible, verifiable savings**: Across 10 real samples, the 9 valid ones cut fed tokens by 55.38% on average with 100.0% key-information retention and 0 structure-equivalence errors; every run reports before/after counts and kept/dropped items.
3. **Local, offline, read-only sources**: No always-on model service, no per-page fees, and nothing leaves your machine.
4. **Stops when it should, keeps the original for edits**: Scanned pages get OCR first and oversized files are split by question; no invented text, no dropped numbers, and the full original is fetched and validated before any edit.

## Enable and trigger

Once installed and enabled, any task where an AI reads Word, WPS, Excel, PowerPoint, PDF, OFD, or text/config/system-software files is slimmed automatically on demand, with no per-turn reminder; the full original is fetched and validated before any file is edited.

## Delivery case 1 | Quotation (Word) — unit price, quantity and settlement terms

**Real input (question)**: What are the unit price, quantity, total and settlement terms of BETRCG79?

**Real input (source excerpt)**: MATERIAL CODE: BETRCG79

**Real output (kept excerpt)**: No.=001; MATERIAL CODE=BETRCG79; DESCRIPTION OF PRODUCTS=Rubber Belt EP100 1200mmW x4PLY x8mmt x3mmtx50ML Black Edge; QTY (PC)=1; UNIT PRICE (USD/PC)=3590.00; SUB-TOTAL (USD)=3590.00; settlement terms: full T/T within 30 days from B/L date.

Measured: 1,676 -> 426 tokens, 74.58% reduction, 100.0% key-information retention.

## Delivery case 2 | Large spreadsheet (CSV) — pull matching rows before platform limits

**Real input (question)**: Pull shareholder name, changed shares and announcement date for the target shareholder.

**Real output (kept excerpt)**: Matching rows only, normalized to compact column=value lines with repeated headers and empty cells removed.

Measured: 29,773,332 -> 1,539 tokens, 99.99% reduction, 100.0% key-information retention.

## Delivery case 3 | Pitch deck (PowerPoint) — slide points by question

**Real input (question)**: What are the four stages and their deliverables?

**Real output (kept excerpt)**: Slide titles, matching bullet points and tables, with masters, page numbers and decorative images dropped.

Measured: 8,484 -> 6,255 tokens, 26.27% reduction, 100.0% key-information retention.

## Use boundary and fidelity loop

- **Use boundary**: Read the slim copy during locating and comprehension; fetch and validate the full original before editing any file. Every run reports which levels were kept, what was dropped, and how many input tokens were saved.
- **Forbidden scenarios**: Pixel-level acceptance, brand-color matching, evidence or copyright review, and full compliance audits go straight to the complete original.
- **Diff manifest**: Every output lists kept and dropped items with before/after token counts; missing whitelist items are re-read first, and if unrecoverable the run rolls back to the full original.
- **Behavioral equivalence**: Table rows align to original column positions, sub-headers merge into column names, duplicate column names are disambiguated; conclusions, figures, proper nouns, dates and negations stay in a whitelist with 0 structure-equivalence errors.
- **Contract protection**: Source files are read-only, output is saved as a separate copy, visual and text tokens are accounted separately, and scanned pages are never invented as text.
- **Closure completeness**: Scanned pages get OCR first, oversized files are split under platform limits so only matching sections are sent, and follow-up turns carry only the index and deltas.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router.
For picking a more economical model, use the model selection and model advisor skills from the same family.
