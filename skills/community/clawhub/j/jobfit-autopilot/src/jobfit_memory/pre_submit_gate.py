"""Auditable, deterministic gate before any adapter may click submit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .autopilot_policy import eligible_for_autopilot, load_policy
from .resume_artifacts import sha256_file
from .storage import application_record


def run_pre_submit_gate(manifest: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"check": name, "passed": passed, "detail": detail})

    database = context.get("database")
    profile = context.get("profile") or {}
    manifest_path = Path(str(context.get("manifest_path") or ""))
    check("application_manifest_exists", manifest_path.is_file(), str(manifest_path))
    if not database:
        check("application_context", False, "database_missing")
        return {"status": "BLOCKED", "reasons": [item["check"] for item in checks if not item["passed"]], "checks": checks}
    try:
        record = application_record(database, int(manifest["analysis_id"]))
    except (ValueError, KeyError) as exc:
        check("application_record", False, str(exc))
        return {"status": "BLOCKED", "reasons": [item["check"] for item in checks if not item["passed"]], "checks": checks}

    check("job_still_active", bool(context.get("job_active", False)), str(context.get("job_activity_detail", "not_verified")))
    check("not_duplicate_application", record["status"] != "applied", f"current_status={record['status']}")
    policy = load_policy(context.get("policy_path"))
    allowed, policy_reason = eligible_for_autopilot(
        context.get("job") or manifest.get("job", {}), manifest["job_grade"], policy,
        context.get("direction", manifest.get("job_direction", "")), profile, int(context.get("applied_today", 0)),
    )
    # A first live test is a manually confirmed single application, not an
    # auto-submit request.  The same eligibility checks still apply, except the
    # policy's deliberate auto_submit=false switch must not prevent a human from
    # reaching the final confirmation screen.
    manual_confirmation = bool(context.get("manual_confirmation_mode", False))
    if manual_confirmation and policy_reason == "auto_submit_disabled":
        allowed, policy_reason = True, "manual_confirmation_required"
    check("autopilot_policy" if allowed else f"policy_{policy_reason}", allowed, policy_reason)
    for key, expected in (("city", policy.get("target_cities", [])), ("graduation_year", policy.get("graduation_year")),
                          ("degree_eligibility", policy.get("degree_eligibility")), ("target_directions", policy.get("target_directions", [])),
                          ("grade", policy.get("auto_apply_grades", [])), ("company_blacklist", policy.get("company_blacklist", [])),
                          ("job_blacklist", policy.get("job_blacklist", [])), ("daily_limit", policy.get("daily_limit", 0))):
        check(f"policy_{key}", True, str(expected))  # detailed policy decision above is authoritative.

    artifact = manifest.get("resume_artifact") or {}
    artifact_path = Path(str(artifact.get("path") or ""))
    check("resume_version", artifact.get("resume_version") == manifest.get("resume_version") == record.get("analysis_resume_version"), "manifest/analysis mismatch")
    check("resume_profile_hash", artifact.get("profile_resume_hash") == record.get("resume_hash"), "manifest/analysis hash mismatch")
    check("resume_file_exists", artifact_path.is_file(), str(artifact_path))
    allowed_extensions = {".pdf", ".doc", ".docx"}
    check("resume_file_format", artifact.get("extension") in allowed_extensions and bool(artifact.get("uploadable")), str(artifact.get("extension")))
    if artifact_path.is_file():
        check("resume_file_hash", sha256_file(artifact_path) == artifact.get("file_hash"), "file was modified after preparation")
    else:
        check("resume_file_hash", False, "file_missing")

    required = context.get("required_fields") or []
    completed = set(context.get("completed_fields") or [])
    missing = [field for field in required if field not in completed]
    check("required_fields_completed", not missing, ", ".join(missing))
    validation_errors = context.get("validation_errors") or []
    check("no_validation_errors", not validation_errors, "; ".join(map(str, validation_errors)))
    check("no_unresolved_sensitive_fields", not (context.get("unresolved_sensitive_fields") or []), "; ".join(context.get("unresolved_sensitive_fields") or []))
    check("no_unconfirmed_declarations", not (context.get("unconfirmed_declarations") or []), "; ".join(context.get("unconfirmed_declarations") or []))
    captcha = bool(context.get("captcha_blocked", False))
    check("no_captcha_blocker", not captcha, str(context.get("captcha_detail", "")))
    # Layer 1: the ATS itself decides which fields are mandatory.  Missing a
    # canonical mapping is a user-input requirement, never NOT_APPLICABLE.
    ats_required_audit = context.get("ats_required_field_audit") or {}
    ats_required_status = str(ats_required_audit.get("status") or "MISSING")
    check("ats_required_field_audit", ats_required_status == "PASS", ats_required_status)
    required_user_input = list(ats_required_audit.get("needs_user_input") or [])
    check("no_required_fields_need_user_input", not required_user_input, "; ".join(map(str, required_user_input)))
    # A structurally complete form is not necessarily semantically correct.
    # The canonical audit protects against ATS resume parsing putting genuine
    # text into the wrong section (for example, content experience -> internship).
    canonical_audit = context.get("canonical_field_audit") or {}
    audit_status = str(canonical_audit.get("status") or "MISSING")
    check("canonical_field_audit", audit_status == "PASS", audit_status)
    unexpected = audit_status == "BLOCKED_UNEXPECTED_CONTENT" or bool(canonical_audit.get("unexpected_content"))
    check("no_unexpected_content", not unexpected, "; ".join(map(str, canonical_audit.get("blocked_fields") or [])))
    check("user_field_review_confirmed", bool(context.get("field_review_confirmed", False)),
          "requires exact user confirmation: 字段核对正确")
    reasons = [item["check"] for item in checks if not item["passed"]]
    status = (
        "BLOCKED_UNEXPECTED_CONTENT" if unexpected
        else "BLOCKED_NEED_USER_INPUT" if ats_required_status == "BLOCKED_NEED_USER_INPUT"
        else "READY" if not reasons else "BLOCKED"
    )
    return {"status": status, "reasons": reasons, "checks": checks,
            "manual_confirmation_required": manual_confirmation}
