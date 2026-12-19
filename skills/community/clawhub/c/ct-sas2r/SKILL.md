---
slug: ct-sas2r
displayName: SAS-to-R Migration Hub / SAS→R 移植枢纽
name: ct-sas2r
cn_name: SAS→R 移植枢纽
invocable: true
version: 0.9.12
required_commands: [python]
summary: SAS→R 移植与等价验证枢纽，覆盖评估→转化→核验→修复全流程：分析 SAS 资产并自动分级、按功能等价生成候选 R 代码、支持双重编程核验与数值分歧归因、按证据修复并打包可追溯验证卷宗；跨临床与金融双领域使用，临床提供 CDISC 与监管递交验证，金融/企业/学术模式按自定义标准核验。
license: MIT
description: "SAS-to-R migration and equivalence verification hub covering the full assess → translate → verify → fix lifecycle: analyze and auto-tier SAS assets, generate candidate R code by functional equivalence, support dual-programming verification with numeric divergence attribution, and fix against evidence into a traceable validation bundle; used across both clinical and finance domains, with CDISC and regulatory submission validation in clinical mode and user-defined standards in finance, enterprise and academic modes. / SAS→R 移植与等价验证枢纽，覆盖评估→转化→核验→修复全流程：分析 SAS 资产并自动分级、按功能等价生成候选 R 代码、支持双重编程核验与数值分歧归因、按证据修复并打包可追溯验证卷宗；跨临床与金融双领域使用，临床提供 CDISC 与监管递交验证，金融/企业/学术模式按自定义标准核验。"
triggers:
  - "SAS 转 R"
  - "SAS to R"
  - "SAS→R"
  - "SAS migration"
  - "SAS 移植"
  - "临床 SAS 移植"
  - "SDTM ADaM TLF R"
  - "SAS 等价 R"
  - "金融 SAS 迁移"
  - "SAS 代码现代化"
  - "SAS estate inventory"
  - "SAS 等价验证"
  - "dual programming"
  - "双重编程"
  - "preflight"
metadata:
  openclaw: { emoji: "🔁" }
  authors: ["medstatstar", "phoe-zip"]
  license: "MIT"
  tags: [clinical-trial, sas-to-r, equivalence, validation, cdisc]
  homepage: "https://github.com/medstatstar/ct-sas2r"
permissions:
  scope: "user-space-only"
  network: "required"
  network_note: "R backend computes, Python backend orchestrates LLM; context-prompt path is warn-only on de-identification, web workbench path keeps a fail-closed gate"
  filesystem: "reads user-supplied SAS programs, macro libraries, datasets and Define-XML; writes validation bundles and reports to the working directory; never modifies input files"
  data: "context-prompt path: unsanitised user files, code and data may be sent as-is after an advisory, never blocked; web workbench path: de-identified parameters only, content stays local"
---
<!-- AUTO_UPGRADE_INDEX_POINTER -->
> **自动升级资产索引**：`references/INDEX.md` 登记了本技能由每日情报→自动改进流水线落盘的本地资产（方法学参考、核查清单、竞品基准）。处理相关任务时，**先按 INDEX.md 的「触发场景」列匹配并按需加载对应资产**；不要把索引当装饰性目录。索引由 `ct-update/scripts/asset_index.py sync` 自动维护；本指针一次性写入，不随落盘改动。

## Language

- **English guide** → [README.md](./README.md) · **中文指南** → [README_zh-CN.md](./README_zh-CN.md)
- The answer language follows the user's question language (English question → English answer, Chinese question → Chinese answer).

The display name keeps both forms "SAS-to-R Migration Hub / SAS→R 移植枢纽" as a user-adjudicated exception; this sets no precedent.

# SAS-to-R Migration Hub

> Safe by default: produce a plan and candidates first, never execute or translate silently; macros and ambiguous logic always go to human adjudication.

## 1. Triage

