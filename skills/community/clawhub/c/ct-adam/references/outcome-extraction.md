# Outcome Extraction Rules

> 中文摘要：终点提取规则——终点定义标准化（二分类/连续/生存三类）、分析时间窗与访视归窗逻辑、事件判定与删失规则，以及从已发表报告提取终点数据的结构化模式。
>
> **Adapted from**: `outcome-extraction-for-clinical-trials` — 同类开源工具, MIT License
> **Source**: 
> **Migrated**: 2026-08-04 (into ct-adam)

---

## 0. Scope

| Concern | Owner |
|---|---|
| Estimand definition, statistical modelling of endpoints | **Already covered by ct-analysis** |
| Rendering endpoint tables and KM curves | **Already covered by ct-tlf** |
| Which value/event represents the endpoint, in which window, censored how | **This file** — feeds ct-adam U3 (BDS/OCCDS) and U4 (ADTTE) |

Baseline-side rules live in `baseline-extraction.md`; the two files share the same
subject × parameter × window frame.

---

## 1. Endpoint Type Taxonomy

Every endpoint resolves to exactly one of three analysis types. The type determines the ADaM
structure, the extracted quantities, and the effect measure.

| Type | ADaM structure | Per-arm quantities | Effect measure |
|---|---|---|---|
| **Binary / dichotomous** | BDS or OCCDS | n, number of events | RR, OR, RD |
| **Continuous** | BDS | n, mean, SD (or median, IQR) | MD, SMD |
| **Time-to-event (survival)** | **ADTTE** | n, events, HR, 95 % CI | HR |

Ordinal and count endpoints must be declared explicitly in the SAP as either collapsed to
binary, treated as continuous, or modelled with their own family — do not let them default.

---

## 2. Endpoint Definition Standardisation

Before extraction, every endpoint needs a complete definition. An endpoint missing any of the
five components below is not extractable and must be escalated.

| Component | Question it answers | Example |
|---|---|---|
| **Parameter** | What is measured? | Progression-free survival |
| **Analysis timing** | When is it assessed? | From randomisation to Month 24 |
| **Population** | In whom? | ITT (all randomised) |
| **Summary measure** | How is it aggregated? | Median PFS; HR vs. control |
| **Intercurrent-event handling** | What happens on treatment discontinuation, rescue medication, death? | Treatment-policy strategy |

The last row is the ICH E9(R1) estimand attribute most often omitted. A "PFS" endpoint whose
intercurrent-event strategy is unstated is ambiguous and produces irreproducible ADTTE.

**Naming discipline in ADaM**: one `PARAMCD` per fully specified endpoint. If the same
measurement is analysed under two strategies, that is **two** `PARAMCD` values, not one with a
footnote.

---

## 3. Analysis Windows

### 3.1 Why windows exist

Actual visit dates drift. Analysis windows map each observed record to a nominal analysis
visit (`AVISIT` / `AVISITN`) so arms remain comparable.

### 3.2 Window construction rules

- Windows are defined on **study day** relative to a fixed anchor (usually `TRTSDT`, day 1;
  there is no day 0), and must be **pre-specified in the SAP** — never derived post hoc from
  the observed data distribution.
- Windows must be **mutually exclusive and exhaustive** over the analysis period. Overlapping
  windows are a specification defect.
- Typical construction: target day ± half the inter-visit interval, e.g. Week 12 (day 85)
  with window days 71–99.
- Records falling outside every window are retained in ADaM but excluded from the windowed
  analysis via `ANLzzFL`, not deleted.

### 3.3 Selecting one record per window

When several records fall in the same window for the same subject × parameter, apply the
SAP rule; the conventional hierarchy is:

1. The record closest to the **target day**.
2. If tied, the **earlier** record.
3. If still tied, the record with the lower `--SEQ`.
4. For safety endpoints, prefer the **worst-case** value instead of the closest — because the
   analytic question is different. State which convention applies per parameter.

The selected record carries `ANLzzFL = "Y"`. The rule used must be recorded in the derivation
metadata so the selection is reproducible.

### 3.4 Special cases

