"""Execution coordinator: adapter routing, pause/resume context, and non-blocking batch queue."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .apply_router import ApplyRouter
from .beisen_apply_adapter import BeisenApplyAdapter
from .browser_sessions import (
    get_session,
    open_manual_login_bootstrap,
    open_dedicated_session,
    session_page_url,
    update_session_stage,
    verify_session_page,
    session_diagnostics,
)
from .feishu_apply_adapter import FeishuApplyAdapter
from .storage import application_record, record_submission_audit, update_application_state


def default_router() -> ApplyRouter:
    return ApplyRouter([FeishuApplyAdapter(), BeisenApplyAdapter()])


def user_prompt(reason: str, job: dict[str, Any]) -> str:
    name = f"{job.get('company', '该公司')} {job.get('job_title', '岗位')}"
    mapping = {
        "captcha_or_qr": f"{name} 需要验证码或扫码验证。我已保留申请上下文，请完成验证后告诉我“继续”。",
        "login": f"{name} 需要登录专用求职浏览器档案。我已暂停该岗位；登录完成后告诉我“继续”。",
        "sensitive_field": f"{name} 有需人工确认的敏感字段。我已暂停该岗位，请确认后告诉我“继续”。",
        "declaration_field": f"{name} 有声明/授权字段需要你确认。我已暂停该岗位，请处理后告诉我“继续”。",
        "resume": f"{name} 需要你在 manifest 中明确指定可上传的 PDF/DOCX 简历文件。",
    }
    return mapping.get(reason, f"{name} 需要人工处理：{reason}。处理完成后告诉我“继续”。")


def run_dry_application(manifest: dict[str, Any], profile: dict[str, Any], database: str | Path) -> dict[str, Any]:
    adapter = default_router().route(manifest)
    update_application_state(database, int(manifest["analysis_id"]), "applying", context={"page_url": manifest.get("official_url", ""), "adapter": adapter.name, "stage": "open_job"})
    result = adapter.dry_run(manifest, profile)
    steps = result.get("steps", [])
    needs_user = next((step for step in steps if step.get("status") in {"requires_user", "paused"}), None)
    if needs_user:
        reason = str(needs_user.get("reason", "manual_check"))
        reason_key = "login" if "login" in reason else "resume" if "resume" in reason else "captcha_or_qr" if "captcha" in reason else reason
        paused = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", reason, {
            "stage": needs_user.get("step"), "page_url": manifest.get("official_url", ""), "adapter": adapter.name,
        })
        return {"adapter": adapter.name, "run": result, "memory": paused, "user_message": user_prompt(reason_key, manifest.get("job", {}))}
    updated = update_application_state(database, int(manifest["analysis_id"]), "prepared", context={"stage": "dry_run_complete", "adapter": adapter.name})
    return {"adapter": adapter.name, "run": result, "memory": updated}


def resume_application(manifest: dict[str, Any], profile: dict[str, Any], database: str | Path, user_completed: dict[str, Any] | None = None) -> dict[str, Any]:
    record = application_record(database, int(manifest["analysis_id"]))
    if record["status"] != "paused_need_user":
        return {"status": "BLOCKED", "reason": "application_not_paused", "current_status": record["status"]}
    merged = dict(record["application_context"])
    merged.update(user_completed or {})
    session_id = str(merged.get("session_id") or "")
    if session_id and not get_session(session_id):
        return {"status": "BLOCKED", "reason": "browser_session_expired", "page_url": merged.get("page_url", manifest.get("official_url", ""))}
    if session_id:
        identity = verify_session_page(session_id)
        if identity.get("status") != "verified":
            update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "runtime_page_identity_mismatch", {
                "stage": "verify_runtime_page", "session_id": session_id, "current_url": identity.get("page_url", ""),
            })
            return {"status": "BLOCKED", "reason": "runtime_page_identity_mismatch", "page_identity": identity}
        update_session_stage(session_id, "resumed")
    update_application_state(database, int(manifest["analysis_id"]), "applying", context=merged | {"stage": "resumed"})
    # A resume continues from the saved stage; it never discards the selected job/manifest context.
    return {"status": "resumed", "analysis_id": manifest["analysis_id"], "resume_from_stage": record["application_context"].get("stage"),
            "page_url": session_page_url(session_id) if session_id else merged.get("page_url", manifest.get("official_url", "")), "context": merged}


def start_user_assisted_session(manifest: dict[str, Any], database: str | Path) -> dict[str, Any]:
    """Start a Runtime-owned browser session; no existing Chrome tab is reused."""
    adapter = default_router().route(manifest)
    if isinstance(adapter, FeishuApplyAdapter):
        session = adapter.launch_runtime_session(manifest, int(manifest["analysis_id"]))
    else:
        session = open_dedicated_session(
            int(manifest["analysis_id"]), str(manifest["official_url"]),
            job_id=str(manifest.get("source_job_id") or manifest.get("job_id") or ""),
            company=str((manifest.get("job") or {}).get("company") or ""), adapter=adapter.name,
        )
    application_session = {
        key: session[key] for key in (
            "session_id", "company", "job_id", "target_url", "current_url", "adapter", "stage", "pause_reason",
        )
    }
    state = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "login", {
        "stage": "ensure_login", "page_url": session["current_url"], "session_id": session["session_id"],
        "adapter": adapter.name, "application_session": application_session,
        "resume_version": (manifest.get("resume_artifact") or {}).get("resume_version"),
        "resume_hash": (manifest.get("resume_artifact") or {}).get("file_hash"),
    })
    return {"status": "paused_need_user", "runtime_status": "NEED_USER_LOGIN", "session": session, "memory": state,
            "user_message": user_prompt("login", manifest.get("job", {}))}


def bootstrap_login(manifest: dict[str, Any], database: str | Path) -> dict[str, Any]:
    """Explicit login bootstrap action for WorkBuddy.

    It opens the dedicated normal Chrome profile at the requested job and
    pauses.  Login, QR, SMS and any CAPTCHA remain a human-only operation.
    """
    result = start_user_assisted_session(manifest, database)
    return {**result, "action_stage": "bootstrap_login", "browser_owner": "jobfit_runtime",
            "diagnostics": session_diagnostics(str((result.get("session") or {}).get("session_id") or ""))}


def manual_login_bootstrap(manifest: dict[str, Any], database: str | Path) -> dict[str, Any]:
    """Pause for login in a browser Chrome does not expose to automation.

    The continuation action starts a fresh Runtime CDP browser with this exact
    profile only after the user has closed the manual Chrome window.
    """
    adapter = default_router().route(manifest)
    bootstrap = open_manual_login_bootstrap(
        str(manifest["official_url"]), job_id=str(manifest.get("source_job_id") or manifest.get("job_id") or ""),
        company=str((manifest.get("job") or {}).get("company") or ""),
    )
    context = {
        "stage": "manual_login_bootstrap", "adapter": adapter.name,
        "application_session": {
            "bootstrap_id": bootstrap["bootstrap_id"], "company": bootstrap["company"], "job_id": bootstrap["job_id"],
            "target_url": bootstrap["target_url"], "profile_directory": bootstrap["profile_directory"],
            "browser_mode": "manual_login", "runtime_attached": False,
        },
        "resume_version": (manifest.get("resume_artifact") or {}).get("resume_version"),
        "resume_hash": (manifest.get("resume_artifact") or {}).get("file_hash"),
    }
    memory = update_application_state(database, int(manifest["analysis_id"]), "paused_need_user", "manual_login_required", context)
    return {
        "status": "paused_need_user", "runtime_status": "NEED_USER_LOGIN", "action_stage": "manual_login_bootstrap",
        "browser_owner": "user", "bootstrap": bootstrap, "memory": memory,
        "user_message": user_prompt("login", manifest.get("job", {})),
    }


def finalize_submission(database: str | Path, manifest: dict[str, Any], verification: dict[str, Any]) -> dict[str, Any]:
    """Memory changes to applied only after a reliable ATS success signal exists."""
    if verification.get("status") != "verified" or not verification.get("signals"):
        return {"status": "BLOCKED", "reason": "submission_not_verified"}
    artifact = manifest.get("resume_artifact") or {}
    final_url = str(verification.get("final_url") or manifest.get("official_url") or "")
    state = update_application_state(database, int(manifest["analysis_id"]), "applied", context={
        "verification": verification, "adapter": manifest.get("adapter"), "final_url": final_url,
        "uploaded_resume": manifest.get("uploaded_resume") or artifact.get("resume_version"),
    })
    audit = record_submission_audit(
        database, int(manifest["analysis_id"]), "submission_verified", {
            "signals": verification["signals"], "adapter": manifest.get("adapter"),
            "resume_version": artifact.get("resume_version"), "final_url": final_url,
        }, resume_hash=str(artifact.get("file_hash") or ""), final_url=final_url,
    )
    return {**state, "audit": audit}


def process_queue(items: list[dict[str, Any]], profile: dict[str, Any], database: str | Path, prepare: Any) -> dict[str, Any]:
    """Process each item independently: a pause never blocks later jobs."""
    results = []
    for item in items:
        try:
            prepared = prepare(item, profile, database)
            run = run_dry_application(prepared["manifest"], profile, database)
            results.append({"job_id": prepared["manifest"]["job_id"], "status": run["memory"]["status"], "result": run})
        except Exception as exc:
            results.append({"job_id": item.get("source_job_id") or item.get("id"), "status": "failed", "reason": str(exc)})
    return {"items": results, "paused_count": sum(item["status"] == "paused_need_user" for item in results),
            "continued_after_pause": len(results) > 1}
