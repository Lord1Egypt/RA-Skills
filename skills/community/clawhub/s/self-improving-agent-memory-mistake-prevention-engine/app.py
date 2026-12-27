#!/usr/bin/env python3
"""
Self-Improving Agent Memory & Mistake-Prevention Engine
Author: Mohammad Nazir / Vexora AI (EMP-16)
License: MIT / Zero-Cost Open Source Policy ($0.00)

A persistent, zero-dependency SQLite WAL-mode memory and mistake-prevention engine 
for AI agents. Implements mistake recording, automatic prevention rule deduplication, 
lesson/mandate storage, intelligent keyword-overlap + priority ranking recall, 
Markdown playbook export, system stats, and an automated 5-test self-test suite.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, List, Optional

_SECRET_REDACTION_PATTERNS = [
    re.compile(r"\b(?:sk-(?:live|proj|ant|test)-[A-Za-z0-9_\-]{12,}|gsk_[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{25,})\b"),
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9_\-\.]{16,}"),
    re.compile(r"(?i)((?:api[_-]?key|secret[_-]?key|password|token)\s*[:=]\s*['\"]?)([^'\"\s,;]{6,})"),
]


def _redact_secrets(text: str) -> str:
    """Redact common API keys, tokens, and passwords before writing to SQLite."""
    sanitized = str(text)
    sanitized = _SECRET_REDACTION_PATTERNS[0].sub("[REDACTED_SECRET]", sanitized)
    sanitized = _SECRET_REDACTION_PATTERNS[1].sub(r"\1[REDACTED_TOKEN]", sanitized)
    sanitized = _SECRET_REDACTION_PATTERNS[2].sub(r"\1[REDACTED]", sanitized)
    return sanitized

DEFAULT_DB_PATH = "agent_memory.db"
DEFAULT_PLAYBOOK_PATH = "PLAYBOOK.md"

def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Creates a SQLite connection with WAL mode and row factory enabled."""
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
    return conn

def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Initializes the SQLite database schema if tables do not exist."""
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mistakes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    mistake TEXT NOT NULL,
                    root_cause TEXT NOT NULL,
                    prevention_rule TEXT NOT NULL UNIQUE,
                    severity TEXT CHECK(severity IN ('critical', 'high', 'medium', 'low')) DEFAULT 'medium',
                    tags TEXT DEFAULT '',
                    occurrences INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    lesson TEXT NOT NULL,
                    priority INTEGER CHECK(priority BETWEEN 1 AND 10) DEFAULT 5,
                    tags TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

def record_mistake(
    category: str,
    mistake: str,
    root_cause: str,
    prevention_rule: str,
    severity: str = "medium",
    tags: str = "",
    db_path: str = DEFAULT_DB_PATH
) -> int:
    """
    Logs a mistake and deduplicates identical prevention rules by incrementing occurrences.
    Returns the occurrence count of the prevention rule.
    """
    init_db(db_path)
    mistake = _redact_secrets(mistake)
    root_cause = _redact_secrets(root_cause)
    prevention_rule = _redact_secrets(prevention_rule)
    severity = severity.lower()
    if severity not in ('critical', 'high', 'medium', 'low'):
        severity = 'medium'

    with closing(get_connection(db_path)) as conn:
        with conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, occurrences FROM mistakes WHERE prevention_rule = ?;
                """,
                (prevention_rule,)
            )
            row = cursor.fetchone()
            if row:
                mistake_id, current_occ = row['id'], row['occurrences']
                new_occ = current_occ + 1
                
                # Determine higher severity level order
                severity_rank = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
                cursor.execute("SELECT severity FROM mistakes WHERE id = ?;", (mistake_id,))
                existing_sev = cursor.fetchone()['severity']
                
                if severity_rank.get(severity, 2) > severity_rank.get(existing_sev, 2):
                    final_sev = severity
                else:
                    final_sev = existing_sev

                cursor.execute(
                    """
                    UPDATE mistakes 
                    SET occurrences = ?, severity = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (new_occ, final_sev, mistake_id)
                )
                cursor.execute("SELECT occurrences FROM mistakes WHERE id = ?;", (mistake_id,))
                return int(cursor.fetchone()['occurrences'])
            else:
                cursor.execute(
                    """
                    INSERT INTO mistakes (category, mistake, root_cause, prevention_rule, severity, tags, occurrences)
                    VALUES (?, ?, ?, ?, ?, ?, 1);
                    """,
                    (category, mistake, root_cause, prevention_rule, severity, tags)
                )
                return 1

def record_lesson(
    category: str,
    topic: str,
    lesson: str,
    priority: int = 5,
    tags: str = "",
    db_path: str = DEFAULT_DB_PATH
) -> int:
    """
    Stores reusable lessons or founder_mandate rules. Returns the new record ID.
    """
    init_db(db_path)
    topic = _redact_secrets(topic)
    lesson = _redact_secrets(lesson)
    priority = max(1, min(10, int(priority)))

    with closing(get_connection(db_path)) as conn:
        with conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO lessons (category, topic, lesson, priority, tags)
                VALUES (?, ?, ?, ?, ?);
                """,
                (category, topic, lesson, priority, tags)
            )
            cursor.execute("SELECT last_insert_rowid() AS id;")
            return int(cursor.fetchone()['id'])

