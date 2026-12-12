from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.analysis_service import analyze_candidate_and_resume  # noqa: E402
from jobfit_memory.candidate_match import evaluate_candidate_job_fit  # noqa: E402
from jobfit_memory.jd_analyzer import analyze_job  # noqa: E402
from jobfit_memory.optimizer import generate_optimization_advice  # noqa: E402
from jobfit_memory.resume_match import evaluate_resume_presentation  # noqa: E402


def load_example(name: str) -> dict:
    return json.loads((PROJECT_ROOT / "examples" / name).read_text(encoding="utf-8"))


class CandidateAndResumeMatchTests(unittest.TestCase):
    def test_case_a_agent_candidate_is_strong_but_resume_underrepresents_agent_evidence(self) -> None:
        result = analyze_candidate_and_resume(load_example("sample_agent_job.json"), load_example("sample_agent_profile.json"), "A")
        self.assertGreaterEqual(result["candidate_match"]["candidate_job_fit_score"], 80)
        self.assertGreaterEqual(result["resume_match"]["resume_fit_score"], 40)
        self.assertLess(result["resume_match"]["resume_fit_score"], result["candidate_match"]["candidate_job_fit_score"])
        self.assertEqual(result["resume_match"]["recommended_resume"], "A")
        self.assertTrue(any(item["type"] == "emphasize" and "Agent" in item["target"] for item in result["optimization_advice"]))

    def test_case_b_basic_python_is_partial_and_cannot_be_optimized_to_proficient(self) -> None:
        raw_job = {
            "company": "匿名公司", "job_title": "Python 工程师", "city": "北京", "degree_requirement": "本科及以上",
            "cycle": "2027届正式校招",
            "jd_text": "1、负责 Python 服务开发与测试。1、本科及以上学历。2、熟练掌握 Python，具备扎实工程能力。",
        }
        profile = {
            "profile_version": "basic-python-v1", "education": [{"degree": "本科"}], "skills": ["Python"],
            "programming": {"languages": ["Python"], "level": "基础"}, "ai_capabilities": [], "projects": [],
            "target_directions": ["AI应用"],
            "resumes": {"A": {"skills": [{"name": "Python", "level": "熟练"}]}, "B": {"skills": []}},
        }
        structured = analyze_job(raw_job)
        candidate = evaluate_candidate_job_fit(structured, profile)
        self.assertTrue(any(item["requirement"] == "Python" for item in candidate["partial_matches"]))
        resume = evaluate_resume_presentation(profile, candidate, profile["resumes"]["A"], "A")
        advice = generate_optimization_advice(structured, candidate, resume, profile["resumes"]["A"])
        self.assertTrue(any(item["type"] == "weaken" and item["target"] == "Python" for item in advice))
        self.assertTrue(any(item["type"] == "keep" and "不要改写为“熟练”" in item["suggestion"] for item in advice))

    def test_case_c_cv_pretraining_job_remains_low_priority_and_low_fit(self) -> None:
        raw_job = {
            "company": "匿名研究团队", "job_title": "计算机视觉预训练算法研究员", "city": "北京", "degree_requirement": "硕士及以上",
            "cycle": "2027届正式校招",
            "jd_text": "1、负责计算机视觉基模型预训练和强化学习算法研究。1、硕士及以上学历。2、熟练 Python、C++ 和深度学习框架。",
        }
        structured = analyze_job(raw_job)
        candidate = evaluate_candidate_job_fit(structured, load_example("sample_agent_profile.json"))
        self.assertEqual(structured["job_priority"]["grade"], "D")
        self.assertLess(candidate["candidate_job_fit_score"], 50)
