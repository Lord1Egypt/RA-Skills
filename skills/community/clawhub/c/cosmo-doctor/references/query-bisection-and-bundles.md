# Automated Query Bisection & Redacted Support Bundles

## 1. Automated Selection-Set Bisection
Instead of manually deleting fields from a multi-thousand-line query:
1. Run `wg-skills query bisect --operation ./failing.graphql --schema ./schema.graphql --json` (or `--fail-on-substring <field>` to isolate a target branch).
2. Inspect `data.originalFields`, `data.minimalFields`, and `data.minimalQuery`.
3. Re-verify the minimal query against both routers and diff JSON outputs with `wg-skills diff responses --left ./baseline.json --right ./candidate.json --json`.

## 2. Redacted Support Bundle Checklist
Always include via `wg-skills bundle create --include ... --redact --out ./support-bundle.json --json`:
- Router version and CLI version (`doctor --json`)
- Minimal bisected operation (not the full production query)
- Redacted router `config.yaml` (all Bearer tokens, API keys, JWTs, and emails scrubbed)
- Exact response diff output (`diff responses --json`)
