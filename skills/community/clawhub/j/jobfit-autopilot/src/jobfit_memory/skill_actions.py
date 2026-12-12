"""Public, local-only actions exposed by the JobFit Memory localhost server."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from .analysis_service import analyze_candidate_and_resume
from .application_prep import prepare_application
from .application_execution import bootstrap_login, default_router, manual_login_bootstrap, process_queue, resume_application, run_dry_application, start_user_assisted_session
from .browser_sessions import session_diagnostics
from .live_test import confirm_first_live_field_review, confirm_first_live_submission, continue_first_live_test, prepare_first_live_test
from .resume_artifacts import RegisteredResumeProvider
from .direction_recommendation import recommend_career_directions
from .beisen_apply_adapter import BeisenApplyAdapter
from .job_discovery import discover_feishu_jobs, load_snapshot
from .onboarding import build_candidate_career_profile
from .resume_tailoring import compare_resume_versions
from .storage import career_summary, record_application, record_feedback, save_discovered_job

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_PROFILE = ROOT / "data" / "private" / "candidate_profile.json"
DEFAULT_DB = ROOT / "data" / "jobfit_memory.db"


class ExplanationRuntime(Protocol):
    def semantic_parse(self, raw_job: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]: ...
    def explain(self, result: dict[str, Any]) -> str: ...


def _load_json_file(relative_path: str) -> dict[str, Any]:
    path = _resolve_local_path(relative_path)
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_local_path(relative_path: str) -> Path:
    path = (ROOT / relative_path).resolve()
    if ROOT not in path.parents:
        raise ValueError("Only files inside the JobFit Skill directory are allowed.")
    return path


def _resolve_profile(payload: dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload.get("profile"), dict):
        return payload["profile"]
    if payload.get("profile_file"):
        return _load_json_file(str(payload["profile_file"]))
    if PRIVATE_PROFILE.exists():
        return json.loads(PRIVATE_PROFILE.read_text(encoding="utf-8"))
    raise ValueError("No local Candidate Profile found. Create data/private/candidate_profile.json or pass profile_file for an anonymous demo.")


def _resolve_job(payload: dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload.get("job"), dict):
        return payload["job"]
    if payload.get("job_file"):
        return _load_json_file(str(payload["job_file"]))
    required = {"company", "job_title", "city", "jd_text"}
    if required.issubset(payload):
        return {key: payload.get(key, "") for key in (*required, "degree_requirement", "cycle")}
    raise ValueError("analyze_job requires job, job_file, or company/job_title/city/jd_text fields.")


def _score_breakdown(candidate_match: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return {
        "matched": candidate_match["matched_requirements"],
        "partial": candidate_match["partial_matches"],
        "no_evidence": candidate_match["unverified_requirements"],
        "missing": candidate_match["missing_requirements"],
    }


def _deterministic_explanation(result: dict[str, Any]) -> str:
    candidate = result["candidate_match"]
    resume = result["resume_match"]
    strengths = "；".join(candidate["strengths"][:3]) or "当前 Profile 没有足够的匹配证据"
    gaps = "；".join(candidate["gaps"][:3]) or "暂无显著能力缺口"
    return (
        f"真实能力匹配为 {candidate['candidate_job_fit_score']}/100：{strengths}。"
        f"当前简历呈现为 {resume['resume_fit_score']}/100：{gaps}。"
        "请只根据 optimization_advice 中的 Profile evidence 调整表述，不要新增或夸大经历。"
    )


def dispatch(action: str, payload: dict[str, Any], runtime: ExplanationRuntime | None = None) -> dict[str, Any]:
    database = Path(payload.get("database", DEFAULT_DB))
    if action == "onboard_candidate":
        return {"action": action, "candidate_career_profile": build_candidate_career_profile(_resolve_profile(payload))}
    if action == "discover_jobs":
        if payload.get("snapshot_file"):
            discovered = load_snapshot(_resolve_local_path(str(payload["snapshot_file"])), str(payload.get("company", "商汤科技")))
        else:
            discovered = discover_feishu_jobs(str(payload["base_url"]), str(payload.get("subject_id", "")), str(payload.get("company", "商汤科技")))
        job_ids = [save_discovered_job(database, job) for job in discovered["jobs"]]
        return {"action": action, **discovered, "memory_job_ids": job_ids}
    if action == "discover_beisen_jobs":
        discovered = BeisenApplyAdapter().discover_jobs(dict(payload.get("source", {})))
        if discovered.get("status") == "BLOCKED":
            return {"action": action, **discovered}
        job_ids = [save_discovered_job(database, job) for job in discovered["jobs"] if job.get("jd_text")]
        return {"action": action, **discovered, "memory_job_ids": job_ids}
    if action == "career_direction_recommendation":
        profile = _resolve_profile(payload)
        jobs = payload.get("jobs")
        if not isinstance(jobs, list):
            if not payload.get("snapshot_file"):
                raise ValueError("career_direction_recommendation requires jobs or snapshot_file")
            jobs = load_snapshot(_resolve_local_path(str(payload["snapshot_file"])), str(payload.get("company", "商汤科技")))["jobs"]
        return {"action": action, **recommend_career_directions(profile, jobs)}
    if action == "analyze_job":
        raw_job = _resolve_job(payload)
        profile = _resolve_profile(payload)
        resume_version = str(payload.get("resume_version", "A"))
        result = analyze_candidate_and_resume(raw_job, profile, resume_version, database, payload.get("parent_analysis_id"))
        semantic_fallback = {
            "job_title": result["job_analysis"]["job"]["job_title"],
            "responsibilities": result["job_analysis"]["responsibilities"],
            "must_have": result["job_analysis"]["must_have"],
            "nice_to_have": result["job_analysis"]["nice_to_have"],
            "core_skills": result["job_analysis"]["core_skills"],
            "education_requirement": result["job_analysis"]["job"]["degree_requirement"],
            "experience_requirement": "未从当前 JD 中稳定提取到明确年限要求",
        }
        semantic_parse = runtime.semantic_parse(raw_job, semantic_fallback) if runtime else semantic_fallback
        explanation = runtime.explain(result) if runtime else _deterministic_explanation(result)
        candidate, resume, job_priority = result["candidate_match"], result["resume_match"], result["job_analysis"]["job_priority"]
        return {
            "action": action, "analysis_id": result["analysis_id"], "job": result["job_analysis"]["job"],
            "semantic_parse": semantic_parse, "candidate_job_fit_score": candidate["candidate_job_fit_score"],
            "resume_fit_score": resume["resume_fit_score"], "job_grade": job_priority["grade"],
            "recommended_resume": resume["recommended_resume"], "strengths": candidate["strengths"],
            "gaps": candidate["gaps"], "risks": candidate["risks"],
            "score_breakdown": _score_breakdown(candidate), "optimization_advice": result["optimization_advice"],
            "resume_optimization_potential": resume["resume_optimization_potential"], "explanation": explanation,
            "analysis_change": result.get("analysis_change"),
        }
    if action == "record_application":
        return {"action": action, **record_application(database, payload.get("analysis_id"), payload.get("resume_version"))}
    if action == "record_feedback":
        stage = str(payload.get("stage", "interview"))
        feedback = str(payload.get("feedback", ""))
        if not feedback:
            raise ValueError("record_feedback requires feedback text")
        return {"action": action, **record_feedback(database, stage, feedback, payload.get("analysis_id"), str(payload.get("failure_reason", "")), payload.get("interview_questions"))}
    if action == "career_summary":
        return {"action": action, **career_summary(database)}
    if action == "prepare_application":
        profile = _resolve_profile(payload)
        job = _resolve_job(payload)
        provider = RegisteredResumeProvider(payload.get("resume_registry", ROOT / "data" / "private" / "resume_registry.json"))
        prepared = prepare_application(job, profile, database, payload.get("resume_version"), payload.get("policy_file"), resume_provider=provider)
        return {"action": action, "analysis_id": prepared["analysis"]["analysis_id"], "application_dir": prepared["application_dir"],
                "manifest": prepared["manifest"], "tailored_resume": prepared["tailored_resume"], "memory": prepared["memory"]}
    if action == "dry_run_apply":
        profile = _resolve_profile(payload)
        provider = RegisteredResumeProvider(payload.get("resume_registry", ROOT / "data" / "private" / "resume_registry.json"))
        prepared = prepare_application(_resolve_job(payload), profile, database, payload.get("resume_version"), payload.get("policy_file"), resume_provider=provider)
        prepared["manifest"]["browser_probe"] = bool(payload.get("browser_probe", False))
        run = run_dry_application(prepared["manifest"], profile, database)
        return {"action": action, "analysis_id": prepared["analysis"]["analysis_id"], "manifest": prepared["manifest"], "application_dir": prepared["application_dir"], "dry_run": run, "memory": run["memory"]}
    if action == "pre_submit_check":
        profile = _resolve_profile(payload)
        manifest = _load_json_file(str(payload["manifest_file"]))
        context = dict(payload.get("context", {}))
        context.update({"database": str(database), "profile": profile, "manifest_path": str(_resolve_local_path(str(payload["manifest_file"]))),
                        "job": payload.get("job", manifest.get("job", {}))})
        return {"action": action, "adapter": default_router().route(manifest).name,
                "gate": default_router().route(manifest).pre_submit_check(manifest, context)}
    if action == "resume_application":
        profile = _resolve_profile(payload)
        manifest = _load_json_file(str(payload["manifest_file"]))
        # WorkBuddy uses one user utterance ("继续") to advance the retained
        # first-live-test session.  The Feishu adapter, not WorkBuddy, owns all
        # page DOM work and revalidates page.url before it writes any field.
        if str(manifest.get("job_id", "")) == "7660078186973202731":
            return {"action": action, **continue_first_live_test(profile, database, payload.get("policy_file"))}
        return {"action": action, **resume_application(manifest, profile, database, dict(payload.get("user_completed", {})))}
    if action == "start_user_assisted_session":
        manifest = _load_json_file(str(payload["manifest_file"]))
        return {"action": action, **start_user_assisted_session(manifest, database)}
    if action == "bootstrap_login":
        manifest = _load_json_file(str(payload["manifest_file"]))
        return {"action": action, **bootstrap_login(manifest, database)}
    if action == "manual_login_bootstrap":
        manifest = _load_json_file(str(payload["manifest_file"]))
        return {"action": action, **manual_login_bootstrap(manifest, database)}
    if action == "application_session_diagnostics":
        return {"action": action, **session_diagnostics(str(payload.get("session_id") or ""))}
    if action == "run_apply_queue":
        profile = _resolve_profile(payload)
        jobs = payload.get("jobs") or []
        provider = RegisteredResumeProvider(payload.get("resume_registry", ROOT / "data" / "private" / "resume_registry.json"))
        return {"action": action, **process_queue(jobs, profile, database, lambda job, person, db: prepare_application(job, person, db, policy_path=payload.get("policy_file"), resume_provider=provider))}
    if action == "register_resume":
        version = str(payload.get("resume_version", ""))
        resume_path = str(payload.get("path", ""))
        if not resume_path:
            raise ValueError("register_resume requires one explicit absolute PDF/DOCX path")
        provider = RegisteredResumeProvider(payload.get("resume_registry", ROOT / "data" / "private" / "resume_registry.json"))
        return {"action": action, "resume": provider.register_resume(version, resume_path, str(payload.get("label", "")))}
    if action == "live_test_readiness":
        return {"action": action, **prepare_first_live_test(job_id=str(payload.get("job_id", "7660078186973202731")), profile=None, database=database, policy_path=payload.get("policy_file"), registry_path=payload.get("resume_registry"))}
    if action == "prepare_live_test":
        # Live preparation never accepts an examples profile.  Candidate facts must
        # already reside in the ignored private profile file.
        profile = _resolve_profile({}) if PRIVATE_PROFILE.exists() else None
        return {"action": action, **prepare_first_live_test(job_id=str(payload.get("job_id", "7660078186973202731")), profile=profile, database=database, policy_path=payload.get("policy_file"), registry_path=payload.get("resume_registry"))}
    if action == "continue_live_test":
        if not PRIVATE_PROFILE.exists():
            raise ValueError("continue_live_test requires data/private/candidate_profile.json")
        return {"action": action, **continue_first_live_test(_resolve_profile({}), database, payload.get("policy_file"))}
    if action == "confirm_live_submit":
        # Deliberately returns blocked unless the action payload contains the exact
        # human confirmation text; dispatch never supplies it implicitly.
        return {"action": action, **confirm_first_live_submission(str(payload.get("confirmation", "")), database)}
    if action == "confirm_live_field_review":
        # This is deliberately separate from final submission confirmation.
        # It only records that the user has inspected expected-vs-actual fields.
        profile = _resolve_profile({}) if PRIVATE_PROFILE.exists() else {}
        return {"action": action, **confirm_first_live_field_review(str(payload.get("confirmation", "")), database, payload.get("policy_file"), profile)}
    if action == "compare_resume_versions":
        profile = _resolve_profile(payload)
        job = _resolve_job(payload)
        before_version, after_version = str(payload.get("before_version", "A")), str(payload.get("after_version", "B"))
        before = analyze_candidate_and_resume(job, profile, before_version)
        after = analyze_candidate_and_resume(job, profile, after_version)
        return {"action": action, **compare_resume_versions(before, after)}
    raise ValueError(f"Unsupported action: {action}")
