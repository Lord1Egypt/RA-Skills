---
name: technical-rfc-prd-openapi-3-1-design-doc-generator
description: Zero-dependency offline Technical RFC, Product Requirements Document (PRD), and OpenAPI 3.1.0 specification generator and spec-readiness linter. Validates feature specs against 6 engineering readiness rules (DOC-001 to DOC-006), computes a 0-100 Spec Readiness Score, and generates synchronized PRD.md, RFC.md (with ADRs, Mermaid diagrams, threat checklist, and rollback plan), and valid openapi_3_1.json contracts.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Technical RFC, PRD & OpenAPI 3.1 Design-Doc Generator

A production-grade, 100% offline, zero-dependency engineering design-doc generator and spec-readiness linter for staff engineers, product managers, and AI coding agents. Converts a single structured JSON specification into three synchronized artifacts—an executive `PRD.md`, an engineering `RFC.md` (with ADRs, Mermaid architecture diagram, security checklist, and phased rollback plan), and a valid `openapi_3_1.json` API contract.

## When to Use This Skill

- Before starting any new microservice, API feature, or cross-team initiative to align Product, Engineering, and Security.
- To enforce a deterministic spec-readiness gate (`DOC-001` to `DOC-006`) in CI before engineering sprints begin.
- To keep PRDs, Technical RFCs, and OpenAPI 3.1.0 contracts synchronized from a single source of truth.

## Spec Readiness Linter Rules (DOC-001 to DOC-006)

| Rule ID | Check Name | Severity | What It Verifies |
| :--- | :--- | :--- | :--- |
| `DOC-001` | Problem & Goals Clarity | High | Verifies non-empty `problem_statement` and at least 2 measurable `goals`. |
| `DOC-002` | Explicit Non-Goals Scope Guard | Medium | Requires explicit `non_goals` to prevent scope creep during implementation. |
| `DOC-003` | Functional & NFR SLA Coverage | High | Requires prioritized `functional_requirements` and measurable `non_functional_requirements` (latency, availability, throughput). |
| `DOC-004` | API Endpoint Contract Completeness | High | Verifies each API endpoint defines HTTP method, path, summary, auth requirement, and response schema fields. |
| `DOC-005` | Architecture Decision Records (ADRs) | Medium | Requires at least 1 documented ADR capturing decision, rationale, and rejected alternatives. |
| `DOC-006` | Security, Privacy & Rollback Plan | Critical | Requires `security_controls` and multi-phase `rollout_phases` including a rollback trigger/plan. |

## CLI Usage

### 1. Scaffold a Starter Feature Specification
```bash
python3 app.py init-spec --out ./design/feature_spec.json
```

### 2. Lint Spec Readiness (0-100 Score)
```bash
python3 app.py lint-spec --spec ./design/feature_spec.json
```

### 3. Generate Synchronized PRD.md, RFC.md & openapi_3_1.json
```bash
python3 app.py generate --spec ./design/feature_spec.json --out-dir ./design/generated
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Execution:** Zero external network calls, zero LLM API keys, and zero telemetry. Product roadmaps and internal API specs never leave your machine.
- **Symlink & Path Safety:** Rejects symlinked input spec files and validates output paths cleanly.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
