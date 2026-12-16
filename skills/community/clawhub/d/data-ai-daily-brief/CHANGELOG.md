# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.1.0] - 2026-12-15

### Changed
- **Item count 10–14 → 8–12 (Monday ≤12), with the reason stated in the skill.** The cap is derived from the WeChat Work 4096-byte message limit, not from an editorial preference: each item costs roughly 250–300 bytes for headline plus summary, so beyond ~14 items the channel truncates summaries. The skill now says so, which lets a reader retarget the number for a different channel instead of treating it as arbitrary.
- **Pre-flight runs programmatically, not via shell `grep`.** Step 4.5 previously instructed `grep -c`, which fails on Windows hosts without coreutils and misreports Chinese filenames. Counts are now specified as Python `re` over the file.
- **Pre-flight gained three real assertions:** per-section field-name check (a global existence check misses one section borrowing another's field names), source-URL reuse limits (≤3 items per section on a release-notes/roundup page, zero reuse across sections), and an actual WeChat byte-budget run instead of an estimate.
- **`scripts/send_wecom.py` no longer loses item summaries silently.** Added a budget-negotiation pass: compress the verdict first, then truncate item summaries at complete clause boundaries through descending targets (200/150/100/80 bytes), then drop the footer line if the overage is ≤60 bytes, and only then drop summaries from the tail — printing a `[budget]` warning for each. Previously the script skipped any summary that did not fit, which on a 16-item day silently dropped most of the section content.
- **`send_wecom.py` display fixes.** Section headers were emitted as raw `## A. ...` (unreliable in WeChat markdown) and item headlines were emitted unbolded; both now render as bold. The verdict was also truncated to its first sentence on every push — it is now kept whole and left to the budget pass.
- **`send_wecom.py` accepts the current MD shape.** The takeaways block was only recognised as `## 今日...`, so a `**今日最重要的3点：**` heading caused the entire opening — takeaways and verdict both — to be dropped from the WeChat message. Both forms (and the English `**Top 3...**`/`**Verdict**` equivalents) are now recognised.
- **WeChat-summary rule tightened.** Summaries must report the event rather than the artifact: opening with "the release notes state…" or "the official blog describes…" is now explicitly disallowed, since the source line above already carries provenance.

### Added
- **Hard Rule #11 (carried from 5.0.11): regeneration re-runs the full pre-flight.** Assertion output from a discarded draft does not carry over.
- **Failure handling: push timeout is ambiguous, not a failure.** A timeout may mean delivery succeeded; reconcile the named channel before replaying, and treat 403 as a permission failure that should not be retried.
- **Empty sections documented as correct output for C and D.** These boards run on a monthly cadence and are often empty in a 24h window. The skill now states that leaving them empty is right and that admission criteria are never relaxed to fill them.

### Fixed
- **Mother copy drifted behind the published version.** The local master sat at 5.0.8 while 5.0.11 was live, missing Hard Rule #11 and both failure-handling corrections. Resynced before this release.

## [5.0.0] - 2026-06-23

### Changed
- **English-first SKILL.md.** The full body is rewritten in English. The framework — workflow, confidence tiers, section definitions, format contract, hard rules, failure handling — is now industry-agnostic, with all Data+AI specifics isolated into a clearly-marked `[Default Profile: Data+AI]` block that users replace when targeting another domain.
- **Display name → "Industry Daily Brief".** Repositions the skill as a general engine that ships with a Data+AI example, rather than a Data+AI-only tool. Slug remains `data-ai-daily-brief` to preserve version history.
- **Value-first description.** Rewritten to lead with the outcome (any industry → daily brief, 9 channels, machine-checked formatting) instead of a feature/keyword list.
- **WeChat-summary cap relaxed 30–80 → ≤120 chars.** The 80-char ceiling could not accommodate high-density days (e.g. major vendor summits); 120 covers >90% of cases and the WeChat push script adaptively trims overflow.

### Added (backfilled rules accumulated since 4.3.5)
- **Source links must be Markdown `[text](url)`** — Hard Rule #10 + Step 4.5 assertion. Bare `（https://...）` text passes the old "source line exists" check but renders as non-clickable plain text in HTML.
- **Step 4.5 expanded** with four machine-checkable assertions: source-link format, `---` item separator presence, WeChat-summary ≤120 chars, and Top-3 char-count (15–30). Plus numbering-reset (each section restarts at 1) and field-order assertions.
- **Stale-news guard** — a "big news" item from search results must have its *original* publish date independently confirmed; search ranking is not recency.
- **Stability-first** promoted to Hard Rule #1 — zero format drift / zero missed push / zero manual repair; no new features or structural changes unless explicitly requested.
- **Non-ASCII filename detection** — Failure Handling note to use `find` not `ls`, because shells like Git Bash mishandle quoting of Chinese/non-ASCII paths and report false "file missing".

### Preserved
- All 4.3.x rules, search strategy, vendor/source lists, section definitions, item-count limits, confidence tiers, and failure handling are preserved — reorganized and translated, not removed. 5.0.0 is a structural + language rework with additive rule backfill.

## [4.3.5] - 2026-06-01

### Changed
- **Republish only** to fix display-name regression introduced in 4.3.4 (the `+` in "Data+AI" was lost when ClawHub auto-derived the display name from a temporary working directory). Display name explicitly pinned to "Data+AI Daily Brief Skill" via `--name` flag. Content identical to 4.3.4.

## [4.3.4] - 2026-06-01

### Added
- **Step 4.5 — three new field-level assertions** to close drift loopholes that the original mechanical checks (item count / summary count / section count) could not catch:
  - **Field name compliance** — per-section verification of the four-element template (e.g. A: `**来源：**` + `**摘要：**` + `**为什么对数据平台重要：**` + `> 企微摘要：`); explicitly forbids self-invented fields like `**影响维度：**` or `**So What：**` substituting required fields.
  - **Field order** — `**来源：**` must be the first line after the heading; `> 企微摘要：` must be the last line of each item.
  - **3-points format** — must use `**今日最重要的3点：**` followed by an ordered list `1./2./3.`; rejects any heading-style or unordered-list variants.
- **Windows UTF-8 publish guidance** — explicit warning in Step 6 that on Windows GBK locale, `print("✅")` in `publish.py` triggers `UnicodeEncodeError`, killing the wecom channel while GitHub Pages had already succeeded; correct invocation: `PYTHONIOENCODING=utf-8 python -X utf8 publish.py ...`. Permanent fix recommendation: add `sys.stdout.reconfigure(encoding='utf-8')` to `publish.py` top.

### Fixed
- **First-run drift after v4.3 refactor** — on 2026-06-01 the LLM internalized the v4.3 Section 1.2 "six-dimension mapping" concept as an output field (`**影响维度：**`), bypassing the formal A.3 four-element template across all sections. v4.3.3's Step 4.5 only validated mechanical features and false-passed this drift. v4.3.4 closes the gap with field-name and field-order assertions.
- **Cross-channel publish race on Windows** — when `publish.py` crashes mid-flight due to encoding issues, earlier channels (e.g. GitHub Pages) succeed but later channels (e.g. wecom) fail silently with no rollback. Now documented as a known issue with both temporary (env vars) and permanent (`sys.stdout.reconfigure`) fixes.

### Preserved
- All v4.3.3 rules, search queries, vendor lists, section definitions, item-count limits, format contracts (Appendix A), and failure handling (Appendix B) are preserved verbatim. v4.3.4 is purely additive on Step 4.5 assertions and Step 6 platform-specific guidance.

## [4.3.3] - 2026-05-29

### Added
- **Step 4.5: Mandatory Format Pre-flight** — generate-then-assert workflow that forces the LLM to output three statistics (N1=item count, N2=WeChat summary count, N3=section count) plus all assertions (N1>0, N1==N2, N3==5, English section titles, no bold/numbers in 3-points, verdict ≤120 chars). Any ❌ → return to Step 3 for regeneration; patching in review stage is forbidden.
- **Appendix A: MD Format Contract** — single-source format specification (A.1 title & opening / A.2 section titles / A.3 item structure / A.4 WeChat summary uniqueness / A.5 self-check formula) referenced by Step 3, Step 4.5, and Step 5. Eliminates rule duplication across multiple chapters.
- **Appendix B: Failure Handling** — complete failure path coverage (B.1 generation crash → regenerate / B.2 candidate insufficient → expand search or downgrade / B.3 automation vs manual gating differences).
- **Section 0: Rule Maintenance Protocol** — "locate → optimize → record" anti-patch-piling discipline. Mandatory before any future PROMPT change: locate existing rules first, prefer optimizing original clauses over adding new ones, and synchronize changelog + MEMORY records.
- **N1>0 assertion** — explicit guard against the "N1=0 ∧ N2=0 → N1==N2 ✅ false-pass" loophole; forensic-tested on the 2026-05-29 crash MD that triggered the refactor.

### Changed
- **3-layer architecture** — flat structure → 1. Editorial Principles (norms) / 2. Section Definitions (content) / 3. Workflow (process) + 2 appendices. Rules no longer scatter across multiple chapters.
- **Unified 6-dimension mapping** — three inconsistent versions (5/6/7 dimensions across v4.2 lines 53/196/339) consolidated into one definition: cost / performance / architecture / governance / engineering efficiency / procurement & market landscape.
- **Step 5 Review reduced from format+business mixed checks to 7 business-only items** — format completeness fully delegated to Step 4.5 machine pre-check; Step 5 focuses on timeliness / dedup / section admission / source quality / content quality / search coverage / restraint.
- **Section 9 hard constraints absorbed into Appendix A** — original 9 hard constraints split by dimension and merged into Appendix A.1-A.5; cross-chapter duplication with Step 5 fully eliminated.

### Fixed
- **Failed CN policy site searches replaced with keyword search** — `site:caict.ac.cn OR site:ccidreport.com OR site:cesi.cn` (which v4.2 itself annotated as "indexing is poor, cannot be used as the only means") replaced with direct keyword search.
- **Cross-month date arithmetic flaw** — the `today - 3 days` formula for "last Friday" calculation (which fails on month boundaries) replaced with mandatory calendar/`date` command lookup.
- **3-points reverse-example self-contradiction** — the v4.2 negative example accidentally used the bold formatting it was trying to forbid; reworded.
- **Generation-stage drift loophole** — review-stage repair was previously implicitly trusted to fix generation crashes (e.g. 2026-05-29 fully missing item numbers + WeChat summaries); now explicitly forbidden in Appendix B.1 and Hard Rule #5/#8.

### Preserved (zero-deletion guarantee)
- All v4.2 712-line rules, search queries, vendor lists, open-source project lists, analyst lists, source requirements, section definitions/admission criteria/templates/item-count limits, boundary case table, positive/negative example tables, historical lessons (2026-03-23 timeliness lesson, 2026-05-29 format crash lesson) are preserved verbatim — only relocated and deduplicated. Daily brief item selection, section assignment, count distribution, and text templates remain consistent with v4.2.

### Forensic Validation
v4.3 Step 4.5 was tested against the 2026-05-29 crash MD (which v4.2 review failed to catch) and identified all 7 violations with 100% coverage: zero numbered items, all WeChat summaries missing, 3-points containing bold formatting + USD amounts + GA/round labels, verdict 143 chars (>120), and `## 🔥 ...` forbidden title variant.

---

## [4.2.0] - 2026-04-02

### Added
- Phase 1 Chinese search: keyword search for CAICT (信通院)、CCID (赛迪)、National Data Administration (国家数据局) policy sources
- Phase 1 funding search: Crunchbase News、TechCrunch、CB Insights macro capital sources
- Phase 2 Chinese search: iResearch (艾瑞)、EqualOcean (亿欧) reports; partnership/integration search for ecosystem news
- Information sources list: + Crunchbase News、CB Insights、PitchBook News、TechCrunch Venture
- Analyst institutions: + Futurum Group、Constellation Research、Wikibon/SiliconANGLE Research
- New category "Policy & Standards Institutions" (国家数据局、工信部)
- C-Board admission: policy & standards content type
- Importance ranking rules for search expansion
- WeChat/HTML differentiated item counts (WeChat: A≤3/B≤6/C≤5/D≤4/E≤3, HTML: +2-3 each)

### Changed
- Domestic institution search: site search (caict.ac.cn etc.) downgraded to auxiliary, keyword search added as primary
- Phase 2 search scope: + partner ecosystem search

### Fixed
- Search strategy coverage gap causing 18-report analysis: D-board 44%、C-board 39%、B-board 33% empty; missed Q1 2026 global VC $297B report and Wiliot-Databricks partnership

---

## [3.0.0] - 2026-03-20

### Added
- Major restructuring: merge C+D into C (Views & Research)
- New D-board: Capital & Corporate
- Confidence levels for all news items
- Self-check for duplicates
- Review step with 3-point trend judgment (15-30 chars) with "so what"
- Verdict constraint (≤120 chars)
- Funding search strategy
- Item count control: 10-14 items (14-20 on Mondays)

### Changed
- Impact analysis format
- Output template structure

---

## [2.0.0] - 2026-03-15

### Added
- Multi-channel delivery support (Slack, Teams, email, WeChat, DingTalk, Feishu, Discord, Telegram)
- Configurable templates per channel
- Auto-formatting for HTML output

---

## [1.0.0] - 2026-03-10

### Added
- Initial release
- Core daily brief generation workflow
- Web search, filtering, writing pipeline
