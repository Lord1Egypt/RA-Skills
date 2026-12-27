# Zero-Cost Local RAG & SQLite FTS5 Knowledge Base

A **100% zero-dependency**, offline Retrieval-Augmented Generation (RAG) and BM25 search engine (`SKILL.md` + `app.py`) built on Python 3.10+ `sqlite3` FTS5 by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost, zero vector databases).

## Quick Start

```bash
# 1. Run all 5 isolated built-in verification tests
python app.py self-test

# 2. Index a local docs or codebase folder
python app.py index ./docs --db rag_kb.db --chunk-lines 40 --overlap 8 --json

# 3. Search with BM25 ranking & exact file:line citations
python app.py query --q "sqlite wal concurrency" --db rag_kb.db --top-k 5 --json

# 4. View index statistics
python app.py stats --db rag_kb.db --json
```

## Security & Privacy Scope
- **Allowed Tools:** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline local SQLite WAL + FTS5).
- **Secret Protection:** Strictly excludes `.env*`, `.pem`, `.key`, `id_rsa`, `.git`, `node_modules`, `.venv`, and scrubs API keys/Bearer tokens/passwords before indexing.

## License
MIT — Free forever (`$0.00` operating cost).
