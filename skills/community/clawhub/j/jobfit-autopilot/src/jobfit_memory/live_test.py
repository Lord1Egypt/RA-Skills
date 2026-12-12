"""User-assisted first-live-test orchestration for one explicit Feishu job.

No function in this module is called by a queue.  The first final click is
available only through ``confirm_first_live_submission`` with the exact text
``确认提交`` after a ready manual confirmation gate.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .application_execution import default_router, finalize_submission, manual_login_bootstrap
from .application_prep import prepare_application
from .analysis_service import analyze_candidate_and_resume
from .browser_sessions import get_session, open_dedicated_session, session_diagnostics, session_page_url, update_session_stage
from .feishu_apply_adapter import FeishuApplyAdapter, _checkpoint
from .pre_submit_gate import run_pre_submit_gate
from .resume_artifacts import RegisteredResumeProvider
from .storage import application_record, applications_today, update_application_state


ROOT = Path(__file__).resolve().parents[2]
READINESS_PATH = ROOT / "data" / "private" / "LIVE_TEST_READINESS.json"
FDE_ID = "7660078186973202731"
FDE_JOB_PATH = ROOT / "examples" / "sensetime_fde_job.json"


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_fde_job(job_id: str) -> dict[str, Any]:
    if str(job_id) != FDE_ID:
        raise ValueError(f"The first live-test entry is intentionally limited to approved job id {FDE_ID}.")
    return json.loads(FDE_JOB_PATH.read_text(encoding="utf-8"))


def _registered(provider: RegisteredResumeProvider, version: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        return provider.get_resume(version), None
    except ValueError as exc:
        return None, str(exc)


def _base_readiness(job: dict[str, Any], activity: dict[str, Any], provider: RegisteredResumeProvider) -> dict[str, Any]:
    a, a_error = _registered(provider, "A")
    b, b_error = _registered(provider, "B")
    return {
        "status": "WAITING_FOR_USER_LIVE_TEST",
        "company": job["company"], "job_title": job["job_title"], "job_url": job["official_url"],
        "job_id": FDE_ID, "job_active": activity.get("status") == "opened", "job_activity": activity,
        # These are prior deterministic FDE results supplied by the project state;
        # they are replaced by a private-profile analysis before a browser opens.
        "candidate_job_fit_score": 59, "resume_fit_score": 67,
        "score_source": "previous deterministic FDE analysis; rerun required with private profile before live test",
        "recommended_resume": "A", "registered_resume": "A" if a else None,
        "resume_hash": a.get("hash") if a else None,
        "registered_versions": {"A": bool(a), "B": bool(b)},
        "registry_errors": {key: value for key, value in {"A": a_error, "B": b_error}.items() if value},
        "uploaded_resume": None, "tailored_resume_available": False,
        "unresolved_fields": [], "login_required": True, "captcha_state": "not_checked_in_dedicated_profile",
        "declarations": [], "pre_submit_gate": {"status": "BLOCKED", "reasons": []},
        "next_safe_action": "Register private Version A and create data/private/candidate_profile.json; then rerun live_test.",
    }


def prepare_first_live_test(
    *, job_id: str, profile: dict[str, Any] | None, database: str | Path,
    policy_path: str | Path | None = None, registry_path: str | Path | None = None,
    open_browser: bool = True,
) -> dict[str, Any]:
    """Verify public availability and open a dedicated browser only when all private prerequisites exist."""
    job = _load_fde_job(job_id)
    provider = RegisteredResumeProvider(registry_path or ROOT / "data" / "private" / "resume_registry.json")
    activity = FeishuApplyAdapter().open_job({"official_url": job["official_url"], "source": "feishu", "browser_probe": True})
    readiness = _base_readiness(job, activity, provider)
    missing = []
    if not activity or activity.get("status") != "opened":
        missing.append("job_activity_not_verified")
    if profile is None:
        missing.append("private_candidate_profile")
    else:
        # Score A and B from the same merged fact profile.  Candidate Fit must be
        # identical; only the Resume Presentation Fit can differ by version.
        scored_a = analyze_candidate_and_resume(job, profile, "A", database)
        scored_b = analyze_candidate_and_resume(job, profile, "B", database)
        candidate_score = scored_a["candidate_match"]["candidate_job_fit_score"]
        if scored_b["candidate_match"]["candidate_job_fit_score"] != candidate_score:
            raise ValueError("Candidate Fit changed across resume versions; refusing live preparation.")
        scores = scored_a["resume_match"]["resume_scores_by_version"]
        recommended = max(scores, key=lambda version: (scores[version], version == "A"))
        registered, registry_error = _registered(provider, recommended)
        readiness.update({
            "candidate_job_fit_score": candidate_score,
            "resume_fit_score": scores[recommended], "resume_fit_scores_by_version": scores,
            "score_source": "current private-profile deterministic analysis",
            "recommended_resume": recommended,
            "registered_resume": recommended if registered else None,
            "resume_hash": registered.get("hash") if registered else None,
            "score_breakdown": {
                "matched": scored_a["candidate_match"]["matched_requirements"],
                "partial": scored_a["candidate_match"]["partial_matches"],
                "no_evidence": scored_a["candidate_match"]["unverified_requirements"],
                "missing": scored_a["candidate_match"]["missing_requirements"],
            },
        })
        if registry_error:
            readiness["registry_errors"][recommended] = registry_error
    if readiness["registered_resume"] != readiness["recommended_resume"]:
        missing.append(f"registered_resume_{readiness['recommended_resume']}")
    if missing:
        readiness["unresolved_fields"] = missing
        readiness["pre_submit_gate"] = {"status": "BLOCKED", "reasons": missing}
        _write_json(READINESS_PATH, readiness)
        return readiness

    prepared = prepare_application(job, profile, database, readiness["recommended_resume"], policy_path, resume_provider=provider)
    manifest = prepared["manifest"]
    readiness.update({
        "candidate_job_fit_score": manifest["candidate_job_fit_score"], "resume_fit_score": manifest["resume_fit_score"],
        "score_source": "current private-profile deterministic analysis", "recommended_resume": manifest["recommended_resume"],
        "registered_resume": manifest["registered_resume"]["version"], "resume_hash": manifest["resume_artifact"]["file_hash"],
        "tailored_resume_available": manifest["tailored_resume_available"], "manifest_path": prepared["memory"].get("manifest_path", str(Path(prepared["application_dir"]) / "application_manifest.json")),
        "analysis_id": manifest["analysis_id"], "pre_submit_gate": {"status": "PENDING_FORM_AUDIT", "reasons": []},
        "next_safe_action": "Dedicated browser will open. Complete login / SMS / QR yourself, then run the continue command.",
    })
    offline_gate = run_pre_submit_gate(manifest, {
        "database": str(database), "profile": profile,
        "manifest_path": readiness["manifest_path"], "job": job,
        "direction": manifest.get("job_direction"), "job_active": bool(readiness["job_active"]),
        "job_activity_detail": readiness["job_activity"].get("page_title", ""),
        "applied_today": applications_today(database), "policy_path": policy_path,
        "manual_confirmation_mode": True, "required_fields": [], "completed_fields": [],
        "validation_errors": [], "unresolved_sensitive_fields": [],
        "unconfirmed_declarations": [], "captcha_blocked": False,
    })
    readiness["offline_pre_submit_gate"] = offline_gate
    readiness["pre_submit_gate"] = {"status": "PENDING_WEB_AUDIT", "offline_result": offline_gate}
    readiness["web_checks_pending"] = ["login", "captcha_or_qr", "required_fields", "validation_errors", "sensitive_fields", "declarations"]
    if not open_browser:
        readiness["status"] = "READY_TO_OPEN_BROWSER" if offline_gate["status"] == "READY" else "WAITING_FOR_USER_LIVE_TEST"
        readiness["next_safe_action"] = "Open the dedicated browser only when the user explicitly starts the live test."
        _write_json(READINESS_PATH, readiness)
        return readiness
    # Login is deliberately outside the automation environment.  It uses the
    # same private browser profile but no CDP/Playwright arguments.
    started = manual_login_bootstrap(manifest, database)
    readiness["manual_login_bootstrap"] = started["bootstrap"]
    readiness["login_required"] = True
    readiness["status"] = "WAITING_FOR_USER_LIVE_TEST"
    _write_json(READINESS_PATH, readiness)
    return {**readiness, "user_message": started["user_message"]}


def _load_readiness() -> dict[str, Any]:
    if not READINESS_PATH.is_file():
        raise ValueError("No LIVE_TEST_READINESS.json exists. Run live_test first.")
    return json.loads(READINESS_PATH.read_text(encoding="utf-8"))


def _manifest(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def continue_first_live_test(profile: dict[str, Any], database: str | Path, policy_path: str | Path | None = None) -> dict[str, Any]:
    """Resume a clean Runtime page through upload, canonical normalization and audit.

    This never submits.  It pauses for a separate human field review before a
    pre-submit gate can become ready.
    """
    readiness = _load_readiness()
    if not readiness.get("manifest_path") or not readiness.get("analysis_id"):
        return {"status": "BLOCKED", "reason": "live_test_prerequisites_incomplete", "readiness": readiness}
    manifest = _manifest(str(readiness["manifest_path"]))
    record = application_record(database, int(manifest["analysis_id"]))
    session_id = str(record["application_context"].get("session_id") or readiness.get("session", {}).get("session_id") or "")
    session = get_session(session_id)
    if not session:
        # Server/model restarts must not force a new analysis or discard the
        # selected resume. Reopen the same dedicated persistent profile and
        # continue from the saved manifest/job context.
        try:
            recovered = open_dedicated_session(
                int(manifest["analysis_id"]), str(manifest["official_url"]),
                job_id=str(manifest.get("source_job_id") or manifest.get("job_id") or ""),
                company=str((manifest.get("job") or {}).get("company") or ""), adapter="feishu",
            )
        except Exception as exc:
            return {"status": "paused_need_user", "reason": "browser_session_recovery_failed", "detail": str(exc)[:240],
                    "user_message": "专用求职浏览器会话需要恢复，但本地 Profile 仍被占用。请关闭旧的专用求职 Chrome 窗口后告诉我“继续”。"}
        session_id = str(recovered["session_id"])
        session = get_session(session_id)
        update_application_state(database, int(manifest["analysis_id"]), "applying", context={
            "stage": "session_recovered", "session_id": session_id, "page_url": recovered["current_url"], "adapter": "feishu",
            "application_session": {key: recovered[key] for key in ("session_id", "company", "job_id", "target_url", "current_url", "adapter", "stage", "pause_reason", "browser_mode", "debug_port")},
        })
    page = session.page
    adapter = default_router().route(manifest)
    if not isinstance(adapter, FeishuApplyAdapter):
        return {"status": "BLOCKED", "reason": "expected_feishu_adapter"}
    page_identity = adapter.verify_runtime_page(page, manifest)
    if page_identity.get("status") != "verified":
        update_session_stage(session_id, "verify_runtime_page", "runtime_page_identity_mismatch")
        state = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "runtime_page_identity_mismatch", {
            "stage": "verify_runtime_page", "session_id": session_id, "current_url": page_identity.get("page_url", ""),
        })
        return {"status": "paused_need_user", "runtime_status": "NEED_USER_LOGIN", "reason": "runtime_page_identity_mismatch",
                "page_identity": page_identity, "memory": state,
                "user_message": "专用浏览器没有停留在已验证的商汤目标岗位页。我已暂停，Skill 会保留会话并在恢复时重新打开目标 URL。"}
    login_session = adapter.check_login_session_on_page(page, manifest)
    if login_session.get("status") != "VALID":
        update_session_stage(session_id, "ensure_login", str(login_session.get("reason", "login")))
        state = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "manual_login_required", {
            "stage": "ensure_login", "session_id": session_id, "page_url": session_page_url(session_id),
            "login_session": login_session,
        })
        return {"status": "paused_need_user", "runtime_status": "NEED_USER_LOGIN", "reason": login_session.get("reason", "login"),
                "login_session": login_session, "memory": state,
                "user_message": "专用 Profile 的登录态无效或已过期。请再次运行 manual_login_bootstrap，在普通 Chrome 完成登录后关闭窗口，再告诉我“继续”。"}
    try:
        body = page.locator("body").inner_text(timeout=5_000)
    except Exception as exc:
        return {"status": "BLOCKED", "reason": "page_unavailable", "detail": str(exc)[:240]}
    checkpoint = _checkpoint(body)
    if checkpoint == "captcha_or_qr":
        update_session_stage(session_id, "ensure_login", "captcha_or_qr")
        state = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "captcha_or_qr", {"stage": "ensure_login", "session_id": session_id, "page_url": session_page_url(session_id)})
        return {"status": "paused_need_user", "runtime_status": "NEED_USER_VERIFICATION", "reason": "captcha_or_qr", "memory": state,
                "diagnostics": session_diagnostics(session_id),
                "user_message": "商汤 FDE工程师-生态渠道部需要登录、短信或扫码验证。请在已打开的专用浏览器完成验证，再告诉我“继续”。"}
    started = adapter.begin_application_on_page(page)
    # Some ATS pages already show the form after login; absence of a visible
    # start control is therefore non-fatal if a file input/form is present.
    audit_before = adapter.audit_form_on_page(page)
    has_form = audit_before.get("status") == "inspected" and (
        int(audit_before.get("field_count", 0)) > 0 or page.locator("input[type='file']").count() > 0
    )
    if started.get("status") == "BLOCKED" and not has_form:
        return {"status": "paused_need_user", "reason": started.get("reason"), "detail": started.get("detail"),
                "user_message": "申请表尚未出现，请在保留的岗位页完成登录并打开申请表，然后告诉我“继续”。"}
    # The ATS may parse the uploaded resume and mutate fields.  Upload first,
    # wait for that mutation to settle without clicking any parser/overwrite
    # control, then overwrite only with canonical legacy Profile facts.
    upload = adapter.upload_resume_to_page(page, manifest)
    if upload.get("status") != "completed":
        update_session_stage(session_id, "upload_resume", "resume")
        state = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "resume", {"stage": "upload_resume", "session_id": session_id, "page_url": session_page_url(session_id), "upload": upload})
        return {"status": "paused_need_user", "reason": upload.get("reason"), "memory": state, "upload": upload}
    manifest["uploaded_resume"] = manifest["resume_artifact"]["resume_version"]
    Path(str(readiness["manifest_path"])).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fill = adapter.canonical_normalize_on_page(page, profile, str(manifest["resume_version"]))
    canonical = fill.get("canonical") or adapter.canonical_form_profile(profile, str(manifest["resume_version"]))
    ats_required_audit = adapter.ats_required_field_audit_on_page(page, canonical)
    semantic_audit = adapter.semantic_audit_on_page(page, canonical)
    audit = adapter.audit_form_on_page(page)
    gate_context = {
        "database": str(database), "profile": profile, "manifest_path": str(readiness["manifest_path"]), "job": json.loads(FDE_JOB_PATH.read_text(encoding="utf-8")),
        "direction": manifest.get("job_direction"), "job_active": bool(readiness.get("job_active")), "job_activity_detail": readiness.get("job_activity", {}).get("page_title", ""),
        "applied_today": applications_today(database), "policy_path": policy_path, "manual_confirmation_mode": True,
        "required_fields": audit.get("required_fields", []), "completed_fields": audit.get("completed_fields", []),
        "validation_errors": [], "unresolved_sensitive_fields": audit.get("unresolved_sensitive_fields", []),
        "unconfirmed_declarations": audit.get("unconfirmed_declarations", []), "captcha_blocked": False,
        "ats_required_field_audit": ats_required_audit, "canonical_field_audit": semantic_audit, "field_review_confirmed": False,
    }
    gate = run_pre_submit_gate(manifest, gate_context)
    readiness.update({"uploaded_resume": manifest["uploaded_resume"], "resume_hash": manifest["resume_artifact"]["file_hash"],
                      "unresolved_fields": [item["detail"] for item in gate["checks"] if not item["passed"] and item["detail"]],
                      "declarations": audit.get("unconfirmed_declarations", []), "login_required": False,
                      "captcha_state": "clear", "pre_submit_gate": gate, "form_audit": audit, "fill_result": fill,
                      "upload_result": upload, "ats_required_field_audit": ats_required_audit,
                      "canonical_field_audit": semantic_audit,
                      "field_review_confirmed": False, "final_url": session_page_url(session_id)})
    non_review_failures = [reason for reason in gate["reasons"] if reason != "user_field_review_confirmed"]
    if ats_required_audit.get("status") == "PASS" and semantic_audit.get("status") == "PASS" and not non_review_failures:
        readiness["status"] = "WAITING_FOR_USER_FIELD_REVIEW"
        readiness["next_safe_action"] = "Review the actual field audit and page. Only the user may issue the exact confirmation: 字段核对正确."
    elif (ats_required_audit.get("status") == "BLOCKED_NEED_USER_INPUT"
          or semantic_audit.get("status") == "NEED_USER_INPUT"):
        need_user_input = list(ats_required_audit.get("needs_user_input", [])) + list(semantic_audit.get("need_user_input", []))
        readiness["status"] = "WAITING_FOR_USER_INPUT"
        readiness["next_safe_action"] = "Required ATS fields have no confirmed canonical value. Supply the listed values before continuing."
        readiness["need_user_input"] = need_user_input
        readiness["canonical_field_audit"] = semantic_audit
        _write_json(READINESS_PATH, readiness)
        update_session_stage(session_id, "need_user_input", "need_user_input")
        update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "need_user_input",
                                 {"stage": "need_user_input", "session_id": session_id, "page_url": session_page_url(session_id),
                                  "gate": gate, "ats_required_field_audit": ats_required_audit,
                                  "canonical_field_audit": semantic_audit})
        return {"status": "WAITING_FOR_USER_INPUT", "runtime_status": "NEED_USER_INPUT",
                "ats_required_field_audit": ats_required_audit, "field_audit": semantic_audit,
                "need_user_input": need_user_input, "gate": gate,
                "user_message": "商汤 FDE工程师-生态渠道部存在 ATS 必填字段但没有已确认的 canonical 值。系统不会自行推断；请集中确认清单中的字段后再继续。"}
    else:
        readiness["status"] = "WAITING_FOR_USER_LIVE_TEST"
        readiness["next_safe_action"] = "Do not submit. Resolve the canonical field-audit mismatches on a clean page, then continue again."
    _write_json(READINESS_PATH, readiness)
    stage = "field_review" if readiness["status"] == "WAITING_FOR_USER_FIELD_REVIEW" else "form_incomplete"
    update_session_stage(session_id, stage, "" if stage == "field_review" else "form_incomplete")
    update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", stage,
                             {"stage": stage, "session_id": session_id, "page_url": session_page_url(session_id),
                              "gate": gate, "ats_required_field_audit": ats_required_audit,
                              "canonical_field_audit": semantic_audit})
    return {"status": readiness["status"], "ats_required_field_audit": ats_required_audit,
            "field_audit": semantic_audit,
            "final_confirmation_summary": final_confirmation_summary(readiness), "gate": gate}


def final_confirmation_summary(readiness: dict[str, Any]) -> dict[str, Any]:
    gate = readiness.get("pre_submit_gate") or {}
    audit = readiness.get("form_audit") or {}
    return {
        "company": readiness.get("company"), "job": readiness.get("job_title"),
        "candidate_fit": readiness.get("candidate_job_fit_score"), "resume_fit": readiness.get("resume_fit_score"),
        "uploaded_resume": readiness.get("uploaded_resume"), "resume_hash": readiness.get("resume_hash"),
        "required_fields": audit.get("required_fields", []), "sensitive_fields": audit.get("unresolved_sensitive_fields", []),
        "declarations": readiness.get("declarations", []), "captcha": readiness.get("captcha_state"),
        "ats_required_field_audit": readiness.get("ats_required_field_audit", {}),
        "field_audit": readiness.get("canonical_field_audit", {}), "pre_submit_gate": gate.get("status"),
        "status": readiness.get("status", "WAITING_FOR_USER_LIVE_TEST"),
    }


def confirm_first_live_field_review(confirmation: str, database: str | Path, policy_path: str | Path | None = None,
                                    profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Move from page review to final-gate review; never click submit."""
    readiness = _load_readiness()
    if readiness.get("status") != "WAITING_FOR_USER_FIELD_REVIEW":
        return {"status": "BLOCKED", "reason": "not_at_field_review"}
    if confirmation.strip() != "字段核对正确":
        return {"status": "BLOCKED", "reason": "exact_field_review_confirmation_required"}
    audit = readiness.get("canonical_field_audit") or {}
    if audit.get("status") != "PASS":
        return {"status": "BLOCKED", "reason": "canonical_field_audit_not_passed", "field_audit": audit}
    required_audit = readiness.get("ats_required_field_audit") or {}
    if required_audit.get("status") != "PASS":
        return {"status": "BLOCKED", "reason": "ats_required_field_audit_not_passed", "ats_required_field_audit": required_audit}
    manifest = _manifest(str(readiness["manifest_path"]))
    web_audit = readiness.get("form_audit") or {}
    gate = run_pre_submit_gate(manifest, {
        "database": str(database), "profile": profile or {}, "manifest_path": str(readiness["manifest_path"]),
        "job": json.loads(FDE_JOB_PATH.read_text(encoding="utf-8")), "direction": manifest.get("job_direction"),
        "job_active": bool(readiness.get("job_active")), "job_activity_detail": readiness.get("job_activity", {}).get("page_title", ""),
        "applied_today": applications_today(database), "policy_path": policy_path, "manual_confirmation_mode": True,
        "required_fields": web_audit.get("required_fields", []), "completed_fields": web_audit.get("completed_fields", []),
        "validation_errors": [], "unresolved_sensitive_fields": web_audit.get("unresolved_sensitive_fields", []),
        "unconfirmed_declarations": web_audit.get("unconfirmed_declarations", []), "captcha_blocked": False,
        "ats_required_field_audit": required_audit, "canonical_field_audit": audit, "field_review_confirmed": True,
    })
    readiness["field_review_confirmed"] = True
    readiness["pre_submit_gate"] = gate
    readiness["status"] = "WAITING_FOR_USER_CONFIRMATION" if gate["status"] == "READY" else "WAITING_FOR_USER_LIVE_TEST"
    readiness["next_safe_action"] = ("Review final summary. Only the user may issue the exact confirmation: 确认提交."
                                      if gate["status"] == "READY" else "Do not submit; resolve the remaining Gate failures.")
    _write_json(READINESS_PATH, readiness)
    return {"status": readiness["status"], "gate": gate, "final_confirmation_summary": final_confirmation_summary(readiness)}


