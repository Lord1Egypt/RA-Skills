# Self-Improving Agent Memory & Mistake-Prevention Engine

A persistent, **100% zero-dependency** SQLite WAL-mode memory and mistake-prevention engine (`SKILL.md` + `app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

Every time an AI agent hits an error or receives corrective feedback, it logs the root cause, deduplicates prevention rules, boosts `founder_mandate` & `critical` rules to the top, and recalls them automatically **before** starting future tasks — ensuring the same mistake is never repeated twice.

## Quick Start

```bash
# 1. Run the 5 built-in isolated verification tests
python app.py self-test

# 2. Record a mistake and promote a prevention rule
python app.py record-mistake \
  --category "database" \
  --mistake "Unclosed SQLite connection locked DB on Windows" \
  --root-cause "Context manager only committed transaction without closing handle" \
  --prevention-rule "Always wrap sqlite3.connect() with contextlib.closing()" \
  --severity critical \
  --tags "sqlite,windows"

# 3. Record a Founder Mandate (Priority 10 — always recalled first)
python app.py record-lesson \
  --category "founder_mandate" \
  --topic "Zero-Placeholder Standard" \
  --lesson "Every deliverable must be live-tested with zero placeholders or TODOs." \
  --priority 10 \
  --tags "mandate,qa"

# 4. Recall relevant rules before starting a task
python app.py recall --query "sqlite windows backup" --limit 5 --json

# 5. Export the full memory to a shareable Markdown playbook
python app.py export-playbook --output PLAYBOOK.md

# 6. View memory statistics
python app.py stats --json
```

## License
MIT — Free forever (`$0.00` operating cost, Python 3.10+ stdlib only).