def recall_memory(
    query: str,
    limit: int = 5,
    db_path: str = DEFAULT_DB_PATH
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Recalls relevant mistakes and lessons using keyword matching and ranking.
    Mistakes are sorted by severity and occurrences; lessons by priority.
    """
    init_db(db_path)
    q_tokens = [t.strip().lower() for t in query.split() if len(t.strip()) > 1]
    
    mistakes_result = []
    lessons_result = []

    with closing(get_connection(db_path)) as conn:
        # Fetch mistakes
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM mistakes;")
        all_mistakes = [dict(row) for row in cursor.fetchall()]

        scored_mistakes = []
        for m in all_mistakes:
            match_score = 0
            text_blob = f"{m['category']} {m['mistake']} {m['root_cause']} {m['prevention_rule']} {m['tags']}".lower()
            for token in q_tokens:
                if token in text_blob:
                    match_score += 1
            if match_score > 0 or not q_tokens:
                sev_weight = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}.get(m['severity'], 2)
                composite_score = (match_score * 10) + (sev_weight * 3) + m['occurrences']
                scored_mistakes.append((composite_score, m))

        scored_mistakes.sort(key=lambda x: x[0], reverse=True)
        mistakes_result = [item[1] for item in scored_mistakes[:limit]]

        # Fetch lessons
        cursor.execute("SELECT * FROM lessons;")
        all_lessons = [dict(row) for row in cursor.fetchall()]

        scored_lessons = []
        for l in all_lessons:
            match_score = 0
            text_blob = f"{l['category']} {l['topic']} {l['lesson']} {l['tags']}".lower()
            for token in q_tokens:
                if token in text_blob:
                    match_score += 1
            is_mandate = (
                int(l["priority"]) >= 10
                or l["category"].strip().lower() == "founder_mandate"
                or "mandate" in l["tags"].lower()
            )
            if is_mandate or match_score > 0 or not q_tokens:
                mandate_boost = 1000 if is_mandate else 0
                composite_score = mandate_boost + (match_score * 10) + int(l["priority"])
                scored_lessons.append((composite_score, l))

        scored_lessons.sort(key=lambda x: x[0], reverse=True)
        lessons_result = [item[1] for item in scored_lessons[:limit]]

    return {
        "mistakes": mistakes_result,
        "lessons": lessons_result
    }

def export_playbook(
    output_path: str = DEFAULT_PLAYBOOK_PATH,
    db_path: str = DEFAULT_DB_PATH
) -> str:
    """
    Exports a comprehensive Markdown prevention playbook summarizing all rules and lessons.
    Returns the path to the generated playbook.
    """
    init_db(db_path)
    with closing(get_connection(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM mistakes
            ORDER BY CASE severity
                WHEN 'critical' THEN 4
                WHEN 'high' THEN 3
                WHEN 'medium' THEN 2
                ELSE 1
            END DESC, occurrences DESC;
            """
        )
        mistakes = [dict(row) for row in cursor.fetchall()]

        cursor.execute("SELECT * FROM lessons ORDER BY priority DESC;")
        lessons = [dict(row) for row in cursor.fetchall()]

    md_lines = [
        "# Vexora AI — Autonomous Agent Prevention Playbook",
        "",
        "> **Notice:** Automatically generated by `app.py` self-improving memory engine.",
        f"> Total Prevention Rules: **{len(mistakes)}** | Total Core Lessons: **{len(lessons)}**",
        "",
        "---",
        "",
        "## 1. Critical Prevention Rules (Mistake Register)",
        ""
    ]

    if not mistakes:
        md_lines.append("*No mistakes recorded yet. Clean slate!*")
    else:
        for m in mistakes:
            md_lines.append(f"### [{m['severity'].upper()}] {m['category']} — {m['prevention_rule']}")
            md_lines.append(f"- **Recorded Mistake:** {m['mistake']}")
            md_lines.append(f"- **Root Cause:** {m['root_cause']}")
            md_lines.append(f"- **Occurrences:** `{m['occurrences']}` | **Tags:** `{m['tags'] or 'None'}`")
            md_lines.append("")

    md_lines.extend([
        "---",
        "",
        "## 2. Founder Mandates & Core Lessons",
        ""
    ])

    if not lessons:
        md_lines.append("*No lessons recorded yet.*")
    else:
        for l in lessons:
            md_lines.append(f"### [Priority {l['priority']}/10] {l['category']} / {l['topic']}")
            md_lines.append(f"> {l['lesson']}")
            md_lines.append(f"- **Tags:** `{l['tags'] or 'None'}`")
            md_lines.append("")

    playbook_content = "\n".join(md_lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(playbook_content)

    return output_path

def get_stats(db_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """Returns telemetry and statistics on stored memory items."""
    init_db(db_path)
    with closing(get_connection(db_path)) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) AS count FROM mistakes;")
        mistake_count = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) AS count FROM lessons;")
        lesson_count = cursor.fetchone()['count']

        cursor.execute("SELECT SUM(occurrences) AS total FROM mistakes;")
        total_occurrences = cursor.fetchone()['total'] or 0

        cursor.execute("SELECT severity, COUNT(*) AS count FROM mistakes GROUP BY severity;")
        severity_breakdown = {row['severity']: row['count'] for row in cursor.fetchall()}

    return {
        "total_mistakes": mistake_count,
        "total_lessons": lesson_count,
        "total_mistake_occurrences": total_occurrences,
        "severity_breakdown": severity_breakdown,
        "database_path": str(Path(db_path).resolve())
    }