def confirm_first_live_submission(confirmation: str, database: str | Path) -> dict[str, Any]:
    """The sole first-test submit path; caller must explicitly pass 确认提交."""
    readiness = _load_readiness()
    if readiness.get("status") != "WAITING_FOR_USER_CONFIRMATION":
        return {"status": "BLOCKED", "reason": "not_at_final_confirmation"}
    # Reject a READY state produced by the pre-regression form gate.  A real
    # click is legal only after the new expected-vs-actual audit and the
    # separate human review confirmation have both been persisted.
    if readiness.get("field_review_confirmed") is not True:
        return {"status": "BLOCKED", "reason": "field_review_not_confirmed"}
    if (readiness.get("canonical_field_audit") or {}).get("status") != "PASS":
        return {"status": "BLOCKED", "reason": "canonical_field_audit_not_passed"}
    if (readiness.get("ats_required_field_audit") or {}).get("status") != "PASS":
        return {"status": "BLOCKED", "reason": "ats_required_field_audit_not_passed"}
    if confirmation.strip() != "确认提交":
        return {"status": "BLOCKED", "reason": "exact_user_confirmation_required"}
    manifest = _manifest(str(readiness["manifest_path"]))
    record = application_record(database, int(manifest["analysis_id"]))
    session = get_session(str(record["application_context"].get("session_id") or ""))
    if not session:
        return {"status": "BLOCKED", "reason": "browser_session_expired"}
    gate = dict(record["application_context"].get("gate") or {})
    gate_checks = {item.get("check"): item.get("passed") for item in gate.get("checks", []) if isinstance(item, dict)}
    if (gate_checks.get("ats_required_field_audit") is not True or gate_checks.get("canonical_field_audit") is not True
            or gate_checks.get("user_field_review_confirmed") is not True):
        return {"status": "BLOCKED", "reason": "stale_or_incomplete_semantic_gate"}
    adapter = default_router().route(manifest)
    submitted = adapter.submit_first_live_test_page(session.page, manifest, gate, confirmation)
    if submitted.get("status") != "clicked":
        return submitted
    verification = adapter.verify_result_on_page(session.page)
    verification["final_url"] = session_page_url(str(record["application_context"].get("session_id")))
    final = finalize_submission(database, manifest, verification)
    if final.get("status") == "applied":
        report = ROOT / "applications" / str(manifest["job_id"]) / "FIRST_LIVE_TEST_REPORT.md"
        report.write_text("# First Live Test Report\n\n- Company: 商汤科技\n- Job: FDE工程师-生态渠道部\n- Adapter: feishu\n- Verification: " + ", ".join(verification["signals"]) + "\n", encoding="utf-8")
        return {"status": "applied", "verification": verification, "memory": final, "report": str(report)}
    return {"status": "BLOCKED", "verification": verification, "memory": final}
