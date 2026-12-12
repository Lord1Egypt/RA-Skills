from __future__ import annotations

import copy
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.analysis_service import analyze_candidate_and_resume  # noqa: E402


def load_example(name: str) -> dict:
    return json.loads((PROJECT_ROOT / "examples" / name).read_text(encoding="utf-8"))


class PersistenceTests(unittest.TestCase):
    def test_schema_tracks_input_hashes_and_reanalysis_keeps_candidate_fit_stable(self) -> None:
        job, profile = load_example("sample_agent_job.json"), load_example("sample_agent_profile.json")
        with tempfile.TemporaryDirectory() as temp_dir:
            database = Path(temp_dir) / "memory.db"
            first = analyze_candidate_and_resume(job, profile, "A", database)
            improved_profile = copy.deepcopy(profile)
            improved_profile["resumes"]["A"]["summary"] = "使用 Python 和 LangChain 构建 Agent 工作流，实现工具调用、Prompt 设计与结果记录。"
            improved_profile["resumes"]["A"]["projects"][0]["facts"].append("实现工具调用并编写 Prompt 模板")
            second = analyze_candidate_and_resume(job, improved_profile, "A", database, first["analysis_id"])
            connection = sqlite3.connect(database)
            try:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(analyses)")}
                rows = connection.execute(
                    "SELECT profile_hash, resume_hash, parent_analysis_id FROM analyses ORDER BY id"
                ).fetchall()
            finally:
                connection.close()
        self.assertTrue({"profile_version", "profile_hash", "resume_version", "resume_hash", "parent_analysis_id", "created_at"}.issubset(columns))
        self.assertEqual(second["analysis_change"]["candidate_fit_change"], 0)
        self.assertGreater(second["analysis_change"]["resume_fit_change"], 0)
        self.assertEqual(rows[0][0], rows[1][0])
        self.assertNotEqual(rows[0][1], rows[1][1])
        self.assertEqual(rows[1][2], first["analysis_id"])
