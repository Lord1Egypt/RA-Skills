# Plan fields and ready-made checks

Read the fields, then only the sections for your stack.

## Fields in `.forgeone/plan.json`

| Field | Meaning |
|---|---|
| `setup` | Commands that install everything, run in order in the clean copy. |
| `gates[].run` | One command. No shell operators (`&&`, `|`, `>`): make two gates or a package script. Use forward slashes. |
| `gates[].kind` | `"test"` for test suites. Passing with zero tests counts as a failure. |
| `gates[].serve`, `ready` | Start this server first and wait until it prints the `ready` text. It is stopped afterwards. |
| `gates[].timeout` | Seconds, default 300. |
| `gates[].required` | `false` reports a failure as a gap instead of blocking. |
| `gates[].blocked` | Why it cannot run on this machine, such as `"Docker is not installed"`. Always shown as a gap. |
| `gates[].count` | Regular expression with one group that captures the number of passed tests, for a runner the script does not recognise. |
| `criteria[].gates` | The checks that back this claim. |
| `criteria[].manual` | Why no check can back it. Always shown as a gap. |
| `env` | Test-only values, such as `{"DATABASE_URL": "file:test.db"}`. Never a real secret. |
| `pass_env` | Names of variables to let through from the user's environment. Only the name is reported. |

Checks see only basic system variables.

## Node.js

```json
"setup": ["npm ci"],
"gates": [
  {"id": "types", "run": "npx tsc --noEmit"},
  {"id": "build", "run": "npm run build"},
  {"id": "unit", "run": "npm test", "kind": "test"},
  {"id": "audit", "run": "npm audit --omit=dev --audit-level=high", "required": false}
]
```

- `npm ci` needs a committed lock file. Create it with `npm install`.
- `npm test` must run once and exit: `vitest run`, not `vitest`.
- For a small project with no framework, `node --test` needs no dependency.

## Python

```json
"setup": ["{python} -m pip install -q -r requirements.txt"],
"gates": [{"id": "unit", "run": "{python} -m pytest -q", "kind": "test"}]
```

`{python}` means a fresh virtual environment in the clean copy, and the project's own `.venv` while you work. Without it, packages installed globally can hide a missing requirement. Drop `setup` if there are no dependencies, and use `python -m unittest`.

## Go, Rust, Java

`go test ./...`, `cargo test`, `mvn -q test` or `gradle test` work as `kind: "test"` gates. Add `go vet ./...` or `cargo clippy -- -D warnings` as a gate.

## Does it start?

Always include one for anything with a server. Use the production start command, because development servers may silently move to another port.

```json
{"id": "starts", "serve": "npm start", "ready": "listening", "run": "curl -fsS http://127.0.0.1:3000/health"}
```

- Pick a port nothing else uses. The gate fails if the check already passes before the server starts.
- `ready` must be text the program itself prints. For Python, use `python -u` so it appears at once.
- `curl -f` fails on an error status. If curl is missing, use a few lines of script that exit non-zero.

## Browser

Check logic with unit tests, then one or two journeys in a real browser as a `kind: "test"` gate.

- **Smallest option:** `playwright-core` with `chromium.launch({ channel: "msedge" })` or `"chrome"` uses the browser already installed, with nothing to download.
- **Otherwise:** `@playwright/test`, with `npx playwright install chromium` in `setup`.
- **No browser at all:** test the page with jsdom and add the real-browser gate as `blocked`.

For a page opened from disk (`file://`), use classic scripts: browsers refuse `<script type="module">` there. jsdom gives such pages no `localStorage`, so tests that need it must use a real browser or an `http://localhost` address.

## Databases

Prefer a real engine over a mock: SQLite in a temporary file or in memory, or an embedded engine such as PGlite for PostgreSQL. If the project needs a server that is not available, mark that gate `blocked` and say so.
Test that data survives a restart: write, close, reopen, read.
