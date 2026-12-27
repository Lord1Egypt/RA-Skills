# Data Cleaning Checklist (FDA / EMA Submission-Ready)

> 中文摘要：面向 FDA/EMA 递交的临床数据清洗规范——缺失值处理策略、异常值检测阈值、日期与单位标准化、CDISC 合规检查清单与可追溯性要求。
>
> **Adapted from**: `clinical-data-cleaner` — 同类开源工具, MIT License
> **Source**: 
> **Migrated**: 2026-08-04 (into ct-adam)

---

## 0. Scope and Boundaries

This reference governs the **pre-derivation cleaning contract** consumed by ct-adam U1
(`references/units.md`). It is a rule set, not an execution path.

| Concern | Owner |
|---|---|
| Edit checks, consistency/plausibility checks, CDISC conformance runs | **Already covered by ct-datacheck** — do not duplicate here |
| SDTM domain mapping and controlled terminology application | **Already covered by ct-sdtm** |
| Baseline flag (`ABLFL`) / change-from-baseline derivation | **Already covered by ct-adam U5** — see `baseline-extraction.md` |
| Cleaning decision rules, imputation policy, outlier thresholds | **This file** |

**Hard rule (B-tier)**: never mutate raw/source data. Cleaning always produces a *new*
dataset plus an audit record. Raw files stay read-only.

---

## 1. Pre-Cleaning Gate

Do not start until every item is satisfied. A failure here invalidates all downstream ADaM.

- [ ] **CRITICAL** — Source is a validated EDC extract, not a draft or ad-hoc export.
- [ ] Data cutoff date, extract timestamp, and database lock status recorded.
- [ ] File encoding and delimiter confirmed (UTF-8 expected; flag GBK/Latin-1).
- [ ] Target SDTM domain(s) declared (DM / LB / VS / AE / EX / CM / MH …).
- [ ] Protocol and SAP reviewed for the expected data structure and analysis populations.
- [ ] Raw file absolute path logged for the audit trail.
- [ ] Cleaning parameters agreed with the trial statistician **before** execution.

**Post-lock rule**: any change after hard lock requires a documented, signed approval and a
protocol-deviation record (→ `ct-ecrf/references/deviation-classification.md`).

---

## 2. Required-Field Contract by Domain

Reject the dataset (do not silently impute) if a required key is absent.

| Domain | Required variables |
|---|---|
| **DM** | STUDYID, USUBJID, SUBJID, RFSTDTC, RFENDTC, SITEID, AGE, SEX, RACE |
| **LB** | STUDYID, USUBJID, LBTESTCD, LBCAT, LBORRES, LBORRESU, LBSTRESC, LBDTC |
| **VS** | STUDYID, USUBJID, VSTESTCD, VSORRES, VSORRESU, VSSTRESC, VSDTC |

Key integrity checks: `USUBJID` unique per subject and **identical across all domains**
(mismatch is the commonest cause of ADaM merge failure); `STUDYID` constant within the
extract; record counts reconciled before vs. after, with every delta explained in writing.

---

## 3. Missing-Value Policy

### 3.1 Decision rule — choose by missingness mechanism, not by convenience

| Mechanism | Evidence | Permitted handling |
|---|---|---|
| **MCAR** | Missingness unrelated to observed or unobserved data | Complete-case, or mean/median imputation for non-endpoint covariates |
| **MAR** | Missingness explained by observed covariates | Multiple imputation, or model-based (MMRM) at analysis stage — **not** at cleaning stage |
| **MNAR** | Missingness depends on the unobserved value itself | Do **not** impute silently; escalate to statistician; plan sensitivity analysis |

### 3.2 Operational strategies

| Strategy | Appropriate for | Never use for |
|---|---|---|
| `median` | Skewed continuous covariates (age, BMI, lab baseline) | Primary/secondary endpoints |
| `mean` | Approximately symmetric continuous covariates | Skewed or bounded variables |
| `mode` | Low-cardinality categorical covariates | Ordinal scales with clinical meaning |
| `forward` (LOCF) | Only if pre-specified in the SAP | Default choice — LOCF is biased and disfavoured by ICH E9(R1) |
| `drop` | Records failing the required-field contract | Reducing apparent missingness |

### 3.3 Non-negotiables

- **Never impute a primary or secondary efficacy endpoint during cleaning.** Endpoint
  missingness is an *estimand* question, handled in ct-analysis under ICH E9(R1).
- Missing must be encoded as a true empty value, **not** `NA`, `N/A`, `.`, `-`, `999`,
  `9999`, or `UNKNOWN`. Normalise these sentinels first, then evaluate.
- Flag any variable with **> 5 %** missing in the audit note; **> 20 %** is a candidate for
  exclusion from the analysis model.
- Every imputed cell must be traceable: variable, subject, original state, method, rationale.

---

## 4. Outlier Detection

### 4.1 Method selection

| Method | When to use | Note |
|---|---|---|
| `domain` (clinical thresholds) | LB and VS — **preferred** | Uses physiologically defensible limits, not distributional artefacts |
| `iqr` (Q1 − 1.5·IQR, Q3 + 1.5·IQR) | Continuous variables without accepted clinical limits | Robust to skew |
| `zscore` (\|z\| > 3) | Approximately normal, large n | Fragile with small n or heavy tails |