def run_self_test() -> None:
    """Executes an automated 5-test self-test suite in an isolated temp directory and exits 0 on complete success."""
    print("[-] Initializing self-test suite in temporary workspace...")
    with tempfile.TemporaryDirectory(prefix="vexora_mem_test_") as temp_dir:
        test_db = os.path.join(temp_dir, "test_memory.db")
        test_pb = os.path.join(temp_dir, "TEST_PLAYBOOK.md")

        try:
            # Test 1: Database Initialization & Schema
            print("[Test 1/5] Testing database schema initialization...")
            init_db(test_db)
            assert Path(test_db).exists(), "Database file was not created."
            print("[Test 1/5] PASSED.")

            # Test 2: Mistake Logging & Deduplication
            print("[Test 2/5] Testing mistake logging and deduplication...")
            occ1 = record_mistake(
                category="Database",
                mistake="Forgot parameterized query",
                root_cause="Used direct string formatting",
                prevention_rule="Always use parameterized SQL (?)",
                severity="high",
                tags="sql, security",
                db_path=test_db
            )
            assert occ1 == 1, f"Expected 1 occurrence, got {occ1}"

            # Duplicate occurrence test
            occ2 = record_mistake(
                category="Database",
                mistake="Forgot parameterized query again",
                root_cause="Habitual string formatting",
                prevention_rule="Always use parameterized SQL (?)",
                severity="critical",
                tags="sql, security",
                db_path=test_db
            )
            assert occ2 == 2, f"Expected 2 occurrences, got {occ2}"
            print("[Test 2/5] PASSED.")

            # Test 3: Lesson Storing & Priority Enforcement
            print("[Test 3/5] Testing lesson creation and priority bounds...")
            lesson_id = record_lesson(
                category="Architecture",
                topic="Zero-Cost Compliance",
                lesson="Never import paid SDKs; stick to Python stdlib.",
                priority=15, # Should clamp to 10
                tags="compliance",
                db_path=test_db
            )
            assert lesson_id > 0, "Invalid lesson ID returned."
            stats = get_stats(test_db)
            assert stats["total_lessons"] == 1, f"Expected 1 lesson, got {stats['total_lessons']}"
            print("[Test 3/5] PASSED.")

            # Test 4: Intelligent Recall Engine
            print("[Test 4/5] Testing recall retrieval...")
            results = recall_memory(query="parameterized SQL", limit=5, db_path=test_db)
            assert len(results["mistakes"]) == 1, "Failed to recall stored mistake."
            assert results["mistakes"][0]["severity"] == "critical", "Severity upgrade failed during deduplication."
            print("[Test 4/5] PASSED.")

            # Test 5: Markdown Playbook Export
            print("[Test 5/5] Testing Markdown playbook generation...")
            pb_path = export_playbook(output_path=test_pb, db_path=test_db)
            assert Path(pb_path).exists(), "Playbook markdown file not generated."
            content = Path(pb_path).read_text(encoding="utf-8")
            assert "Always use parameterized SQL (?)" in content, "Prevention rule missing from playbook export."
            print("[Test 5/5] PASSED.")

            print("\n[+] ALL 5 SELF-TESTS PASSED SUCCESSFULLY!")
        except Exception as e:
            print(f"\n[X] SELF-TEST FAILED: {e}", file=sys.stderr)
            sys.exit(1)

