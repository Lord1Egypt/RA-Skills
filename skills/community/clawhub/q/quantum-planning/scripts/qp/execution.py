import re

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import claim_steps
from qp import claims
from qp import evidence
from qp import gates
from qp import types
from qp import views

ITEM_ID = re.compile(r"C-[0-9]+\Z")


def prepare_edd(plan, data):
    task = claims.running_task(plan, data)
    claim_steps.claim_launch(plan, task, ("prepare-edd", None), data)
    require(task["discipline"] == "EDD", "Eval baselines apply only to EDD tasks.")
    try:
        baseline = types.obj(data.get("baseline"), "baseline", {"dataset", "graders", "baseline", "threshold", "runs"})
        for field in ("dataset", "graders"):
            types.string(baseline.get(field), f"baseline.{field}")
        for field in ("baseline", "threshold"):
            evidence.rate(baseline.get(field), f"baseline.{field}")
        evidence.count(baseline.get("runs"), "baseline.runs", "Record at least two runs of the same baseline suite.")
        if "eval_baseline" in task:
            require(task["eval_baseline"] == baseline, "The baseline is already fixed for this task.")
            return {"task_id": task["id"], "baseline": baseline,
                    "commands": {"complete": claim_steps.claim_step(plan, task)["request"]}}, False
        require(not any(item["checked"] for item in task["checklist"]),
                "Fix the eval baseline before recording completed work.")
        # A baseline measured before a drift cannot speak for the changed requirement: the drift kept its digest.
        require(not evidence.discarded_evidence(task, baseline),
                "This baseline repeats the one a drift discarded, so it was measured before the change.",
                field="baseline", hint="Measure the baseline again against the changed requirement and send what "
                                       "you observed; a body identical to the discarded one is refused again.")
    except PlanError as exc:
        raise PlanError("invalid_evidence", str(exc), **exc.details) from exc
    task["eval_baseline"] = baseline
    return {"task_id": task["id"], "baseline": baseline,
            "commands": {"complete": claim_steps.claim_step(plan, task)["request"]}}, True


def require_eval_baseline(task):
    require(task["discipline"] != "EDD" or "eval_baseline" in task,
            "Save an EDD baseline before checking off completed work.", "invalid_evidence")


def check(plan, data):
    task = claims.running_task(plan, data)
    claim_steps.claim_launch(plan, task, ("check", None), data)
    item_id = types.string(data.get("item_id"), "checklist ID", pattern=ITEM_ID)
    item = next((item for item in task["checklist"] if item["id"] == item_id), None)
    require(item is not None, "Unknown checklist item.", "not_found")
    mark = types.flag(data, "checked", True)
    if mark:
        require_eval_baseline(task)
    changed = item["checked"] != mark
    item["checked"] = mark
    return views.task_result(plan, task, remaining=[entry["id"] for entry in task["checklist"] if not entry["checked"]]), changed


def mark_checked(task, value):
    if value == "all":
        ids = [item["id"] for item in task["checklist"]]
    else:
        ids = [types.string(item, "checklist ID", pattern=ITEM_ID) for item in types.items(value, "checked")]
    by_id = {item["id"]: item for item in task["checklist"]}
    unknown = sorted(set(ids) - by_id.keys())
    require(not unknown, "Unknown checklist item.", "not_found", unknown=unknown)
    if ids:
        require_eval_baseline(task)
    for item_id in ids:
        by_id[item_id]["checked"] = True


def complete(plan, data):
    """Mark the listed checks and finish the task in one transition. A failure leaves the plan unchanged."""
    task = claims.get_task(plan, data)
    worker = types.string(data.get("worker"), "worker", single_line=True)
    if task["status"] == "done" and task.get("worker") == worker:
        return evidence.repeated_completion(plan, task, data)
    if task["status"] == "pending":
        claim = {"task_id": task["id"], "worker": worker, "parallel": True}
        if "coordinator" in data:
            claim["coordinator"] = data["coordinator"]
        try:
            claims.next_task(plan, claim)
        except PlanError as exc:
            if exc.code == "retired_worker":
                # The retired attempt's evidence and launch never speak for the next one: the retry observes anew.
                sent = {field: value for field, value in data.items() if field not in {"launch_id", "integration"}}
                retry = claims.retry_with_worker("complete", {"key": plan["key"], **sent}, claims.suggested_worker(plan, task))
                retry["request"]["evidence"] = evidence.evidence_template(task)
                exc.details.update(next_request=retry, hint="Run the task's verification again with the new worker, "
                                                            "fill next_request's evidence with what you observed, and "
                                                            "send it.")
            raise
    task = claims.running_task(plan, data)
    if claim_steps.delegated_claim(task):
        # A stale brief learns that before any check on its evidence; task_status judges the launch again, unchanged.
        claims.require_coordinator(plan, data.get("coordinator"))
    evidence.completing_launch(plan, task, ("complete", None), data)
    mark_checked(task, data.get("checked", []))
    result, _ = gates.task_status(plan, {**data, "status": "done"})
    if "reason" in data:
        task["reason"] = types.string(data["reason"], "completion reason")
    return result, True
