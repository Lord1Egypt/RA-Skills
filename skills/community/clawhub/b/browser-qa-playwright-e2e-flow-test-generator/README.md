# Browser QA & Playwright E2E Flow Test Generator

A **100% zero-dependency**, offline HTML accessibility/DOM auditor and zero-flake Playwright E2E test generator (`SKILL.md` + `app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

## Quick Start

```bash
# 1. Run built-in isolated verification tests
python app.py self-test

# 2. Audit a local HTML page (0-100 QA Readiness Score)
python app.py audit-html ./index.html --json

# 3. Generate a zero-flake Playwright TypeScript E2E test
python app.py generate-e2e \
  --name "Checkout Flow" \
  --base-url "http://localhost:3000" \
  --steps "goto:/checkout|fill:Email:user@example.com|click:Pay Now|expect-text:Order Confirmed" \
  --lang ts \
  --output checkout.spec.ts
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline Python 3.10+ standard library).

## License
MIT — Free forever (`$0.00` operating cost).
