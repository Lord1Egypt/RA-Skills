# Contributing to `maliang-deai`

Contributions for new language rules, domain profiles, Fact-Lock v2 anchor patterns, and test fixtures are welcome!

## Development Workflow
1. Edit the single canonical rule file [`profiles/rules.json`](./profiles/rules.json), then sync it to `mcp-server/src/rules.json`:
   ```bash
   cp profiles/rules.json mcp-server/src/rules.json
   ```
2. Add or update golden test fixtures in `tests/fixtures/parity_cases.json`.
3. Run Python unit tests (zero external dependencies):
   ```bash
   python3 -m unittest discover -s tests -v
   ```
4. Build and typecheck the TypeScript MCP Server:
   ```bash
   cd mcp-server && npm install && npm run typecheck && npm run build
   ```
5. Verify Python and TypeScript produce matching `lang`, `mode`, `level`, `style_signal_score`, and `fact_pass` outputs across every fixture in `tests/fixtures/parity_cases.json`.