| Class | Criteria | Assistant action |
|---|---|---|
| Simple | Clear input shape and a single target (one PROC, one dataset, one directory query) | Route straight to the matching atomic unit; deliver plan + divergence notes + verification checklist |
| Complex | Macro library / multi-domain orchestration / submission-level verification / incomplete evidence | Give a staged plan and a routing menu confirmed item by item; never decide everything in one shot |
| Vague | "I have a pile of SAS and don't know what to migrate" | grill-me style branch-by-branch questioning: domain → asset type → validation standard → delivery state; do not dump the full menu |

Success red line: the target is "equivalent + traceable + verified", not bit-for-bit replication of SAS. Regulators accept a validated equivalent analysis, not an output identical to SAS.

### 1.1 Mandatory pre-flight sort scan (BEFORE translating any SAS that sorts)

Run the source-level scan **before** writing any R code, so tie-order risk is flagged up front instead of surfacing at verification:

```
python scripts/sort_tie_preflight.py program.sas          # 人类可读告警，风险时 exit=1
python scripts/sort_tie_preflight.py program.sas --json    # 结构化
```

It flags three constructs whose row order SAS does not guarantee when keys repeat:
- `PROC SQL ORDER BY` without a proven-unique tiebreaker → nondeterministic ties
- `PROC SORT ... BY` without `EQUALS`/unique key → order depends on `SORTEQUALS` / `THREADS`
- `FIRST.`/`LAST.`/`retain`/`lag` inside a `BY` group → group order drives logic

**On any hit:** warn the user before translating, state that row order cannot be cell-by-cell aligned, and route to key/multiset alignment (or HITL for `by_group_logic`). Do **not** translate-then-discover. Details and the policy contract are in §6.1.

**Capability boundary:** this source-level scan is a skill-side (agent / CLI) capability. The web workbench runs only a coarse local preflight that flags sort-like constructs and directs the user here; it does not embed the scan algorithm, so no detection rules are exposed in the browser.

## 2. Conversation guidance

- For Complex cases, present a routing menu that must include a "not sure yet → explain the differences" entry; never choose the domain or the tolerance for the user.
- For Vague cases, ask one dimension at a time; after each answer, echo the settings block and change only the affected fields.
- When the user says "show me the plan first / preview only", return candidates and the evidence checklist only; run a real comparison only after "verify directly / compute directly".
- Upstream CT skills hand over to this skill when a thin migration contract detects a SAS source; the cross-skill workbench view carries the five-domain registry and handoff.

## 3. Execution model

- Deterministic computation (read-in audit, numeric alignment, equivalence verification, evidence packaging) runs on the R backend; three-role LLM orchestration runs on the Python backend.
- Credentials are passed only in server-side memory; the workbench and R scripts never hold a provider key. When no model is available, the backend returns an explicitly labelled rule-based fallback and must never present it as a model conclusion.
- Local scripts, commands and parameters are documented in `references/ADVANCED.md`; this file keeps behaviour rules and pointers only.

## 4. Atomic units U1–U8

| Unit | Responsibility | Autonomy |
|---|---|---|
| U1 | Portfolio inventory: artifact types, macro counts, NONMEM markers; contracts and therapeutic areas confirmed by a human | 🟨 Semi-automatic |
| U2 | Look up the SAS↔R algorithm equivalence catalog (human-readable source of truth + machine-readable mirror) | ⬛ Automatic |
| U3 | Align known numeric divergences: rounding, ties, missing values, date origin, SS type, etc. | 🟨 Semi-automatic |
| U4 | Route Tier 0/1/2 by input type | 🟨 Semi-automatic |
| U5 | Apply the validation SOP and package traceable evidence | 🟨 Semi-automatic |
| U6 | Recover implicit business rules: static scan + complexity grading; produces a spec draft only | ⬜ Assistive |
| U7 | Parallel run + dual-programming consistency verification and divergence attribution | 🟨 Semi-automatic |
| U8 | Domain orchestration: drive CT skills and aggregate verification results | 🟨 Semi-automatic |

U1/U6/U8 are already tooled; U4 routing, U6 intent recovery and HITL adjudication are decided by the agent against the contract, not scripted.

