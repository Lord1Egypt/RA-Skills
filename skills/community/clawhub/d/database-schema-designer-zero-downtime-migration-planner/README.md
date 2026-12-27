# Database Schema Designer & Zero-Downtime Migration Planner

A **100% zero-dependency**, offline SQL static analyzer, Expand-Contract migration scaffolder, and Mermaid ER diagram exporter (`SKILL.md` + `app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Audit a PostgreSQL migration for locking DDL hazards
python app.py audit-sql ./migration.sql --dialect postgres --json --strict

# 3. Generate paired Expand-Contract UP & DOWN SQL migration scripts
python app.py generate-migration \
  --name add_user_email \
  --table users \
  --action add-column \
  --column email \
  --col-type "VARCHAR(255)" \
  --output-dir ./migrations

# 4. Export a Mermaid erDiagram from a SQL schema
python app.py generate-er ./schema.sql --output er_diagram.mmd
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline static SQL analysis; zero live DB connections).

## License
MIT — Free forever (`$0.00` operating cost).
