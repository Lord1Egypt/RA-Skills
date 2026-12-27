---
name: capstone-report-reviewer
examples_en:
- Review my capstone report chapter structure
- How do I organize test data credibly?
- My similarity score is too high - what should I check?
version: 1.4.0
displayName: Capstone Report Reviewer
description: "Capstone report reviewer: offline spec/citation checks (APA/IEEE), LaTeX bib, traceability, repo & chart tools."
license: MIT-0
---



# Capstone Report Reviewer

Turn your capstone report / FYP dissertation (embedded, software, AI or mechatronics) from a "product manual" into an "engineering verification report". The report's job is not to narrate — it is to convince the examiners: **you designed this system, you know why every module is the way it is, and it actually runs.**

**Scope (fixed)**: outputs **structure reviews, methods and wording feedback** — never ghostwrites, never fabricates data. All test data must come from your real experiments (examiners check the report against the physical demo; invented data collapses under one question).

## Academic Integrity — Read This First

- **Three-tier policy**: most universities set Prohibited / Allowed-with-disclosure / Encouraged **per assessment task**. Check the course outline first — you cannot read it for the student.
- **AI prose submitted as your own writing is misconduct** at most institutions; structure review and method feedback are commonly allowed with disclosure. Follow your own institution's published policy.
- **Process evidence beats detector guesswork**: Turnitin-style AI flags trigger human review — keep drafts, version history, and the ability to explain every decision in a viva.
- **Fabricated citations are the #1 way students get caught.** Every reference must be real and verified by you. File the institution's **AI Use Declaration** honestly where required.

## Quick Start

The checker uses Python 3.8+ stdlib only (reads `.docx` XML directly; no third-party install, no network, never edits your file).

1. **Zero-setup first run (skill root)**:

```bash
python scripts/thesis_check.py --demo --lang en
python scripts/trace_check.py --demo --lang en
python scripts/repo_check.py --demo --lang en
python scripts/stats_chart.py --demo --lang en
python tests/test_thesis_check.py
```

2. **Check your draft (`.md`/`.txt` or `.docx`)**:

```bash
python scripts/thesis_check.py ./draft.docx --checks spec,xref,refs,structure --style ieee --lang en
python scripts/thesis_check.py ./draft.md --template ./university_template.docx --lang en
```

**Extras**: `--style apa|harvard`, `.tex`+`--bib` checks and opt-in `--checks layout` (docx, WARN). `scripts/trace_check.py` (7-col scope vs measured) and `scripts/repo_check.py` + `scripts/stats_chart.py` (repo hygiene, mean±SD SVG charts): manuals in `references/traceability-matrix-manual.md`, `references/offline-report-checker-manual.md` and `references/delivery-and-chart-checker-manual.md`. `--baseline` (from `trace_check.py --export-baseline` or trace CSV; fill `Keywords` column) flags off-target Must values (`BASELINE_TARGET_MISS` FAIL) and missing/drifting values (WARN); demo: `examples/demo_baseline.json` + `examples/demo_baseline_thesis.md`.

3. **Chat review (no script required)**:

> Program shape: US/CA capstone (20–40 pages). I am halfway through my report — paste Ch.2 specs and Ch.5 results and tell me where the engineering evidence chain breaks before I keep writing.

**Exit codes**: `0` = no FAIL; `1` = FAIL (or WARN with `--strict`); `2` = input error (missing file, `.pdf`, bad `--checks` value) with clean stderr hint.

## Program-Shape Variants (Step 0 — pin the system first)

Ask once which system the student is in and record it. **Defaults, not rules — the course outline wins** [VERIFY: stage names and dates against your outline]. Detail: `references/program-shape-profiles.md`.

| Profile | Oral stage & default minutes | Report & interim checkpoint |
|---|---|---|
| US / Canada | talk + demo + Q&A, 10–15 min | pages 20–40 · design review |
| UK / Ireland | viva (often **no slides**), ~45–60 min | words 8,000–12,000 · formative feedback |
| Australia / NZ | short talk + individual Q&A, ~10 min | words 6,000–15,000 · mid-semester review |
| Continental Europe | Kolloquium 10–20 min, or written-only | pages + ECTS hours · interim report |
| India | talk + submission, 10–15 min | pages 40–80 · semester review |

**Ethics gate (hard rule)**: if anyone besides the builder uses the device or answers its questionnaire, ethics review takes **2–8 weeks** — submit in week 1 parallel with procurement and never collect human data before approval. Too late → bench-only demo with simulated data, stated plainly in the report `[SUPERVISOR: confirm ethics requirement]`.

**Applied here**: budget in pages vs words; external examiners (UK/IE) need each design constraint and ethics reference explicit; EU written-only chains must close on the page.

