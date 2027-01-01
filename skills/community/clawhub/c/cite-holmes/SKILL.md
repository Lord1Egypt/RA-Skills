---
name: cite-holmes
version: 10.7.0
author: DoctorQ Lab
license: MIT
description: >-
  Deep research that interrogates its own sources (Verified Deep Research):
  literature discovery (topic in, verified reference list out), then calibrates scope first (3-5 sharp questions), then searches iteratively and
  machine-verifies every citation. Also a standalone citation checker: paste
  any reference list and it runs full citation verification (it will verify
  citations before you cite) against official registries —
  hallucinated references, fabricated DOIs, fake PMIDs, arXiv IDs, stitched
  fakes, retracted papers; a fact check for your bibliography. Five verdicts;
  unverified references never masquerade as real (AI hallucination detection).
  Medical mode (Cochrane/BMJ/ChiCTR/NMPA/CDC/NICE presets, PMID check) and
  bibliography export (BibTeX/GB·T 7714-2025/RIS/CSV + JSON workpaper) built
  in. Skip when: translation, polishing, rewriting, de-AI-flavoring — anything
  not about citation authenticity (mis-triggers are harmless; state your real
  intent). Trigger matching is semantic, not exact.
when_to_use: >-
  Use when the user says "deep research", "look into", "investigate",
  "compare A vs B", "fact check", "verify this claim", "is it true that...",
  "check these references", "are these citations real", wants a research
  report with sources, a literature review, a medical evidence lookup, or
  wants references verified before submission — even if they never say the
  word "research".
---

# cite-holmes (Cite Holmes): deep research with citation verification

One line: **a question goes in — a verified report comes out.**

Three differences from a plain "search and summarize":

1. **Calibrate before working** — sharp questions first; the costliest waste is researching the wrong question.
2. **Conclusions carry evidence grades** — 🟢 two independent sources agree / 🟡 single authority / 🔴 contested.
3. **Every citation is checked** — mechanical layer (reachability, authority, completeness, dedup) + semantic layer (does the source support the claim?); unverified references never masquerade as real.

---
## ⛔ Iron rules (zero exceptions)

1. **Never fabricate**: citations must come from pages actually fetched this
   session. Re-search rather than write URLs from memory.
2. **Never pretend**: unchecked references are marked `unverified`; fetch
   failures are `unreachable` (≠ nonexistent — flagged for human review).
3. **Don't hide conflicts**: when sources disagree, present the disagreement,
   mark 🔴, show each side's evidence.
4. **Budgeted search**: QUICK ≤6 searches, FULL ≤15. Out of budget → state the
   gaps honestly instead of forcing conclusions.
5. **Calibrate before searching** (FULL mode): scope / timeframe / audience /
   output format must be locked first.

---
## 30-second quickstart

```bash
# 1. references as JSON (title/url/source/year) — or a Zotero .bib / .ris
# 2. verify:
python scripts/verify_refs.py --refs refs.json --out report.md
# 3. read report.md — CiteScore + pre-submission conclusion at the top.
# Paper? add --export bibtex.  Medical? add --profile medical.
# Literature hunt? --discover "topic" --review-kit (verified at birth, kit out).
# Already verified once? add --grill report.json for the review checklist.
```

---
## Step 0: mode selection

| Mode | Fits | Calibration | Budget | Output |
|---|---|---|---|---|
| **QUICK** | Single fact-check: "is this claim true", "when was X released" | skipped | ≤6 | short report |
| **FULL** | Open research: "state of X", "A vs B", "do a survey" | mandatory | ≤15 | full report |

One verifiable fact → QUICK. Synthesis or trade-offs → FULL. Unsure → FULL.
Pre-submission final check skips this: `--preset submission` (one flag =
strict + GB·T/BibTeX/CSV exports).

## Five-phase workflow

### 1. CALIBRATE (FULL only)

