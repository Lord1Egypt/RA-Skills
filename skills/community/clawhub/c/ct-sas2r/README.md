# SAS→R Migration Hub (ct-sas2r)

- **English guide** → [README.md](https://github.com/medstatstar/ct-sas2r/blob/main/README.md) · **中文指南** → [README\_zh-CN.md](https://github.com/medstatstar/ct-sas2r/blob/main/README_zh-CN.md)

<div align="center">
  <img src="assets/icon.svg" width="240" height="240" alt="ct-sas2r logo"/>
</div>

## How to Use This Skill

> **Tier: B (confidential input)** ｜ Lifecycle stage: statistical programming and validation. Turns SAS programs, macros and datasets into traceable, verified R deliverables.

Choose one of the following ways to use it:

1. **Web interface (recommended)**: open **https://ct.medstatstar.com** — no installation; guided screens and examples, a shared daily free quota, and data processed on our own server (de-identified before submission).
2. **Installed skill**: for users embedding assess → translate → verify → fix into their own systems; ships source and calling interfaces. Contact the author for custom / on-prem deployment.

Not sure which to choose? Try the web interface first; install the local skill only when you need local integration.

<p align="center">
  <img src="assets/screenshots/en/01-home.jpg" width="760" alt="ct-sas2r Workbench home page (English UI)">
</p>

## Who This Is For

The `ct-*` clinical-trial skill family covers the full trial lifecycle. This hub serves three groups:

- **Clinical-trial practitioners at sponsors and CROs** — statistical programmers and validation leads who must move SAS deliverables to R with auditable equivalence evidence.
- **Enterprise and finance analysts** — teams modernising a SAS estate who need business-rule recovery, tolerance classification and hash-chained evidence under their own validation standard.
- **Researchers and students** — anyone learning SAS-to-R translation who wants a structured plan and a clear list of numeric divergences before writing code.

## 1. What Can It Do — Scenario Index

| Capability | What you get | Try saying |
|---|---|---|
| Input routing | Tier 0/1/2 decision, target units, migration steps and a verification checklist | "Here is a SAS program. Don't translate it yet — tell me its tier and verification checklist." |
| Equivalence catalog | SAS PROC → R package mapping with equivalence grades and divergence notes | "What is the R counterpart of PROC MIXED, and what should I watch out for?" |
| Asset inventory | Counts of programs, macros and data steps, plus NONMEM markers | "Inventory this SAS program directory before we migrate anything." |
| Macro intent recovery | Static scan, complexity grade and a spec draft for human adjudication — never automatic translation | "Scan this macro library and flag the implicit business rules." |
| Equivalence verification | Key-by-key, column-by-column comparison with a reproducible verdict | "Compare these two result tables and show me the differences." |
| Delivery verdict | Four delivery states with a traceability dossier | "Judge the delivery state from this evidence bundle." |
| Next-step skill guide | Points to the right CT skill workbench by SAS artifact type | "The SAS is now R. Which skill should I use next?" |
| Safe preflight | Zero-model structural check and divergence triggers | "Check whether this SAS source is structurally sound before translation." |
| Streaming output (agent integration) | Incremental rendering via `call_stream` / `stream_chat`; same final result as one-shot, automatic fallback when the backend has no `/stream` | "Stream the translation result into my UI as it arrives." |

### Functional Categories at a Glance

The skill's capabilities span the full SAS→R migration lifecycle, organised into six functional categories:

| Category | What it covers | Typical output |
|---|---|---|
| Assess & plan | SAS asset inventory (programs, macros, data steps, NONMEM markers), input tier routing (Tier 0/1/2), zero-model structural preflight and divergence-trigger prediction | Inventory list, tier decision, verification plan |
| Equivalence mapping & translation | SAS PROC → R package equivalence catalog lookup, functional-equivalence candidate R code generation, format / label / controlled-terminology conversion | Equivalence mapping (with grades), candidate code |
| Macro & implicit-rule handling | Static scan of macro signatures, parameters and call graphs, complexity grading, implicit business-rule recovery (spec draft only, never automatic translation) | Macro inventory, call graph, intent spec draft |
| Verification & divergence alignment | Dual-programming consistency checks, key-by-key and column-by-column comparison, attribution across 11 classes of numeric divergence (rounding / ties / missing / date origin / sum-of-squares type, etc.), static code-trust review, cross-dataset consistency checks | Difference report, tolerance verdict, divergence attribution record |
| Fix & delivery verdict | Evidence-driven repair of candidate code, four-state delivery verdict (blocked / needs_review / migration_ready / validated), traceable validation bundle packaging | Fix record, delivery-state decision, evidence bundle |
| Orchestration & next-step guidance | Cross-skill domain orchestration, routing to the appropriate follow-up CT skill by SAS artifact type | Orchestration result, next-step skill guidance |

Functional boundary: macros and implicit business rules are always adjudicated by a human — never auto-translated. "Equivalent" means statistically equivalent and traceable, not bit-for-bit identical to SAS output.

### Translation Template Coverage at a Glance

> Snapshot: 2026-12-16 · 242 reusable translation templates in total. Counts are refreshed as the library grows.

The library organises its reusable translation templates by the SAS functionality they serve:

| Category | Templates | What it helps with |
|---|---|---|
| DATA step & data preparation | 63 | Reading data, deriving variables, sorting, transposing and combining datasets |
| Statistical procedures | 60 | Common statistical analysis and modelling workflows |
| Plotting & visualisation | 19 | Producing standard statistical graphics |
| SQL queries | 19 | Querying, summarising and joining data with SQL |
| Reporting & output | 16 | Tabular reports and result output |
| Formats, macros & cross-cutting rules | 65 | Format handling, macro-related structures and rules shared across procedures |

The overall approach pairs reusable templates with precise LLM-based correction, orchestrated through a carefully designed process architecture to keep translation accuracy as high as possible.

Templates accelerate candidate-code generation by functional equivalence; they do not establish equivalence on their own. Macro intent and implicit business rules remain subject to human adjudication, and every conversion still requires verification.

## 2. Use Cases

Every case below follows the same three-part shape: you say a copy-ready sentence, the assistant replies with a sketch of the expected answer, and the workbench shows the same task on the web page. All sample data is synthetic.

### ★ Case 1 · Route a statistical PROC

**You say:**
> Don't translate this PROC MIXED yet — tell me which tier it belongs to, which units it needs and how to verify it.

**Assistant replies (sketch):**
> Routes the input to Tier 0 for statistical PROCs (mature R packages exist, but equivalence evidence is mandatory), lists the target units, and returns a verification checklist covering the equivalence catalog, numeric divergences and double programming. No R code is produced at this step.

**🖥️ Workbench:** open the unified portal → this skill → **Migration Console** → choose input type `Statistical PROC` → paste the source → **Generate migration plan** → read the routing and verification sections. The page demo can load a synthetic PROC MEANS in one click.

### ★ Case 2 · Look up an equivalence

**You say:**
> What is the R counterpart of PROC MIXED? Show me the equivalence grade and any divergence warnings.

**Assistant replies (sketch):**
> Returns the PROC→R mapping, equivalence grades and notes, linked to the 11-class numeric divergence list; covariance structure, degrees of freedom and defaults must be registered in the analysis plan.

**🖥️ Workbench:** open **Equivalence Catalog & Divergences** → search `MIXED` → read the mapping and the linked divergence table. No upload is needed.

### ★★ Case 3 · Recover macro intent

**You say:**
> Scan this macro library for signatures, parameters and call relationships, then mark the implicit business rules separately.

**Assistant replies (sketch):**
> Static scanning emits only macro signatures, parameters, call graphs and comment markers (inventory / callgraph CSV). It produces no confidence grades and no spec drafts; implicit-rule recovery and intent adjudication are human tasks. Macros are never auto-translated.

**🖥️ Workbench:** open **Migration Console** → input type `Macro` → paste the macro → **Generate migration plan** → review the Tier 2 inventory and call graph → human adjudication path. You can load a synthetic macro from the built-in example card.

### ★★ Case 4 · Verify two result tables

**You say:**
> Compare these two result tables point by point and give me a reproducible verdict with tolerances.

**Assistant replies (sketch):**
> Returns a key-by-key, column-by-column difference report with the tolerance used. The result is double-programming evidence and still requires a business interpretation.

**🖥️ Workbench:** open **Verification & verdict** → read the equivalence-check command template and item-by-item checklist → read the difference-attribution notes; the real comparison is run through the verification tool in this conversation. Files are submitted through the upload control, never as local paths.

### ★★★ Case 5 · Complex routing with a menu

**You say:**
> I need to migrate a whole study — SDTM, ADaM and TLF. I can't decide what to do first and I'm not sure which validation standard applies.

**Assistant replies (sketch):**
> Pops a short route menu covering clinical, enterprise and lightweight modes, with an explicit "not sure yet → explain the differences" entry. It waits for your choice instead of deciding the domain or tolerance for you.

**🖥️ Workbench:** open **Next-step skill guide** → find the skill matching your SAS artifacts → click "Open skill workbench". This skill converts SAS to R; it does not execute downstream skills here.

### ★★★ Case 6 · Vague request, step-by-step clarification

**You say:**
> I have a pile of old SAS stuff. I don't really know what I want to migrate.

**Assistant replies (sketch):**
> Asks one question at a time: first the domain (clinical or enterprise), then the asset type, then the validation standard, then the delivery state. It echoes the agreed settings before acting and does not dump a full menu.

**🖥️ Workbench:** start at **Overview & Methodology** to review tiering and delivery states, then move to **Migration Console** once the domain and asset shape are clear.

## 3. FAQ

**Q: Do I need to supply a complete migration specification?**
A: No. A single program, dataset or macro is enough for a first plan. Missing validation choices are listed as questions rather than guessed.

**Q: What does "equivalent" mean here?**
A: It means equivalent, traceable and verified — not bit-for-bit identical to SAS output. Every equivalence statement carries the check that produced it.

**Q: Can macros be translated automatically?**
A: No. Macros are Tier 2: inventory → static scan → intent recovery → human adjudication. Intent recovery produces a spec draft only.

**Q: How do I switch language?**
A: Write in Chinese for a Chinese reply, or in English for an English reply. Runtime prompts follow the same choice.

**Q: Where do I get the results?**
A: Every view produces a structured plan that can be copied as Markdown or exported as JSON, plus any verification artifacts generated for that task.

**Q: Do clinical validation claims apply to enterprise migrations?**
A: No. Non-clinical reports are explicitly marked as not having CDISC or-validation-tool compliance checks; the validation standard is defined by the user.

## 4. Regulatory Submission and Validation Evidence

When SAS→R conversion outputs are used for regulatory submissions, the review focus is not "which language was used" but **equivalent results, a controlled environment, and a traceable process**. The required evidence falls into two layers: conversion equivalence proof (specific to SAS→R and required in practice) and environment/package validation evidence (an industry framework — not an FDA mandate, but examined during review).

### 4.1 Conversion Equivalence Proof

| Evidence | How to produce it |
|---|---|
| **Numeric equivalence comparison report** | Run R and SAS on the same dataset in parallel, compare cell by cell, and record the tolerance rules and conclusions of any discrepancy investigation. Use a cell-level comparison utility and run it automatically in continuous integration. |
| **Methodology difference note** | Explicitly document default-setting differences and how they are reconciled: rounding rules (SAS `ROUND` uses half-up, R `round` uses banker's rounding), missing-value semantics, percentile definitions, sum-of-squares types, tie handling, etc. These differences are "both correct" and must be written into the SAP / analysis specification rather than chased down as bugs afterwards. |
| **Dual-running protocol** | Keep both result sets and both sign-offs during the parallel period; agree in advance on "how close is equivalent enough" and the rationale; let tools flag differences automatically instead of relying on visual inspection. |
| **Test evidence** | For each Intended-for-Use package function, build unit-test cases covering input types, missing values, boundary conditions, internal object attributes, single- and multi-parameter combinations, and error/warning triggering. FDA does not prescribe a test-case count; the sponsor determines it based on risk. |

### 4.2 Package and Tooling Validation Evidence

| Framework | Evidence provided |
|---|---|
| **R Validation Hub white paper** *A Risk-Based Approach for Assessing R Package Accuracy within a Validated Infrastructure* (2020) | Three core elements: **accuracy, reproducibility, traceability**. Separates environment validation (GAMP change control) from package validation; only packages actually loaded (Intended for Use) undergo risk assessment, while transitive Imports only need reproducibility management; four assessment criteria: Purpose / Maintenance Good Practice / Community Usage / Testing. |
| **Objective quality assessment** | Objective quality metrics + judgement by a qualified assessor and reviewer (a single aggregate score is deliberately avoided so as not to hide the judgement an auditor needs to see). High-risk packages require documented usage requirements and corresponding tests; base/recommended core packages are treated as low risk. |
| **Environment freeze** | Pin dependencies, serve dated package snapshots, and use containerisation for long-term retention; the snapshot itself becomes part of the reproducibility record. OS updates must trigger reassessment. |
| **Change management** | Adopt a fixed package-upgrade cadence (e.g. every 6–12 months) so breaking changes do not invalidate previously validated programs. |

### References

- FDA *Statistical Software Clarifying Statement* (2015)
- FDA *Study Data Technical Conformance Guide* (SDTCG) v6.x, Section 4.1.2.10
- FDA/CDER Schuette presentations on open-source software (EFSPI / FCSM)
- ICH E9 *Statistical Principles for Clinical Trials*
- R Validation Hub white paper (2020) and PharmaSUG 2024 SI-269
- R Consortium R Submissions Pilots 1/3 (public GitHub materials, PHUSE 2025 PP17)
- CDE *Guiding Principles for Clinical Trial Data Submission (Trial)*

## Safety

Safe preview is the default: the assistant first produces a plan and candidate code without executing anything. Say "please verify directly" or "please compute" in the conversation to trigger a real comparison. Unfaithful macro and DATA-step constructs are flagged for human adjudication, and no equivalence claim is made without evidence.

## Data & Privacy

- **Migration and verification requests:** when you explicitly ask for a real comparison or an LLM-assisted step, a sanitised request is sent to our managed servers at `ct.medstatstar.com`. The request carries only whitelisted parameters, non-content metadata and a hashed origin value; subject identifiers, cell values and raw logs stay local.
- **Metadata sent with every request:** a hashed origin value and language setting, used for logging and correct language rendering. The same metadata applies to analysis requests and error reports.
- **Error reports:** if you choose to report a problem, only the sanitised minimum is submitted through the feedback entry. You are asked to confirm before anything is sent.
- **Refusal or unavailable model:** the service returns an explicitly labelled rule-based fallback; it is never presented as a model conclusion. Local static checks remain available without a model.

In short: content-level clinical data never leaves the project boundary; only sanitised parameters and request metadata are sent, and only after an authorised action.

**Version**: v0.9.12 | **License**: MIT | **Authors**: medstatstar, phoe-zip

For feature requests, bug reports, or other feedback, feel free to contact the author directly at medstatstar@gmail.com (Wintone Zhang / 张文彤).

---

## Confidentiality Notice

> The CT series consists of 20+ skills, organized into **two tiers — A and B** — by "whether the input contains confidential information", providing full coverage of the new-drug clinical trial lifecycle.
>
> - **Tier A (non-confidential input)**: the input is ordinary data and involves no confidential information. Tier A skills can run after local installation or be used via the Web interface, and all Tier A skills are published openly on GitHub.
> - **Tier B (confidential input)**: requires input of clinical-trial data / protocols / CRFs and other information that pharma sponsors must keep strictly confidential. All of these skills use a front-end + back-end service architecture and are mainly used via the Web with no installation required (data is mandatorily masked before being sent to cloud services for processing); local deployment keeps the entire workflow inside the enterprise boundary, but Tier B skills are not publicly released by default. For custom / on-prem deployment, please contact the author.
