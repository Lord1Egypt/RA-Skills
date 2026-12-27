# AGENTS.md, CLAUDE.md & .cursorrules Auto-Architect

A **100% zero-dependency**, offline repository analyzer and multi-agent rules generator (`SKILL.md` + `app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

Scan any local repository (strictly excluding `.env*` and private keys) to detect its real tech stack, package managers, and build/test/lint commands — then generate synchronized `AGENTS.md`, `CLAUDE.md`, and `.cursorrules` files with zero hallucinated commands.

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Scan a repository (read-only JSON summary)
python app.py scan-repo ./my-project --json

# 3. Generate synchronized AGENTS.md, CLAUDE.md, and .cursorrules
python app.py generate ./my-project --targets agents,claude,cursor

# 4. Audit existing rule files (0-100 Rules Health Score)
python app.py audit-rules ./my-project --json
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline Python 3.10+ standard library).
- **Secret Exclusion:** Automatically skips `.env*`, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `.git`, `node_modules`, and `.venv`.

## License
MIT — Free forever (`$0.00` operating cost).