Ask 3–5 high-leverage questions at once: scope, timeframe, audience/depth,
output format, decision context. Never re-ask what the user provided; if they
decline, proceed with stated defaults. Three rules: order questions by dependency; **each carries a recommended answer phrased so "yes" accepts it**;
facts you can look up yourself never become questions — decisions stay with
the user.

### 2. PLAN

Show a short plan: 3–7 sub-questions, source priority (primary/official >
major media > community/blog as leads only), budget.

### 3. SEARCH (iterative)

Read `references/search-strategies.md` first. Each round targets one
sub-question; evolve queries with discovered terms; search both English and
Chinese when the topic spans both; fetch full text of the 2–5 most valuable
sources (never conclude from snippets); verify key numbers on the original
page before quoting.

### 4. VERIFY (the heart of this skill)

Register every reference in `research_refs.json` (schema in
`references/report-template.md`), then run:

```bash
python scripts/verify_refs.py --refs research_refs.json --out verify_report.md
# Zotero/EndNote .bib feeds in directly:
python scripts/verify_refs.py --refs bibliography.bib --out report.md
# Big batch? Self-check first (zero outbound by default):
python scripts/verify_refs.py --doctor --net
```

Five verdicts: `verified` / `partial` / `unreachable` (needs_human_check) /
`invalid` / `unverified`. Every identifier (`url`/`doi`/`pmid`/`arxiv`) is
cross-checked against its official registry, so fabricated IDs are judged
`invalid` — never silently `unreachable`. Every report opens with a **BLUF
dual-reader header** + **CiteScore** (0-100 + A-D grade) + a one-line
**pre-submission conclusion**.

#### Mechanical layer (the script) — grouped by task

**① Verdict accuracy**

| Capability | Boundary |
|---|---|
| Registry consistency (title/year/journal/author) | 14 machine-readable error codes (severity P0/P1/P2); thresholds 0.50/0.82 |
| Clone-pair detection | same title under different DOIs / one DOI with different titles — paired leads, never verdicts |
| Cross-lingual title bridging | six writing-system families (Latin/Cyrillic/Greek/Han/Kana/Hangul); hit→`verified`, miss→`partial`; language difference is never fabrication evidence; families outside the six (Arabic/Hebrew/Thai…) do NOT trigger the guard yet — attach an English/romanized title |
| Bibliography profiling | list-level batch-fabrication fingerprints — review leads, never verdicts |
| Preprint upgrade hints | arXiv-only refs since published get the formal DOI annotated; medRxiv/bioRxiv (10.1101) and SSRN (10.2139) preprints are checked through Crossref relation `is-preprint-of` (Europe PMC fallback for medRxiv/bioRxiv — commentCorrection Published/Preprint-of entries give the formal DOI/PMID); a published version cited in the same batch is paired by normalized DOI/PMID with the preprint's published target, with Crossref `has-preprint` recorded as corroborating evidence when available — upgrade/pairing notes only, verdicts untouched (`checks.preprint_cross`) |

**② Retractions, medicine & identifier-less**

