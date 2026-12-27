# Changelog

## 0.2.0 — 2026-12-19
- **5 Domain Profiles**: Expanded `--mode` from `fiction|article` to `auto|fiction|article|academic|marketing|tech` with automatic syntax masking (code blocks, inline code, LaTeX math, citations, and pure dialogue).
- **Fact-Lock v2**: Added typed anchor extraction (`--extract` / `extract_fact_lock`) and per-category verification (`numbers`, `prices`, `citations`, `equations`, `code_blocks`, `inline_code`, `cli_flags_and_env`, `urls`, `english_tokens`, `dialogue_quotes`, `markdown_headings`).
- **Shared Rules Bundle**: Consolidated all lexicon, domain profiles, and stopwords into a single canonical `profiles/rules.json` mirrored in `mcp-server/src/rules.json`, with unified `snake_case` schema parity between Python CLI and TypeScript MCP Server.
- **Multilingual & Short-Text Calibration**: Added Japanese (`ja`) and Korean (`ko`) detection + cliché tables, `confidence` / `evidence_units` reporting, and Bayesian shrinkage on short snippets.
- **Workspace & CI Productivity**: Added directory batch scanning, `--changed-since <git-ref>` incremental scanning, SARIF 2.1.0 output (`--format sarif`), `--fail-above` CI gate, and 3 new MCP tools (`scan_file`, `scan_workspace`, `extract_fact_lock`).
- **Client Guards**: Enforced 100,000 non-whitespace char cap, `Idempotency-Key` regex validation, and 45s request timeout across both Python and TypeScript clients.

## 0.1.0 — 2026-12-19
- Initial release with zero-key local Chinese/English scanner, basic Fact-Lock diff auditor, REST API v1 client, OpenAPI 3.0 spec, and 6-tool MCP server.
