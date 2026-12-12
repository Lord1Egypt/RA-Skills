from __future__ import annotations

from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.storage import initialize_database  # noqa: E402


class StorageTests(unittest.TestCase):
    def test_initializes_all_memory_tables(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database = initialize_database(Path(temp_dir) / "memory.db")
            connection = sqlite3.connect(database)
            try:
                names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            finally:
                connection.close()
        self.assertTrue({"jobs", "analyses", "applications", "feedback"}.issubset(names))

    def test_migrates_a_phase_one_analysis_table_without_deleting_rows(self) -> None:
        phase_one_schema = """
        CREATE TABLE analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL,
            profile_version TEXT NOT NULL, candidate_fit_score INTEGER,
            resume_fit_score INTEGER, job_grade TEXT, recommended_resume TEXT,
            strengths TEXT, gaps TEXT, risks TEXT, optimization_advice TEXT,
            created_at TEXT
        );
        INSERT INTO analyses (job_id, profile_version) VALUES (1, 'old-profile');
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "phase-one.db"
            connection = sqlite3.connect(database)
            try:
                connection.executescript(phase_one_schema)
                connection.commit()
            finally:
                connection.close()
            initialize_database(database)
            connection = sqlite3.connect(database)
            try:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(analyses)")}
                old_row = connection.execute("SELECT profile_version FROM analyses WHERE id=1").fetchone()
            finally:
                connection.close()
        self.assertTrue({"profile_hash", "resume_version", "resume_hash", "parent_analysis_id", "job_priority"}.issubset(columns))
        self.assertEqual(old_row[0], "old-profile")

    def test_migrates_legacy_jobs_before_creating_source_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "legacy-jobs.db"
            connection = sqlite3.connect(database)
            try:
                connection.executescript("""
                    CREATE TABLE jobs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, company TEXT NOT NULL,
                        job_title TEXT NOT NULL, jd_hash TEXT NOT NULL UNIQUE,
                        jd_text TEXT NOT NULL, direction TEXT, created_at TEXT
                    );
                """)
                connection.commit()
            finally:
                connection.close()
            initialize_database(database)
            connection = sqlite3.connect(database)
            try:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(jobs)")}
                indexes = {row[1] for row in connection.execute("PRAGMA index_list(jobs)")}
            finally:
                connection.close()
        self.assertTrue({"source", "source_job_id", "official_url"}.issubset(columns))
        self.assertIn("idx_jobs_source_job_id", indexes)