| Capability | Boundary |
|---|---|
| Retraction checks | Crossref online, or offline via `--retraction-cache`; OpenAlex `is_retracted` second-path cross-check (any path reporting = strict, dual-path consensus noted); notice granularity: retraction / partial retraction / withdrawal → human hand-off, Expression of Concern → caps `verified` at `partial`, correction → note only; a failed check is flagged, never reported as clean |
| Identifier-less references (Vancouver) | PubMed title reverse-lookup → `verified` with PMID anchor back-filled; works from 2 content words; a transport failure is marked `network_error` and never counted as a miss; ISBN-only book citations are validated by ISBN-10/13 check digit (checks.isbn) and never misjudged invalid — offline caps at partial; online compares OpenLibrary bibliographic metadata and caps every book-channel outcome (match/mismatch/cross-script) at partial for human review; common DataCite DOI prefixes (Zenodo/Dryad/Figshare/Mendeley Data/Harvard Dataverse/OSF) get an api.datacite.org check (checks.datacite: title/year/publisher/resource type/state/version; title mismatch flags human review, verdict unchanged; cross-script titles are not machine-compared) |
| GB/T 7714 Chinese medical references | `[1]`-style bracket numbering and title-first entries parse; inline `PMID:`/`DOI:` anchors are extracted and verified; when no ID exists, journal+year+volume(issue):page uniquely located in PubMed upgrades to `verified` (Single-Citation-Matcher semantics, language-independent — a Chinese claimed title against an English registered title never counts as fabrication) |
| Chinese scholarly registries | wanfangdata / CNKI / yiigle classified at journal tier |
| Non-MEDLINE journals (identifier-less) | OpenAlex anchor search → DOI resolution: the aggregator is only an index, the verdict evidence comes entirely from the DOI registry (retraction checks still run on the anchored DOI) |
| Retraction checks at scale | `tools/build_retraction_cache.py` builds a local Retraction Watch index from the official daily-updated dump — `--retraction-cache` then verifies offline with notice granularity |
| EB/OL references (guidelines, labels) | URLs in [EB/OL]-style entries are extracted (when no stronger identifier exists) and routed through reachability + source-tier checks; when such a reference lands partial, the page <title> is cross-checked against the claim and a match is recorded as existence evidence in the workpaper |

**③ Literature workflow**