## When to Use This

Starting the report (need evidence-chain plan) · halfway with broken chapter logic · pre-submission consistency check · similarity/AI-flavor concerns · preparing traceable numbers for Q&A.

## Chapter-by-Chapter Framework: The Engineering Evidence Chain

Mirrors V-model verification: **intro states need → design proves feasibility → HW/SW implement → testing closes loop**. Full detail: `references/chapter-by-chapter-framework.md` and `references/writing-and-format-rules.md`.

| Chapter | What it proves | Core content & non-negotiable rule | Classic failure |
|---|---|---|---|
| Abstract (last) | System result | ~300-word contract with quantified specs matching Ch.2 & Ch.5; 3–5 specific keywords | Unquantified claims or mismatched numbers |
| 1 Intro | Demand source | Pain point → 3–4 literature lines (real citations) → 3–5 objectives mapped to chapters | "With the development of technology" fluff |
| 2 System Design | Feasibility | Spec table + one-page block diagram + 2–3 option comparison on constraints (current/voltage/cost) | Chip spec dump or "because it was cheap" |
| 3 Hardware | Circuit reliability | Per module requirement → candidate chips → circuit math & protection; power budget & filter cutoff | Schematic dump; vendor HAL claimed as own work |
| 4 Software | Algorithm validity | Flowchart + state diagram with transitions + I/O & bounds + ISR priorities; ≤20-line debugged snippets | Flowchart logic differs from real code |
| 5 Testing | Performance | Rig + instruments, customizable case tables, error sources, multi-hour stability, 1–2 debug stories | One success screenshot; no boundary cases |
| 6 Conclusion | Self-awareness | Item-by-item spec verdict + 2 real limitations + concrete next step; specific thanks ≤1 page | "Due to time constraints" |

**Write-as-you-build & tables**: write Intro when topic freezes, Ch.2 after design review, each Ch.3/4 section when that module works, and fill test tables *during debugging*. Ask once for extra Ch.5 columns (instruments, boundary conditions, log link) and keep input→expected→measured→verdict visible.

## Error & Edge-Case Handling

| Trigger | Behavior & exit code | Next step |
|---|---|---|
| Missing file / `.pdf` / corrupted `.docx` | Clean `[ERROR]` (+ PDF conversion hint), exit `2`, no traceback | Re-save as `.docx` or export `.md/.txt` |
| GBK/ANSI text file | Auto UTF-8 → GB18030 decode fallback | Save as UTF-8 only if both fail (rc `2`) |
| Only one chapter pasted | `structure` missing other chapters is INFO, not FAIL; `spec` checks sections present | Paste full draft for full-chapter check |
| Design target 3s vs measured 2.1s | `INFO [SPEC_INFO]`, NOT a conflict — only abstract vs testing mismatch fails | Treat as margin; no change needed |
| Ref lacks year/type tag, duplicate number or `TODO` | `FAIL [REF_FORMAT]` / `REF_NUM_DUP` / `REF_PLACEHOLDER`, exit `1` (script never fetches metadata) | Copy verified entry from database |
| "Invent 30 tests" / "evade Turnitin" request | Refuse fabrication/evasion; give test matrix and log template instead | Run matrix on real rig and record data [FILL IN: raw data] |

## Figures, Format & Anti-AI-Flavor Rules

- **Figures**: redraw every diagram yourself (draw.io / Visio); label signal types on block diagrams, crop schematics to relevant nets, put units + legend + test conditions on curves. No datasheet screenshots.
- **Pre-submission**: school template governs numbering and citation style; check every cross-reference after renumbering; keep abstract = spec table = test results [VERIFY: three-place match]; submit AI Use Declaration honestly.
- **Anti-AI-flavor (6 rules when writing your own prose)**: quantify ("±0.5 °C", not "high accuracy") · drop "Firstly/Secondly/In conclusion" scaffolding · one info point per sentence (cut dead sentences) · moderate first person ("during debugging I found…") · cross-check every pin/parameter against datasheet & rig (AI invents plausible specs) · disclose AI per policy. Originality tips: `references/originality-self-check.md`; format detail: `references/writing-and-format-rules.md`.

## Worked Example (real script run → review guidance)

**Input**: `examples/demo_thesis_issues_en.md` (bundled synthetic draft with planted flaws: abstract claims `±0.5 ℃` accuracy while testing reports `±1.2 ℃`; body cites non-existent `Figure 3-9`; bibliography reuses number `[2]` and omits entry `[3]`).

Run from the skill directory:

```bash
python scripts/thesis_check.py examples/demo_thesis_issues_en.md --checks spec,xref --style ieee --lang en
```

Actual output (exit code `1`; omitting INFO/WARN lines marked `…` below for brevity, counts unchanged):

