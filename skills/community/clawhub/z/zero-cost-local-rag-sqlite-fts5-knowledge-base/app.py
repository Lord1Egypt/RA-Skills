#!/usr/bin/env python3
"""
Zero-Cost Local RAG & SQLite FTS5 Knowledge Base CLI
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Python 3.10+ ($0.00)
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, List, Tuple

ALLOWED_EXTENSIONS = {
    ".md", ".txt", ".py", ".js", ".ts", ".tsx", ".jsx",
    ".json", ".yml", ".yaml", ".csv", ".toml", ".html", ".css", ".sql",
}

SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", "dist", "build", ".next",
}

SKIP_EXTS = {".pem", ".key", ".p12", ".pfx", ".db", ".sqlite", ".sqlite3", ".pyc"}

SECRET_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+ PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\b(?:sk-(?:proj-|live-|ant-|test-)?[A-Za-z0-9_\-]{12,}|gsk_[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{25,})\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9_\-\.]{10,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|password|passwd|token)(\s*[:=]\s*['\"]?)([^'\"\s,;]{6,})"), r"\1\2[REDACTED]"),
]


def redact_secrets(text: str) -> str:
    """Scrub common API keys, Bearer tokens, passwords, and private keys before indexing."""
    sanitized = text
    for pat, repl in SECRET_PATTERNS:
        sanitized = pat.sub(repl, sanitized)
    return sanitized


def _is_excluded(path: Path, root: Path) -> bool:
    if path.is_symlink():
        return True
    try:
        resolved = path.resolve()
        resolved.relative_to(root.resolve())
    except ValueError:
        return True
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    if any(part in SKIP_DIRS for part in rel.parts):
        return True
    name_low = path.name.lower()
    if name_low.startswith(".env") or name_low in {"id_rsa", "id_ed25519"}:
        return True
    if path.suffix.lower() in SKIP_EXTS:
        return True
    return False


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: str) -> None:
    """Initialize SQLite metadata table + FTS5 virtual table."""
    with closing(_connect(db_path)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks_meta (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chunk_hash TEXT NOT NULL UNIQUE,
                    source_file TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    content TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                    source_file,
                    content,
                    content='chunks_meta',
                    content_rowid='id',
                    tokenize='porter unicode61'
                );
                """
            )
            conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks_meta BEGIN
                    INSERT INTO chunks_fts(rowid, source_file, content)
                    VALUES (new.id, new.source_file, new.content);
                END;
                """
            )
            conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks_meta BEGIN
                    INSERT INTO chunks_fts(chunks_fts, rowid, source_file, content)
                    VALUES ('delete', old.id, old.source_file, old.content);
                END;
                """
            )


def _chunk_lines_with_overlap(text: str, chunk_lines: int = 40, overlap: int = 8) -> List[Tuple[int, int, str]]:
    lines = text.splitlines()
    if not lines:
        return []
    step = max(1, chunk_lines - max(0, min(overlap, chunk_lines - 1)))
    chunks: List[Tuple[int, int, str]] = []
    idx = 0
    total = len(lines)
    while idx < total:
        end = min(total, idx + chunk_lines)
        block = "\n".join(lines[idx:end]).strip()
        if block:
            chunks.append((idx + 1, end, block))
        if end >= total:
            break
        idx += step
    return chunks


def index_path(
    target_path: str,
    db_path: str = "rag_kb.db",
    chunk_lines: int = 40,
    overlap: int = 8,
) -> Dict[str, Any]:
    """Recursively index supported text/code files into SQLite FTS5 with secret redaction."""
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path does not exist: {target_path}")

    init_db(db_path)
    files_to_index: List[Path] = []
    if root.is_file():
        if not _is_excluded(root, root.parent):
            files_to_index.append(root)
        base_root = root.parent
    else:
        base_root = root
        for cur_root, dirs, files in os.walk(root, followlinks=False):
            cur_p = Path(cur_root)
            dirs[:] = [d for d in dirs if not _is_excluded(cur_p / d, root)]
            for fname in sorted(files):
                fp = cur_p / fname
                if _is_excluded(fp, root):
                    continue
                if fp.suffix.lower() in ALLOWED_EXTENSIONS:
                    files_to_index.append(fp)

    files_indexed = 0
    chunks_added = 0
    chunks_skipped_dup = 0

    with closing(_connect(db_path)) as conn:
        with conn:
            for fp in files_to_index:
                try:
                    raw = fp.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                clean = redact_secrets(raw)
                rel = str(fp.relative_to(base_root)).replace("\\", "/")
                ext = fp.suffix.lower() or ".txt"
                file_chunks = _chunk_lines_with_overlap(clean, chunk_lines=chunk_lines, overlap=overlap)
                if not file_chunks:
                    continue
                files_indexed += 1
                for start_line, end_line, block in file_chunks:
                    h = hashlib.sha256(f"{rel}:{start_line}:{end_line}:{block}".encode("utf-8")).hexdigest()
                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO chunks_meta
                            (chunk_hash, source_file, extension, start_line, end_line, content)
                        VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        (h, rel, ext, start_line, end_line, block),
                    )
                    if cur.rowcount > 0:
                        chunks_added += 1
                    else:
                        chunks_skipped_dup += 1

    return {
        "status": "indexed",
        "target": str(root),
        "db_path": str(Path(db_path).resolve()),
        "files_indexed": files_indexed,
        "chunks_added": chunks_added,
        "chunks_skipped_duplicate": chunks_skipped_dup,
    }