| Capability | Boundary |
|---|---|
| Literature discovery | `--discover "topic"` searches PubMed + OpenAlex and verifies every hit at birth - a verified reference list out, GB/T 7714 / BibTeX export ready; `--discover-since 2020` filters by year; `--discover-sort cited|newest` orders by citations or date; `--demo` runs the bundled 8-reference sample (3 planted fakes) for a zero-setup tour |
| Review kit (literature review) | `--review-kit` turns any verified batch into a review-ready file: comparison table (verified first, citations-per-paper shown) + annotated bibliography + paste-ready GB/T 7714 list — with `--discover` it is a one-command literature workflow; verdicts stay verdicts (partial is never "verified") |
| Scholarly usage & open access | Semantic Scholar citing contexts show usage distribution (methodology/background/result) + one sample quote; a heuristic divergence signal flags batches where sampled contexts contain contrastive/critical phrasing (advisory banner, never a verdict); `--mailto` also queries Unpaywall for open-access status (X/N free-to-read summary, per-entry license) — enhancement signals only, never a verdict; absent data renders nothing |
| Deep-research controls | `--plan plan.json --plan-out plan.md` validates & renders an editable research-plan artifact (collaborative planning); `--preset deep` raises the discovery ceiling (25) and timeout floor (20s); `--source-policy journal_only,deny-domain=x.com` curates discovery hits and annotates policy hits at verify (annotation only, never a verdict); `--trace trace.md` appends a per-round audit log; `--research-profile p.json` injects persistent preference defaults (explicit flags win); `--require-version` strict tier: multi-revision arXiv citations without a pinned version degrade to partial for human confirmation (default off) |
| Reference-list completeness | `--check-document` audits orphans (listed but never cited — a writing-integrity advisory, never a verdict) and coverage; one-file mode: pass the document alone and the reference section is auto-extracted (document may be .md/.txt/.html/.docx — Word/HTML read directly, PDF unsupported); `--refs` accepts JSON, BibTeX or RIS (`.ris`) reference lists; --field-audit audits per-source-type required/recommended fields (journal/preprint/book/dataset/guideline/web → field_audit JSON + advisory notes; single-batch scope, not forwarded in --corpus); --locator-audit compares claimed volume/issue/pages against registered metadata (abbreviated page-ends normalized; divergences are advisory notes only, verdicts untouched; single-batch scope, not forwarded in --corpus); --format-audit scores each entry for GB/T 7714-2025 structural compliance (type marker — explicit field or parsed from markdown/bib — + author/title/venue/year/vol-issue-pages/DOI completeness → 0-100 score, compliant/partial/non_compliant → `<out>.FORMAT.md` report + format_summary JSON + partial/non-compliant notes; advisory only; single-batch scope, not forwarded in --corpus; markdown parsing preserves type markers and author segments, while an invalid entry score only audits the fields present in the input); `--dedupe-list` clusters duplicate/near-duplicate references — same normalized DOI/PMID/arXiv, exact normalized title (length >=8; Han-dominant >=4), or fuzzy title similarity >=0.92 (length >=25; Han-dominant >=12) — title matches require an author/year guard (same year or matching author; conflicting years require a matching author; correction/erratum/retraction/editorial-style titles are excluded from automatic title merging); a canonical entry is recommended by verdict > identifier > field completeness > index → `<out>.DEDUPE.md` + `dedupe_suggestions` JSON (advisory only: never edits inputs or verdicts, only adds the report sidecar and JSON key; >3000 entries skip fuzzy matching with explicit disclosure; single-batch scope, not forwarded in --corpus); `--baseline prev.json` diffs the current run against a previous JSON report (added / removed / verdict-changed / newly-retracted / note-changed → `<out>.BASELINE.md` + baseline_diff JSON with before/after verdict distributions; entries without an identity key are skipped and counted, and volatile cache-hit note fragments are ignored when diffing notes; offline-capable; single-batch scope, not forwarded in --corpus); `--stream in.jsonl` verifies one reference JSON per line (per-entry semantic cap and completeness applied as in normal batches) and emits per-line result JSONL plus a trailing stream_summary (stdout by default for piping; `--stream-out`/`--json-out` write to a file; `--strict` returns 1 on invalid/unreachable/retracted) with an `<out>.cursor` resume file bound to input sha256 plus version/profile/offline/timeout (resume appends with cumulative verdict stats; input or option change resets; malformed lines isolate as unverified, non-object lines as invalid; batch-level notes do not apply); `--bundle` packs the run's artifacts (report, JSON, sidecars, graph/trace outputs and exports) into `<out stem>.bundle.zip` (or `--bundle-out PATH`) with a manifest (per-file sha256/size, engine version, profile, offline flag, input fingerprints); `--bundle-key FILE` adds an HMAC-SHA256 signature; `--verify-bundle ZIP` verifies a bundle offline (manifest provenance, per-file sha256/size, missing/extra/duplicate entries, signature — a signed bundle requires `--bundle-key`, unsigned ones verify without authentication; PASS rc=0, FAIL rc=2); `--bundle` does not apply in `--stream`/`--corpus`/early-exit modes; `--archive-db PATH` appends the run's per-reference results to a local SQLite evidence archive (runs/results history keyed by normalized DOI/pure-digit PMID/arXiv-without-version/title+bounded hash; entries without an identity key are skipped and counted; offline; single transaction; mutually exclusive with --archive-stats; must not collide with any input or output path; foreign/corrupt/wrong-schema DBs are refused with zero side effects); `--archive-stats PATH` reads an archive read-only and reports runs, unique works, latest verdict distribution, verdict flips (counted per reference key), retracted signals and top error codes -> `--out PATH` report (default `archive_stats.md`) + optional `--json-out` (`{version,archive_stats}`) + console summary (advisory); `--text-triage FILE` scans a document (md/txt/html/docx) against a curated tortured-phrase sample lexicon (`references/data/tortured_phrases.json`; extendable via `--triage-lexicon FILE`) → report at `--out PATH` (default `<input stem>_triage.md`), optional `--json-out PATH` (`{version,text_triage}`), and a console summary (advisory only, human review required; `--strict` returns 1 on hits); `--describe` emits a machine-readable capability manifest as JSON (schema/version/verdicts/exit codes/input formats/and every CLI flag derived live from the argparse table; stdout or `--out PATH`; `--describe-md` renders the markdown table version; advisory metadata only, never a verdict); `--bibliography-audit` computes a pure-offline advisory risk profile per reference from result + raw ref metadata (0-100 score, high>=50 / medium>=20, capped at 100; flags: missing title/authors/year/venue/identifier, placeholder title/author, short title, malformed year/DOI/PMID/arXiv/URL, future year (> current year+1), implausible year (<1800), malformed year, retracted signal (F105 truthy parity), verdict-based risk; refs align positionally with results like the verification input order, raw ref metadata takes precedence and the empty-title sentinel is normalized to missing title; retracted/invalid-verdict flags alone reach high; top_risky shows at most 20 of N) -> `<out>.BIB_AUDIT.md` + `bibliography_audit` JSON + console summary (single-batch scope, not forwarded in --corpus; advisory only, never edits inputs or verdicts, not a truth verdict); `--check-tex PATH` audits a LaTeX project statically and offline: extracts `\\cite*` family citation keys (comma lists; optional `[...]` args; `%` comments respected), `\\bibitem` definitions and `\\bibliography`/`\\addbibresource` declared .bib files (plus optional `--tex-bib PATH` comma-separated extra .bib) and cross-checks cited vs defined keys -> missing entries (cited but undefined), uncited entries (defined but not cited), duplicate keys, missing bib files -> report at `--out` (default `<tex stem>_TEX.md`) + optional `--json-out` (`{version,latex_audit}`) + console summary (`--strict` returns 1 on missing entries, missing bib files or duplicate keys; outputs colliding with tex, explicit or declared bib files (hardlink-aware) are rejected and `-` is rejected; `\\nocite{*}` treats all defined entries as cited and multi-group `\\cites` accept per-group `[...]` args; advisory only, never edits tex/bib); `--audit-mode` renders an editor-facing audit report (P0 fabrication suspects / P1 high-risk leads / P2 review items + action checklist); `--refs-dir` batch-loads a local library folder into one batch; `--next-round report.json` regenerates a retry skeleton from unresolved entries (invalid never recycled); `--check-paper doc.md` runs the whole pre-submission audit package in one command (verify + audit tiers + GB/T/BibTeX export + INDEX with a mechanical READY/NOT-READY verdict and explicit human-review boundary) |

