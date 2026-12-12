from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.skill_actions import dispatch  # noqa: E402
from jobfit_memory.storage import career_summary  # noqa: E402


class _MockRuntime:
    def semantic_parse(self, _raw_job: dict, fallback: dict) -> dict:
        return fallback

    def explain(self, _result: dict) -> str:
        return "本地 mock 解释：仅以 Profile evidence 为准。"


class SkillActionTests(unittest.TestCase):
    def test_four_local_skill_actions_persist_and_summarize(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database = str(Path(temp_dir) / "memory.db")
            analyze = dispatch("analyze_job", {
                "job_file": "examples/sample_agent_job.json", "profile_file": "examples/sample_agent_profile.json",
                "resume_version": "A", "database": database,
            }, _MockRuntime())
            self.assertIn("score_breakdown", analyze)
            self.assertEqual(analyze["job_grade"], "A")
            applied = dispatch("record_application", {"analysis_id": analyze["analysis_id"], "database": database}, _MockRuntime())
            self.assertEqual(applied["status"], "applied")
            feedback = dispatch("record_feedback", {
                "analysis_id": analyze["analysis_id"], "stage": "interview", "feedback": "Python 和 Tool Calling 问得较深。",
                "interview_questions": ["如何实现工具调用？"], "database": database,
            }, _MockRuntime())
            self.assertEqual(feedback["stage"], "interview")
            summary = dispatch("career_summary", {"database": database}, _MockRuntime())
        self.assertEqual(summary["analyzed_job_count"], 1)
        self.assertEqual(summary["application_status"]["interview"], 1)
        self.assertIn("样本不足", summary["data_sufficiency"])
