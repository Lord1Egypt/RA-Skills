# Clinical Trial ADaM Expert (ct-adam)

- **English guide** → [README.md](https://github.com/medstatstar/ct-adam/blob/main/README.md) · **中文指南** → [README\_zh-CN.md](https://github.com/medstatstar/ct-adam/blob/main/README_zh-CN.md)

<div align="center">
  <img src="assets/icon.svg" width="240" height="240" alt="ct-adam logo"/>
</div>

> **Tier B (confidential input)** | Lifecycle stage: ⑤/⑥ Data management → Statistical analysis

Derives compliant **SDTM** into analysis-ready **ADaM** datasets (ADSL / BDS / OCCDS / ADTTE / ADRS), including derived variables such as baseline, change, and analysis flags, with full end-to-end traceability. A deterministic Python engine (zero dependencies) is the default; quality gates (主流校验工具-aligned validation, Data Fitness Score, Define-XML v2.1, study-level acceptance report) ship in the same package. **Runs entirely locally; data is not transferred to any uncontrollable third party.**

---

## How to Use This Skill

You can choose either of the following modes:

1. **Web interface (recommended for most users)**: Open **https://ct.medstatstar.com** and start right away — no installation. The interface includes guidance and examples; all users share a daily free quota, and data is masked before it is sent to our own server for processing. Per view:
   - **Compliance validation**: paste the ADaM CSV → "Run validation" is executed by the built-in validation engine (seven structural checkers, 456 reference rules) → Data Fitness Score + grade + Reject gating; when the backend is unavailable or rate-limited, the page states the reason and retry wait — **no second set of results is produced** (single-engine caliber);
   - **Define-XML v2.1 generation and variable lineage / change-impact analysis**: completed offline in the browser, data is not transferred to any uncontrollable third party;
   - **Derivation**: a conversation-request generator — the derivation itself is executed by the installed skill.
2. **Installed skill (local)**: For advanced users who need the full derivation, quality-gate and compliance workflow embedded in their own systems. Source code and calling interfaces are provided; contact the author for custom or on-prem deployment.

Not sure which one? Start with the web interface on one or two scenarios, then install the skill when you really need local integration.

> ⚠️ **Confidentiality**: for studies with strictly confidential pharma data (trial data / protocols / CRFs), use the **installed skill** first — inputs, specs and all artifacts stay on your machine and are not transferred to any uncontrollable third party. The Define / lineage views can be used offline in the browser; compliance validation requires a connection to our own server and is recommended only for non-confidential or de-identified data.

---

## Who This Is For

The ct-\* family of clinical-trial skills covers needs across the entire clinical-trial lifecycle. ct-adam is built for three groups that need to **turn compliant SDTM into analysis-ready ADaM**:

- **Statistical programmers and biostatisticians at pharmaceutical companies** — sponsors, CROs, and statistical programming / data management roles: SDTM → ADaM derivation, baseline/change/flag logic, 主流校验工具-style validation, and submission export;
- **Clinicians and medical reviewers who consume TFLs**: check how an analysis variable (e.g. `AVAL`, `TRTEMFL`, `CNSR`) was derived, and trace it back to its SDTM source;
- **Medical students who want to learn clinical-trial data methodology in a structured way**: ADaMIG v1.1 dataset structures (ADSL / BDS / OCCDS), derivation conventions, and Define-XML v2.1 metadata.

---

## 1. What You Can Do — Capability Scenario Index

Grouped by usage scenario; every row includes a phrase you can **copy verbatim**.

### ① Forward derivation (SDTM → ADaM)

| Capability | Description | Try saying |
|:---|:---|:---|
| One-shot directory derivation | Auto-derives ADSL (mandatory) plus any requested BDS / OCCDS / ADTTE / ADRS datasets; absent optional SDTM sources are auto-skipped | "Derive ADaM from the SDTM under out/sdtm" |
| Selected datasets | Derive only chosen datasets, in any combination | "Only ADSL and ADLB for now; ADVS later" |
| Safe preview | Print subject counts / dataset rows / PARAMCD counts without writing files | "Preview the derivation first, don't write files" |
| Analysis-set flags | SAFFL / RANDFL / COMPFL / ITTFL / FASFL / PPSFL per design | "Treatment arms X/Y/placebo; analysis sets ITT and PP" |
| ADTTE time-to-event | OS / PFS / EFS endpoints: PARAMCD / STARTDT / ADT / ADURN / EVENT / CNSR | "Build a PFS ADTTE; event = PD from RS" |
| ADRS tumour response | RECIST 1.1 best-overall-response from SDTM RS | "Derive ADRS (BOR) from my RECIST assessments" |
| Incremental rounds | Re-run later to add datasets as their SDTM sources arrive | "Now that sdtm_ds.csv is here, add ADTTE" |

### ② Specification-driven derivation (declarative)

| Capability | Description | Try saying |
|:---|:---|:---|
| Spec validation | Validate the declarative spec (fields / colmap / params) before deriving | "Check my ADaM spec for problems first" |
| Spec-readiness gate | Six-item readiness score; an incomplete spec is rejected and returned to the spec author | "Don't derive until the spec passes the readiness gate" |
| End-to-end spec derivation | Drive the engine from YAML/JSON spec: variable whitelist, source-column aliases, PARAMCD whitelist | "Derive from my spec file adam_spec.yaml" |
| Pseudocode intermediate representation | Compile derivation logic into human-auditable JSON/Markdown — reviewers audit the spec and pseudocode, not the code | "Emit the derivation pseudocode for review" |

### ③ Validation & quality gates

| Capability | Description | Try saying |
|:---|:---|:---|
| SDTM input preflight | Pre-derivation gate: missing domains, duplicate `--SEQ`, non-ISO dates, null requireds; Reject-level blocks the pipeline | "Preflight my SDTM input before deriving" |
| 主流校验工具-aligned validation | Bundled ADaM rule snapshot (456 rules, IDs `AD*`), three-market severity, Data Fitness Score A/B/C/D | "Validate the ADaM directory and tell me if it's submission-ready" |
| Multi-market severity | FDA / PMDA / NMPA severities for the same dataset; `all` applies the strictest | "Show FDA, PMDA and NMPA conclusions separately" |
| CORE official-rule track (optional) | CDISC CORE engine run as an external second opinion; degrades gracefully when absent | "Also run the official CORE rules as a cross-check" |
| Semantic assertion set | Record-level / variable-level / business-rule assertions (A01–A10 + CL-002/CL-003) plus value anchors | "Run the semantic assertions on my ADaM output" |
| Reproducibility self-check | Re-run the derivation and diff cell-by-cell against existing output | "Prove to an auditor that re-runs are identical" |
| Study-level acceptance report | Five-section report: dataset stats → contract verification → 主流校验工具 findings → execution blockers, with three-way mismatch attribution | "Produce the study-level acceptance report" |
| Pre-send commercial masking | On by default in the Validate view: term-list-driven masking of drug / sponsor / institution information before sending to our own server, findings mapped back to the original wording; privacy options (ID pseudonymization / date shift) off by default; project term files and paste-in both supported | "Validate my real data without sending the trial drug name out" |

### ④ Traceability & lineage

| Capability | Description | Try saying |
|:---|:---|:---|
| Runtime trace columns | `SRCDOM`/`SRCSEQ` source pointers plus spec-driven `TRACE` columns in every BDS row | "I need every value traceable to its SDTM source" |
| Traceability roll-up | Post-build `traceability.csv/json` — a regulator-readable per-variable evidence chain | "Give me a traceability summary for the whole build" |
| Variable lineage graph | Static variable-level dependency graph SDTM source → ADaM variable → TFL, with 主流校验工具 rule hooks | "Emit the lineage graph for the build" |
| Upstream trace | Which SDTM columns feed a given ADaM variable | "Where does ADLB.CHG come from?" |
| Change-impact propagation | Transitive closure: change a source column, list everything downstream that must be re-checked | "If I change LB.STRESN, what breaks?" |
| Build manifest | Version-pin snapshot + composite fingerprint + datasets written per run | "I need an auditable build record" |

### ⑤ Export & submission

| Capability | Description | Try saying |
|:---|:---|:---|
| XPT v5/v8 export | Submission-ready SAS transport files, pure standard library | "Export submission-ready XPT v5" |
| Define-XML v2.1 (ADaM subset) | `ItemGroupDef`/`ItemDef`/`Origin`, `def:Class` ADSL/BDS/OCCDS, ADaM→SDTM traceability metadata | "Generate define.xml for my ADaM datasets" |

### ⑥ Governance & AI boundaries

| Capability | Description | Try saying |
|:---|:---|:---|
| Deterministic-first boundary | Standard derivations always run on the deterministic engine; LLM/expert only as a controlled fallback, classified up front | "Does my custom endpoint need the LLM path?" |
| AI-suggestion adjudication | AI drafts are recorded as mandatory-PENDING items; a human adjudicates — the AI never decides | "Turn the AI suggestions into an adjudication list" |
| Business-rule contract | Reviewers validate declarative contracts (analysis-set domains, baseline uniqueness, first-occurrence uniqueness), not code | "Run the business-rule contract verification" |
| Rule registry & refresh | Unified registry: 主流校验工具 456 + internal 30 rules; snapshot refresh never touches the network unless explicitly allowed | "Refresh the 主流校验工具 rule snapshot from the file I downloaded" |

### ⑦ Extensions

| Capability | Description | Try saying |
|:---|:---|:---|
| TCM extension | Syndrome/treatment variables (`SYNDTYPE`, `SYNDSCORE`, `SYNDEFF`, `TMHIST`, `FORMULACD`, `SYNDCHG`) wired into Define-XML | "This is a TCM trial — syndrome and formula variables go into ADaM too" |
| R engine (optional) | Domain-specific R packages for specialist derivations; installs only on explicit request | "When should I use the R engine instead?" |

---

## 2. Case Collection (conversation prompts)

> Difficulty: ★ basic / ★★ advanced / ★★★ professional. Each card ends with a "🖥️ Workbench" pointer to the matching view. Note: on the web, results are not persisted by default — the results panel *is* the artifact list; use the download action to fetch files.

## ★ Basic usage

### Case 1 · One-shot derivation of a compliant SDTM directory

**You say:**
> Derive the ADaM datasets from the compliant SDTM under out/sdtm.

**Assistant replies (sketch):**
> Read out/sdtm (DM + EX + AE + LB + VS present) and derived: adam_adsl.csv (254 subjects), adam_adae.csv (1,183 events), adam_adlb.csv (9,842 rows), adam_advs.csv (6,301 rows). Three things happened automatically:
>
> 1. Analysis-set flags derived on ADSL (SAFFL 254 / ITTFL 249 / COMPFL 231);
> 2. Every BDS row carries SRCDOM/SRCSEQ source pointers for traceability;
> 3. traceability.csv + build_manifest.json written alongside (version pin + composite fingerprint).
>
> sdtm_ds.csv was absent, so ADTTE was auto-skipped — say the word when it arrives.

**🖥️ Workbench:**
> Open the "Derivation" view → fill in the SDTM directory → tick the datasets (ADSL mandatory, locked) → click "Generate conversation request" → send the generated prompt to the conversation to execute; the conversation reports per-dataset rows / findings and the artifact list.

### Case 2 · Preview before writing (safe preview)

**You say:**
> Don't write anything yet — just show me what the derivation will produce.

**Assistant replies (sketch):**
> Preview mode (no files written): ADSL 254 subjects / ADAE 1,183 rows / ADLB 9,842 rows / 34 PARAMCDs / ADVS 6,301 rows / 12 PARAMCDs. Preview and real derivation run the same code path, so row and subject counts match exactly. Say "start" when you're ready.

**🖥️ Workbench:**
> In the "Derivation" view, fill in the directory and datasets to generate the conversation request; preview mode is triggered by asking for "preview first" in the conversation — nothing is persisted until you actually run.

### Case 3 · BDS / OCCDS derivation with baseline and change

**You say:**
> Turn the lab domain into ADLB with baseline values, change from baseline, and percent change.

**Assistant replies (sketch):**
> ADLB derived (BDS structure, one row per subject × parameter × visit): PARAM/PARAMCD/PARAMN assigned, AVAL/AVALC populated, ABLFL baseline flag (exactly one per subject × parameter), BASE/BASEC carried from the baseline record, CHG = AVAL − BASE, PCHG = CHG/BASE × 100 with divide-by-zero protection, ANL01FL analysis flag, AVISIT/ADY from the visit windows. Missing baselines propagate as missing CHG rather than fabricating a value.

**🖥️ Workbench:**
> In the "Derivation" view, tick "BDS (ADLB/ADVS)" to generate the conversation request, then execute it in the conversation; baseline / change derivations for BDS datasets run automatically.

### Case 4 · "Is it submission-ready?" — 主流校验工具 validation & Data Fitness Score

**You say:**
> Validate my finished ADaM directory and tell me whether it's fit for submission.

**Assistant replies (sketch):**
> 主流校验工具-aligned ADaM validation complete (456-rule local snapshot, FDA severity): score 92/100, grade B（小问题待清）— Reject 0 / Error 1 / Warning 6. The Error: ADAE row 214 TRTEMFL='N' but AOCCFL='Y' (a treatment-emergent occurrence flag inconsistency). Honest coverage note: rules executable from the bundled snapshot are scored; rules needing external dictionaries (MedDRA/WHODrug) or cross-file Define-XML metadata are disclosed as unexecuted, never silently passed. Grade A is "submission-ready", not "regulatory approval".

**🖥️ Workbench:**
> "Validate" view → paste / upload the ADaM CSV → pick market → "Run validation"; executed by the built-in validation engine on the snapshot track (456 rules, seven checkers), returning the grade, severity breakdown, honest coverage disclosure and every finding. When the backend is unavailable or rate-limited, only the reason and retry wait are shown (single-engine caliber).

### Case 5 · SDTM input preflight (gate before deriving)

**You say:**
> Before you derive anything, check whether my SDTM input is complete and clean.

**Assistant replies (sketch):**
> SDTM preflight complete: **blocked — exit code 1**. [Reject] required domain DM missing (sdtm_dm.csv not found); [Error] LB.SEQ duplicated within USUBJID+LBSEQ (3 rows); [Warning] 2 AESTDTC values not ISO 8601 ('2026-13-01'). Derivation not attempted — fixing upstream is cheaper than diagnosing garbage-in downstream. Re-run preflight after fixing; exit code 0 unblocks the build.

**🖥️ Workbench:**
> The SDTM preflight is a installed-skill CLI capability (`sdtm_preflight.py`); Reject-level findings block the pipeline by design. The equivalent gate on the web appears as the preflight hints and pre-derivation gating of the "Validate" view.

## ★★ Advanced usage

### Case 6 · ADSL with treatment arms and analysis populations

**You say:**
> Build ADSL only. Treatment arms are investigational high / low / placebo, and I need ITT and PP analysis sets.

**Assistant replies (sketch):**
> adam_adsl.csv written (254 rows, one per subject): TRT01P/TRT01A mapped from the randomization and exposure sources, AGEGR1 age grouping, ITTFL 249 / PPSFL 202 / SAF­FL 254 / COMPFL 231. Population-flag logic follows your design declaration — flag definitions that the SAP leaves ambiguous are returned as questions, not guessed.

**🖥️ Workbench:**
> In the "Derivation" view, tick ADSL only to generate the conversation request; population flags are derived per the standard logic and reported in the summary.

### Case 7 · ADTTE time-to-event derivation (OS / PFS)

**You say:**
> I need a PFS ADTTE — events come from the RS domain (PD), everything else censored at the data cut.

**Assistant replies (sketch):**
> adam_adtte.csv derived (PARAMCD=PFS, PARAM="Progression-Free Survival"): STARTDT from randomization, ADT = first PD date (RSSTAT=PD) or the censor date, EVENT=1 on PD / CNSR=0, otherwise censored (CNSR=1) at the last evaluable assessment before the cut. Review rule applied: an event code hit wins over any censor date. OS variant uses DS with DEATH the same way.

**🖥️ Workbench:**
> In the "Derivation" view, tick ADTTE to generate the conversation request (state the event domain / event codes / censor date in the conversation). For custom endpoints use the installed skill.

### Case 8 · ADRS tumour response (RECIST 1.1)

**You say:**
> Derive the best overall response dataset from my RECIST assessments.

**Assistant replies (sketch):**
> adam_adrs.csv derived: AVALC = CR/PR/SD/PD/NE per RECIST 1.1, BOR confirmed across assessments (the 4-week confirmation window is applied and reported), response flags (ISRESP / ISCR) derived, target/non-target/new-lesion contributions preserved from the RS long table. A JSON summary of response distribution accompanies the dataset.

**🖥️ Workbench:**
> In the "Derivation" view, tick ADRS to generate the conversation request (supply the RS long table in the directory); RECIST confirmation rules run automatically.

### Case 9 · Spec-driven derivation (declarative spec)

**You say:**
> My study maintains its ADaM spec in a YAML file — derive straight from it instead of me restating the rules.

**Assistant replies (sketch):**
> Spec loaded (adam_spec.yaml): `fields` whitelists output variables per dataset, `colmap` adapts your EDC/source column aliases, `params` whitelists PARAMCDs. Validation passed (0 errors) → derived end-to-end from the spec, output projected exactly to the declared variable lists. JSON specs work too; YAML parsing falls back to a built-in zero-dependency parser when PyYAML is absent. Your spec is now the auditable source of truth — changes are spec diffs, not code diffs.

**🖥️ Workbench:**
> Spec-driven runs and custom colmaps are configured in the installed skill; the web "Derivation" view generates conversation requests for the standard derivation set.

### Case 10 · Variable lineage & change-impact analysis

**You say:**
> If I change how LB.STRESN handles unit conversion, which ADaM variables and outputs are affected?

**Assistant replies (sketch):**
> Change-impact analysis (transitive closure over the lineage graph): LB.STRESN → ADLB.AVAL → ADLB.BASE → ADLB.CHG → ADLB.PCHG → ADLB.TRACE, plus 5 downstream TFLs. Every affected variable node lists its attached 主流校验工具 rule indices. The reverse question is supported too — ask “what feeds ADLB.CHG?” and it shows exactly which SDTM columns and intermediate variables feed it. Use this before touching a derivation — the blast radius is computed, not guessed.

**🖥️ Workbench:**
> "Lineage" view → pick a variable or dataset → upstream trace / downstream impact; each node carries its compliance-rule hooks.

### Case 11 · Study-level acceptance report (with mismatch attribution)

**You say:**
> Produce an acceptance report a reviewer can read — and when something mismatches, tell me *why*.

**Assistant replies (sketch):**
> Five-section report generated: ① dataset statistics (5 datasets, rows, variables) → ② business-contract verification → ③ 主流校验工具 findings with severity → ④ execution blockers (Reject-level open items gate submission readiness). Every residual mismatch is attributed to one of three causes — spec ambiguity (returned to the spec author with its spec location), engine defect (with a reproduction path), or data problem (source SDTM quality) — no bare mismatch rates; averages are never used to hide a bimodal failure concentrated in one domain.

**🖥️ Workbench:**
> The five-section acceptance report is available in the installed skill; the web "Validate" view covers its rule-hit and execution-gate sections, and the exported report file contains all five sections.

### Case 12 · Multi-market validation severity (FDA / PMDA / NMPA)

**You say:**
> Same ADaM package, three regulators — show me each authority's conclusion separately.

**Assistant replies (sketch):**
> Three runs: FDA score 92/B · PMDA score 95/B · NMPA score 88/C. Differences come from severity mapping per market (the same finding can be Warning at one agency and Error at another). Choosing “all markets” applies the strictest-of-three in one pass — use it for a single conservative gate before submission.

**🖥️ Workbench:**
> "Validate" view → market selector (FDA / PMDA / NMPA / all); switching re-runs validation and reports the market used.

## ★★★ Professional usage

### Case 13 · End-to-end submission pipeline with CI gates

**You say:**
> Wire the whole delivery as a gated pipeline: preflight → derive → validate → export → report, failing fast on Reject-level findings.

**Assistant replies (sketch):**
> Pipeline assembled as five gates: ① SDTM preflight → ② ADaM derive + validate (per market) → ③ Define-XML export + validate → ④ study-level acceptance report → ⑤ traceability roll-up. Each gate is **exit-code driven**: while Reject-level 主流校验工具 findings remain, validation fails and the run stops before defective data can ship. XPT export slots in after gate ②.

**🖥️ Workbench:**
> The web portal exposes each step as its own view; the full gated pipeline is an installed-skill workflow.

### Case 14 · Reproducibility self-check (and the read-answer leak guard)

**You say:**
> An auditor wants proof that re-running the build reproduces the shipped data exactly.

**Assistant replies (sketch):**
> Repro-check executed: the engine re-derived from the SDTM inputs and diffed cell-by-cell against the existing adam_\*.csv — 0 differences, byte-identical output (deterministic engine, zero random sources). One guard worth knowing: the derivation input directory must never equal the output directory — using shipped results as derivation input is a "reading the answer" leak, and the build refuses it outright (the output dir is used only as a read-only comparison baseline).

**🖥️ Workbench:**
> Repro-check runs in the installed skill; the report is written to the output location you choose.

### Case 15 · Semantic assertion set with value anchors

**You say:**
> Beyond structural checks, assert the semantics: baseline uniqueness, change-from-baseline consistency, treatment-emergent flag logic — and pin a few known values.

**Assistant replies (sketch):**
> Assertion suite executed on ADSL/ADAE/ADVS: record-level A01, variable-level A02, business-rule A03–A10 (ABLFL uniqueness, BASE constancy, CHG blank at baseline, PCHG divide-by-zero protection, TRTEMFL logic, first-occurrence uniqueness), plus the AI-201 appendix-B pair: CL-002 (CHG non-null ⇒ BASE non-null, CRIT) and CL-003 (AOCCFL='Y' ⇒ TRTEMFL='Y', CRIT). Anchors: `ADSL.rows==254` passed; `ADVS.mean(AVAL)==70.5:tol=0.01` passed. Failures name row, subject and expected-vs-actual.

**🖥️ Workbench:**
> Assertions run in the installed skill; assertion findings are folded into the five-section acceptance report (an installed-skill artifact).

### Case 16 · Pseudocode IR + business-rule contract (review the spec, not the code)

**You say:**
> Our reviewers won't read Python. Give them something auditable that isn't code.

**Assistant replies (sketch):**
> Two artifacts, both human-readable and engine-independent:
>
> 1. **Pseudocode IR** — the derivation logic compiled to JSON/Markdown straight from the rule registry: reviewers read *what* is derived and *from where*, not Python;
> 2. **Business-rule contract** — declarative assertions (analysis-set value domains, baseline uniqueness, missing-value propagation, first-occurrence uniqueness) executed as a minimal-SDTM→expected-value suite plus a cross-check on your real datasets.
>
> Reviewers sign off on the spec and the contract; the code is an implementation detail that cannot silently diverge from what was approved.

**🖥️ Workbench:**
> Both artifacts are generated in the installed skill; the pseudocode Markdown lands in the output folder you choose.

### Case 17 · Full traceability & audit trail

**You say:**
> I need the whole build auditable: which source produced each value, which rules applied, which versions were pinned.

**Assistant replies (sketch):**
> Traceability package assembled: per-row SRCDOM/SRCSEQ pointers and spec-driven TRACE columns inside the datasets; a post-build traceability roll-up (ADaM variable → SDTM source evidence chain, coverage reconciled against the spec at 100%); the variable-lineage graph with 主流校验工具 rule hooks per node; and build_manifest.json pinning engine version, ADaMIG version pin, spec version and generation time — the audit-trail equivalent. Together with the repro-check (Case 14) this satisfies the ALCOA+ expectations reviewers ask about.

**🖥️ Workbench:**
> "Lineage" view covers the graph; traceability roll-up and build manifest bundle with the installed skill's artifacts.

### Case 18 · Spec-readiness gate (don't derive from an incomplete spec)

**You say:**
> Check whether my spec is actually ready for automated derivation before you run it.

**Assistant replies (sketch):**
> Readiness gate executed (six items): 派生规则显式 ✓ / SDTM 源变量指明 ✓ / 边界情况有文档 ✗ / 变量元数据 ✗ / 人群 flag 逻辑 ✓ / 访视·时间定义 ✓ → **score 4/6, derivation refused (exit 2)**. Missing items listed with what to add: document boundary handling (LOCF? windowing?) in `notes`, and declare variable metadata. Fill the gaps and re-run — the gate exists so ambiguities are caught at spec time, not discovered as wrong data at review time.

**🖥️ Workbench:**
> The gate runs in the installed skill (`spec_drive`); a rejected spec never reaches the derivation engine.

### Case 19 · AI-suggestion adjudication & the deterministic-first boundary

**You say:**
> The assistant suggested a custom derivation for our composite endpoint — how does that stay under control?

**Assistant replies (sketch):**
> Two mechanisms:
>
> 1. **Deterministic-first routing** — the task classifier says standard derivations (analysis sets, baseline/change, flags) always run on the deterministic engine; novel/composite endpoints, free-text SAP wording and cross-dataset logic are flagged for the controlled LLM/expert path. The classifier itself never triggers an external call — nothing leaves the machine;
> 2. **Adjudication list** — the AI's draft suggestion is recorded with a mandatory PENDING status, its basis cited (ADaMIG clause + rule-registry ID), and waits for a human decision (approve / reject / amend). The AI produces, a human disposes — draft suggestions never enter the build unadjudicated.

**🖥️ Workbench:**
> Both run in the installed skill; adjudication history is a JSON you can attach to the study file.

### Case 20 · TCM extension (syndrome & formula variables)

**You say:**
> This is a Traditional Chinese Medicine trial — syndrome typing and formula exposure belong in the analysis data too.

**Assistant replies (sketch):**
> TCM spec loaded: SYNDTYPE (syndrome type), SYNDSCORE (syndrome score), SYNDEFF (syndrome efficacy), SYNDCHG (score change), TMHIST (TM history), FORMULACD (formula code) added to the derivation and wired into Define-XML so reviewers see the extension metadata. Variable definitions follow the TCM variable dictionary that ships with the skill.

**🖥️ Workbench:**
> TCM variables are configured through the spec file in the installed skill; the web "Define" view reflects them on export.

---

## 3. First-Time FAQ

**Q: I don't have a mapping spec — just compliant SDTM. Can it still derive?**

A: Yes. Standard ADSL / BDS / OCCDS / ADTTE derivations run from the engine's built-in rule set with no spec at all. A spec file only *overrides* defaults — `colmap` for source-column aliases, `fields` to whitelist output variables, `params` to whitelist PARAMCDs.

**Q: Which SDTM domains are mandatory?**

A: Only `sdtm_dm.csv`. EX / AE / LB / VS / DS / RS are optional — any dataset whose SDTM source is absent is auto-skipped, and you can add it later by re-running with that dataset requested.

**Q: Do preview and real derivation agree?**

A: Yes — they run the same code path, so row and subject counts are identical; the only difference is that preview writes no files.

**Q: Python or R — which engine runs?**

A: The deterministic Python engine is the default and covers all standard derivations (zero dependencies, regression-tested). The optional R engine is an enhancement for specialist therapeutic-area derivations; it never installs anything unless you explicitly ask for it, and even then only from a local CRAN mirror.

**Q: Which ADaM class fits my dataset — ADSL, BDS or OCCDS?**

A: ADSL is one row per subject. BDS (ADLB / ADVS / ADEG) is one row per parameter × visit — use it for Findings-type data with baseline/change logic. OCCDS (ADAE / ADCM / ADRS) is one row per occurrence — use it for events. The class drives `def:Class` in Define-XML and the expected derivation pattern.

**Q: Does a passing validation mean it's regulator-approved?**

A: No — and the skill says so. The validator runs a 主流校验工具-aligned rule *implementation*, not the CDISC standard itself; executed vs. unexecuted rules are disclosed in every report, and known divergences against the CDISC CORE oracle are logged and shipped with the report package. Grade A means "submission-ready for your internal review", never a substitute for QA and statistical-programming review.

**Q: Is the output Chinese in a Chinese environment?**

A: The conversation language follows your question. Dataset variable names and derived values follow ADaMIG (English identifiers); Chinese labelling belongs in Define-XML metadata. Note that XPT transport files only carry ASCII labels.

**Q: What if my data must stay confidential?**

A: Use the **installed skill** — no network calls by default; SDTM inputs, specs and all artifacts stay on your machine. The web workbench sends uploads to our own managed server for processing and shares a daily free quota — no per-case risk assessment needed.

**Q: When do I actually need the LLM path?**

A: Only for what the deterministic engine can't cover: novel study-specific derivations, unstructured sources (free-text narratives), ambiguous SAP wording needing statistical/medical judgement, or external-knowledge cross-references. Ask for the task classification and it will tell you which path applies — the fallback is human-gated and never makes network calls.

**Q: Once derivation finishes, how do I get the files?**

A: Installed skill: artifacts are written to your output directory (datasets, traceability, build manifest, reports). Web interface: the results panel *is* the artifact list — use the download action to fetch them.

---

## Output Artifacts

| File | Contents |
|---|---|
| `adam_<dataset>.csv` | Per-dataset ADaM analysis dataset (e.g. `adam_adsl.csv`), with SRCDOM/SRCSEQ source pointers |
| `adam_<dataset>.xpt` | XPT v5/v8 submission-ready transport file (pure standard library) |
| `traceability.csv` / `.json` | Post-build per-variable traceability roll-up (ADaM → SDTM evidence chain) |
| `build_manifest.json` | Build manifest: version-pin snapshot + composite fingerprint + datasets written |
| `p21.json` / `p21.md` | Compliance report (grade + Data Fitness Score + honest coverage statement) |
| `define.xml` | Define-XML v2.1 (ADaM subset: `def:Class`, ADaM→SDTM traceability metadata) |
| `lineage.json` / `lineage.md` | Variable-level lineage graph with 主流校验工具 rule hooks (upstream trace / impact ready) |
| Study acceptance report | Five-section report + execution blockers + three-way mismatch attribution |
| Preflight result | SDTM input gate (Reject-level blocks the pipeline, exit 1) |
| `rule_registry.json` | Unified rule registry (主流校验工具 456 + internal 30) |
| CORE report | CDISC CORE external validation findings (optional track) |
| Pseudocode IR | Derivation logic compiled to auditable JSON/Markdown |
| Adjudication list | AI-draft suggestions with mandatory-PENDING human decisions |
| TCM spec | `spec/adam_spec_tcm.yaml` extension variables |

---

## Boundary with `ct-sdtm` (why the 主流校验工具 & Define-XML checks live in this skill)

ct-adam consumes *compliant SDTM* and produces *analysis-ready ADaM*; `ct-sdtm` does the upstream standardization (raw → SDTM). The two skills reuse **module names** for two quality checks, but the scope is deliberately disjoint — there is no functional duplication:

| Module | `ct-sdtm` | `ct-adam` |
|---|---|---|
| 主流校验工具 validation | `p21_check.py` over **SDTM.json** (rule IDs `SD*`/`CT*`/`DD*`, SDTMIG) | `p21_check.py` over **ADaM.json** (rule IDs `AD*`, ADaMIG) |
| Define-XML | `define_xml_kit.py` — shared **ct-base** asset, generates SDTM datasets | `define_xml.py` — **ADaM datasets only** (`def:Class` ADSL/BDS/OCCDS + ADaM→SDTM traceability) |

---

## Security Model (Tier B, highest priority)

- **Local processing**: SDTM inputs, specs and all artifacts stay on your machine; no reading of private user files without explicit authorization.
- **Single-engine architecture**: no duplicate local engine and no in-browser fallback checker — the outbound endpoint is already security-assured (TLS + token auth + private deployment); for private / on-prem deployment the same service can be hosted locally behind the same interface to get equivalent offline capability; the validation view shows only the reason and retry wait when the backend is unavailable or rate-limited.
- **Local rule library**: `network: none` by default; the 主流校验工具 rule snapshot is bundled locally and never fetched online. The LLM/expert fallback never initiates external calls — confidential data is not transferred to any uncontrollable third party.
- **Input validation**: all file paths pass whitelist validation; output de-identification eliminates injection / RCE.
- **Workbench backend hardening**: `ct-adam-proxy.py` bind address is overridable via `CT_PROXY_HOST`, static serving goes through an extension allowlist plus directory anchoring, and security response headers (`nosniff` / frame-deny / CSP) are issued uniformly.
- **R installs are opt-in**: the skill only shows you the install command by default; actual installation happens only when you explicitly ask for it, from a local CRAN mirror.

## Tier-B Red Line & Mandatory Outbound Masking (permanent ruling, 2026-11-12)

- **Red line never relaxed**: the Tier-B data red line is permanent and is not loosened by any delivery form.
- **Mandatory masking module**: every workbench ships with the `wb-deid-gate.js` outbound gate; all outbound requests carrying uploaded documents are masked before leaving the device, and requests are **blocked fail-closed** when the term list is not ready - plaintext never egresses.
- **Outbound definition**: same-origin requests on local `127.0.0.1` are not outbound; cross-origin calls, external compute endpoints, private mirrors and non-local same-origin `/api/*` in an online deployment are.
- **Config & verification**: the workbench declares its compliance profile (Tier B, masking gate required, package publishing forbidden); static checks plus three end-to-end browser paths guard it. Implementation references stay in the skill's own documents.

## Workbench & Cross-Skill Coordination (synced 2026-11-12)

- **Thin links to the migration hub**: ct-sas2r is the SAS-to-R migration hub with thin hooks into five leaf skills (ct-sdtm / ct-adam / ct-tlf / ct-analysis / ct-submission). The shared thin-link assets and their generated manifest keep each workbench limited to SAS-origin detection, an entry hint and a deep link back to the hub; equivalence and evidence stay on the hub side.
- **Rule allocation (three-skill governance)**: SDTM single-domain IG semantics and CDISC CORE checks live in ct-sdtm; ADaM derivation contracts in ct-adam; SDTM cross-domain consistency (DC.1xx) and generic data quality (DC.2xx) in ct-datacheck. All three workbenches state the split explicitly to avoid duplicate rule implementations.
- **Commercial de-identification**: the project term list is managed once in the ct-datacheck workbench (ct-ctx key `deid:terms`) and shared by all three; study drug, sponsor/company, site and protocol code are masked before upload and findings are mapped back automatically. The personal-privacy layer (subject pseudonymization, date shift) is off by default.
- **This workbench**: `crossSkill.role=leaf` (domain=ADaM); the validation view consumes the shared term list read-only and maps findings back via `remapRows`.

## Data & Privacy

| Usage mode | Where data goes | Notes |
|:---|:---|:---|
| Installed skill (local) | **No transfer to any uncontrollable third party** | SDTM inputs, specs, and all artifacts are processed locally; no network calls by default; rule snapshot bundled locally |
| Workbench offline views (Define / lineage) | **No transfer to any uncontrollable third party** | Define-XML generation and lineage / change-impact analysis run offline in the browser |
| Workbench compliance validation | **Sent to our own server** | The seven structural checkers (456 reference rules) run on the built-in validation engine; TLS + token authenticated; when unavailable or rate-limited, only a notice is shown — no second set of results (single-engine caliber) |

---

**Version**: v0.9.9 | **License**: MIT | **Authors**: medstatstar, phoe-zip

For feature requests, bug reports, or other feedback, please contact the author directly at medstatstar@gmail.com (Wintone Zhang / 张文彤).

---

## Confidentiality Notice

> The CT series consists of 20+ skills, organized into **two tiers — A and B** — by "whether the input contains confidential information", providing full coverage of the new-drug clinical trial lifecycle.
>
> - **Tier A (non-confidential input)**: the input is ordinary data and involves no confidential information. Tier A skills can run after local installation or be used via the Web interface, and all Tier A skills are published openly on GitHub.
> - **Tier B (confidential input)**: requires input of clinical-trial data / protocols / CRFs and other information that pharma sponsors must keep strictly confidential. All of these skills use a front-end + back-end service architecture and are mainly used via the Web with no installation required (data is mandatorily masked before being sent to cloud services for processing); local deployment keeps the entire workflow inside the enterprise boundary, but Tier B skills are not publicly released by default. For custom / on-prem deployment, please contact the author.
