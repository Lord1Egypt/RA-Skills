from datetime import datetime, timedelta

from qp import launches
from qp.store import now, require

from qp import build
from qp import claims
from qp import drift_state
from qp import findings
from qp import gates
from qp import routing
from qp import types
from qp import views

# Lists a coordinator acts on next; mutation results include only the nonempty ones.
ACTION_LISTS = ("runnable", "overdue", "unconfirmed", "inherited", "cancellation_pending", "blocked_ids")


def execution_status(plan):
    active = []
    timestamp = now()
    inherited_workers = (plan.get("orchestration") or {}).get("inherited_workers", {})
    for task in plan["tasks"].values():
        if task["status"] != "in_progress":
            continue
        execution = task["execution"]
        # The candidate pool stays out of status; the launch ID is what a coordinator matches a native launch by.
        entry = {"id": task["id"], "worker": task["worker"], **launches.claim_view(task)}
        if inherited_workers.get(task["id"]) == task["worker"]:
            entry["inherited"] = True
        if execution["mode"] == "delegated" and "run_id" not in entry:
            entry["launch_pending"] = True
        if deadline := entry.get("deadline_at"):
            entry["overdue"] = datetime.fromisoformat(deadline) <= timestamp
        active.append(entry)

    pending = [entry["id"] for entry in active if entry.get("cancel_requested_at")]
    inherited = [entry["id"] for entry in active if entry.get("inherited")]
    actionable = [entry for entry in active if not entry.get("cancel_requested_at") and not entry.get("inherited")]
    overdue = [entry["id"] for entry in actionable if entry.get("overdue")]
    # A claim with no route left is released before anything else is dispatched, so it is listed first.
    exhausted = [entry["id"] for entry in actionable if entry.get("routes_exhausted")]
    unconfirmed = exhausted + [entry["id"] for entry in actionable if entry["id"] not in exhausted
                               and entry.get("launch_pending")]
    runnable = []
    if plan["phase"] == "ready":
        claimed = [task for task in plan["tasks"].values() if task["status"] == "in_progress"]
        runnable = [task["id"] for task in claims.runnable_tasks(plan, claimed, parallel=True)]
        if runnable:
            state = "dispatch"
        elif overdue:
            state = "worker_deadline"
        elif unconfirmed:
            state = "launch_unconfirmed"
        else:
            state = "waiting_for_worker" if active else "blocked"
    else:
        state = views.phase_state(plan)["state"]
    plan_next, blocked = views.plan_action(plan)
    if exhausted:
        next_action = "reconcile_launch"
    elif runnable:
        next_action = "dispatch"
    elif inherited:
        next_action = "reconcile_takeover"
    elif overdue:
        next_action = "recover_overdue"
    elif unconfirmed:
        # A fresh launch is tracked by its ID; a claim with no route left (listed first) can only be released.
        first = next(entry for entry in actionable if entry["id"] == unconfirmed[0])
        next_action = "track_launch" if first.get("launch_pending") else "reconcile_launch"
    elif plan["phase"] != "ready" and any(entry.get("mode") == "inline" for entry in actionable):
        # An inline claim is finished before an approval; a tracked worker keeps running and is awaited below.
        next_action = "reconcile_phase"
    elif plan_next in {"revise_blocked", "revise_spec"}:
        next_action = plan_next
    elif any(entry.get("mode") == "inline" for entry in actionable):
        next_action = "resume_inline"
    elif pending:
        next_action = "cancellation_pending"
    elif actionable:
        # Workers run within their deadlines and nothing else can start: their events, not a cancellation, move on.
        next_action = "await_event"
    else:
        # Every approval, a drift's included, waits until no claim runs, so the user approves a settled plan.
        next_action = plan_next
    return {"state": state, "next_action": next_action, "coordinator": plan.get("orchestration"),
            "runnable": runnable, "active": active, "overdue": overdue, "unconfirmed": unconfirmed,
            "inherited": inherited, "cancellation_pending": pending, "progress": views.compact(plan),
            **({"blocked_ids": blocked} if blocked else {}),
            **({"dependent_checks": checks} if (checks := drift_state.dependent_checks(plan)) else {}),
            **({"await": await_details(actionable)} if next_action == "await_event" else {})}


def await_details(actionable):
    """The soonest worker deadline and how to wait for it, for every result whose next_action is await_event."""
    deadline = min((entry["deadline_at"] for entry in actionable if "deadline_at" in entry), default=None)
    hint = "End the turn: each tracked worker's completion event wakes you. Then handle that event."
    if deadline:
        hint += f" If no event arrives by {deadline}, orchestrate names recover_overdue."
    return {"deadline_at": deadline, "hint": hint}


def mutation_result(plan, task=None):
    status = execution_status(plan)
    owner = plan.get("orchestration")
    return {**({"task_id": task["id"], "status": task["status"]} if task else {}),
            "coordinator": {"id": owner["id"], "mode": owner["mode"]} if owner else None,
            "progress": views.progress_view(plan), "next_action": status["next_action"],
            **{field: status[field] for field in (*ACTION_LISTS, "await") if status.get(field)}}


def orchestrate(plan, data):
    action = types.choice(data.get("action", "status"), ACTIONS, "action")
    if action not in {"status", "track"}:
        # A worker can finish the last task before its track arrives; that late track still records its run.
        require(plan["phase"] != "complete", "A completed plan is read-only.", "wrong_phase")
    return ACTIONS[action](plan, data)


