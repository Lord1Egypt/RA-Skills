"""Prepare private, inspectable application manifests without submitting anything."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .analysis_service import analyze_candidate_and_resume
from .autopilot_policy import eligible_for_autopilot, load_policy
from .resume_tailoring import tailor_resume
from .storage import record_preparation
from .storage import applications_today
from .storage import canonical_hash
from .resume_artifacts import RegisteredResumeProvider, ResumeArtifactProvider


ROOT = Path(__file__).resolve().parents[2]
PRIVATE_APPLICATIONS = ROOT / "applications"


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _interview_focus(result: dict[str, Any]) -> dict[str, Any]:
    candidate = result["candidate_match"]
    return {
        "strengths_to_explain": candidate["strengths"][:5],
        "gaps_to_prepare": candidate["gaps"][:5],
        "questions_to_prepare": [
            f"请用真实项目说明你如何处理：{item['requirement']}"
            for item in candidate["partial_matches"] + candidate["unverified_requirements"]
        ][:5],
        "constraint": "只准备真实经历；没有证据的能力不编造答案。",
    }


def prepare_application(
    job: dict[str, Any], profile: dict[str, Any], database: str | Path,
    resume_version: str | None = None, policy_path: str | Path | None = None, application_root: str | Path | None = None,
    resume_provider: ResumeArtifactProvider | None = None,
) -> dict[str, Any]:
    requested_version = resume_version or "A"
    initial = analyze_candidate_and_resume(job, profile, requested_version, database)
    selected_version = resume_version or initial["resume_match"]["recommended_resume"]
    result = initial if selected_version == requested_version else analyze_candidate_and_resume(job, profile, selected_version, database)
    tailored = tailor_resume(profile, selected_version, result["job_analysis"], result["optimization_advice"])
    job_id = str(job.get("source_job_id") or job.get("id") or result["analysis_id"])
    output_dir = Path(application_root or PRIVATE_APPLICATIONS) / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    policy = load_policy(policy_path)
    grade = result["job_analysis"]["job_priority"]["grade"]
    can_submit, policy_reason = eligible_for_autopilot(
        job, grade, policy, result["job_analysis"]["job_direction"]["label"], profile, applications_today(database),
    )
    manifest = {
        "job_id": job_id, "analysis_id": result["analysis_id"], "job": result["job_analysis"]["job"],
        "official_url": job.get("official_url", ""), "source": job.get("source", "manual"),
        "job_grade": grade, "candidate_job_fit_score": result["candidate_match"]["candidate_job_fit_score"],
        "resume_fit_score": result["resume_match"]["resume_fit_score"], "resume_version": selected_version,
        "job_direction": result["job_analysis"]["job_direction"]["label"],
        "adapter": "feishu" if job.get("source") == "feishu" else None,
        "dry_run": bool(policy.get("dry_run", True)), "auto_submit_authorized": can_submit,
        "policy_decision": policy_reason, "policy_applied_count_today": applications_today(database),
        "required_human_checkpoints": ["login", "captcha_or_qr", "sensitive_or_declaration_fields", "final_submit_when_dry_run"],
    }
    analysis_export = {
        "job_analysis": result["job_analysis"], "candidate_match": result["candidate_match"],
        "resume_match": result["resume_match"], "optimization_advice": result["optimization_advice"],
        "score_breakdown": {"matched": result["candidate_match"]["matched_requirements"], "partial": result["candidate_match"]["partial_matches"],
                            "no_evidence": result["candidate_match"]["unverified_requirements"], "missing": result["candidate_match"]["missing_requirements"]},
    }
    _write_json(output_dir / "analysis.json", analysis_export)
    _write_json(output_dir / "resume_patch.json", tailored["resume_patch"])
    _write_json(output_dir / "interview_focus.json", _interview_focus(result))
    markdown_path = output_dir / "tailored_resume.md"
    markdown_path.write_text(tailored["markdown"], encoding="utf-8")
    provider = resume_provider or RegisteredResumeProvider(application_root=application_root)
    # No arbitrary resume_file parameter exists here: every upload candidate must
    # originate from the private registry and pass a current SHA-256 verification.
    registered = provider.get_resume(selected_version)
    tailored_artifact = provider.get_tailored_artifact(job_id)
    manifest["resume_artifact"] = {
        "path": registered["path"], "filename": registered["filename"], "file_hash": registered["hash"],
        "profile_resume_hash": canonical_hash(profile["resumes"][selected_version]), "resume_version": selected_version,
        "extension": registered["extension"], "uploadable": True, "registered": True,
        "source": registered["source"], "registry_label": registered["label"],
    }
    manifest["recommended_resume"] = selected_version
    manifest["registered_resume"] = {"version": selected_version, "label": registered["label"], "hash": registered["hash"]}
    # This is intentionally null until the browser has visibly accepted the file.
    manifest["uploaded_resume"] = None
    manifest["tailored_resume_available"] = bool(tailored_artifact["available"])
    manifest["tailored_resume_artifact"] = tailored_artifact
    _write_json(output_dir / "application_manifest.json", manifest)
    memory = record_preparation(database, result["analysis_id"], selected_version, str(output_dir / "application_manifest.json"), manifest["adapter"], "dry_run" if manifest["dry_run"] else "live")
    return {"analysis": result, "tailored_resume": tailored, "manifest": manifest, "application_dir": str(output_dir), "memory": memory}
