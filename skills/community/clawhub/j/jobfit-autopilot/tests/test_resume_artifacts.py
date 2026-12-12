from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobfit_memory.application_prep import prepare_application
from jobfit_memory.live_test import prepare_first_live_test
from jobfit_memory.resume_artifacts import RegisteredResumeProvider


class ResumeArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.pdf = self.root / "A.pdf"
        self.pdf.write_bytes(b"anonymous-formal-resume")
        self.provider = RegisteredResumeProvider(self.root / "registry.json", self.root / "applications")
        self.profile = json.loads((ROOT / "examples" / "sample_agent_profile.json").read_text(encoding="utf-8"))
        self.job = json.loads((ROOT / "examples" / "sample_agent_job.json").read_text(encoding="utf-8"))

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_registered_file_is_hashed_and_detects_later_changes(self) -> None:
        registered = self.provider.register_resume("A", self.pdf, "anonymous A")
        self.assertTrue(registered["registered"])
        self.assertTrue(self.provider.verify_hash("A")["valid"])
        self.pdf.write_bytes(b"changed-after-registration")
        self.assertFalse(self.provider.verify_hash("A")["valid"])
        with self.assertRaisesRegex(ValueError, "registered_hash_mismatch"):
            self.provider.get_resume("A")

    def test_manifest_accepts_only_registered_resume_and_marks_markdown_as_draft(self) -> None:
        self.provider.register_resume("A", self.pdf, "anonymous A")
        prepared = prepare_application(self.job, self.profile, self.root / "memory.db", "A", application_root=self.root / "applications", resume_provider=self.provider)
        manifest = prepared["manifest"]
        self.assertTrue(manifest["resume_artifact"]["registered"])
        self.assertEqual(manifest["recommended_resume"], "A")
        self.assertIsNone(manifest["uploaded_resume"])
        self.assertTrue(manifest["tailored_resume_available"])
        self.assertFalse(manifest["tailored_resume_artifact"]["uploadable"])

    def test_live_readiness_stops_before_browser_without_private_profile_or_registered_a(self) -> None:
        readiness_file = self.root / "LIVE_TEST_READINESS.json"
        with patch("jobfit_memory.live_test.READINESS_PATH", readiness_file), patch(
            "jobfit_memory.live_test.FeishuApplyAdapter.open_job",
            return_value={"status": "opened", "page_title": "public job page"},
        ):
            readiness = prepare_first_live_test(
                job_id="7660078186973202731", profile=None, database=self.root / "memory.db",
                registry_path=self.root / "registry.json",
            )
        self.assertEqual(readiness["status"], "WAITING_FOR_USER_LIVE_TEST")
        self.assertIn("private_candidate_profile", readiness["unresolved_fields"])
        self.assertIn("registered_resume_A", readiness["unresolved_fields"])
        self.assertTrue(readiness_file.is_file())


if __name__ == "__main__":
    unittest.main()
