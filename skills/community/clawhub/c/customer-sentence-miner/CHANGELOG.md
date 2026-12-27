# Changelog

## 0.1.0 (2026-12-27)

- Initial release. Mines sales calls, support tickets, lost-deal notes, competitor reviews, surveys and Reddit, X or forum threads for verbatim customer sentences, then runs Quote, Angle, Proof, Offer to produce a sourced quote bank, scored angles, and the top proof-backed offer angles with quotes and source links.
- Scoring: unique-buyer frequency (40%), provability (30%), competitor distinctiveness (30%), with saved calibration corrections in `corrections.json`.
- Hard rules: exact quotes only, never invented; no proof, no claim.
- `scripts/quote_miner.py`: standard library CLI with `ingest`, `verify`, `score`, `export` and `weekend`.
- Boundaries: sales-copy writes the conversion copy, post-hooks writes post openings, straight-prose edits AI-sounding drafts.
- Source credit: Riya (@riyagrowth), https://x.com/riyagrowth/status/2136756403494650073. Restated in our own words.
- Tests: 32 script tests pass; `check_skill.py` 0 fail, 0 warn; 14 trigger cases reviewed by hand, not executed in a live session.