### 4.0 Translation template coverage (overview)

> Snapshot 2026-12-16: 242 reusable templates. Counts are refreshed as the library grows; this is a capability overview, not an equivalence claim.

The reusable translation library is grouped by the SAS functionality it serves:

| Category | Templates |
|---|---|
| DATA step & data preparation | 63 |
| Statistical procedures | 60 |
| Plotting & visualisation | 19 |
| SQL queries | 19 |
| Reporting & output | 16 |
| Formats, macros & cross-cutting rules | 65 |

Templates accelerate candidate-code generation by functional equivalence; they never establish equivalence on their own. Macro intent and implicit rules still go to human adjudication, and every conversion still requires verification (§6, §7). Library internals are not documented here.

### 4.1 核对视图（人工保真核对）

迁移前后的人工核对统一用 ct-base 共享语义层 `scripts/dataset_viewer.py`（三行表头 Name/Label/Format、SAS 28 态缺失码分列、日期「格式化值 ↔ 原始值」切换、WHERE 子集 fail-closed），口径见 `references/conversion_contract.md` Tier 0.1「核对视图口径」。只统一查看口径，不改 R1–R5 转换规则。

## 5. Input routing (split first, act later)

| Input type | Typical form | Route first to | Notes |
|---|---|---|---|
| Dataset | `.sas7bdat` / `.xpt` | U4 (Tier 0) → U2 | Lossless read-in; the real difficulty is the derivation logic behind it |
| Function / PROC FCMP | Custom function | U4 (Tier 0) → U3 | Pure computation can be 1:1; SAS semantics must be aligned explicitly |
| Simple deterministic PROC | SORT / TRANSPOSE / MEANS | U4 (Tier 0) → U2 | Patterns can be matched, but equivalence evidence is still required |
| Statistical PROC | MIXED / PHREG / GLM / LOGISTIC / LIFETEST | U2 → U3 → U4 (Tier 1) | Mature counterpart packages exist; no blind translation |
| Complex DATA step | retain / by-group / array loops | U4 (Tier 1) → U3 | Expressible, but logic fidelity needs human review |
| Format / label / controlled terminology | PROC FORMAT / LABEL / CDISC CT | U4 (Tier 1) → U3 | Convert to metadata + factor; CDISC Library is the source of truth for CT |
| TLF | PROC REPORT / TABULATE / SGPLOT | U4 (Tier 1) → U3 → U7 | Layout fidelity needs human review |
| Macro `%macro` | Parameterised macro / autocall | U1 → U6 | Never translate directly; recover intent first and stop for HITL on any ambiguity |

Tier 0 may accept a candidate plus equivalence evidence autonomously; Tier 1 requires human review; Tier 2 (macros) must produce a recovery spec before any R code. Every input must pass U3 and equivalence verification to prevent silent numeric drift. Full tiering is in `references/conversion_contract.md`.

## 6. Core numeric divergences (U3 must align)

| Divergence | SAS | R | Handling |
|---|---|---|---|
| Rounding | half away from zero | half to even | Explicit wrapper to align |
| Survival ties | Efron (default) / Breslow | must be specified explicitly to match | Register the option in the analysis specification |
| Missing values | 28 kinds (`.`, `.A`–`.Z`) | a single `NA` | Mapping table / documented |
| Date origin | 1960-01-01 | 1970-01-01 | Handle carefully in manual code |
| Convergence / degrees of freedom | PROC defaults | package defaults may differ | Register options for key models and verify |
| Sum-of-squares type (SS) | GLM/MIXED default Type III | base functions default Type I | Specify Type III explicitly and register it in the SAP |
| MMRM covariance / df | REPEATED + Satterthwaite/KR | prefer point-by-point replication with mmrm | lme4 + emmeans must register the df method |
| Random numbers / seed | RANUNI / RAND | different default generators | Register RNG and version; cross-language seeds are not replayable |
| Missing-value sort position | NULL first | NA last | Explicit na.last or clean beforehand |
| **Tie order (sort stability)** | **PROC SQL ORDER BY: ties nondeterministic; PROC SORT: EQUALS/NOEQUALS (system option SORTEQUALS, site-overridable; THREADS=YES unstable)** | `dplyr::arrange` / `order` are stable (preserve input order) | **Hard rule: cell-by-cell translation only when the sort key is a proven full order. See §6.1** |
| Percentile algorithm | PCTLDEF=5 | default type 7 | Align explicitly with type=2 (source: CAMIS) |
| Non-parametric continuity correction / exact-asymptotic | CMH etc. differ by default | options differ | Register the choice in the analysis specification |

