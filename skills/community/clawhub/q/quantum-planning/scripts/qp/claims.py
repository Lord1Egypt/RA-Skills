import secrets

from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import brief
from qp import build
from qp import paths
from qp import types
from qp import views

def get_task(plan, data):
    tid = types.string(data.get("task_id"), "task ID", pattern=build.TASK_ID)
    require(tid in plan["tasks"], "Task is not in this plan.", "not_found", task_id=tid)
    return plan["tasks"][tid]


def claim_hint(plan, task):
    status = task["status"]
    if status == "in_progress":
        return f"{task['worker']} holds this claim. Use that worker ID, or stop it and requeue through orchestrate."
    if status == "done":
        return "The task is already done."
    if status == "blocked":
        return "The task is blocked. Reopen it with revise and task_id."
    if plan["phase"] != "ready":
        return f"The plan is in {plan['phase']}. Follow next_action from progress."
    if waiting := views.unmet(plan, task):
        return "Finish its dependencies first: " + ", ".join(waiting) + "."
    active = [other for other in plan["tasks"].values() if other["status"] == "in_progress"]
    if task not in runnable_tasks(plan, active, parallel=True):
        return "An active claim overlaps its files. Wait for it to finish."
    return "Claim it with next and this worker, or send complete, which claims inline work."


def running_task(plan, data):
    task = get_task(plan, data)
    worker = types.string(data.get("worker"), "worker", single_line=True)
    if task["status"] != "in_progress" or task.get("worker") != worker:
        raise PlanError("not_claimed", "The worker must claim this task via next.",
                        claimed_by=task["worker"] if task["status"] == "in_progress" else None,
                        status=task["status"], hint=claim_hint(plan, task))
    return task


def set_coordinator(plan, coordinator, mode="inline", run_id=None, *, implicit=False):
    record = {"id": coordinator, "mode": mode, "started_at": now().isoformat()}
    if implicit:
        record["implicit"] = True
    if run_id:
        record["run_id"] = run_id
    plan["orchestration"] = record
    return record


def ensure_coordinator(plan, worker="inline"):
    if "orchestration" not in plan:
        set_coordinator(plan, worker, implicit=True)


def require_coordinator(plan, value):
    owner = plan.get("orchestration", {}).get("id")
    if owner is None:
        hint = 'Register a coordinator first: orchestrate with "action": "start" and "coordinator".'
    elif value is None:
        hint = f'Resend this request with "coordinator": "{owner}".'
    else:
        hint = f'Only coordinator "{owner}" can do this. A new coordinator replaces it with orchestrate "takeover".'
    require(value is not None, "Supply the current coordinator ID.", "not_coordinator", coordinator=owner, hint=hint)
    coordinator = types.string(value, "coordinator", single_line=True)
    require(owner == coordinator, "Only the current coordinator can perform this operation.", "not_coordinator",
            coordinator=owner, hint=hint)
    return coordinator


def retire_claim(task):
    launches.retire(task)
    if worker := task.pop("worker", None):
        task.setdefault("retired_workers", []).append(worker)
    task.pop("execution", None)
    brief.reset_checklist(task)


def runnable_tasks(plan, active, *, parallel):
    return [task for task in plan["tasks"].values()
            if task["status"] == "pending" and not views.unmet(plan, task)
            and (not active or parallel and all(paths.disjoint(task, existing) for existing in active))]


def fresh_worker(plan, task):
    """Mint an attempt ID that no other plan shares and this plan never used, so it can key a native launch."""
    used = {worker for other in plan["tasks"].values()
            for worker in [other.get("worker"), *other.get("retired_workers", [])] if worker}
    attempt = len(task.get("retired_workers", [])) + 1
    while (worker := f"{plan['key']}-{task['id']}-w{attempt}-{secrets.token_hex(3)}") in used:
        pass
    return worker


def suggested_worker(plan, task):
    """The worker ID every view suggests for the task's next inline attempt: deterministic, and never one used."""
    owner = (plan.get("orchestration") or {}).get("id", "inline")
    used = {worker for other in plan["tasks"].values()
            for worker in [other.get("worker"), *other.get("retired_workers", [])] if worker}
    attempt = len(task.get("retired_workers", [])) + 1
    while (worker := f"{owner}-{task['id']}-a{attempt}") in used:
        attempt += 1
    return worker