**④ Delivery & weak networks**

| Capability | Boundary |
|---|---|
| Wayback archive links | attached to dead links automatically |
| Completeness scoring | how many export fields the registry CSL can back-fill |
| Speed | 20-ref mixed list ≈18s at `--workers 4` (default), ≈7s cache-warm, ≈47s serial — measured table: `references/verification-details.md` |
| Weak network | `--proxy` / `--cn` / `--preflight`; auto degraded-network mode after 3+ registry transport failures; on `--cn` the Semantic Scholar context layer is skipped (frequently unreachable there; pass an explicit `--s2-key` to opt back in) |

#### Semantic layer (the model)

Decompose each cited claim into atomic
claim-triplets (subject–relation–object) and verify each against the source;
register the verdict structurally (`"semantic": {"claim", "support", "quote",
"note"}`) — it becomes auditable workpaper; `not_in_source`/`contradicted` cap
the mechanical verdict at `partial` — a source that exists is not a source
that agrees.

#### Task → flag

| Task | Flags |
|---|---|
| Medical topics | `--easy` · `--profile medical` |
| Literature review build-out | `--discover "topic" --review-kit` (table + annotated bibliography + GB/T) |
| Share / archive | `--format html` (self-contained single file: light/dark design tokens + theme toggle + print CSS) |
| Export | `--export bibtex,gbt7714,ris,csv,auditjson` |
| CI | `--strict` · `--offline` |
| Polite pacing | `--mailto you@lab.edu` |
| API keys | `--openalex-key` / `--s2-key` / `--ncbi-key` |
| Weak network | `--proxy` · `--cn` · `--preflight` · `--timeout` |
| Cache | `--no-cache` / `--refresh-cache` / `--cache-ttl` · big-batch observability `--progress` (stderr ETA + throughput lines) + `tools/bench_throughput.py` offline throughput benchmark |
| Self-check | `--doctor` (add `--net`) · corpus mode `--corpus DIR` (per-file audits + aggregate report + fingerprint-incremental rerun) |
| Pre-submission check | `--preset submission` · `--compliance` (10-item audit checklist → READY / CONDITIONAL / NOT READY verdict) |
| Repair suggestions | `--repair` (field-level fixes for partial/invalid from registry metadata; sidecar files, originals untouched) · `--recover` (recovery candidates for invalid/unverified: Crossref+OpenAlex title search → candidate DOI + similarity, .recover.md sidecar; advisory only; single-batch scope) |
| Inline reviewer annotations | `--check-document ... --inline-view` (per-line citation annotations grouped by source line - annotate-only autonomy) |
| Evidence graph | `--graph` / `--graph-out` (claims --cites→ sources --evidence→ checks; deterministic mermaid + JSON; unbound claims = off-list citation candidates) |
| Explain one verdict | `--explain N` |
| Pre-submission grill | `--grill report.json` / `--reviewer` (same checklist embedded into the report) |
| External judging | `--judge-url` (schema v2: quote-anchored verdicts, engine re-verifies the quote in evidence) / `--nli-url` / `--fast-judge-url` (notes only) |
| MCP server | `mcp/server.py` — `verify_references` / `discover_references` / `check_document` / `build_review_kit` / `explain_verdict` / `repair_references` / `evidence_graph` |