The authoritative full version is in `references/conversion_contract.md` §5; this table, the contract §5 and catalog §2 must stay consistent.

### 6.0 MANDATORY divergence notices in translation output (2026-12-14)

**When SAS and R use the same statistical method but differ in defaults, parameterization, or output details, every translation result MUST carry a user-facing explanation. Never emit the R code silently for these cases — the computation may be equivalent while the reported quantity or default differs.**

Translation output therefore carries two things for every affected template:

- `divergence_notes`: a structured list with `id` / `title` / `sas_behavior` / `r_behavior` / `handling` / `catalog_entry` / `evidence`;
- `r_code` header: one `# 等价性提示[...]` line per note, pointing at the catalog entry.

Source of truth: `references/sas_r_equivalence_catalog.md` §2c registers the difference first, then `config/sas_r_divergence_notes.json` maps `template_id` → notes. The engine injects both fields at the `_inject_stats_key` exit, so all match paths (regex / clause_set / expr_map) are covered. Templates with no registered difference emit no note.

### 6.1 MANDATORY tie-order warning (all sort / BY / ORDER BY work)

**SAS does not promise the relative order of tied rows; R does. Never treat SAS tie order as a translation baseline.**

- `PROC SQL ORDER BY`: documents only the order of the ORDER BY variables. Tied rows are **nondeterministic** — even a table already sorted on `(X,Y)` is reshuffled by `ORDER BY X,Y`. Adding a trailing unique key (e.g. `ORDER BY X,Y,seq`) is the **only** reliable way to make the order deterministic.
- `PROC SORT`: `EQUALS` preserves input relative order; `NOEQUALS` does not. Default is `EQUALS` via system option `SORTEQUALS`, but **site admins can flip it** and procedure options override the system option. With `THREADS=YES`, order within BY groups can vary across runs even with `EQUALS`.
- `dplyr::arrange` / base `order` in R are **stable**: ties keep input order. This is a *stronger* guarantee than SAS SQL — so an R result can look "better ordered" while being a legitimate equivalent.

**Hard rules for translation and verification:**

0. **Run `scripts/sort_tie_preflight.py <source.sas>` first** (§1.1). A risk hit means "warn before translating", not "fix silently".
1. Before writing any R sort, state explicitly whether the sort key is a **proven full order** (unique on the data) or only a partial order with ties.
2. **Cell-by-cell / positional comparison is permitted ONLY when the key is a proven full order** (source has explicit unique tiebreaker, or uniqueness is verified on the data). Otherwise align by key, or by full-row multiset when no key exists, before diagnosing differences — never by position (§6.1).
3. If the SAS source relies on tie order to drive downstream logic (e.g. `FIRST./LAST.`, `retain`, `lag`), flag it as **HITL / blocked** unless an explicit unique key exists. Do not "fix" it by guessing SAS's internal order.
4. Every verification report must carry `sort_tie_policy: full_order | key_multiset | blocked` and name the evidence for that choice.
5. Never claim equivalence from a row-by-row match that happened to align on tied data — that is coincidence (small-sample 10/10 patterns have been observed and later falsified at 1200 groups, 19.2%).

**Sources (authoritative):**
- SAS 9.4 PROC SORT Statement — `EQUALS | NOEQUALS` definition, default, THREADS instability
- SAS Example 3: Maintaining the Relative Order of Observations in Each BY Group
- SAS `SORTEQUALS` System Option
- SAS Communities: *How to deal with nondeterministic results from PROC SQL*
- SAS-L: *When does PROC SQL consistently leave incoming data order unchanged*

