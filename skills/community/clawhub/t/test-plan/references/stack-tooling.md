# Stack tooling for the test matrix

Use what the repo already has before recommending a new tool; a repo on Jest doesn't need Vitest introduced by a test plan. The commands below are examples to adapt to the repo's paths.

## TypeScript / Node / React (web and desktop frontends)

| Row | Tool | Command |
|---|---|---|
| Static | `tsc` | `npx tsc --noEmit` |
| Lint | ESLint (+ Prettier check) | `npm run lint` |
| Unit / Functional / Component | Vitest or Jest + Testing Library | `npm test -- invoices` / `npx vitest run invoices` |
| Coverage | Vitest/Jest coverage + diff-cover | `npx vitest run --coverage` then `npx diff-cover coverage/lcov.info` |
| Property-based | fast-check | `import fc from 'fast-check'` |
| Fuzz | fast-check arbitraries on input boundaries; Jazzer.js for JS targets | — |
| Mutation | Stryker JS | `npx stryker run` |
| Contract | Pact (`@pact-foundation/pact`) or a zod → JSON-schema snapshot | `npx pact-broker publish` / snapshot test |
| E2E | Playwright | `npx playwright test` — or the `e2e-verify` skill |
| Performance / Load | k6, autocannon; React Profiler for render | `k6 run perf/list.js` / `npx autocannon http://localhost:3000/api` |
| Benchmark | mitata / benchmark.js | `npx mitata bench/*.js` |
| Penetration | `npm audit`, Semgrep, OWASP ZAP baseline | `npx semgrep --config auto` / `zap-baseline.py -t http://localhost:3000` |
| Smoke | health-check script in CI | `curl -fsS http://localhost:3000/healthz` |

## Rust (desktop app backends)

| Row | Tool | Command |
|---|---|---|
| Static | `cargo check` | `cargo check --all-targets` |
| Lint | clippy | `cargo clippy -- -D warnings` |
| Unit / Functional | `cargo test` | `cargo test -p app invoice` |
| Property-based | proptest | `use proptest::prelude::*;` |
| Fuzz | cargo-fuzz (libFuzzer) | `cargo fuzz run parse_invoice` |
| Mutation | cargo-mutants | `cargo mutants` |
| Contract | `schemars` JSON schema + `insta` snapshot | `cargo insta test` |
| Performance / Benchmark | Criterion | `cargo bench` |
| Penetration | `cargo audit`, `cargo deny` | `cargo audit` |
| Smoke | app launch + probe (`tauri-driver` where a driver is wired) | launch the dev build, then the health probe |

## React Native / Expo

| Row | Tool | Command |
|---|---|---|
| Unit / Component | Jest or Vitest + Testing Library RN | `npm test -- Admin` |
| E2E | Maestro | `maestro test .maestro/admin.yaml` — or the `maestro-mobile-test` skill |
| Static / Lint | `tsc`, ESLint | `npm run typecheck && npm run lint` |
| Performance | Flashlight / profiler | manual budget note |
| Smoke | Maestro launch flow | `maestro test .maestro/smoke.yaml` |

## Python

| Row | Tool | Command |
|---|---|---|
| Static | mypy / pyright | `mypy src/` |
| Lint | ruff | `ruff check src/` |
| Unit / Functional | pytest | `pytest tests/invoices -q` |
| Property-based / Fuzz | Hypothesis (atheris for coverage-guided fuzz) | `from hypothesis import given, strategies as st` |
| Mutation | mutmut | `mutmut run` |
| Contract | schemathesis (OpenAPI) | `st run openapi.yaml --checks all` |
| Coverage | pytest-cov + diff-cover | `pytest --cov=src --cov-report=xml && diff-cover coverage.xml` |
| Performance / Load | pytest-benchmark / locust | `pytest --benchmark-only` / `locust -f perf/locustfile.py` |
| Penetration | `pip-audit`, bandit | `bandit -r src/` |
| Smoke | health script | `curl -fsS http://localhost:8000/healthz` |

## Workflow automation (n8n and similar)

Workflow tools have no unit tests in the usual sense, so the rows map to fixtures and live probes.

| Row | Equivalent |
|---|---|
| Unit / Functional | pinned input → expected output fixture per node (`run once` with test data on a development instance — never production) |
| Regression | one fixture per past bug; re-run after every workflow edit |
| Contract | the inbound webhook payload validated against a JSON Schema (a validation node or a schema-check command) |
| Smoke | manual trigger with a known-good payload; confirm the final node's output |
| Integration | the credential exists on the instance — the operator owns credentials; a placeholder credential is a blocker |
| Performance / Coverage | N-A — say so |

## LLM / agent code

| Row | Equivalent |
|---|---|
| Functional | golden set: N real inputs → expected properties of the output (not exact string match) |
| Regression | eval diff per prompt / model change (promptfoo or a hand-rolled eval script); a prompt change without an eval run is a gap |
| Contract | tool-call JSON schema validated on every call; malformed tool args = fuzz input |
| Fuzz | malformed / adversarial tool args and user inputs through the parser |
| Property-based | structured-output parser round-trips; invariants on extracted fields |
