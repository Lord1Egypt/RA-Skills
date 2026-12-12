import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobfit_memory.application_prep import prepare_application
from jobfit_memory.apply_router import ApplyRouter
from jobfit_memory.direction_recommendation import recommend_career_directions
from jobfit_memory.feishu_apply_adapter import FeishuApplyAdapter
from jobfit_memory.job_discovery import load_snapshot
from jobfit_memory.onboarding import build_candidate_career_profile
from jobfit_memory.resume_tailoring import compare_resume_versions
from jobfit_memory.analysis_service import analyze_candidate_and_resume
from jobfit_memory.resume_artifacts import RegisteredResumeProvider


class AutopilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads((ROOT / "examples" / "sample_agent_profile.json").read_text(encoding="utf-8"))
        cls.job = json.loads((ROOT / "examples" / "sample_agent_job.json").read_text(encoding="utf-8"))
        cls.job.update({"source": "feishu", "source_job_id": "anonymous-agent", "official_url": "https://hr-jobs.sensetime.com/edu/position/anonymous-agent/detail"})

    def test_onboarding_derives_known_facts_and_only_asks_for_city(self):
        career = build_candidate_career_profile(self.profile)
        self.assertFalse(career["ready_for_discovery"])
        self.assertEqual([item["field"] for item in career["missing_required_questions"]], ["target_cities"])

    def test_snapshot_is_normalized_and_direction_recommendation_is_auditable(self):
        discovered = load_snapshot(ROOT / "examples" / "feishu_jobs_snapshot.json")
        self.assertEqual(discovered["mode"], "snapshot")
        self.assertTrue(all({"source", "official_url", "jd_text"}.issubset(job) for job in discovered["jobs"]))
        recommendation = recommend_career_directions(self.profile, discovered["jobs"])
        self.assertEqual(recommendation["discovered_job_count"], 3)
        self.assertIn("Agent", [item["direction"] for item in recommendation["directions"]])

    def test_tailoring_does_not_change_candidate_fit_and_dry_run_stops_before_submit(self):
        before = analyze_candidate_and_resume(self.job, self.profile, "A")
        after = analyze_candidate_and_resume(self.job, self.profile, "B")
        comparison = compare_resume_versions(before, after)
        self.assertTrue(comparison["invariant_ok"])
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "memory.db"
            resume = Path(temporary) / "anonymous.pdf"
            resume.write_bytes(b"anonymous-pdf")
            provider = RegisteredResumeProvider(Path(temporary) / "registry.json", Path(temporary) / "applications")
            provider.register_resume("A", resume, "anonymous A")
            prepared = prepare_application(self.job, self.profile, database, application_root=Path(temporary) / "applications", resume_provider=provider)
            self.assertTrue((Path(prepared["application_dir"]) / "analysis.json").exists())
            self.assertEqual(prepared["memory"]["status"], "prepared")
            run = ApplyRouter([FeishuApplyAdapter()]).dry_run(prepared["manifest"], self.profile)
            submit = next(step for step in run["steps"] if step["step"] == "submit")
            self.assertEqual(submit["reason"], "dry_run_stops_before_submit")


if __name__ == "__main__":
    unittest.main()