def retry_with_worker(command, data, worker):
    """The same request with a usable worker; a delegated claim omits it, so next mints a launch-safe one."""
    request = {field: value for field, value in data.items() if field not in {"worker", "storage"}}
    if not (command == "next" and data.get("delegated") is True):
        request["worker"] = worker
    return {"command": command, "request": request}


def require_claim_coordinator(plan, data, delegated):
    """A claim, first or replayed, names the registered coordinator; an implicit one needs no ID."""
    coordinator = plan.get("orchestration")
    if delegated or (coordinator and not coordinator.get("implicit")):
        require_coordinator(plan, data.get("coordinator"))


def next_task(plan, data):
    worker = types.string(data["worker"], "worker", single_line=True) if "worker" in data else None
    task_id = types.string(data["task_id"], "task ID", pattern=build.TASK_ID) if "task_id" in data else None
    delegated = types.flag(data, "delegated")
    if delegated:
        require(task_id, "A delegated claim needs a specific task ID.", missing=["task_id"])
        held = get_task(plan, {"task_id": task_id})
        # Omitting worker replays the task's held claim; a new attempt gets its ID once a task is selected.
        worker = worker or (held["worker"] if held["status"] == "in_progress" else None)
    active = [task for task in plan["tasks"].values() if task["status"] == "in_progress"]
    owned = next((task for task in active if worker and task.get("worker") == worker), None)
    if owned:
        # The holder keeps its brief in every phase, so it can finish while the plan awaits an approval.
        require_claim_coordinator(plan, data, delegated)
        require(task_id in (None, owned["id"]), "This worker already holds a different task.", "worker_busy")
        return {"state": "ready", "worker": worker, "task": views.task_view(owned),
                "brief": brief.task_brief(plan, owned, commands=True)}, False
    if delegated:
        # A delegated request can return a held claim's route and launch ID, which only the coordinator may use.
        require_coordinator(plan, data.get("coordinator"))
    if waiting := views.phase_state(plan):
        return waiting, False

    parallel = types.flag(data, "parallel")
    available = runnable_tasks(plan, active, parallel=parallel)
    batch = []
    for task in available:
        if all(paths.disjoint(task, selected) for selected in batch) and task["files"] and not (len(task["files"]) <= 3 and task["delegation"]["context_bound"]):
            batch.append(task)
    selected = next((task for task in available if task_id in (None, task["id"])), None)
    if not selected:
        state = "busy" if active else "blocked"
        result = {"state": state, "progress": views.progress_view(plan)}
        if not parallel and any(task["id"] == task_id for task in runnable_tasks(plan, active, parallel=True)):
            # Its files are disjoint from every running claim, so only the missing parallel flag held it back.
            request = {field: value for field, value in data.items() if field != "storage"}
            result.update(next_request={"command": "next", "request": {"key": plan["key"], **request, "parallel": True}},
                          hint=f"{task_id} can run beside the running claims: send next_request, the same request "
                               "with parallel: true.")
        return result, False
    if delegated and not worker:
        worker = fresh_worker(plan, selected)
    if worker:
        if worker in selected.get("retired_workers", []):
            suggestion = suggested_worker(plan, selected)
            raise PlanError("retired_worker", "Use a new worker ID for this task attempt.", claimed_by=None,
                            next_request=retry_with_worker("next", {"key": plan["key"], **data}, suggestion),
                            hint=f"{worker} ended an earlier attempt. Send next_request, which claims the task as "
                                 f"{suggestion}. Omit worker on a delegated claim to get a fresh ID.")
        require_claim_coordinator(plan, data, delegated)
        ensure_coordinator(plan, worker)
        selected.update(status="in_progress", worker=worker,
                        execution={"mode": "delegated" if delegated else "inline", "claimed_at": now().isoformat()})
    claim = {"worker": worker} if worker else {}
    return {"state": "ready", **claim, "task": views.task_view(selected), "brief": brief.task_brief(plan, selected, commands=bool(worker)),
            "parallel_candidates": [entry["id"] for entry in batch] if len(batch) >= 2 else []}, bool(worker)
