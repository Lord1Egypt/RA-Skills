"""The phase-two analysis orchestration and optional SQLite persistence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .candidate_match import evaluate_candidate_job_fit
from .jd_analyzer import analyze_job
from .optimizer import generate_optimization_advice
from .resume_match import evaluate_resume_presentation
from .storage import get_analysis_scores, save_analysis


def analyze_candidate_and_resume(
    raw_job: dict[str, Any], profile: dict[str, Any], resume_version: str,
    database: str | Path | None = None, parent_analysis_id: int | None = None,
) -> dict[str, Any]:
    """Run a complete local analysis; persistence is explicit through `database`."""
    if resume_version not in profile.get("resumes", {}):
        raise ValueError(f"Profile does not contain resume version {resume_version}")
    structured_job = analyze_job(raw_job)
    candidate_match = evaluate_candidate_job_fit(structured_job, profile)
    resume = profile["resumes"][resume_version]
    resume_match = evaluate_resume_presentation(profile, candidate_match, resume, resume_version)
    optimization_advice = generate_optimization_advice(structured_job, candidate_match, resume_match, resume)
    result: dict[str, Any] = {
        "job_analysis": structured_job,
        "candidate_match": candidate_match,
        "resume_match": resume_match,
        "optimization_advice": optimization_advice,
        "input_versions": {"profile_version": profile.get("profile_version", "unversioned"), "resume_version": resume_version},
    }
    if database is not None:
        analysis_id = save_analysis(
            database, raw_job, structured_job, profile, resume, resume_version, candidate_match,
            resume_match, optimization_advice, parent_analysis_id,
        )
        result["analysis_id"] = analysis_id
        if parent_analysis_id is not None:
            previous = get_analysis_scores(database, parent_analysis_id)
            result["analysis_change"] = {
                "candidate_fit_change": candidate_match["candidate_job_fit_score"] - previous["candidate_job_fit_score"],
                "resume_fit_change": resume_match["resume_fit_score"] - previous["resume_fit_score"],
            }
    return result