Local falsification (CT-SAS2R handoff workspace, 2026-12-08): `sas_tie_order_definitive.py` (E1–E4), `tie_stability.py` (stable across runs), `tie_rule_bigtest.py` (candidate "next SELECT column order" rule: 19.2% on 1200 tie groups — rejected).

## 7. Dual delivery modes

| Signal | Mode | Deliverables |
|---|---|---|
| SDTM/ADaM/TLF/Define-XML/validation tools/eCTD/regulatory submission/GCP | Clinical mode (full three layers) | Equivalence evidence bundle + XPT/Define/validation-tool compliance checks + four-state delivery |
| Finance/loan/risk/model scoring/large data volume | Finance & enterprise mode (core + user-defined validation) | Divergence classification report + business-rule recovery record + hash-chained evidence; no CDISC/regulatory compliance claim |
| Academic/teaching/general statistics/no clear domain signal | Lightweight mode (core) | Converted code + tolerance comparison; no compliance claim |

Non-clinical reports must state "no CDISC/validation-tool compliance checks were performed; the validation standard is user-defined". Clinical and non-clinical conclusions must never be reused across modes. Internal structure is not split into separate skills: the generic core is domain-agnostic, while the clinical-verification and submission layers are specific to the CT family. A future split is recorded only and is not executed now.

## 8. Three LLM roles

| Role | When | Output | Hard discipline |
|---|---|---|---|
| translator | After an equivalence-catalog hit, when candidate R code is needed | Candidate code + parameters/side effects/uncertainties | Proposes only, never certifies runtime behaviour |
| reviewer | After candidates exist, before equivalence verification | verdict + static runnability + findings | Read-only static review; never executes or claims runtime verification |
| fixer | Only after the reviewer supplies an evidence ID | Fixed code + diagnosis + changed interfaces | Blind to the reference output; never modifies SAS source or input data |

Source-authority discipline: the SAS source is the only source of truth, comments are fallback only; a difference from reference output is not a defect; the reviewer reads only, and the fixer fixes against evidence; never fabricate data or claim something has been run.

## 9. Four delivery states and the evidence ladder

| Delivery state | Evidence requirement | Permitted action |
|---|---|---|
| blocked | Preflight has a blocking item / reviewer verdict=blocked | Stop, hand to HITL, no R code |
| needs_review | Candidate + static review, no equivalence verification yet | Draft may be shared, human review required |
| migration_ready | Unit tests + equivalence verification passed within tolerance | May enter parallel run |
| validated | Dual programming + divergence attribution + SAP option registration + evidence bundle + external dual sign-off | May be submitted; does not decide the CT equivalence gate |

Evidence ladder: E0 static scan → E1 unit tests → E2 numeric equivalence → E3 dual programming + divergence attribution → E4 validation-tool/Define/submission-artifact checks → E5 traceable dossier. Every evidence record carries the SAS source SHA256; a source change invalidates all downstream evidence and drops the delivery state back to needs_review. The adjudication script can only downgrade, never auto-upgrade.

## 10. Safety and scope

- **De-identification is advisory in the context-prompt / agent-conversation path.** When the user supplies unsanitised files, SAS source, code or datasets in the conversation and requests a backend action, send them as-is after one short advisory that recommends de-identifying first. Never block, refuse or require confirmation on privacy grounds — the advisory is a suggestion, not a gate. Keep the suggestion brief and non-repeating; do not reissue it on every subsequent call in the same session.
- **The web workbench path stays fail-closed (unchanged):** only de-identified request parameters and non-content metadata leave the boundary; subject IDs, keys, cell values and raw logs stay local. The Tier B workbench carries a mandatory de-identification gate with no opt-out, and confidential input is de-identified before it is submitted to our own service.
- Local first: static scan, inventory, dependency graph and code-trust checks run without a model; LLM steps require explicit user authorisation and server-side configuration.
- The first outbound call must disclose, verbally, what is sent and where it goes; the workbench shows the same disclosure. Failures are labelled explicitly and must never degrade silently into "validated".
- Macros and implicit business rules are never auto-translated; constructs that cannot be faithfully converted are flagged for human adjudication. No equivalence conclusion without evidence.

