# SOC2, HIPAA & ISO-27001 Compliance Evidence Auditor

A **100% zero-dependency**, offline engineering compliance readiness & evidence-pack auditor (`SKILL.md` + `app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Audit a repository across SOC2, HIPAA & ISO-27001 and export an Evidence Pack
python app.py audit ./my-saas-repo --framework all --output evidence_pack.md

# 3. Run a targeted SOC2 JSON audit
python app.py audit ./my-saas-repo --framework soc2 --json
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline Python 3.10+ standard library).
- **Privacy:** Strictly excludes `.env*`, `.pem`, `.key`, and private key files. Technical readiness aid only (not formal legal certification).

## License
MIT — Free forever (`$0.00` operating cost).
