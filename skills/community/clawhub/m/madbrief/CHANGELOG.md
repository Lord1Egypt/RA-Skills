# Changelog

## [1.7.0] - 2026-12-17

### Added
- Scope & Decision Boundaries section ("Use for" vs "Do not use for") and concrete example scenarios in `SKILL.md`.
- Bilingual `README.md` covering `clawhub install madbrief`, keyless `/feed/agent` quick trial, optional `MADBRIEF_API_KEY` + Remote MCP setup, privacy boundaries, and MIT-0 vs hosted service scope.
- Aligned all 14 tools (`6 Free + 8 Pro/Team`, including `predict_account_renewals` and `get_org_profile`) and unified upgrade URL `https://madbrief.com/membership`.

### Limitations
- Keyless quick trial (`GET /feed/agent`) covers recent high-signal marketing news only; cases, semantic search, tenders, renewals, org dossiers, trends, strategy, and calendar gates require an `mk_` key (and MAD Pro / Team for the 8 advanced tools).
