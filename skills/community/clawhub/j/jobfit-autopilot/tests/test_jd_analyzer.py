from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory import analyze_job  # noqa: E402
from jobfit_memory.job_priority import score_job_priority  # noqa: E402


class JobAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.job = json.loads((PROJECT_ROOT / "examples" / "sample_job.json").read_text(encoding="utf-8"))

    def test_returns_required_job_analysis_fields(self) -> None:
        result = analyze_job(self.job)
        self.assertEqual(result["job"]["company"], "商汤科技")
        self.assertTrue(result["responsibilities"])
        self.assertTrue(result["must_have"])
        self.assertIn("core_skills", result)
        self.assertEqual(result["job_direction"]["id"], "ai_test_eval")
        self.assertIn(result["job_priority"]["recommended_resume"], {"A", "B"})
        self.assertNotIn("candidate_job_fit_score", result)

    def test_title_override_keeps_test_jobs_in_test_direction(self) -> None:
        result = score_job_priority(
            title="测试工程师", jd_text="负责 Agent 工作流测试与自动化脚本。", location="北京",
            degree_requirement="本科及以上", cycle="2027届正式校招",
        )
        self.assertEqual(result["direction_id"], "ai_test_eval")
        self.assertEqual(result["normalized"]["city"], "北京")

    def test_missing_required_job_field_is_rejected(self) -> None:
        invalid = dict(self.job)
        invalid["jd_text"] = ""
        with self.assertRaises(ValueError):
            analyze_job(invalid)