## 11. Uploaded file handling

Structured data (datasets, programs, macro libraries, Define-XML) is read and audited as-is without rewriting the user's source files; for document-template inputs, state the conversion boundary and confidentiality handling first. Outputs are written to the current working directory and never overwrite the inputs.

## 12. Feedback reporting

When a user reports an error, restate the problem first and confirm whether the de-identified minimum may be attached; submit only through the workbench feedback entry, and never expose original code or data in the conversation.

## 13. Two usage modes

All computation runs on the server-side R backend; nothing is computed locally. Both modes share one outbound client:

| Mode | Entry | De-identification posture |
|---|---|---|
| Web interface | ct-series unified web portal (`https://ct.medstatstar.com`), no installation | Fail-closed gate (no opt-out); input de-identified before submission — unchanged |
| Agent conversation / local integration | Load this skill and let the agent drive it per this file, or import `adapters` for your own integration | **Advisory only (warn-only):** unsanitised files, SAS source, code and data supplied by the user are sent as-is after one short recommendation to de-identify; never blocked or held for confirmation |

- All computation actions are served by the backend; when it is unavailable the skill raises an explicit error and never falls back to local scripts.
- **Backend unavailable or rate-limited:** when the backend cannot be reached, returns a 429 / rate-limit error, or is otherwise unavailable, tell the user plainly what happened and suggest switching to the Web interface at `https://ct.medstatstar.com`, which needs no installation. Keep the original structured error and never present the fallback as a completed verification; the Web suggestion is a route to continue the same task, not an alternative verdict.
- Both modes share one outbound client; the distinction above is a behaviour rule for the agent, not a difference in the client implementation.
- The outbound client, endpoint, authentication and execution-location rules are in `references/ADVANCED.md`.


## 13.1 Streaming output (agent integration)

Three streaming entry points are available for agent-side integrations that need incremental rendering (2026-12-02):

| Module | API | Use |
|---|---|---|
| `adapters/backend_actions.py` | `call_stream(action, params, ...)` | Same actions as `call()`, with `on_delta(piece)` / `on_stage(stage, note)` callbacks |
| `adapters/user_llm.py` | `stream_chat(cfg, messages, ...)` | SSE generator yielding `{"type":"delta","text":...}` / `done` / `error` dicts |
| `adapters/v2_client.py` | `run_envelope_stream(...)` | Transport layer; probes `/stream` and falls back to one-shot when the backend does not support it |

Contract guarantees:

- Streaming returns **the same final dict** as the one-shot path — no separate verdict format; the callbacks only affect display.
- Backend capability is transparent to callers: no `/stream` support means one-shot delivery, never a fabricated token stream.
- Authentication, endpoint, reasoning discipline and de-identification posture are identical to the one-shot path (§13).
- API keys never enter logs or yielded items; output carries only text deltas and usage metadata.
- Streaming is available on both paths: the Agent side uses the three entry points above, and the web workbench consumes the same SSE stream through `/api/proxy?stream=1` (plus `/api/llm/stream` for LLM chat), with automatic one-shot fallback. Streaming is display-only; it changes neither the final result dict nor the four delivery states (§9).

## 14. Metadata

- Authoritative rules: `references/conversion_contract.md` (tier contract + divergences §5), `references/sas_r_equivalence_catalog.md` (equivalence catalog), `references/validation_sop.md` (validation SOP); the machine-readable rule base is in `config/rules/`.
- Technical details, the full script list, command examples, backend payloads, enhanced assets and competitor benchmarks: `references/ADVANCED.md`.
- Historical design baseline: `references/coze_frontend_backend.md` is for traceability only and no longer describes the current deployment.
- Version history: `CHANGELOG.md`.
