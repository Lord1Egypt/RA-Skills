# Systematic Debugging & Root-Cause Bug-to-PR Engine

A **100% zero-dependency**, offline 4-phase systematic debugging and Bug-to-PR skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Analyze a stack trace with automatic secret redaction
python app.py analyze-trace ./error.log --json

# 3. Scaffold a minimal regression test (Python or JavaScript)
python app.py scaffold-test \
  --bug-id "BUG-142" \
  --summary "Handle None payload in parser" \
  --language python \
  --function parse_payload \
  --output test_bug_142.py

# 4. Generate a GitHub PR Root-Cause Analysis (RCA) Markdown report
python app.py generate-pr-rca \
  --bug-id "BUG-142" \
  --root-cause "parse_payload assumed dict when None was passed" \
  --fix-summary "Added explicit None guard returning empty dict" \
  --verification "python -m unittest test_bug_142.py" \
  --output PR_RCA.md
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline Python standard library).
- **Secret Protection:** Automatically redacts API keys, Bearer tokens, Basic Auth URLs, and PEM private keys before returning analysis or writing reports.

## License
MIT — Free forever (`$0.00` operating cost).
