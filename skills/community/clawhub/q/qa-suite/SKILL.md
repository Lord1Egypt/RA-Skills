---
name: qa-suite
description: >
  Testing strategy and execution for any project. Determines what test types
  apply, recommends frameworks, inspects existing test infrastructure, sets
  up environments, generates detailed interaction (E2E) test plans, and
  executes integration tests and E2E tests (including regression, robustness,
  and failure path testing). Produces a QA Report with coverage matrix and
  results. Unit test execution is delegated to coding-tactics (TDD/BDD).
  Triggers when users ask about testing strategy, test setup, test
  environment, what tests to write, how to test interactive features,
  or when integration/E2E test execution is needed.
  Chinese triggers: "测试策略", "写测试", "测试环境", "搭建测试", "单元测试",
  "集成测试", "e2e", "测试框架", "覆盖率", "没有测试", "加测试", "测试数据",
  "mock", "测试计划", "交互测试", "怎么测", "测什么", "回归测试", "边界测试",
  "健壮性", "跑测试", "执行测试".
metadata:
  author: shipmate
  version: "2.0.1"
  openclaw:
    emoji: "🛡️"
    requires:
      bins:
        - python3
---

# qa-suite

## Mode Picker

| Intent | Load |
|---|---|
| Full strategy / incremental adoption | `references/test-types.md` |
| Environment setup | `references/environment-inspection.md`, then `references/environment-backend.md` / `references/environment-frontend.md` / `references/environment-mobile.md` / `references/environment-desktop.md` |
| No test environment | `references/no-environment.md` |
| Test data / fixtures | `references/test-data.md` |
| CI/CD integration | `references/ci-integration.md` |
| E2E / interaction test plan | `references/interaction-test-plan.md` |
| Integration test execution | `references/integration-test-execution.md` |
| E2E / regression / robustness execution | `references/e2e-test-execution.md` |
| Failure patterns / gotchas | `references/gotchas.md` |

## Rules

1. **Inspect before recommending**: Check package manifests, existing tests/config, and CI before proposing frameworks. Never add a new framework when one is already configured.
2. **Boundary of ownership**: Delegate unit tests (TDD/BDD) to `/coding-tactics`; write and run integration and E2E tests here.
3. **Failure paths mandatory**: Every feature must cover failure paths, boundary attacks, and concurrency—not just happy paths. For UI, cover validation, loading, empty, and error states.
4. **Prefer Docker**: Use Docker Compose or Testcontainers over host installs for test environments.
5. **Risk-proportional scope**: Match test types and env complexity to project risk; avoid arbitrary coverage % targets. Skip framework internals, trivial getters, mock-call assertions, and generated code.
6. **One QA Report**: Generated strictly by script from runner output—never hand-write counts.

## Workflow

1. **Discover & Inspect**: Read manifests, existing `*test*`/`*spec*`, test configs, CI files, and run `references/environment-inspection.md`. Output maturity (`none` / `minimal` / `partial` / `mature`).
2. **Strategy & Frameworks**: Load `references/test-types.md` and select applicable types. Prefer existing project deps; defaults when absent: Python `pytest`+`testcontainers`, Go `testing`+`testcontainers-go`, Node/Frontend `vitest`+`MSW`+`Playwright`, Rust `cargo test`+`testcontainers-rs`, Mobile `XCTest`/`JUnit`+`Detox`/`Maestro`, Desktop `Playwright` (Electron) / `cargo test` (Tauri).
3. **Environment & CI**: Load the matching `references/environment-*.md` (or `no-environment.md`) and `references/ci-integration.md` as needed.
4. **Interaction Test Plan** (UI/E2E): Load `references/interaction-test-plan.md` to inventory features, elements, and all element states (happy, validation, loading, empty, error, edge).
5. **Execute Integration Tests**: Load `references/integration-test-execution.md`. Test real services (happy + failure + data integrity).
6. **Execute E2E Tests**: Load `references/e2e-test-execution.md`. Run Playwright `.spec.ts` (default) or live browser automation covering happy paths, 8 robustness categories, failure paths, and regression baselines. Capture failure screenshots.
7. **Quality Gate & QA Report**: Run tests with JUnit XML or `go test -json`, then:

```bash
python3 scripts/qa_collect.py --plan qa_plan.json --junit results.xml [--go-json go.json] \
  --out qa_report.json --markdown qa_report.md
python3 scripts/validate_qa_gate.py check qa_report.json [--json]
```

Gate criteria: planning integrity, 100% planned execution (`planned == executed`), zero unresolved P0/P1, failure evidence chain. `qa_collect.py` records a `qa-report` entry automatically and picks up `[[ATTACHMENT|path]]` screenshots from runner output.

- `PASSED` (exit 0): deliver QA Report.
- `CONDITIONAL_PASS` (exit 2): P2/P3 only; document risks and deliver.
- `BLOCKED` (exit 1): critical P0 failure, unexecuted planned tests, or incomplete planning. Standalone mode must not terminate hard—surface root cause/evidence and offer `[Fix Code]` / `[Waive Block]` / `[Update Expectation]`; orchestrated mode emits `gate_verdict: "BLOCKED"` for `workflow-orchestrator`.
- `MALFORMED` (exit 3): report lacks `generated_by` provenance or has inconsistent counts.

## Recording

Uses `scripts/shipmate_record.py` (joins `SHIPMATE_WORK_ITEM`/`--wi` or standalone log; exit 4 if data dir unwritable—report, do not redirect `XDG_DATA_HOME`).

```bash
python3 scripts/shipmate_record.py note qa-strategy --data '{"language":"python","platform":"backend","maturity":"partial","test_types":["unit","integration"],"frameworks":["pytest"],"verify_commands":["pytest -q"],"gaps":[]}'
python3 scripts/shipmate_record.py run --step verify -- pytest -q --junitxml=results.xml
```

Record `qa-strategy` once settled (it is the `qa-suite` handoff in a strict workflow); run test commands via `run` and produce reports with `qa_collect.py`.

## Integration & Output

- Unit tests → `/coding-tactics tdd` or `/coding-tactics bdd`.
- Strategy output: Project Profile, Recommended Test Types table, Environment Setup, Gap Analysis, Next Steps.
- Post-execution output: QA Report template in `references/e2e-test-execution.md` Part 8.
- Common pitfalls: `references/gotchas.md`.