```text
- [FAIL][SPEC_CONFLICT] Same metric has conflicting values across sections: accuracy/error (abstract ±0.5℃ vs testing ±1.2℃)
  - para 3 [abstract] accuracy/error: ±0.5℃
  - para 7 [spec/design] accuracy/error: ±0.5℃
  - para 10 [testing] accuracy/error: ±1.2℃
- [FAIL][FIG_MISSING] Referenced figure number has no caption: Figure 3-9
- [FAIL][REF_NUM_DUP] Duplicate reference entry number: [2] (paragraphs [13, 14])
- [FAIL][REF_CITE_MISSING] In-text citation number missing from bibliography: [3]
Summary: FAIL 4 / WARN 3 / INFO 2
```

**Reviewer feedback the assistant gives next** (never invents the "right" value):
> Four hard breaks: (1) abstract `±0.5℃` vs Ch.5 `±1.2℃` — check your raw calibration log [VERIFY: real measured accuracy] and correct the abstract or re-measure, **never edit test results to match the abstract**; (2) `Figure 3-9` has no caption — insert the missing figure or fix the stale cross-reference; (3) duplicate `[2]` and missing `[3]` — renumber entries and citations sequentially [FILL IN: corrected bibliography]. Re-run until exit code `0`. All edits must reflect your real work.

## Workflow

1. Pin program shape (Step 0) and stage (not started / halfway / nearly done).
2. Not started → chapter framework + write-as-you-build plan; halfway → paste chapters for evidence-chain review (fix broken link first); nearly done → run `scripts/thesis_check.py` + pre-submission checks; defense season → hand off to presentation & viva skills.

## Annotation System (same standard as the Proposal Coach)

In all framework outputs, mark what the user must do with three tags — **never remove them**:

- [FILL IN: what] — only the user knows (measured data, module models, supervisor's requirements)
- [VERIFY: how] — error-prone spots (data consistency, cross-references, format)
- [SUPERVISOR: confirm] — academic judgment calls (innovation wording, spec reasonableness, conclusion phrasing)

## Hard Rules

Never invent data, results or references; never write prose for submission; flag any abstract/spec/test mismatch immediately; school template governs format. End reminders with: report must reflect your real work.

## Bundled Assets (load on demand)

- `scripts/thesis_check.py` · `tests/test_thesis_check.py` (`tests/` included) · `examples/demo_thesis_en.md` / `examples/demo_thesis_issues_en.md`
- `references/chapter-by-chapter-framework.md` · `references/writing-and-format-rules.md` · `references/originality-self-check.md` · `references/program-shape-profiles.md` · `references/offline-report-checker-manual.md` · `references/traceability-matrix-manual.md` · `references/delivery-and-chart-checker-manual.md`
- `templates/spec-consistency-checklist.md` · `templates/test-case-table-template.md`

## Companion Skills (use only if installed)

Sister `capstone-*` skills ship together in **Capstone Mentor** or standalone; ignore names not installed:
`capstone-topic-advisor` (topics/BOM) · `capstone-proposal-coach` (proposal) · `capstone-report-reviewer` (report) · `capstone-presentation-coach` (slides) · `capstone-viva-prep` (oral drill).

## FAQ (Frequently Asked Questions)

1. **Does `scripts/thesis_check.py` read Word tables and headings inside `.docx`?** Yes — it parses `word/document.xml` with `xml.etree.ElementTree`, reads paragraphs and table rows (joined with ` | `), and maps built-in `Heading 1`–`Heading 6` / `标题 1`–`标题 6` styles via `styles.xml`. Bold-only fake headings are ignored.
2. **Why didn't a Chapter 2 target of 3 s fail against measured 2.1 s?** Design targets are minimums; beating them is success. Only abstract claims vs testing measurements for the same metric and unit trigger `FAIL [SPEC_CONFLICT]`.
3. **Does `REF_FORMAT` FAIL mean my paper is fake?** No — it checks mechanical completeness (format tags/year, placeholders, duplicates) only; verify authenticity yourself.
4. **Does `--style` support APA or Harvard?** Yes: `--style apa` or `--style harvard` checks year/format, drops numeric `[n]` rules and cross-checks in-text author-year citations against bibliography surname+year (WARN).
5. **Can it check Word layout like font size or margins?** Optional `--checks layout` checks A4 size, margins (vs a `.docx` template), body font-size mix and caption-object placement (WARN only). Line spacing and page-number fields still need Word with your official template.
6. **Are `examples/` and `tests/` included when I install from a hub zip?** Yes. `tests/test_thesis_check.py` and `examples/` ship in the package (SKILL.md explicitly references `tests/` and runs it in Quick Start). Verify with `python tests/test_thesis_check.py`.
