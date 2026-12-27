from qp import launches

from qp import claim_steps
from qp import claims
from qp import drift
from qp import drift_state
from qp import gates
from qp import orchestrate
from qp import waves

def next_request(plan, action):
    """The request that performs next_action, with null for each value the caller supplies, or None for a wait."""
    tasks = list(plan["tasks"].values())
    owner = plan.get("orchestration") or {}
    claim_owner = {} if not owner or owner.get("implicit") else {"coordinator": owner["id"]}

    def request(command, **fields):
        return {"command": command, "request": {"key": plan["key"], **fields}}

    def task_where(condition):
        return next(task for task in tasks if condition(task))

    def claim_request(task_id, status_action, **fields):
        task = plan["tasks"][task_id]
        run = launches.run_of(task)
        return request("orchestrate", action=status_action, coordinator=owner["id"], task_id=task_id,
                       worker=task["worker"], **({"run_id": run} if run else {}), **fields)

    def requeue(task_id):
        # The live launch, when one remains, names the attempt this requeue ends.
        live = launches.current_id(plan["tasks"][task_id])
        return claim_request(task_id, "requeue", **({"launch_id": live} if live else {}), stopped=None, reason=None)

    wave = plan["waves"][-1] if plan["waves"] and "decision" not in plan["waves"][-1] else None
    if action == "dispatch":
        claimed = [task for task in tasks if task["status"] == "in_progress"]
        if not owner:
            # Execution starts by registering its one coordinator. An implicit inline one, which a claim registers,
            # already accepts the next claim without a coordinator, so it needs no start.
            return request("orchestrate", action="start", coordinator=None)
        task = claims.runnable_tasks(plan, claimed, parallel=True)[0]
        if launches.ended_with_route(task) and not claim_owner:
            # A delegated claim needs a registered coordinator; with claims running, only their implicit owner can.
            return request("orchestrate", action="start", coordinator=owner["id"] if claimed else None)
        if launches.ended_with_route(task):
            # The attempt that ended still had a route, so the task is offered to a worker again. The coordinator
            # fills capabilities from this turn's orchestrator_capabilities; the CLI never guesses them.
            return request("next", task_id=task["id"], delegated=True, capabilities=None, parallel=True,
                           **claim_owner)
        return request("next", task_id=task["id"], worker=claims.suggested_worker(plan, task), parallel=True, **claim_owner)
    if action == "explore":
        return request("wave-probe", probe=None) if wave else request("wave-open", hypothesis=None, criterion=None)
    if action == "record_probes":
        return request("wave-probe", probe_id=waves.unrecorded_probes(wave)[0]["id"], evidence=None)
    if action == "close_wave":
        return request("wave-close", decision=None, evidence=None)
    if action == "converge":
        return request("converge", evidence=None, tasks=None)
    if action == "escalate":
        return request("revise", hard=None, reason=None)
    if action in {"approve_requirements", "approve_design"}:
        return request("approve", phase=action.removeprefix("approve_"))
    if action == "approve_drift":
        return request("approve", phase="drift", task_id=task_where(lambda task: drift_state.approvable_drift(plan, task["id"]))["id"])
    # A spec revision counts for every open drift, so a proposal names no task.
    if action == "propose_requirements":
        return request("revise", spec={"requirements": None, "acceptance": None}, reason=None)
    if action == "propose_design":
        return request("revise", spec={"design": None}, reason=None)
    if action == "add_tasks":
        return request("revise", tasks=None, reason=None)
    if action == "revise_blocked":
        task = task_where(lambda task: task["status"] == "blocked" and task["id"] not in plan["drifts"])
        return request("revise", task_id=task["id"], reason=None)
    if action == "revise_spec":
        # A drift sent without its change gets the change through drift again.
        return {"command": "drift", "request": drift.drift_template(plan, plan["tasks"][drift_state.unrevised(plan, "change")[0]])}
    if action == "check_dependents":
        return request("revise", acknowledge=sorted(plan["dependent_checks"]), reason=None)
    if action == "finalize":
        return request("finalize", evidence=gates.finalize_evidence(plan), **claim_owner)
    if action in {"reconcile_takeover", "recover_overdue", "reconcile_launch", "track_launch", "reconcile_phase",
                  "resume_inline", "cancellation_pending"}:
        if not owner:
            # A claim from before coordinators existed is recovered only after one registers.
            return request("orchestrate", action="start", coordinator=None)
        status = orchestrate.execution_status(plan)
        actionable = [entry for entry in status["active"]
                      if not entry.get("cancel_requested_at") and not entry.get("inherited")]
        if action == "reconcile_takeover":
            return requeue(status["inherited"][0])
        if action == "cancellation_pending":
            # Requeue once the cancelled run has stopped: stopped true confirms it.
            return requeue(status["cancellation_pending"][0])
        if action == "track_launch":
            task = plan["tasks"][status["unconfirmed"][0]]
            return claim_request(task["id"], "track", launch_id=launches.current_id(task), run_id=None)
        if action == "recover_overdue":
            # Cancel first: the run may still be alive, and requeue needs it stopped. A run-less claim is requeued.
            task_id = status["overdue"][0]
            return claim_request(task_id, "cancel-requested") if launches.run_of(plan["tasks"][task_id]) else requeue(task_id)
        if action == "reconcile_launch":
            # A claim with no route left can only be released.
            return requeue(status["unconfirmed"][0])
        inline = [plan["tasks"][entry["id"]] for entry in actionable if entry.get("mode") == "inline"]
        if action == "reconcile_phase":
            # Settle active work before the approval: finish an inline claim, or stop and release a worker.
            return claim_steps.claim_step(plan, inline[0]) if inline else requeue(actionable[0]["id"])
        return claim_steps.claim_step(plan, inline[0])
    return None

