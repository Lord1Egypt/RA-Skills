# Clinical Trial Data QC Expert (ct-datacheck)

- **English guide** → [README.md](https://github.com/medstatstar/ct-datacheck/blob/main/README.md) · **中文指南** → [README\_zh-CN.md](https://github.com/medstatstar/ct-datacheck/blob/main/README_zh-CN.md)

<div align="center">
  <img src="assets/icon.svg" width="240" height="240" alt="ct-datacheck icon"/>
</div>

> **Tier: B (confidential input · local processing · no egress)** ｜ Lifecycle stage: ⑤ Data Management · Quality Control (pipeline gatekeeper)

Reads sponsor-confidential datasets locally (SDTM / ADaM / raw), runs configurable edit checks (**DC.001–DC.021 single-domain + DC.101–DC.110 cross-domain + CORE**), domain-level structure self-inspection and CDISC compliance validation, producing issue lists and QC reports where every finding carries a rule ID and severity; plus a CRA-facing monitoring-support mode (**MN.001–MN.005**: SDV checklists / SDR nine-section review / SAE 24h reporting timeliness / LPLV) and the CDE Notice No. 44 (2026) E4/E8 compliance checklist (device-source-domain metadata presence / audit-trail periodic review). **Everything runs locally; subject-level confidential data is not transferred to any uncontrollable third party. Sitting in the middle of the ct-sdtm → ct-datacheck → ct-adam pipeline, it is the data-quality gate between standardization and analysis.**

---

## How to Use This Skill

You can choose either of the following modes:

1. **Web interface (recommended for most users)**: Open **https://ct.medstatstar.com** and start right away — no installation. The interface includes guidance and examples; all users share a daily free quota, and data is masked before it is sent to our own server for processing.
2. **Installed skill (local)**: For advanced users who need the full checking, monitoring-support and compliance workflow embedded in their own systems. Source code and calling interfaces are provided; contact the author for custom or on-prem deployment.

Not sure which one? Start with the web interface on one or two scenarios, then install the skill when you really need local integration.

---

## Who This Is For

The `ct-*` clinical-trial skill family covers the full trial lifecycle. ct-datacheck is built for four groups who need to **guard data quality before database lock and analysis**:

- **Data managers and statistical programmers at pharma / CRO** — run edit checks, cross-domain consistency and CDISC compliance validation on SDTM / ADaM datasets before database lock;
- **CRAs and clinical monitors** — turn the same subject-level data into actionable monitoring queues: SDV checklists, LPLV, SAE reporting timeliness;
- **QA / audit and regulatory staff** — get issue lists with rule IDs traceable to standard sources, aligned with CORE / 主流校验工具 conventions;
- **Medical students learning clinical-trial methodology** — understand how SDTM data-quality checks, controlled terminology and CDISC validation rules operate in real projects.

---

## 1. What You Can Do — Capability Scenario Index

Grouped by scenario; each row comes with a sentence you can **copy verbatim**.

### ① Single-domain edit checks (DC.001–DC.021)

| Capability | Notes | Try saying |
|:---|:---|:---|
| Missing-value checks | Required variables missing, located by domain / subject | "Find records missing required fields" |
| Uniqueness checks | USUBJID primary key / (USUBJID, --SEQ) uniqueness | "Check for duplicate subjects or sequence numbers" |
| Range checks | Numeric values outside plausible bounds | "Any AGE values out of range?" |
| Date logic | End date not earlier than start date within a record | "Check AE end vs start dates" |
| Date format | ISO 8601 partial dates (YYYY / YYYY-MM / YYYY-MM-DD) or datetime with time (--DTC legal form) | "Are all dates ISO-formatted?" |
| Referential integrity | AE / LB / VS / EX subjects must exist in DM | "Any event records with no DM parent?" |
| Controlled terminology | SEX / AESEV / AESER / RACE / flags against SDTM CT | "Do AESEV values conform to CT?" |
| Zero variance / full duplicates | DC.008 constant columns, DC.009 fully duplicated rows | "Find constant columns and duplicate rows" |
| CM / DS / SV domain extensions | DC.010–DC.018 per-domain required fields, dates, logic, key uniqueness | "Check the CM / DS / SV domains too" |
| Outliers & clinical ranges | DC.019 / DC.020 IQR and z-score outliers, DC.021 clinical ranges (HGB / BP etc.) | "Flag outliers as well" |

### ② Cross-domain consistency checks (DC.101–DC.110)

| Capability | Notes | Try saying |
|:---|:---|:---|
| Death flag / date consistency | DM death flag against DS disposition and dates | "Cross-check death records across domains" |
| AE date window vs exposure | AE start/end against exposure window | "Check AE onset against dosing" |
| Post-death records | Event records dated after the death date | "Any records after the death date?" |
| EX dose & disposition | Dose consistency, dosing / disposition alignment | "Check dosing consistency" |
| DS disposition vs AE | Discontinuation records reconciled against AEs | "Do discontinuations match AEs?" |
| SAE flag consistency | AESER against seriousness disclosure | "Check SAE flags" |
| Partial-date safe comparison | Precision-aware date comparison — `2024` equals `2024-03-01`; no false findings from date granularity | "Don't flag records with year-only dates" |

### ③ Domain-level structure self-inspection

| Capability | Notes | Try saying |
|:---|:---|:---|
| Eight-facet structure check | Required / expected variables, sequence uniqueness, data types, ISO 8601, text length, cross-domain USUBJID, CT | "Run a structure self-inspection on these domains" |
| No rule config needed | Inspects the datasets themselves, independent of rule thresholds | "Check structure only, no rule file" |
| Never guesses | Falls back to a built-in minimal dictionary when variable metadata is missing; skips are explicitly labeled | "Structure only — don't guess" |

### ④ Custom rules & sponsor SOP adaptation

| Capability | Notes | Try saying |
|:---|:---|:---|
| Threshold overrides | Required variables / plausible ranges adjusted per sponsor SOP | "Check against our SOP ranges" |
| CORE-style custom rules | Rule arrays with JSON Schema validation; invalid input refuses to run, never silently enabled | "Add a few company-internal edit checks" |
| Standalone rule validator | Custom rule files are validated before use | "Validate my rule file first" |

### ⑤ Rule documentation & maturity

| Capability | Notes | Try saying |
|:---|:---|:---|
| Rule list export | Markdown doc of built-in + custom rules (ID / name / type / severity / description) | "Export the full rule list" |
| Maturity view | Rule-maturity distribution to decide what to fix first | "Show rule maturity" |
| Rule-set fingerprint | sha256-based ruleset digest (first 12 hex) — two reports can be compared for identical caliber | "Are these two reports on the same rule caliber?" |

### ⑥ Monitoring-support mode (CRA-facing · MN.001–MN.005)

| Capability | Notes | Try saying |
|:---|:---|:---|
| SAE 24h reporting timeliness | Onset → sponsor report beyond 24h is an Error; when no report log is provided, explicitly states it cannot be verified — never invented | "Check SAE reporting timeliness" |
| LPLV | Last-patient-last-visit with closeout status; reference date fixed for reproducibility | "Compute LPLV" |
| SDV checklist | AE / LB / VS / EX key-field verification queue | "Give me the SDV checklist" |
| SDR nine-section report | Data-derivable items auto-filled; human-review items marked manual | "Generate the SDR nine-section report" |

### ⑦ CDE Notice No. 44 (2026) E4/E8 compliance checklist

| Capability | Notes | Try saying |
|:---|:---|:---|
| Device metadata presence (E4) | Device source domains (default EG / VS / LB / PC / PP, customizable) checked for metadata-bearing variables (device version / ID / firmware / calibration); absence recorded as GAP for human confirmation — never presumed non-compliant | "Run the CDE 44 compliance checklist" |
| Audit-trail completeness (E8) | Validates audit_trail.json required fields and eventId uniqueness; a missing file is explicitly UNAVAILABLE, never silently passed | "Is our audit trail complete?" |
| Periodic review & anomaly detection (E8) | With ≥2 runs, compares issue counts period over period; a jump >2× and >5 issues raises a WARNING for human attribution | "Any anomalies in the issue trend across runs?" |

### ⑧ Plausibility & dual programming

| Capability | Notes | Try saying |
|:---|:---|:---|
| Plausibility scoring | Missing / outlier / anomaly signals summarized per dataset | "Give me a plausibility summary" |
| Dual-programming reconciliation | Two independent productions compared into a difference table | "Compare the two programmers' outputs" |
| Post-fix re-scan | Full re-scan against an existing issue list (detect → full scan → fix → verify) | "I fixed them — rescan to confirm" |

### ⑨ Unified compute backend (envelope entry + thin client)

| Capability | Notes | Try saying |
|:---|:---|:---|
| Envelope engine layer | One entry dispatching five actions (data checks / monitoring support / CDE 44 checklist / rule-set browsing / ruleset digest), verdict-equivalent to the installed skill, no network calls | "Run the checks through the envelope API" |
| Thin-client five states | `run()` reports remote / mock / unconfigured / blocked / error; `run_local()` degrades straight to the local engine | "Is the cloud backend available now?" |
| Tier-B data boundary | Data is not transferred to any uncontrollable third party; sending to our own managed services (private backend / owned servers) is not an external transfer and needs no per-case assessment; mandatory masking before every send; boundary notices always carry meta and error envelopes never echo data | "Send this de-identified data to the cloud" |

### ⑩ Upload-boundary sensitive information masking (commercially sensitive information)

| Capability | Notes | Try saying |
|:---|:---|:---|
| Automatic pre-upload commercial masking | Masks drug / sponsor / institution and other commercially sensitive information (term-list driven, consistent placeholders); mapping table stays in your browser only; project term files and paste-in both supported | "Check my real data, but don't send the trial drug name out" |
| Automatic result re-mapping | Findings are mapped back to the original wording on return; privacy options (ID pseudonymization / date shift) are off by default and opt-in | "What drug is <DRUG_01> in the results?" |
| Structure-preserving | Transforms never break QC verdicts: cross-domain references, date ordering and duplicate detection all keep working | "Are results still accurate after de-identification?" |

---

## 2. Case Collection (conversation prompts · also available in the Workbench UI)

> Difficulty tiers: ★ Basic / ★★ Advanced / ★★★ Professional. Each case ends with a "🖥️ Workbench" pointer to the relevant view and actions.

## ★ Basic usage

### Case 1 · One-click check of an entire SDTM directory

**You say:**
> Run every built-in rule against the SDTM datasets under data/sdtm.

**Assistant replies (sketch):**
> Read data/sdtm: 5 domains (DM / AE / LB / VS / EX), 2,431 records total. Full rule families executed: 21 single-domain + 10 cross-domain + CORE. 3 Errors found (DC.001 ×2, DC.102 ×1), 7 Warnings, 2 Notices. The issue list is written to `qc_issues.csv` — each row carries rule ID / domain / subject / variable / severity / description, Errors first. Two key Errors: AE-013 missing AESTDTC; DM-004's death date inconsistent with its DS record. Fix and rerun; the report regenerates.

**🖥️ Workbench:**
> Open the "Data Check" view → upload domain CSVs → pick rule set "All" → click "Run Check"; results list every issue color-coded by severity, with search and filters; "Export CSV / Download bundle" retrieves the report.

### Case 2 · Run only selected rule IDs

**You say:**
> This time only run DC.001 and DC.007; hold everything else.

**Assistant replies (sketch):**
> Done — restricted to DC.001 (missing values) and DC.007 (controlled terminology): 1 Error (AESER="YES" not in the closed codelist; should be Y), 3 Warnings (ETHNIC undeclared). Other rules not executed; `qc_issues.csv` contains only hits from these two rules. Say the word to restore the full set.

**🖥️ Workbench:**
> Switch the "Data Check" rule set to the single-domain subset; or, in the installed skill, specify the ID list directly in the request.

### Case 3 · Zero-variance columns and fully duplicated rows

**You say:**
> Find constant columns and fully duplicated rows — those usually betray naive mapping-script bugs.

**Assistant replies (sketch):**
> DC.008 (zero variance) hit 2 columns: LB.LBTESTCD holds a single value across all 1,562 rows ('HGB' — looks like only one lab test was mapped); AE.AEBODSYS similar. DC.009 (full duplicates) hit 1 row: EX row 88 equals row 89 in every field (including --SEQ) — likely a copy-paste artifact. Zero-variance columns are Warnings for human confirmation of plausibility; fully duplicated rows are Errors — same key and values inevitably double-count on the analysis side.

**🖥️ Workbench:**
> The "Data Check" rule set includes DC.008 / DC.009; the results table names the offending column directly.

### Case 4 · Locating controlled-terminology violations

**You say:**
> Check whether AESEV, RACE and SEX conform to controlled terminology and list every violation.

**Assistant replies (sketch):**
> CT validation (DC.007) complete, 4 violations: AESEV="SEVRE" (closed codelist — did you mean 'SEVERE'? Error); AESEV="轻" (Chinese value; should map to MILD/MODERATE/SEVERE/NA — Error); RACE="Han" (extensible codelist — Notice, non-blocking); SEX="male" (should be M/F/U — Error). Closed-codelist misses are Errors, extensible-codelist new values are Notices — consistent with CT extensibility rules; blanks are not violations (missing values belong to DC.001).

**🖥️ Workbench:**
> Applied automatically after upload in the "Data Check" view; filter the issue list by variable = AESEV / RACE / SEX for this class of hits.

### Case 5 · Outliers and clinical ranges

**You say:**
> Flag outliers in labs and vitals; also flag HGB and blood-pressure values outside clinical plausibility.

**Assistant replies (sketch):**
> Three signal layers reported separately: DC.019 (IQR outliers) flags 12 statistical outliers (e.g. WBC=1.1 — advisory only); DC.020 (z-score ≥3) flags 4 strong outliers; DC.021 (clinical ranges) hits 2 — HGB=35 g/L (outside 40–200) and SYSBP=30 mmHg (outside 50–250), both Errors requiring medical review. Statistical outliers and clinical implausibility are different things: the former may be genuine extremes, the latter is almost certainly a data error.

**🖥️ Workbench:**
> The outlier family is part of the "Data Check" rule set; hit rows name the test code (HGB / SYSBP) in the variable column for per-test review.

## ★★ Advanced usage

### Case 6 · Threshold overrides per sponsor SOP

**You say:**
> Our SOP requires AGE 18–80, height 120–220, and AESER must never be blank. Check accordingly.

**Assistant replies (sketch):**
> Thresholds overridden: AGE range adjusted to 18–80, height 120–220, AESER added to the required-variable set. Rerun results: 2 AGE violations (one 17-year-old, one 82-year-old — Errors), 0 height violations, 1 blank AESER (Error). The overridden config is stored alongside the report; same input reruns identically.

**🖥️ Workbench:**
> Threshold overrides are configured in the installed skill (config stored with the report); the workbench checks run on built-in defaults.

### Case 7 · Cross-domain consistency deep-dive

**You say:**
> Focus on cross-domain consistency: deaths, AE time windows, dosing.

**Assistant replies (sketch):**
> 10 cross-domain rules (DC.101–DC.110) executed on DM / AE / EX / DS: 2 Errors, 1 Warning. Errors: S-007's DS death date is later than an AE end date — a post-death record (DC.104); S-011 has DM DTHFL=Y but no death disposition in DS (DC.101). Warning: one subject has 2 dosing days with missing EXDOSE (DC.105). Every finding is located to subject + domain + variable, with the rule's standard-source pointer. Date comparison is precision-aware: a partial date (e.g. DTHDTC='2024', year only) is treated as equal to '2024-03-01' — no false contradictions from granularity.

**🖥️ Workbench:**
> Switch the "Data Check" rule set to "Cross-domain" and upload DM + AE + EX + DS; or run everything in one pass with the full set.

### Case 8 · Domain-level structure self-inspection

**You say:**
> Structure self-inspection on these domains — required variables, sequence uniqueness, date formats.

**Assistant replies (sketch):**
> Eight-facet structure check complete, zero rule configuration needed: 2 duplicate sequence keys (AE, DC003), 5 ISO 8601 violations (VS contains "2025/06/01"-style dates, DC005), 1 cross-domain USUBJID mismatch (an AE subject not in DM, DC007). The full report is in `domain_checks.md`, facet hit counts in `domain_checks.json`. Facets lacking variable metadata fall back to a built-in minimal dictionary with explicit skip labels — no guessing.

**🖥️ Workbench:**
> Selecting the structural rule classes in the "Data Check" view covers the main facets; the full eight-facet report exports from the installed skill.

### Case 9 · Custom rule package (enterprise rules)

**You say:**
> Our internal QC requirements: worsening AE severity must have a corresponding action record, USUBJID must contain no spaces, INVID must be a 3-digit center code. Can you add these?

**Assistant replies (sketch):**
> Custom rule package loaded (CORE-style rule arrays), each entry JSON-Schema-validated on load before joining the rule set: NEW.001 worsening AE severity without action record → Warning; NEW.002 USUBJID contains spaces → Error; NEW.003 INVID not a 3-digit code → Error. The package self-checks before saving (ID conflicts / severity / conditions / required parameters); invalid packages are rejected, never silently skipped; emptying the package disables the custom layer. Exported rule documentation lists custom rules alongside built-ins.

**🖥️ Workbench:**
> Custom rules are configured in the installed skill; the "Rule Set" view browses the full active rule set (IDs and severities included).

### Case 10 · Death-consistency deep-dive (with partial-date precision protection)

**You say:**
> Cross-check all death-related records — DTHFL, DTHDTC, DS death dispositions — but don't false-flag records whose dates are year-only.

**Assistant replies (sketch):**
> Death-consistency deep-dive (DC.101 / DC.103 / DC.104) complete: S-011 DTHFL=Y with no DEATH disposition in DS (Error); S-007's DS death date later than an AE end date (Error, post-death record). S-015's DTHDTC='2024' (year only) vs the DS record '2024-03-01' is treated as consistent by precision-aware comparison — partial dates are not contradictions, no false positives; if further confirmation is needed, have DM complete the date granularity and rerun.

**🖥️ Workbench:**
> Upload DM + DS + AE (+EX) in the "Data Check" view to cover the death family; filter results by rule IDs DC.101–DC.104.

### Case 11 · Checking ADaM datasets (the upstream gatekeeper covers analysis data too)

**You say:**
> The ADaM datasets also need a quality pass — flags, duplicate keys, date logic.

**Assistant replies (sketch):**
> Checks executed on the ADaM directory (this skill accepts SDTM / ADaM / raw): ADSL USUBJID primary-key uniqueness ✓; 3 ADAE rows with TRTEMFL='Y' but ASTDT earlier than TRTSDT (date-logic Errors); ADLB has multiple ABLFL='Y' per subject × parameter (baseline-uniqueness Warnings); 2 fully duplicated rows in ADVS (Errors). ADaMIG-specific rules (e.g. TRTEMFL logic) belong to ct-adam's 主流校验工具 track; this skill covers the general data-quality layer — the two gates complement each other.

**🖥️ Workbench:**
> Upload adam_*.csv in the "Data Check" view to run the general rule set; pair with ct-adam's "Validate" view for ADaMIG-specific checks.

## ★★★ Professional usage

### Case 12 · CRA monitoring support full suite (SAE / LPLV / SDV / SDR)

**You say:**
> Monitoring-support mode: SAE onset 2026-10-10 09:00, sponsor report 2026-10-11 16:00; also need the SDV queue and LPLV with reference date 2026-10-17.

**Assistant replies (sketch):**
> Monitoring mode executed (read-only, no data changes): SAE 24h timeliness 31 hours > 24h → Error (ICH-GCP E6(R2) 4.11 common SOP); LPLV 2026-10-12, closeout status LIKELY_CLOSED (>90 days from the reference date); SDV checklist with 6 missing key fields (AESER / LBORRES / EXDOSE etc.) written to `sdv_checklist.csv`; the SDR nine-section report is in `monitor_report.md` — data-derivable items (subjects / AEs / SAEs / LPLV / SDV pending) auto-filled, human-review items marked manual. Boundary: this mode only locates items to verify; the source-data verification itself remains yours.

**🖥️ Workbench:**
> Open the "Monitoring Support" view → upload datasets (optionally attach the SAE report log) → click "Run Monitoring"; the SDV queue exports to CSV. Without an SAE log, timeliness is explicitly marked unverifiable — never invented.

### Case 13 · CDE Notice No. 44 E4/E8 compliance checklist

**You say:**
> Run the CDE Notice 44 compliance checklist — device-source-domain metadata presence and audit-trail completeness.

**Assistant replies (sketch):**
> CDE 44 (2026) checklist generated: E4.1 device metadata — VS / LB carry device variables (DEVDEVID / DEVVERS); EG / PC not detected, recorded as GAP (human confirmation, not presumed non-compliant — there may genuinely be no device source); E8.1 audit trail — audit_trail.json required fields complete, eventId unique ✓; E8.2 periodic review — 4 issues this period vs 3 last period, ratio 1.33× (threshold 2×) → PASS. The checklist lands in three formats (CSV / JSON / Markdown); GAP and WARNING rows are exported separately for human review.

**🖥️ Workbench:**
> Open the "CDE 44 Checklist" view → upload datasets and (optionally) audit_trail.json → click "Generate Checklist"; results split into E4 / E8 sections.

### Case 14 · Audit-trail trend review across multiple runs

**You say:**
> We run QC quarterly — review the issue trend across runs for abnormal jumps.

**Assistant replies (sketch):**
> E8.2 periodic review across the last three runs: Q1 3 → Q2 5 (1.67×, PASS) → Q3 14 (2.8× with increment 9 > 5, **WARNING**). Anomalies are not auto-attributed — common causes (new sites onboarded / eCRF version change / rule-set update) are listed as investigation hints only, escalated for human attribution. The review conclusion is written back to `cde44_checklist.md`, evidence that QC operates under controlled review for audits.

**🖥️ Workbench:**
> Periodic review requires at least two run inputs via the installed skill (historical issue lists); the "CDE 44 Checklist" view shows the current result and trend status.

### Case 15 · Dual-programming reconciliation

**You say:**
> Two programmers produced SDTM independently — compare them.

**Assistant replies (sketch):**
> Dual-programming comparison complete (domain → record → value convergence): AE domain — programmer A 38 rows / B 40 rows; B's 2 extra rows verified as duplicate submissions (same USUBJID+AESEQ); LB domain — 6 value-level differences (LBORRES unit annotation ×4, LBSTRESN conversion ×2). The difference table is ranked by "does it affect analysis conclusions" — value-level differences that feed ADaM inputs rank first. Both productions are preserved verbatim; nothing is merged or adjudicated — rulings belong to data management.

**🖥️ Workbench:**
> Dual-programming comparison runs in the installed skill (`reconcile`); the difference table exports with the QC report.

### Case 16 · Post-fix re-scan confirmation

**You say:**
> I fixed the issues from last time — rescan to confirm.

**Assistant replies (sketch):**
> Re-scan complete: of the original 13 findings, 11 confirmed fixed, 2 remain (DC.007 AESER="YES" still non-compliant; one VS date still non-ISO). A fresh full scan found no new findings — fixes introduced no regressions. The updated issue list is written to `qc_issues.csv`; every change is traceable by rule ID.

**🖥️ Workbench:**
> Re-upload the fixed data in the "Data Check" view and run again; comparing old vs new issue lists by rule ID + subject + variable yields the fix-confirmation table.

### Case 17 · Rule list export and maturity review

**You say:**
> Export every rule's ID, severity and description for QA review; also show the maturity distribution.

**Assistant replies (sketch):**
> Rule documentation exported to `rules_doc.md`: 21 single-domain (DC.001–DC.021) + 10 cross-domain (DC.101–DC.110) + 5 monitoring (MN.001–MN.005) + CORE subset entries, each with ID / name / type / default severity / condition description; deterministic assertions vs configurable items clearly separated. The maturity view adds the verified / pilot / draft distribution — QA can decide which rules enter the SOP first and which observe another cycle.

**🖥️ Workbench:**
> The "Rule Set" view browses the full rule set of the current engine version (ruleset digest included); full document export runs in the installed skill.

### Case 18 · Ruleset fingerprints — proving two reports share one caliber

**You say:**
> The Q2 and Q3 QC reports were produced by different colleagues — how do I prove they used the same rule caliber?

**Assistant replies (sketch):**
> Compared both reports' ruleset digests (sha256, first 12 hex): Q2 = `a3f19c02e7b4`, Q3 = `a3f19c02e7b4` — the rule sets are byte-identical and the calibers comparable. Q3 additionally carries a custom rule package version (NEW.001–NEW.003 v1.2); if the package is upgraded, the digest changes and cross-report caliber differences become immediately visible. The fingerprint also lands in lineage.json and the audit trail — the rule-layer anchor of the ALCOA+ chain.

**🖥️ Workbench:**
> The "Rule Set" view header shows the current ruleset digest; session history keeps each run's digest and issue counts.

---

## 3. First-Time FAQ

**Q: Which data formats are supported?**

A: CSV is the native input. Three entry patterns:

- Datasets already exported as CSV from EDC / data-management tools (e.g. `sdtm_dm.csv`, `adam_adsl.csv`) — domain inferred from the file name;
- SAS datasets / XPT / Excel — convert to CSV locally first, or have the assistant convert in conversation;
- A single CSV for one domain, or a full directory of all domains at once — both work.

**Q: How do I pick a rule set? What distinguishes the four?**

A: Pick by purpose:

- **All**: single-domain + cross-domain + monitoring + CDE44 — the final pre-lock sweep;
- **Single-domain**: within-domain edit checks only — data-management day-to-day cleaning;
- **Cross-domain**: between-domain consistency only — medical review and SAE reconciliation;
- **CORE**: external CDISC CORE official-rule cross-validation — the second opinion before submission; gracefully degrades when absent.

Every run's ruleset digest (sha256 fingerprint) ships with the report, keeping the caliber traceable.

**Q: Do partial dates (year or year-month only) cause false positives?**

A: No. Date comparison is precision-aware: `2024` equals `2024-03-01` when the granularity matches — no false contradictions from granularity; real contradictions (e.g. a death date later than an event end date) still hit.

**Q: Are preview and formal checks consistent?**

A: Yes — preview and formal checks share the same processing path and per-rule hit counts; the only difference is that preview writes no files.

**Q: Does it modify data automatically?**

A: No. The skill locates problems and writes reports; it never edits input data or imputes values. Fixes are yours or upstream (ct-sdtm / ct-adam); rerun to confirm.

**Q: Is the QC report de-identified?**

A: By default. Reports keep only USUBJID pseudonyms; direct identifiers are removed and stay in the local datasets — never in reports.

**Q: Are findings traceable to standards?**

A: Yes. Every issue carries a rule ID; DC rules trace to the SDTMIG / consistency sources registered in this skill's reference docs; CORE hits carry CORE identifiers. Assertions that cannot be traced are explicitly marked "needs official verification" — never presented as settled. Cell-level lineage: see `lineage.json`.

**Q: Can I add company-internal rules?**

A: Yes. Custom rule files follow a public JSON Schema: conditions, severities and provenance fields are validated one by one on load; invalid files refuse to run, never silently skipped. Severities reuse Error / Warning.

**Q: Does subject-level data ever leave my machine?**

A: Three patterns:

- Installed skill: no transfer to any uncontrollable third party — datasets, rules and artifacts all stay local;
- Workbench UI: uploaded data is processed on the workbench server by the built-in skill engine (same-source verdicts as the CLI), never touching any third-party public cloud;
- Private-deployment compute path (in-conversation envelope calls, optional): only de-identified data may egress, with no opt-out. Use the installed skill for subject-level confidential data.

**Q: Must I install R?**

A: No. The default engine is deterministic Python with zero third-party dependencies — same input, same output. R / sdtmchecks are optional enhancements, only suggested when you explicitly ask for domain-specific checks.

---

## Output Artifacts

| File | Contents |
|---|---|
| `qc_issues.csv` | Consolidated issue list (rule ID + domain + subject + variable + severity + description) |
| `domain_checks.json` / `domain_checks.md` | Eight-facet domain structure self-inspection report |
| `monitor_issues.csv` | Monitoring-mode full issue list (MN.001–MN.005) |
| `sdv_checklist.csv` | SDV key-field verification queue |
| `monitor_report.json` / `monitor_report.md` | Monitoring report incl. the SDR nine sections |
| `rules_doc.md` | Built-in + custom rule documentation (ID / name / type / severity / description) |
| `lineage.json` | Cell-level lineage (domain / variable / subject → rule → standard source + ruleset digest + human-review status) |
| `audit_trail.json` | ALCOA+ audit events (rationale / process version / input fingerprint / control mode) |
| `cde44_checklist.csv` / `.json` / `.md` | CDE 44 (2026) E4/E8 compliance checklist (device metadata / audit-trail completeness / periodic-review anomalies; GAP and WARNING rows escalated to human review) |
| Bundle download (ZIP) | Retrieve all report artifacts at once from the workbench |

---

## Version Baseline & Security Model (Tier B)

- **Version baseline**: check caliber aligned to **SDTMIG v3.4** + **Define-XML v2.1**, same generation as upstream/downstream pipeline skills — do not carry over v3.2.
- **Local processing**: datasets, rules and artifacts stay local; no reading of private user files without explicit authorization.
- **Local rule library**: the rule library is bundled inside the skill package — no online term lookup.
- **Deterministic**: the default engine is pure-stdlib Python — same input, same output; every finding carries a rule ID traceable to its standard source; untraceable assertions are explicitly marked "needs official verification".
- **Traceable to the cell**: every issue carries rule provenance; `lineage.json` exports cell-level lineage (domain / variable / subject → rule → standard source); `audit_trail.json` records ALCOA+ audit events (rationale, process version, input fingerprint).
- **De-identified reports**: reports keep only USUBJID pseudonyms by default; direct identifiers never enter reports.

## Tier-B Red Line & Mandatory Outbound Masking

- **Red line never relaxed**: the Tier-B data red line is permanent and is not loosened by any delivery form.
- **Mandatory masking**: every workbench ships with an outbound gate; all outbound requests carrying uploaded documents are masked before leaving the device, and requests are **blocked fail-closed** when the term list is not ready - plaintext never egresses.
- **Outbound definition**: same-origin requests on local `127.0.0.1` are not outbound; cross-origin calls, external compute endpoints, private mirrors and non-local same-origin `/api/*` in an online deployment are.

## Cross-Skill Coordination

- **Thin links to the migration hub**: ct-sas2r is the SAS-to-R migration hub with thin hooks into five leaf skills (ct-sdtm / ct-adam / ct-tlf / ct-analysis / ct-submission). The workbench only performs SAS-origin detection, an entry hint and a deep link back to the hub; equivalence and evidence stay on the hub side.
- **Rule allocation**: SDTM single-domain IG semantics and CDISC CORE checks live in ct-sdtm; ADaM derivation contracts in ct-adam; SDTM cross-domain consistency (DC.1xx) and generic data quality (DC.2xx) in ct-datacheck. All three workbenches state the split explicitly to avoid duplicate rule implementations.
- **Sensitive-information masking**: the project term list is managed once in the ct-datacheck workbench and shared by all three; study drug, sponsor/company, site and protocol code are masked before upload and findings are mapped back automatically. The personal-privacy layer (subject pseudonymization, date shift) is off by default.

## Data & Privacy

| Usage mode | Where data goes | Notes |
|:---|:---|:---|
| Installed skill (conversation prompts) | **No transfer to any uncontrollable third party** | Datasets, rules and artifacts are processed locally; reports de-identified by default |
| Workbench UI (unified portal) | **Built-in engine on the workbench server** | Uploaded data is processed server-side by the skill's own engine (same engine as the installed skill, deterministic, no third-party egress); all users share the daily free quota |
| Private-deployment compute path (envelope calls, optional) | **Our own server** | Only de-identified data may egress, with no opt-out; TLS + token authenticated; never shared with any third party; error responses never echo data |

---

**Version**: v0.7.0 | **License**: MIT | **Authors**: medstatstar, phoe-zip

For feature requests, bug reports, or other feedback, please contact the author directly at medstatstar@gmail.com (Wintone Zhang / 张文彤).

---

## Confidentiality Notice

> The CT series consists of 20+ skills, organized into **two tiers — A and B** — by "whether the input contains confidential information", providing full coverage of the new-drug clinical trial lifecycle.
>
> - **Tier A (non-confidential input)**: the input is ordinary data and involves no confidential information. Tier A skills can run after local installation or be used via the Web interface, and all Tier A skills are published openly on GitHub.
> - **Tier B (confidential input)**: requires input of clinical-trial data / protocols / CRFs and other information that pharma sponsors must keep strictly confidential. All of these skills use a front-end + back-end service architecture and are mainly used via the Web with no installation required (data is mandatorily masked before being sent to cloud services for processing); local deployment keeps the entire workflow inside the enterprise boundary, but Tier B skills are not publicly released by default. For custom / on-prem deployment, please contact the author.
