# Advantages vs market skills

We do not claim higher raw percentages than vendor self-reports or single-stage paper numbers. Our advantage is **end-to-end verifiable fidelity**.

| Market route | Public figure (grade) | Market boundary | Our approach and advantage |
|---|---|---|---|
| Watermark triggers and host protocols (context-guard / hawk-context) | 180k -> 32k example (B, self-report) | Always-on hooks, modifies host call chain | `scan` gives a read-only diagnosis and timing advice, no daemon |
| Dry-run preview then confirm (conversation-slimmer / smart-compact) | Dry-run estimate (B, self-report) | Often byte-based estimates | `preview` + `slim` two-stage confirmation with source MD5 check and real tokenization |
| Handoff cards and snapshots (pre-compact-resume-card / compaction-survival) | Qualitative (A, source) | Needs hooks or WAL service | Three-field handoff card plus source MD5 snapshot manifest, offline zero deployment |
| Stable-prefix caching (prompt-cache-optimizer) | Qualitative (A, source) | Structural rules without byte-level gate | Stable prefix / dynamic split plus gate 6 byte-level check |
| Verbatim fidelity and dual-tested gates | No complete equivalent seen | Summaries or regex deletion | Real tokenization + 100.0% verbatim whitelist + line pointers + 7 dual-tested gates (unique) |

## Measured on our own real samples (single source of truth)

10 real samples across 5 conversational forms; 5 valid samples averaged **40.47%** fewer input tokens with **100.0%** key-information retention, **0** structural errors and **0** whitelist misses.

| Sample | Form | Role | Baseline tokens | Slim tokens | Saved | Key retention |
|---|---|---|---:|---:|---:|---:|
| A1_rep | Decision thread | Representative | 44,637 | 33,982 | 23.87% | 100.0% |
| B1_rep | QA rework feedback | Representative | 29,468 | 22,599 | 23.31% | 100.0% |
| C1_rep | Tool-output context | Representative | 2,946 | 1,110 | 62.32% | 100.0% |
| C1_stress | Tool-output context | Stress | 59,152 | 13,448 | 77.27% | 100.0% |
| D1_stress | Bilingual context | Stress | 23,269 | 19,639 | 15.60% | 100.0% |
