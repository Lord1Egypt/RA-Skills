from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import build
from qp import claim_steps
from qp import claims
from qp import drift_state
from qp import evidence as evidence_mod
from qp import findings
from qp import types
from qp import views

STATUSES = {"pending", "in_progress", "blocked", "done"}


def task_status(plan, data):
    status = types.choice(data.get("status"), STATUSES - {"in_progress"}, "status")
    task = claims.get_task(plan, data)
    if status == "done" and task["status"] == "done" and task.get("worker") == data.get("worker"):
        return evidence_mod.repeated_completion(plan, task, data)
    task = claims.running_task(plan, data)
    preserved = findings.finding_ids(plan, data.get("preserved", []))
    require(status == "done" or not preserved, "Send preserved only with status done.")
    execution = task.get("execution", {})
    if claim_steps.delegated_claim(task):
        claims.require_coordinator(plan, data.get("coordinator"))
    launch, target = evidence_mod.completing_launch(plan, task, ("task-status", status), data)
    if claim_steps.delegated_claim(task):
        if status == "done":
            execution["integration"] = evidence_mod.integration_text(data.get("integration"))
        else:
            require(status == "blocked", "Use orchestrate requeue to release a delegated claim.", "wrong_phase")
            require(types.flag(data, "stopped"), "Confirm that the worker has stopped.", "worker_not_stopped")
    if status == "pending":
        require(types.flag(data, "stopped"), "Confirm that the previous attempt has stopped.", "worker_not_stopped")
    claims.ensure_coordinator(plan, task["worker"])
    if status == "done":
        # Sent evidence is judged first, so a malformed field is named before the checklist state.
        if "evidence" in data:
            evidence_mod.evidence_for(task["discipline"], data["evidence"], reopened="reopened" in task)
        missing = [item["id"] for item in task["checklist"] if not item["checked"]]
        require(not missing, "Complete the checklist before marking done.", "checklist_incomplete", missing=missing)
        # Recording an invariant never confirms it: the recorder may have broken it since, so every one is listed.
        unacknowledged = [finding["id"] for finding in findings.invariants_to_preserve(plan, task) if finding["id"] not in preserved]
        require(not unacknowledged, "Confirm that each overlapping invariant still holds and list its ID in preserved.",
                "invariants_unacknowledged", missing=unacknowledged,
                hint="Send the commands.complete from the note that recorded it, or from next with the same worker "
                     "and coordinator, which lists every invariant to confirm.")
        evidence = evidence_mod.evidence_for(task["discipline"], data.get("evidence"), reopened="reopened" in task)
        evidence_mod.current_evidence(plan, task, data, claim_steps.claim_recovery(plan, task)[0] if claim_steps.delegated_claim(task)
                         else claim_steps.claim_commands(plan, task))
        if task["discipline"] == "EDD":
            baseline = task.get("eval_baseline")
            require(baseline and all(evidence[field] == baseline[field] for field in baseline),
                    "Use the same suite, metrics and run count as the recorded baseline.", "invalid_evidence")
        task["evidence"] = evidence
        if preserved:
            task["preserved"] = preserved
        if launch is not None and (actual := launches.finish(launch, target)):
            # The completing launch's route ran the task, unless a record names that same launch with another route.
            records = plan.setdefault("delegation_records", {})
            record = records.get(f"{task['id']}/implement")
            if not (record and record.get("launch_id") == launch["id"]):
                records[f"{task['id']}/implement"] = {"actual": actual, "delegation_fallback": None, "reason": None,
                                                      "attempt": launches.attempt_number(task),
                                                      "launch_id": launch["id"]}
    else:
        task["reason"] = types.string(data.get("reason"), "reason")
        findings.record_reason(plan, task, task["worker"], "Blocked" if status == "blocked" else "Released", task["reason"])
        claims.retire_claim(task)
    task["status"] = status
    if all(item["status"] == "done" for item in plan["tasks"].values()):
        plan["phase"] = "validation" if plan["signals"]["hard"] else "complete"
    return views.task_result(plan, task), True


def finalize(plan, data):
    require(plan["phase"] == "validation", "Final validation follows completion of all gated SDD tasks.",
            "wrong_phase")
    coordinator = plan.get("orchestration")
    if coordinator and not coordinator.get("implicit"):
        claims.require_coordinator(plan, data.get("coordinator"))
    if open_checks := sorted(plan.get("dependent_checks", {})):
        raise PlanError("dependent_checks_open", "Check every task in dependent_checks before final validation.",
                        tasks=open_checks,
                        commands={"revise": {"key": plan["key"], "acknowledge": open_checks, "reason": None}},
                        hint="Check each listed task against the change. Drift each one it breaks; send "
                             "commands.revise with the reason for those that still hold, listing only those.")
    evidence = evidence_mod.evidence_for("verify-only", data.get("evidence"))
    evidence_mod.current_evidence(plan, None, data, {"finalize": {"key": plan["key"], "evidence": finalize_evidence(plan),
                                                     **({"coordinator": coordinator["id"]} if coordinator
                                                        and not coordinator.get("implicit") else {})}})
    claims.ensure_coordinator(plan)
    plan["final_evidence"] = evidence
    plan["phase"] = "complete"
    build.audit(plan, "finalize", "Validated gated SDD acceptance")
    return views.progress_result(plan), True


def finalize_evidence(plan):
    """The final validation template; once the plan drifted, it names the plan revision it validates."""
    revision = evidence_mod.plan_requirement_revision(plan)
    marker = {"revision": revision} if revision > 1 else {}
    return {"commands": [{"command": None, "exit_code": None, "result": None}], **marker}


def approve(plan, data):
    phase = types.choice(data.get("phase"), {"requirements", "design", "drift"}, "phase")
    if phase == "drift":
        task = claims.get_task(plan, data)
        require(drift_state.approvable_drift(plan, task["id"]) and plan["phase"] in {"tasks", "ready"},
                "Approve a drift once its owed revision is recorded and the requirements and design gates it "
                "reopened are approved.", "wrong_phase")
        drift_state.resume_drift(plan, task)
    else:
        require(plan["phase"] == phase, "This approval does not match the current phase.", "wrong_phase")
        field = phase if phase == "design" else "requirements"
        require(plan["spec"].get(field) and (phase == "design" or plan["spec"].get("acceptance")),
                "Provide the phase deliverables before requesting approval.", "wrong_phase")
        if phase == "requirements":
            # Done work verified the requirements approved before: a drift or revise that changed them, in any
            # phase, leaves each done task to check against the ones approved now.
            drift_state.record_requirement_checks(plan)
            plan["approved_requirements"] = drift_state.requirements_view(plan)
        plan["phase"] = "design" if phase == "requirements" else ("ready" if plan["tasks"] else "tasks")
    build.audit(plan, "approve", phase if phase != "drift" else f"drift {data['task_id']}")
    return views.progress_result(plan), True


def promote(plan, hard):
    plan["strategy"] = "SDD"
    plan["signals"]["hard"] = sorted(set(plan["signals"]["hard"]) | set(hard))
    plan["spec"].pop("design", None)
    plan["phase"] = "requirements"
