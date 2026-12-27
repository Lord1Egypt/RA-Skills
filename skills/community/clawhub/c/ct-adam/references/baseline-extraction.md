# Baseline Extraction Rules

> 中文摘要：基线变量提取规则——受试者级数据中"哪个值算基线"的判定逻辑（ABLFL/窗口/并列处理），以及从已发表试验报告中提取基线特征的 10 字段结构化模式。
>
> **Adapted from**: `baseline-extraction-for-clinical-trials` — 同类开源工具, MIT License
> **Source**: 
> **Migrated**: 2026-08-04 (into ct-adam)

---

## 0. Two Distinct Extraction Problems

The source skill addresses only Problem B. Problem A is the one ct-adam actually performs, so
it is specified first and in more depth.

| | Problem A — subject-level | Problem B — publication-level |
|---|---|---|
| Input | SDTM datasets from ct-sdtm | Full text / PDF / PMID of a trial report |
| Question | Which observed value is *the* baseline for this subject and parameter? | What were the baseline characteristics of this published cohort? |
| Output | `ABLFL`, `BASE`, `BASEC`, `BASETYPE` in ADaM BDS | A structured record for evidence synthesis |
| Owner | **ct-adam U5** — this file is its rule specification | **ct-literature / ct-pipeline** — see §5 |

---

## PART A — Baseline Value Selection (ADaM BDS)

### 1. Definition Hierarchy

Apply in strict order; stop at the first rule that resolves.

1. **Protocol / SAP definition wins.** If the SAP defines baseline for a parameter (e.g.
   "the mean of the Day −7 and Day 1 pre-dose measurements"), implement that literally.
2. **Default rule** where the SAP is silent: baseline is the **last non-missing value on or
   before the first dose of study treatment** (`RFXSTDTC` / `TRTSDT`).
3. **Screening fallback** where no pre-dose value exists on Day 1: use the screening value,
   only if it lies within the protocol-defined screening window.
4. If none of the above yields a value, `BASE` is missing. **Do not** substitute a
   post-baseline value, and do not carry forward from another parameter.

### 2. The Pre-Dose Boundary

- The comparison is **date/time**, not visit label. A visit labelled "Baseline" that was
  actually performed after first dose is **not** baseline.
- When only a date is recorded (no time) and the assessment date equals the first dose date,
  the SAP must state the assumption. The conventional default is to **treat same-day
  assessments as pre-dose** unless a time stamp proves otherwise; record this as a documented
  assumption in the derivation metadata.
- For a crossover or multi-period design, baseline is period-specific. Derive per period and
  set `BASETYPE` accordingly (e.g. `PERIOD 1`, `PERIOD 2`).
- For a titration or run-in design, baseline is the end of run-in, not the start of screening,
  unless the SAP says otherwise.

### 3. Tie-Breaking and Multiple Records

| Situation | Rule |
|---|---|
| Two pre-dose values at the same date/time | Average them if both are valid and the SAP permits; otherwise take the record with the later `--SEQ` and document it |
| Repeat after an out-of-range result | Use the value designated by the SAP; the default is the **last** repeat, since it is the confirmed measurement |
| Scheduled and unscheduled both pre-dose | Include unscheduled visits by default — the rule is "last pre-dose", not "last scheduled pre-dose" — unless the SAP excludes them |
| Value flagged as an outlier during cleaning | The flag does **not** exclude it; exclusion requires a documented decision (→ `data-cleaning-checklist.md` §4) |
| Value missing but the visit occurred | Baseline missing; the visit's existence does not create a value |

### 4. Derived Baseline Variables

| Variable | Definition |
|---|---|
| `ABLFL` | `"Y"` on exactly **one** record per subject × parameter × `BASETYPE`; blank elsewhere |
| `BASE` | Numeric baseline value, copied onto **every** record for that subject × parameter |
| `BASEC` | Character baseline value (for categorical parameters) |
| `BASETYPE` | Populated whenever more than one baseline definition coexists in the dataset |
| `CHG` | `AVAL − BASE`; **only** populated for post-baseline records |
| `PCHG` | `100 × (AVAL − BASE) / BASE`; undefined and left missing when `BASE = 0` |
| `ABLFN` / `ANL01FL` | Analysis flags controlling which records enter the analysis set |