### 4.2 Action policy

Default action is **`flag`**, never `remove`. Regulators expect conservative handling:
an extreme value may be a genuine safety signal, and deleting it can constitute data
manipulation. `cap`/winsorising is permitted only if pre-specified in the SAP.

### 4.3 Clinical plausibility limits (implausible outside `critical_*`)

**Laboratory (LB)**

| TESTCD | Description | Normal range | Critical low | Critical high | Unit |
|---|---|---|---|---|---|
| GLUC | Glucose | 70–100 | 40 | 500 | mg/dL |
| HGB | Hemoglobin | 12–17 | 5 | 20 | g/dL |
| WBC | White blood cells | 4 500–11 000 | 1 000 | 50 000 | cells/µL |
| PLAT | Platelets | 150 000–450 000 | 20 000 | 1 000 000 | cells/µL |
| CREAT | Creatinine | 0.7–1.3 | 0.3 | 15 | mg/dL |
| ALT | Alanine aminotransferase | 7–56 | 5 | 500 | U/L |
| AST | Aspartate aminotransferase | 10–40 | 5 | 500 | U/L |
| BILI | Total bilirubin | 0.1–1.2 | 0.1 | 15 | mg/dL |

**Vital signs (VS)**

| TESTCD | Description | Normal range | Critical low | Critical high | Unit |
|---|---|---|---|---|---|
| SYSBP | Systolic BP | 90–120 | 70 | 220 | mmHg |
| DIABP | Diastolic BP | 60–80 | 40 | 140 | mmHg |
| PULSE | Pulse rate | 60–100 | 40 | 180 | beats/min |
| RESP | Respiratory rate | 12–20 | 8 | 40 | breaths/min |
| TEMP | Temperature | 97–99 | 94 | 108 | °F |
| WEIGHT | Weight | 50–150 | 50 | 500 | kg |
| HEIGHT | Height | 150–200 | 100 | 250 | cm |

> ⚠️ **官方核实** — these thresholds are generic adult reference limits inherited from the
> source skill. Protocol-specific and population-specific ranges (paediatric, renal-impaired,
> oncology) override them. Confirm against the protocol laboratory manual before use.

Values inside `normal_range` but outside protocol limits are **not** outliers — they are
eligibility or safety findings. Route them to ct-datacheck, not to imputation.

---

## 5. Standardisation Rules

### 5.1 Dates and times

- Target format: **ISO 8601** — `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SS`.
- Ambiguous `DD/MM/YYYY` vs. `MM/DD/YYYY` must be resolved against the site locale or the
  source CRF, never guessed. Any day ≤ 12 in an unresolved format is a blocking issue.
- Partial dates are legal in SDTM (`2023-05`, `2023`); do not pad them at the cleaning stage.
  Partial-date imputation belongs to ADaM derivation, following the SAP convention.
- Time zones: normalise central-lab timestamps to the site's local collection time and record
  the offset applied.

### 5.2 Units

- Convert to conventional units and populate `--STRESU`; keep `--ORRES`/`--ORRESU` untouched.
- Recognise common variants before conversion: `mg/dL`|`mg/dl`, `U/L`|`IU/L`,
  `cells/uL`|`K/uL`|`10^3/uL`, `mmHg`|`mm Hg`.
- Conversion factors: `°F → °C = (x − 32) × 5/9`; `lb → kg = x × 0.453592`;
  `in → cm = x × 2.54`; `m → cm = x × 100`.
- Log every conversion with a count. Unit-conversion error is a classic source of false
  safety signals.

- Coded values must resolve against CDISC controlled terminology; free text that fails to map
  is escalated, not force-fitted. (Mapping mechanics → ct-sdtm.)

---

## 6. Post-Cleaning Validation Gate

- [ ] **CRITICAL** — Cleaned datasets validated against the CDISC SDTM IG (v3.2 / v3.4 as
      declared) with a conformance tool (e.g. 主流校验工具). Zero errors; warnings justified.
- [ ] Row and subject counts reconciled before vs. after, with all deltas explained.
- [ ] Every cleaning action present in the audit trail with a rationale.
- [ ] Summary statistics for key variables reviewed against protocol-expected ranges.
- [ ] Test import into the analysis environment (R / SAS) succeeds.
- [ ] Audit trail archived; cleaning programs under version control (21 CFR Part 11).
- [ ] Independent QC review and statistician/medical-monitor sign-off obtained; approach
      demonstrably consistent with the SAP.

Only a dataset passing this gate may enter ct-adam U1.

---

## 7. Traceability Requirement

Each cleaning run must emit a machine-readable audit record containing at minimum: run
timestamp, input file identity, domain, parameters used (missing strategy, outlier method and
action), per-variable imputation and flag counts, date-standardisation and unit-conversion
counts, and record-count reconciliation. This record is a submission artefact and feeds
ct-submission alongside the ADaM traceability metadata from ct-adam U6.

---

**References**: CDISC SDTM IG v3.4 · CDISC Controlled Terminology · FDA Study Data Technical
Conformance Guide · ICH E9(R1) (estimands and missing data) · 21 CFR Part 11.