| Case | Handling |
|---|---|
| Unscheduled visit inside a window | Included by default; excluded only if the SAP says so |
| Early-termination visit | Assign to the window containing its study day, or to a dedicated `AVISIT = "End of Treatment"` |
| Post-treatment follow-up | Separate `AVISIT`; must not be pooled into on-treatment windows |
| Measurement after an intercurrent event | Retained in ADaM; inclusion is governed by the estimand strategy, not by the windowing rule |

---

## 4. Event Adjudication (Time-to-Event)

### 4.1 Required elements for every ADTTE parameter

| Element | ADaM variable | Rule |
|---|---|---|
| Time origin | `STARTDT` | Usually randomisation for efficacy, first dose for safety. Must be identical across arms |
| Event / censoring indicator | `CNSR` | **`CNSR = 0` means event; `CNSR = 1` means censored** (ADaMIG convention — the opposite of many R defaults) |
| Analysis date | `ADT` | Event date, or censoring date |
| Duration | `AVAL` | `ADT − STARTDT + 1` in days, unless the SAP specifies otherwise; state the unit |
| Event description | `EVNTDESC` | Free-text reason, populated for events **and** censorings |
| Source of the date | `SRCDOM` / `SRCVAR` / `SRCSEQ` | Mandatory traceability back to SDTM |

### 4.2 Event determination

- An event counts only if it satisfies the protocol's definition; investigator assessment and
  independent central review are **different** endpoints requiring separate `PARAMCD`.
- The event date is the date of the **first** qualifying assessment, not the date of
  confirmation or of adjudication-committee sign-off.
- For composite endpoints, the event date is the earliest component event date; record which
  component triggered it.
- Events occurring after the analysis cut-off are censored at cut-off, not counted.

### 4.3 Censoring rules

Censoring rules must be pre-specified and ordered, because a subject can satisfy several.
A conventional hierarchy for a progression-type endpoint:

1. Event observed → `CNSR = 0` at the event date.
2. Death without a prior event, where death counts as an event → `CNSR = 0` at death date.
3. Death without a prior event, where death does **not** count → censor at last adequate
   assessment.
4. Lost to follow-up / withdrawal → censor at last adequate assessment before the loss.
5. Alive and event-free at cut-off → censor at the last adequate assessment on or before
   cut-off, **not** at the cut-off date itself.
6. No post-baseline assessment at all → censor at day 1 (or at randomisation), per the SAP.

**Do not censor at the last visit date if that visit produced no adequate assessment.**
Informative censoring is a bias source; if the censoring pattern differs between arms, flag it
for sensitivity analysis in ct-analysis.

---

## 5. Extraction from Published Reports

Used for evidence synthesis rather than subject-level derivation. Primary owner is
**ct-literature / ct-pipeline**; the schema is retained here for interface compatibility.

### 5.1 Quantities to extract, by type

| Type | Per arm |
|---|---|
| Binary | sample size `n`, number of events |
| Continuous | sample size `n`, mean, SD |
| Survival | sample size `n`, HR, 95 % lower CI, 95 % upper CI |

### 5.2 Record structure

```
outcome_name · detection_time_point · groups[]
    group_name · sample_size · outcome_type · data[{value_type, value}]
```

`outcome_type` ∈ {Binary, Continuous, Survival}; `value_type` ∈
{Events, Mean, SD, HR, 95%Lower CI, 95%Upper CI}.

### 5.3 Extraction rules

- Extract from the **full text**, especially the results tables — never the abstract alone.
- Cover **all** arms and **all** requested endpoints; report values regardless of statistical
  significance. Selective extraction of significant results is a reporting-bias mechanism.
- Use specific intervention names in English, not "treatment group" / "control group".
- Record the time point for every value; the same endpoint at different time points is
  different data.
- A value absent from the source is an empty string — never estimated, never imputed at the
  extraction step. Any later derivation (e.g. SD from a CI or from an IQR) is a *synthesis*
  step and must be labelled with the method used.
- Note whether HR is reported as adjusted or unadjusted, and which arm is the reference.

---

**References**: CDISC ADaMIG v1.1 §4 (ADTTE structure, `CNSR` convention) · ICH E9(R1)
(estimand framework and intercurrent events) · ICH E3 §11.4 · CONSORT 2010 item 6 (outcomes).