### 5. SYNTHESIZE

Follow `references/report-template.md`: executive summary first; every key
conclusion carries a confidence grade + citation ids; the reference table
carries verdicts; `unverified/unreachable` live only in the "human review"
section; finish with a **finding ledger** — revisit the plan's question
list and mark each as answered / partially answered / unresolved (with the
budget ledger: rounds used, remaining), then gaps, disagreements, follow-up
questions.

---

## Files

| File | When |
|---|---|
| `scripts/verify_refs.py` · `tools/` | engine (pure stdlib); `run_eval.py` held-out eval runner & gate · `build_holdout.py` holdout build pipeline · `selfcheck.py` offline install check (incl. shipped test subset) · `netcheck.py` live-net stability check · `run_tests.sh` suite entry (time budget + `--shipped`/`--held-out`) |
| `references/GLOSSARY.md` | canonical terms (five verdicts / signals / error codes) with Avoid lists |
| `references/out-of-scope.md` | explicit non-goals + honest limits, each with a reason |
| `references/security.md` | full security & behavior declaration |
| `docs/adr/` · `docs/benchmark.md` · `docs/onboarding.md` | decisions; eval methodology; 5-minute onboarding path |
| `mcp/server.py` | optional MCP server (same engine) |
| `references/verification-details.md` | full option semantics, thresholds |
| `references/anti-patterns.md` | misuse catalog, each with an alternative |
| `references/faq.md` | common questions |
| `references/medical-mode.md` | read before medical/clinical work |
| `examples/demo_refs.json` | 8 refs, 3 planted fabrications |
| `examples/review-kit-sample.md` | real-data review-kit output (discover → verify → kit) |

## ⚠️ Common mistakes

See `references/anti-patterns.md` (16 entries, each with the right way
instead). The two that matter most: never treat `verified` as "the content is
correct" — that is the semantic layer's job; never treat `unreachable` as
"fake" — retry via `--cn`/`--proxy` first.

## Security, honest limits, FAQ

- Security & behavior declaration: single-run; HTTPS-only to official academic
  registries (doi.org / api.crossref.org / eutils.ncbi.nlm.nih.gov /
  export.arxiv.org / api.openalex.org / api.semanticscholar.org / archive.org /
  pubmed.ncbi.nlm.nih.gov) **and the source URLs you submit**; zero telemetry.
  Full text: `references/security.md`
- Honest limits & explicit non-goals: `references/out-of-scope.md`
- Common questions: `references/faq.md`
- No web tools? Say honestly that only "user-supplied material + mechanical
  verification" is possible — never pretend to search.