**Integrity checks (must pass before ADaM release):**

- Exactly one `ABLFL = "Y"` per subject × `PARAMCD` × `BASETYPE` — never zero-with-a-`BASE`,
  never two.
- `BASE` is constant within subject × `PARAMCD` × `BASETYPE`.
- `CHG` is missing on the baseline record itself (unless the SAP defines `CHG = 0` there —
  state which convention is used).
- No `PCHG` where `BASE = 0` or `BASE` is missing.
- Subjects with no post-baseline record still retain their baseline record.

### 5. Baseline Covariates in ADSL

Subject-level baseline covariates (age, sex, race, region, stratification factors, disease
severity at entry, key baseline labs) are carried on ADSL, not BDS.

- **Stratification factors must be carried in two forms**: as randomised (IWRS value) and as
  actually observed (CRF value). Analyses are stratified by the randomised value; mismatches
  are a protocol-deviation finding (→ `ct-ecrf/references/deviation-classification.md`).
- Age is derived at the reference start date using the SAP-specified convention; state whether
  it is derived or CRF-collected.
- Every ADSL baseline covariate must be traceable to its SDTM source variable and domain
  (ADaMIG traceability requirement — ct-adam U5/U6).
- Presentation rules for these covariates → `table1-methodology.md`.

---

## PART B — Baseline Characteristics from Published Reports

Use when building an evidence base from literature rather than from subject-level data.
Primary owner is **ct-literature**; this schema is retained here for interface compatibility.

### 6. Extraction Schema (10 fields)

| # | Field | Content | Example |
|---|---|---|---|
| 1 | `study` | First author surname + publication year | `He, 2024` |
| 2 | `region` | Country/region where the trial was conducted | `China` |
| 3 | `number_of_participants` | Total randomised/enrolled; note if these differ | `486 randomised` |
| 4 | `sex` | Sex distribution, as n (%) or the reported format | `Male 261 (53.7%)` |
| 5 | `age` | Central tendency with dispersion, keeping the reported statistic | `62.4 ± 9.8` |
| 6 | `population` | Disease and defining clinical features | `NSCLC harbouring EGFR mutations` |
| 7 | `intervention_or_exposure` | Named intervention with dose/schedule where reported | — |
| 8 | `comparator_or_context` | Control arm or comparison context | `Placebo + platinum doublet` |
| 9 | `outcome` | Primary and secondary endpoints as stated | — |
| 10 | `study_design` | Design label | `RCT`, `Cohort study` |

### 7. Extraction Rules

- **Do not fabricate.** A field absent from the source is `null` / empty string, never inferred.
- Extract from the **full text**, especially the results section and the baseline table — never
  from the abstract alone.
- Preserve the statistic the authors reported (mean ± SD vs. median [IQR]); do not convert
  between them during extraction. Conversion, if needed, happens at synthesis with the method
  recorded.
- Report values for **every** arm; do not collapse arms into an overall column.
- Use specific intervention names in English, not "treatment group" / "control group".
- Distinguish enrolled / randomised / analysed counts — they are frequently different and
  conflating them corrupts a meta-analysis denominator.
- Record the source locator (table number, page, or section) for each extracted value so a
  second reviewer can verify it.
- If a PMID lookup returns complete structured metadata, use it and stop; otherwise fall back
  to full-text extraction and mark the record as manually extracted.

### 8. Boundary Note

This publication-level path handles **public literature only**. It must never be pointed at
subject-level confidential data — that is Part A's territory and stays local under the ct-adam
B-tier data policy (local execution, no network).

---

**References**: CDISC ADaMIG v1.1 §3 (BDS baseline variables: `ABLFL`, `BASE`, `BASETYPE`,
`CHG`, `PCHG`) · ICH E9 · ICH E3 §11.2 · CONSORT 2010 (participant flow and baseline data).
