# Changelog

## [1.1.0] - 2026-12-31

### Added
- Upgraded from 14 to **18 MCP/REST tools** (`7 Free + 11 MAD Pro / MAD Max`):
  - Free: `check_platform_policy` (official Douyin/Xiaohongshu/WeChat Ads/Kuaishou platform policies and compliance rules).
  - MAD Pro / MAD Max: `benchmark_pricing` (P25/median/P75 marketing procurement pricing bands), `sync_routine_checkpoint` (`workspace:write`, server-persisted delta patrol cursor), and `update_tender_track` (`workspace:write`, team pitch tracking with structured `dropReason` and append-only audit history).
- Added `depth=compact|full` and `since_cursor` delta sync parameters on `search_articles` and `list_tenders`.
- Added optional `constraints` (`budget_yuan`, `has_offline_media`, `has_ip_or_celebrity`, `channels`, `notes`) on `recommend_strategy` for applicability counterchecks and `meta.verification` semantic/constraint checks.
- Added `PLAN_UPGRADE_REQUIRED` (403) and `CHECKPOINT_LIMIT_EXCEEDED` (422) error handling, `closed` tender stage, `body_zh_locked` / `ai_comment_locked` hints, and explicit write-safety guidance.

### Changed
- Aligned package version in `SKILL.md` frontmatter to `1.1.0` to match the ClawHub release version.
- Updated tier naming (`MAD Team` -> `MAD Max`) and Free monthly quota (`100` -> `30 req/month`).
- Clarified security/privacy scope: 16 read-only intelligence tools + 2 narrowly scoped `workspace:write` tools for the user's own patrol cursor and tender tracking ledger.

## [1.0.0] - 2026-12-17

### Added
- Scope & Decision Boundaries section ("Use for" vs "Do not use for") and concrete example scenarios in `SKILL.md`.
- Bilingual `README.md` covering `clawhub install madbrief`, keyless `/feed/agent` quick trial, optional `MADBRIEF_API_KEY` + Remote MCP setup, privacy boundaries, and MIT-0 vs hosted service scope.
- Aligned all 14 tools (`6 Free + 8 Pro/Team`, including `predict_account_renewals` and `get_org_profile`) and unified upgrade URL `https://madbrief.com/membership`.

### Limitations
- Keyless quick trial (`GET /feed/agent`) covers recent high-signal marketing news only; cases, semantic search, tenders, renewals, org dossiers, trends, strategy, and calendar gates require an `mk_` key (and MAD Pro / MAD Max for the 11 advanced tools).