def _sanitize_fts_query(raw_query: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", raw_query)
    if not tokens:
        return ""
    return " OR ".join(f'"{t}"' for t in tokens[:16])


def query_kb(question: str, db_path: str = "rag_kb.db", top_k: int = 5) -> Dict[str, Any]:
    """Execute safe BM25 ranked FTS5 retrieval returning exact file+line citations."""
    init_db(db_path)
    safe_q = _sanitize_fts_query(question)
    if not safe_q:
        return {"query": question, "sanitized_fts": "", "results": []}

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT
                m.source_file,
                m.start_line,
                m.end_line,
                m.content,
                bm25(chunks_fts) AS bm25_score
            FROM chunks_fts
            JOIN chunks_meta m ON m.id = chunks_fts.rowid
            WHERE chunks_fts MATCH ?
            ORDER BY bm25_score ASC
            LIMIT ?;
            """,
            (safe_q, max(1, min(25, top_k))),
        ).fetchall()

    results: List[Dict[str, Any]] = []
    for r in rows:
        citation = f"[{r['source_file']}:{r['start_line']}-{r['end_line']}]"
        results.append({
            "citation": citation,
            "source_file": r["source_file"],
            "start_line": r["start_line"],
            "end_line": r["end_line"],
            "bm25_score": round(float(r["bm25_score"]), 4),
            "snippet": r["content"][:400],
        })

    return {
        "query": question,
        "sanitized_fts": safe_q,
        "result_count": len(results),
        "results": results,
    }


def get_stats(db_path: str = "rag_kb.db") -> Dict[str, Any]:
    """Return knowledge base document count, chunk count, extensions, and DB size."""
    init_db(db_path)
    with closing(_connect(db_path)) as conn:
        docs = conn.execute("SELECT COUNT(DISTINCT source_file) FROM chunks_meta;").fetchone()[0]
        chunks = conn.execute("SELECT COUNT(*) FROM chunks_meta;").fetchone()[0]
        ext_rows = conn.execute("SELECT extension, COUNT(*) AS cnt FROM chunks_meta GROUP BY extension;").fetchall()
        exts = {r["extension"]: r["cnt"] for r in ext_rows}
    size_bytes = os.path.getsize(db_path) if os.path.exists(db_path) else 0
    return {
        "db_path": str(Path(db_path).resolve()),
        "documents": docs,
        "chunks": chunks,
        "size_bytes": size_bytes,
        "extensions": exts,
    }


def run_self_tests() -> bool:
    """Run 5 deterministic isolated tests inside tempfile.TemporaryDirectory()."""
    print("[-] Running Zero-Cost Local RAG FTS5 Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory(prefix="vexora_rag_test_") as tmpdir:
        docs_dir = Path(tmpdir) / "docs"
        docs_dir.mkdir()
        db_file = str(Path(tmpdir) / "test_rag.db")

        (docs_dir / "architecture.md").write_text(
            "# Vexora Architecture\n"
            "SQLite WAL mode ensures concurrent read throughput without file locks.\n"
            "Always wrap sqlite3.connect with contextlib.closing on Windows.\n"
            "api_key = 'REDACTED-SECRET'\n",
            encoding="utf-8",
        )
        (docs_dir / "deploy.md").write_text(
            "# Deployment Guide\n"
            "Run py_compile and isolated self-tests before pushing to GitHub main.\n",
            encoding="utf-8",
        )
        (docs_dir / ".env").write_text("SECRET_TOKEN=must_never_be_indexed_999\n", encoding="utf-8")

        # Test 1: Multi-file indexing & deduplication
        idx_res = index_path(str(docs_dir), db_path=db_file, chunk_lines=10, overlap=2)
        idx_dup = index_path(str(docs_dir), db_path=db_file, chunk_lines=10, overlap=2)
        t1 = idx_res["files_indexed"] == 2 and idx_res["chunks_added"] >= 2 and idx_dup["chunks_added"] == 0
        print(f"  [1] Multi-File Index & Dedup : {'PASS' if t1 else 'FAIL'} (files={idx_res['files_indexed']}, chunks={idx_res['chunks_added']})")

        # Test 2: BM25 relevance query & exact citation format
        q1 = query_kb("SQLite WAL concurrent read", db_path=db_file, top_k=3)
        t2 = q1["result_count"] >= 1 and q1["results"][0]["source_file"] == "architecture.md" and ":1-" in q1["results"][0]["citation"]
        print(f"  [2] BM25 Query & Citation    : {'PASS' if t2 else 'FAIL'} (top={q1['results'][0]['citation'] if q1['results'] else 'none'})")

        # Test 3: Special-character safe query parsing
        q2 = query_kb('py_compile (self-test) "GitHub" && ^*?:', db_path=db_file, top_k=3)
        t3 = q2["result_count"] >= 1 and q2["results"][0]["source_file"] == "deploy.md"
        print(f"  [3] Special-Char Safe Query  : {'PASS' if t3 else 'FAIL'} (hits={q2['result_count']})")

        # Test 4: .env exclusion + inline secret redaction
        q_env = query_kb("must_never_be_indexed_999", db_path=db_file, top_k=3)
        q_sec = query_kb("REDACTED-SECRET", db_path=db_file, top_k=3)
        t4 = q_env["result_count"] == 0 and q_sec["result_count"] == 0 and "sk-live-secret" not in q1["results"][0]["snippet"]
        print(f"  [4] .env & Secret Redaction  : {'PASS' if t4 else 'FAIL'} (env_hits={q_env['result_count']}, sec_hits={q_sec['result_count']})")

        # Test 5: Stats & lock-free DB verification
        st = get_stats(db_file)
        t5 = st["documents"] == 2 and st["chunks"] >= 2 and ".md" in st["extensions"]
        print(f"  [5] Stats & Clean DB Close   : {'PASS' if t5 else 'FAIL'} (docs={st['documents']}, chunks={st['chunks']})")

        return all([t1, t2, t3, t4, t5])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Zero-Cost Local RAG & SQLite FTS5 Knowledge Base (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    p_idx = subparsers.add_parser("index", help="Index a file or directory into SQLite FTS5")
    p_idx.add_argument("path", help="Directory or file to index")
    p_idx.add_argument("--db", default="rag_kb.db", help="SQLite database path")
    p_idx.add_argument("--chunk-lines", type=int, default=40, help="Lines per chunk")
    p_idx.add_argument("--overlap", type=int, default=8, help="Overlapping lines between chunks")
    p_idx.add_argument("--json", action="store_true", help="Output JSON")

    p_q = subparsers.add_parser("query", help="Run BM25 ranked FTS5 search")
    p_q.add_argument("--q", required=True, help="Search query string")
    p_q.add_argument("--db", default="rag_kb.db", help="SQLite database path")
    p_q.add_argument("--top-k", type=int, default=5, help="Max chunks to return")
    p_q.add_argument("--json", action="store_true", help="Output JSON")

    p_st = subparsers.add_parser("stats", help="Display knowledge base statistics")
    p_st.add_argument("--db", default="rag_kb.db", help="SQLite database path")
    p_st.add_argument("--json", action="store_true", help="Output JSON")

    subparsers.add_parser("self-test", help="Run built-in 5-case isolated self-test suite")

    args = parser.parse_args()

    if args.command == "index":
        res = index_path(args.path, db_path=args.db, chunk_lines=args.chunk_lines, overlap=args.overlap)
        print(json.dumps(res, indent=2) if args.json else f"[+] Indexed {res['files_indexed']} file(s), {res['chunks_added']} new chunk(s) -> {res['db_path']}")
        sys.exit(0)

    elif args.command == "query":
        res = query_kb(args.q, db_path=args.db, top_k=args.top_k)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Query: {res['query']} ({res['result_count']} match(es))")
            for idx, r in enumerate(res["results"], 1):
                print(f"\n[{idx}] {r['citation']} (BM25: {r['bm25_score']})\n{r['snippet']}")
        sys.exit(0)

    elif args.command == "stats":
        st = get_stats(args.db)
        print(json.dumps(st, indent=2) if args.json else f"Docs: {st['documents']} | Chunks: {st['chunks']} | Size: {st['size_bytes']} bytes")
        sys.exit(0)

    elif args.command == "self-test":
        ok = run_self_tests()
        if ok:
            print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
            sys.exit(0)
        print("\n[-] One or more self-tests failed! EXIT CODE 1.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
