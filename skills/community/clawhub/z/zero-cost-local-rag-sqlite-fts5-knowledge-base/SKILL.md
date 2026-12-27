---
name: zero-cost-local-rag-sqlite-fts5-knowledge-base
description: 100% offline local RAG and BM25 hybrid search engine powered by Python 3.10+ standard library sqlite3 FTS5. Indexes Markdown, TXT, JSON, CSV, and source code with overlapping chunking, strict .env/secret exclusion, automatic credential redaction, and exact file+line citations.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - rag
  - sqlite-fts5
  - knowledge-base
  - search
  - bm25
  - local-ai
  - zero-cost
author: Mohammad Nazir / Vexora AI
---

# Zero-Cost Local RAG & SQLite FTS5 Knowledge Base

## 1. Overview & Role Split
This skill provides deterministic, **100% offline** Retrieval-Augmented Generation (RAG) and BM25 ranked search using Python's built-in `sqlite3` FTS5 engine (`$0.00` operating cost, zero vector DBs, zero pip installs).

- **Bundled Python CLI (`app.py`):** Indexes local documents into overlapping line chunks, redacts secrets, deduplicates via SHA-256, and executes BM25 ranked FTS5 queries returning exact `source_file`, `start_line`, and `end_line`.
- **AI Agent Role:** Runs retrieval queries first, grounds answers exclusively in returned chunks, and cites every fact as `[source_file:start_line-end_line]`.

---

## 2. Grounded Citation RAG Protocol
1. **Retrieve Before Answering:** Run `python app.py query --q "<question>" --db rag_kb.db --top-k 5 --json` before answering project-specific questions.
2. **Exact Inline Citations:** Cite every retrieved fact as `[source_file:start_line-end_line]`.
3. **Zero Hallucination:** If no relevant chunk matches, state clearly that the local knowledge base does not contain the answer.

---

## 3. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Index a directory or file into SQLite FTS5:**
   `python app.py index ./docs --db rag_kb.db --chunk-lines 40 --overlap 8 --json`
2. **Query using BM25 ranked hybrid search (safe against special characters):**
   `python app.py query --q "sqlite wal backup policy" --db rag_kb.db --top-k 5 --json`
3. **Inspect knowledge base statistics:**
   `python app.py stats --db rag_kb.db --json`
4. **Run the built-in 5-case isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline local SQLite WAL + FTS5 database).
- **Strict Secret Exclusion & Redaction:** Automatically skips `.env*`, `.pem`, `.key`, `id_rsa`, `.git`, `node_modules`, `.venv`, and `__pycache__`, and scrubs API keys, Bearer tokens, and password assignments before writing chunks to SQLite.
- **Isolated Self-Tests:** All 5 self-tests run inside `tempfile.TemporaryDirectory()` with `contextlib.closing()` for lock-free cleanup.
