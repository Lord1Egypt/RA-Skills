# Technical RFC, PRD & OpenAPI 3.1 Design-Doc Generator

A zero-dependency, 100% offline engineering design-doc generator and spec-readiness linter. Validate feature specs against 6 deterministic readiness rules (`DOC-001` to `DOC-006`) and generate synchronized `PRD.md`, `RFC.md` (with ADRs, Mermaid architecture diagrams, security controls, and rollback plans), and valid `openapi_3_1.json` contracts from one source of truth.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a starter feature specification
python3 app.py init-spec --out ./design/feature_spec.json

# 3. Lint specification readiness (0-100 score)
python3 app.py lint-spec --spec ./design/feature_spec.json

# 4. Generate synchronized PRD.md, RFC.md & openapi_3_1.json
python3 app.py generate --spec ./design/feature_spec.json --out-dir ./design/generated
```