def report_status(plan, data):
    # Whether a delegated claim can route at all, so the coordinator picks inline work before calling next.
    return {**execution_status(plan), "models_json": routing.models_state()}, False


def register(plan, data):
    """start, handoff and takeover: name the coordinator that owns every claim's events."""
    action = data.get("action")
    coordinator = types.string(data.get("coordinator"), "coordinator", single_line=True)
    current = plan.get("orchestration")
    if action == "start" and current:
        adopting_idle_plan = current.get("implicit") and not views.compact(plan)["in_progress"]
        if not adopting_idle_plan:
            claims.require_coordinator(plan, coordinator)
        if not current.get("implicit"):
            return mutation_result(plan), False
    if action == "handoff":
        claims.require_coordinator(plan, coordinator)
        require(not views.compact(plan)["in_progress"], "Drain active claims before changing their event owner.",
                "workers_active")
        coordinator = types.string(data.get("successor"), "successor", single_line=True)
    if action == "takeover":
        previous = types.string(data.get("previous"), "previous coordinator", single_line=True)
        claims.require_coordinator(plan, previous)
        require(types.flag(data, "stopped"), "Confirm that the previous coordinator has stopped.",
                "coordinator_not_stopped")
    mode = types.choice(data.get("mode", "inline"), {"inline", "delegated"}, "mode")
    run_id = types.string(data.get("run_id"), "coordinator run ID", single_line=True) if mode == "delegated" else None
    reason = types.string(data.get("reason"), "coordinator transition reason") if action != "start" else coordinator
    owner = claims.set_coordinator(plan, coordinator, mode, run_id)
    if action == "takeover":
        owner["inherited_workers"] = {task["id"]: task["worker"] for task in plan["tasks"].values()
                                      if task["status"] == "in_progress"}
    build.audit(plan, f"orchestrate-{action}", reason)
    return mutation_result(plan), True


def claim_task(plan, data):
    """The task a claim action is about, after the coordinator check every claim action shares."""
    claims.require_coordinator(plan, types.string(data.get("coordinator"), "coordinator", single_line=True))
    return claims.get_task(plan, data)


def track_launch(plan, data):
    task = claim_task(plan, data)
    run_id = types.string(data.get("run_id"), "worker run ID", single_line=True)
    # The launch names its claim, so a track without worker reads it from the task; launches.named still judges both.
    worker = types.string(data.get("worker", task.get("worker")), "worker", single_line=True)
    timeout = data.get("timeout_seconds", 900)
    require(type(timeout) is int and 0 < timeout <= 86400, "Provide a task deadline of up to one day.")
    require(task["status"] != "in_progress" or task.get("execution", {}).get("mode") == "delegated",
            "Track an explicitly delegated claim.", "wrong_phase")
    launch, target = launches.named(plan, task, ("orchestrate", "track"), data, worker=worker, run_id=run_id)
    deadline = now() + timedelta(seconds=timeout)
    changed = launches.apply(launch, target, run_id=run_id, deadline_at=deadline.isoformat())
    return mutation_result(plan, task), changed


def request_cancellation(plan, data):
    claim_task(plan, data)
    task = claims.running_task(plan, data)
    launches.named(plan, task, ("orchestrate", "cancel-requested"), data)
    run_id = types.string(data.get("run_id"), "worker run ID", single_line=True)
    require(launches.run_of(task) == run_id, "The worker run does not match the active claim.", "run_mismatch")
    inherited_workers = plan["orchestration"].get("inherited_workers", {})
    require(inherited_workers.get(task["id"]) != task["worker"],
            "Reconcile the inherited claim with the previous event owner.", "inherited_claim")
    changed = launches.request_cancel(task, run_id)
    return mutation_result(plan, task), changed


def requeue_claim(plan, data):
    claim_task(plan, data)
    coordinator = plan["orchestration"]["id"]
    task = claims.running_task(plan, data)
    launches.named(plan, task, ("orchestrate", "requeue"), data)
    require(types.flag(data, "stopped"), "Confirm that the worker has stopped before reassigning it.", "worker_not_stopped")
    require(launches.run_of(task) == data.get("run_id"), "The worker run does not match the active claim.",
            "run_mismatch")
    reason = types.string(data.get("reason"), "requeue reason")
    findings.record_reason(plan, task, coordinator, f"Requeued {task['worker']}", reason)
    task.update(status="pending", reason=reason)
    claims.retire_claim(task)
    build.audit(plan, "orchestrate-requeue", f"{task['id']} {reason}")
    return mutation_result(plan, task), True


# Every orchestrate action and its handler; plan.HANDLERS lists them for the launch-scope tests.
ACTIONS = {"status": report_status, "start": register, "handoff": register, "takeover": register,
           "track": track_launch, "cancel-requested": request_cancellation, "requeue": requeue_claim}


def approve(plan, data):
    """Record a user approval. Each approval, a drift's included, is accepted only while status names it, so every
    running claim is settled first, as reconcile_phase, resume_inline and await_event say."""
    phase = data.get("phase")
    if phase in {"requirements", "design", "drift"}:
        step = execution_status(plan)["next_action"]
        require(step == f"approve_{phase}", "Settle the plan's next step before this approval.", "wrong_phase",
                next_action=step, hint=f"orchestrate names {step}; follow its next_request, then approve {phase}.")
    return gates.approve(plan, data)