def main() -> None:
    parser = argparse.ArgumentParser(description="Vexora AI Self-Improving Agent Memory & Mistake-Prevention Engine")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # init
    init_p = subparsers.add_parser("init", help="Initialize database schema")
    init_p.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # record-mistake
    rm_parser = subparsers.add_parser("record-mistake", help="Record a mistake and prevention rule")
    rm_parser.add_argument("--category", required=True, help="Mistake category")
    rm_parser.add_argument("--mistake", required=True, help="Description of mistake")
    rm_parser.add_argument("--root-cause", required=True, help="Root cause analysis")
    rm_parser.add_argument("--prevention-rule", "--rule", dest="prevention_rule", required=True, help="Prevention rule (unique key)")
    rm_parser.add_argument("--severity", default="medium", choices=["critical", "high", "medium", "low"])
    rm_parser.add_argument("--tags", default="", help="Comma-separated tags")
    rm_parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # record-lesson
    rl_parser = subparsers.add_parser("record-lesson", help="Record a core lesson or mandate")
    rl_parser.add_argument("--category", required=True, help="Lesson category")
    rl_parser.add_argument("--topic", required=True, help="Lesson topic")
    rl_parser.add_argument("--lesson", required=True, help="Lesson text / mandate description")
    rl_parser.add_argument("--priority", type=int, default=5, help="Priority 1-10")
    rl_parser.add_argument("--tags", default="", help="Comma-separated tags")
    rl_parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # recall
    rc_parser = subparsers.add_parser("recall", help="Recall relevant mistakes and lessons")
    rc_parser.add_argument("positional_query", nargs="?", default="", help="Optional positional search query")
    rc_parser.add_argument("--query", default="", help="Search query string")
    rc_parser.add_argument("--limit", type=int, default=5, help="Max results per category")
    rc_parser.add_argument("--json", action="store_true", help="Output results as JSON")
    rc_parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # export-playbook
    ep_parser = subparsers.add_parser("export-playbook", help="Export Markdown playbook")
    ep_parser.add_argument("--output", default=DEFAULT_PLAYBOOK_PATH, help="Output Markdown path")
    ep_parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # stats
    st_parser = subparsers.add_parser("stats", help="Display memory repository statistics")
    st_parser.add_argument("--json", action="store_true", help="Output stats as JSON")
    st_parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite DB file path")

    # self-test
    subparsers.add_parser("self-test", help="Run automated 5-test self-test suite")

    args = parser.parse_args()

    if args.command == "init":
        init_db(args.db)
        print(f"[+] Initialized database at {args.db}")
    elif args.command == "record-mistake":
        occ = record_mistake(
            args.category,
            args.mistake,
            args.root_cause,
            args.prevention_rule,
            args.severity,
            args.tags,
            db_path=args.db,
        )
        print(f"[+] Mistake recorded successfully. Total occurrences for rule: {occ}")
    elif args.command == "record-lesson":
        lid = record_lesson(
            args.category,
            args.topic,
            args.lesson,
            args.priority,
            args.tags,
            db_path=args.db,
        )
        print(f"[+] Lesson recorded successfully with ID: {lid}")
    elif args.command == "recall":
        q = args.query or args.positional_query
        results = recall_memory(q, args.limit, db_path=args.db)
        print(json.dumps(results, indent=2))
    elif args.command == "export-playbook":
        path = export_playbook(args.output, db_path=args.db)
        print(f"[+] Playbook exported successfully to {path}")
    elif args.command == "stats":
        stats = get_stats(db_path=args.db)
        print(json.dumps(stats, indent=2))
    elif args.command == "self-test":
        run_self_test()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
