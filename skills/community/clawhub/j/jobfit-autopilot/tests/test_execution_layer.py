from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobfit_memory.application_execution import default_router, finalize_submission, manual_login_bootstrap, process_queue, resume_application, start_user_assisted_session
from jobfit_memory.application_prep import prepare_application
from jobfit_memory.browser_sessions import DEDICATED_PROFILE, manual_login_chrome_arguments, runtime_chrome_arguments, validate_page_identity
from jobfit_memory.feishu_apply_adapter import FeishuApplyAdapter
from jobfit_memory.ats_required_audit import audit_required_fields
from jobfit_memory.legacy_feishu_filler import build_fill_plan
from jobfit_memory.legacy_feishu_profile import audit_canonical_sections, build_canonical_form_profile
from jobfit_memory.live_test import confirm_first_live_submission
from jobfit_memory.pre_submit_gate import run_pre_submit_gate
from jobfit_memory.resume_artifacts import RegisteredResumeProvider
from jobfit_memory.storage import application_record, update_application_state


class ExecutionLayerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "memory.db"
        self.resume = self.root / "resume.pdf"
        self.resume.write_bytes(b"anonymous-pdf-content")
        self.registry = self.root / "resume_registry.json"
        self.provider = RegisteredResumeProvider(self.registry, self.root / "applications")
        self.provider.register_resume("A", self.resume, "anonymous A")
        self.policy = self.root / "policy.yaml"
        self.policy.write_text("target_cities: [北京]\ngraduation_year: 2027\ntarget_directions: [Agent]\nauto_apply_grades: [S, A]\ndaily_limit: 5\ncompany_blacklist: []\njob_blacklist: []\ndegree_eligibility: 本科及以上\ndry_run: false\nauto_submit: true\n", encoding="utf-8")
        self.profile = json.loads((ROOT / "examples" / "sample_agent_profile.json").read_text(encoding="utf-8"))
        self.profile["target_cities"] = ["北京"]
        self.job = json.loads((ROOT / "examples" / "sample_agent_job.json").read_text(encoding="utf-8"))
        self.job.update({"source": "feishu", "source_job_id": "execution-agent", "official_url": "https://hr-jobs.sensetime.com/edu/position/execution-agent/detail"})
        self.prepared = prepare_application(self.job, self.profile, self.database, policy_path=self.policy, application_root=self.root / "applications", resume_provider=self.provider)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def gate(self, **overrides: object) -> dict:
        context = {"database": str(self.database), "profile": self.profile,
                   "manifest_path": str(Path(self.prepared["application_dir"]) / "application_manifest.json"),
                   "job": self.job, "job_active": True, "required_fields": ["name", "email"],
                   "completed_fields": ["name", "email"], "validation_errors": [], "unresolved_sensitive_fields": [],
                   "unconfirmed_declarations": [], "captcha_blocked": False, "policy_path": self.policy,
                   "ats_required_field_audit": {"status": "PASS", "blocked_fields": [], "needs_user_input": []},
                   "canonical_field_audit": {"status": "PASS", "blocked_fields": []}, "field_review_confirmed": True}
        context.update(overrides)
        return run_pre_submit_gate(self.prepared["manifest"], context)

    def test_auto_submit_false_never_clicks(self) -> None:
        self.prepared["manifest"]["dry_run"] = True
        result = FeishuApplyAdapter().submit(self.prepared["manifest"])
        self.assertEqual(result["status"], "paused")

    def test_manual_first_live_gate_can_be_ready_while_batch_auto_submit_is_disabled(self) -> None:
        manual_policy = self.root / "manual-policy.yaml"
        manual_policy.write_text(self.policy.read_text(encoding="utf-8").replace("auto_submit: true", "auto_submit: false"), encoding="utf-8")
        result = self.gate(policy_path=manual_policy, manual_confirmation_mode=True)
        self.assertEqual(result["status"], "READY")
        self.assertTrue(result["manual_confirmation_required"])

    def test_required_field_empty_blocks(self) -> None:
        result = self.gate(completed_fields=["name"])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("required_fields_completed", result["reasons"])

    def test_resume_hash_mismatch_blocks(self) -> None:
        self.prepared["manifest"]["resume_artifact"]["profile_resume_hash"] = "wrong"
        result = self.gate()
        self.assertIn("resume_profile_hash", result["reasons"])

    def test_already_applied_blocks(self) -> None:
        update_application_state(self.database, self.prepared["analysis"]["analysis_id"], "applied")
        result = self.gate()
        self.assertIn("not_duplicate_application", result["reasons"])

    def test_captcha_blocks_gate(self) -> None:
        result = self.gate(captcha_blocked=True, captcha_detail="短信验证码")
        self.assertIn("no_captcha_blocker", result["reasons"])

    def test_missing_canonical_audit_blocks_gate(self) -> None:
        result = self.gate(canonical_field_audit={}, field_review_confirmed=False)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("canonical_field_audit", result["reasons"])
        self.assertIn("user_field_review_confirmed", result["reasons"])

    def test_missing_ats_required_audit_blocks_gate(self) -> None:
        result = self.gate(ats_required_field_audit={})
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("ats_required_field_audit", result["reasons"])

    def test_ats_required_audit_keeps_unmapped_required_fields_visible(self) -> None:
        canonical = {"sections": {
            "project": {"entries": [{"项目角色": "开发"}, {"项目角色": "开发"}, {"项目角色": "开发"}]},
            "education": {"entries": [{"结束时间": "2027-06"}]},
            "language": {"entries": [{"掌握程度": "passed"}]},
        }}
        fields = [
            {"section": "project", "index": 0, "label": "项目角色", "display": "项目1·项目角色", "required": True, "actual": ""},
            {"section": "project", "index": 1, "label": "项目角色", "display": "项目2·项目角色", "required": True, "actual": ""},
            {"section": "project", "index": 2, "label": "项目角色", "display": "项目3·项目角色", "required": True, "actual": ""},
            {"section": "education", "index": 0, "label": "结束时间", "display": "教育·结束时间", "required": True, "actual": ""},
            {"section": "language", "index": 0, "label": "精通程度", "display": "语言·精通程度", "required": True, "actual": ""},
            {"label": "意向城市", "required": True, "actual": ""},
            {"label": "性别", "required": True, "actual": "", "validation_error": True},
        ]
        audit = audit_required_fields(canonical, fields)
        self.assertEqual(audit["status"], "BLOCKED_NEED_USER_INPUT")
        statuses = {row["field"]: row["status"] for row in audit["rows"]}
        self.assertEqual(statuses["项目1·项目角色"], "MISMATCH")
        self.assertEqual(statuses["教育·结束时间"], "MISMATCH")
        self.assertEqual(statuses["语言·精通程度"], "NEED_USER_INPUT")
        self.assertEqual(statuses["意向城市"], "NEED_USER_INPUT")
        self.assertEqual(statuses["性别"], "NEED_USER_INPUT")

    def test_stale_pre_regression_ready_state_cannot_submit(self) -> None:
        stale = {"status": "WAITING_FOR_USER_CONFIRMATION", "field_review_confirmed": False,
                 "canonical_field_audit": {"status": "PASS"}}
        with patch("jobfit_memory.live_test._load_readiness", return_value=stale):
            result = confirm_first_live_submission("确认提交", self.database)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "field_review_not_confirmed")

    def test_unexpected_internship_blocks_even_when_required_fields_are_complete(self) -> None:
        result = self.gate(canonical_field_audit={
            "status": "BLOCKED_UNEXPECTED_CONTENT", "blocked_fields": ["unexpected_internship"],
        })
        self.assertEqual(result["status"], "BLOCKED_UNEXPECTED_CONTENT")
        self.assertIn("no_unexpected_content", result["reasons"])

    def test_canonical_audit_rejects_non_empty_internship_for_candidate_without_internships(self) -> None:
        canonical = {
            "sections": {
                "education": {"entries": []}, "internship": {"entries": []}, "work": {"entries": []},
                "project": {"entries": [{"项目名称": "匿名 Agent 项目"}]},
                "language": {"entries": [{"外语种类": "英语", "证书名称（技能名称）": "CET-4", "掌握程度": "passed"}]},
                "computer": {"entries": []}, "awards": {"entries": []},
                "basic": {"values": {}}, "self": {"values": {"自我评价": "匿名候选人已确认内容"}},
            }
        }
        actual = {
            "education": {"entries": []}, "internship": {"entries": [{"公司名称": "知乎内容"}]}, "work": {"entries": []},
            "project": {"entries": [{"项目名称": "匿名 Agent 项目"}], "form_labels": ["项目名称"]},
            "language": {"entries": [{"外语种类": "英语", "证书名称（技能名称）": "CET-4", "掌握程度": "passed"}], "form_labels": ["语言", "证书名称（技能名称）", "掌握程度"]},
            "computer": {"entries": []}, "awards": {"entries": []},
            "basic": {"values": {}}, "self": {"values": {"自我评价": "匿名候选人已确认内容"}, "form_labels": ["自我评价"]},
        }
        audit = audit_canonical_sections(canonical, actual)
        self.assertEqual(audit["status"], "BLOCKED_UNEXPECTED_CONTENT")
        self.assertIn("unexpected_internship", audit["blocked_fields"])
        rows = {(row.get("section"), row.get("field")): row["status"] for row in audit["rows"]}
        self.assertEqual(rows[("project", "项目名称")], "MATCH")
        self.assertEqual(rows[("language", "证书名称（技能名称）")], "MATCH")
        self.assertEqual(rows[("self", "自我评价")], "MATCH")

    def test_untrusted_ats_prefill_cannot_replace_canonical_python_or_project_facts(self) -> None:
        fixture = json.loads((ROOT / "tests" / "fixtures" / "sensetime_atsx_unexpected_internship.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture["expected_gate_status"], "BLOCKED_UNEXPECTED_CONTENT")
        canonical = {
            "sections": {
                "education": {"entries": []}, "internship": {"entries": []}, "work": {"entries": []},
                "project": {"entries": [{"项目名称": "匿名真实项目"}]}, "language": {"entries": []},
                "computer": {"entries": [{"证书名称（技能名称）": "Python", "掌握程度": "基础"}]}, "awards": {"entries": []},
                "basic": {"values": {}}, "self": {"values": {}},
            }
        }
        # Simulates an ATS parser putting a real-text item into the wrong
        # section and upgrading a level.  It is compared, never trusted.
        actual = {
            "education": {"entries": []}, "internship": {"entries": [{"公司名称": "知乎内容"}]}, "work": {"entries": []},
            "project": {"entries": [{"项目名称": "匿名真实项目"}], "form_labels": ["项目名称"]}, "language": {"entries": []},
            "computer": {"entries": [{"证书名称（技能名称）": "Python", "掌握程度": "熟练"}], "form_labels": ["证书名称（技能名称）", "掌握程度"]}, "awards": {"entries": []},
            "basic": {"values": {}}, "self": {"values": {}},
        }
        audit = audit_canonical_sections(canonical, actual)
        self.assertEqual(audit["status"], "BLOCKED_UNEXPECTED_CONTENT")
        self.assertIn("unexpected_internship", audit["blocked_fields"])
        self.assertIn("computer.0.掌握程度", audit["blocked_fields"])

    def test_canonical_plan_never_adds_empty_experience_sections(self) -> None:
        canonical = {"sections": {key: {"entries": []} for key in ("education", "internship", "work", "project", "language", "computer", "awards")}}
        canonical["sections"].update({"basic": {"values": {}}, "self": {"values": {}}})
        plan = {row["section"]: row for row in build_fill_plan(canonical)}
        self.assertFalse(plan["internship"]["allow_add"])
        self.assertFalse(plan["work"]["allow_add"])
        self.assertFalse(plan["awards"]["allow_add"])

    def test_legacy_profile_is_the_form_fact_source_and_keeps_empty_sections_empty(self) -> None:
        legacy = self.root / "anonymous_profile_B.json"
        legacy.write_text(json.dumps({"profileV2": {"sections": {
            "basic": {"values": {"姓名": "匿名候选人"}},
            "education": {"items": [{"values": {"学校": "匿名大学"}}]},
            "internship": {"items": []}, "work": {"items": []}, "awards": {"items": []},
            "project": {"items": [{"values": {"项目名称": "匿名真实项目"}}]},
            "language": {"items": [{"values": {"外语种类": "英语", "证书名称（技能名称）": "CET-4", "掌握程度": "passed"}}]},
            "computer": {"items": [{"values": {"证书名称（技能名称）": "Python", "掌握程度": "基础"}}]},
            "self": {"values": {"自我评价": "匿名候选人确认的评价"}},
        }}}), encoding="utf-8")
        canonical = build_canonical_form_profile({"projects": [{"name": "不应覆盖旧档案"}]}, "B", profile_path=legacy)
        self.assertEqual(canonical["sections"]["internship"]["expected_count"], 0)
        self.assertEqual(canonical["sections"]["project"]["entries"][0]["项目名称"], "匿名真实项目")
        self.assertEqual(canonical["sections"]["language"]["entries"][0]["证书名称（技能名称）"], "CET-4")
        self.assertEqual(canonical["sections"]["computer"]["entries"][0]["掌握程度"], "基础")
        self.assertEqual(canonical["sections"]["self"]["values"]["自我评价"], "匿名候选人确认的评价")

    def test_paused_application_resumes_without_new_analysis(self) -> None:
        analysis_id = self.prepared["analysis"]["analysis_id"]
        update_application_state(self.database, analysis_id, "paused_need_user", "captcha", {"stage": "ensure_login", "page_url": self.job["official_url"]})
        result = resume_application(self.prepared["manifest"], self.profile, self.database, {"captcha_blocked": False})
        self.assertEqual(result["status"], "resumed")
        self.assertEqual(result["resume_from_stage"], "ensure_login")

    def test_only_verified_success_writes_applied(self) -> None:
        blocked = finalize_submission(self.database, self.prepared["manifest"], {"status": "BLOCKED", "signals": []})
        self.assertEqual(blocked["status"], "BLOCKED")
        applied = finalize_submission(self.database, self.prepared["manifest"], {"status": "verified", "signals": ["申请成功"]})
        self.assertEqual(applied["status"], "applied")
        self.assertEqual(applied["audit"]["event"], "submission_verified")

    def test_router_selects_feishu_beisen_and_unsupported(self) -> None:
        router = default_router()
        self.assertEqual(router.route(self.prepared["manifest"]).name, "feishu")
        self.assertEqual(router.route({"official_url": "https://career.naura.com/campus/detail?jobAdId=x"}).name, "beisen")
        self.assertEqual(router.route({"official_url": "https://example.invalid/job"}).name, "unsupported")

    def test_runtime_validates_actual_playwright_page_url_not_desktop_state(self) -> None:
        target = "https://hr-jobs.sensetime.com/edu/position/7660078186973202731/detail"
        apply_page = "https://hr-jobs.sensetime.com/edu/resume/7660078186973202731/apply"
        verified = validate_page_identity(apply_page, target, "7660078186973202731")
        self.assertEqual(verified["status"], "verified")
        login_redirect = validate_page_identity(
            "https://hr-jobs.sensetime.com/edu/login?redirect_path=%2Fresume%2F7660078186973202731%2Fapply",
            target, "7660078186973202731",
        )
        self.assertEqual(login_redirect["status"], "verified")
        self.assertEqual(login_redirect["page_kind"], "login_redirect")
        wrong_job = validate_page_identity("https://hr-jobs.sensetime.com/edu/resume/other/apply", target, "7660078186973202731")
        self.assertEqual(wrong_job["status"], "BLOCKED")

    def test_feishu_adapter_launches_runtime_owned_verified_session(self) -> None:
        adapter = FeishuApplyAdapter()
        session = {
            "session_id": "session-1", "company": "匿名公司", "job_id": "execution-agent",
            "target_url": self.job["official_url"], "current_url": self.job["official_url"],
            "adapter": "feishu", "stage": "open_job", "pause_reason": "", "profile_directory": "private",
            "page_identity": {"status": "verified", "host_ok": True, "job_id_ok": True},
        }
        with patch("jobfit_memory.feishu_apply_adapter.open_dedicated_session", return_value=session) as launcher:
            result = adapter.launch_runtime_session(self.prepared["manifest"], self.prepared["analysis"]["analysis_id"])
        self.assertEqual(result["page_identity"]["status"], "verified")
        launcher.assert_called_once()

    def test_login_session_check_uses_page_state_without_reading_cookies(self) -> None:
        class Body:
            def __init__(self, text: str) -> None: self.text = text
            def inner_text(self, timeout: int = 0) -> str: return self.text
        class Page:
            def __init__(self, url: str, text: str) -> None: self.url, self.text = url, text
            def locator(self, _selector: str) -> Body: return Body(self.text)
        manifest = {
            "job_id": "7660078186973202731", "source": "feishu",
            "official_url": "https://hr-jobs.sensetime.com/edu/position/7660078186973202731/detail",
        }
        adapter = FeishuApplyAdapter()
        login_page = Page("https://hr-jobs.sensetime.com/edu/login?redirect_path=%2Fresume%2F7660078186973202731%2Fapply", "登录 获取验证码")
        self.assertEqual(adapter.check_login_session_on_page(login_page, manifest)["status"], "NEED_USER_LOGIN")
        valid_page = Page("https://hr-jobs.sensetime.com/edu/resume/7660078186973202731/apply", "申请信息")
        self.assertEqual(adapter.check_login_session_on_page(valid_page, manifest)["status"], "VALID")

    def test_start_session_persists_runtime_metadata_without_existing_chrome(self) -> None:
        session = {
            "session_id": "session-2", "company": "匿名公司", "job_id": "execution-agent",
            "target_url": self.job["official_url"], "current_url": self.job["official_url"],
            "adapter": "feishu", "stage": "open_job", "pause_reason": "", "profile_directory": "private",
            "page_identity": {"status": "verified"},
        }
        with patch.object(FeishuApplyAdapter, "launch_runtime_session", return_value=session):
            result = start_user_assisted_session(self.prepared["manifest"], self.database)
        self.assertEqual(result["runtime_status"], "NEED_USER_LOGIN")
        self.assertEqual(result["memory"]["context"]["application_session"]["job_id"], "execution-agent")

    def test_bootstrap_uses_loopback_cdp_and_no_unsafe_browser_flags(self) -> None:
        args = runtime_chrome_arguments(9222)
        self.assertIn("--remote-debugging-address=127.0.0.1", args)
        self.assertIn("--remote-debugging-port=9222", args)
        self.assertIn(f"--user-data-dir={DEDICATED_PROFILE}", args)
        self.assertFalse(any("no-sandbox" in arg or "stealth" in arg or "user-agent" in arg for arg in args))

    def test_manual_login_bootstrap_uses_same_profile_without_cdp(self) -> None:
        args = manual_login_chrome_arguments(DEDICATED_PROFILE)
        self.assertEqual(args, [f"--user-data-dir={DEDICATED_PROFILE}"])
        bootstrap = {
            "bootstrap_id": "manual-1", "company": "匿名公司", "job_id": "execution-agent",
            "target_url": self.job["official_url"], "profile_directory": str(DEDICATED_PROFILE),
            "process_id": 123, "browser_mode": "manual_login", "launch_arguments": args,
            "runtime_attached": False,
        }
        with patch("jobfit_memory.application_execution.open_manual_login_bootstrap", return_value=bootstrap):
            result = manual_login_bootstrap(self.prepared["manifest"], self.database)
        self.assertEqual(result["runtime_status"], "NEED_USER_LOGIN")
        self.assertFalse(result["bootstrap"]["runtime_attached"])
        self.assertEqual(result["memory"]["context"]["application_session"]["browser_mode"], "manual_login")

    def test_queue_continues_after_paused_job(self) -> None:
        first, second = dict(self.job), dict(self.job)
        first["source_job_id"], second["source_job_id"] = "queue-one", "queue-two"
        queue_provider = RegisteredResumeProvider(self.registry, self.root / "queue")
        result = process_queue([first, second], self.profile, self.database,
                               lambda job, profile, db: prepare_application(job, profile, db, application_root=self.root / "queue", resume_provider=queue_provider))
        self.assertEqual(len(result["items"]), 2)
        self.assertTrue(result["continued_after_pause"])


if __name__ == "__main__":
    unittest.main()
