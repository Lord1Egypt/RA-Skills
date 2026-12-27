from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import evidence
from qp import findings

def delegated_claim(task):
    """A delegated claim is completed for its coordinator, with integration and the launch the brief was issued for."""
    return task.get("execution", {}).get("mode") == "delegated"


def explicit_record(record, task):
    """Whether a role record speaks for the task's current attempt. A record stored before attempts were numbered does."""
    number = launches.attempt_number(task)
    return record.get("attempt", number) == number


def worker_commands(plan, task, preserve):
    request = {"key": plan["key"], "task_id": task["id"], "worker": task["worker"]}
    owner = plan.get("orchestration")
    delegated = delegated_claim(task)
    complete = dict(request)
    if owner and (delegated or not owner.get("implicit")):
        complete["coordinator"] = owner["id"]
    complete.update(checked="all", evidence=evidence.evidence_template(task), preserved=[finding["id"] for finding in preserve])
    launch = {}
    if delegated:
        complete["integration"] = None
        if launch_id := launches.current_id(task):
            # Every request the brief offers names its launch, so one from a replaced launch is refused (SCOPED).
            launch = {"launch_id": launch_id}
    complete.update(launch)
    note = {**request, **launch, "kind": None, "paths": task["files"][:findings.MAX_FINDING_PATHS] or ["."], "text": None}
    commands = {"complete": complete, "note": note}
    if task["discipline"] == "EDD" and "eval_baseline" not in task:
        # complete refuses EDD work without a baseline, so the brief names that step first.
        commands["prepare_edd"] = {**request, **launch, "baseline": None}
    return commands


def claim_commands(plan, task):
    """The held claim's remaining steps in order: prepare_edd while the EDD baseline is missing, then complete."""
    commands = worker_commands(plan, task, findings.invariants_to_preserve(plan, task))
    return {name: commands[name] for name in ("prepare_edd", "complete") if name in commands}


def claim_step(plan, task):
    """The request that moves a held claim forward: save the EDD baseline, or complete it."""
    name, request = next(iter(claim_commands(plan, task).items()))
    return {"command": name.replace("_", "-"), "request": request}


def claim_recovery(plan, task):
    """The steps that move a delegated claim on after a refusal: its current launch's worker steps, or, once no route
    remains, the requeue that releases it, since a worker template without a live launch cannot run."""
    if launches.current(task):
        return claim_commands(plan, task), (" commands holds the current launch's steps: send commands.prepare_edd "
                                            "first while it is present, then commands.complete.")
    requeue = {"key": plan["key"], "action": "requeue", "coordinator": plan["orchestration"]["id"],
               "task_id": task["id"], "worker": task["worker"], "stopped": None, "reason": None}
    return {"orchestrate": requeue}, (" No route remains: stop the worker, then send commands.orchestrate to requeue "
                                      "the claim and run it inline.")


def claim_launch(plan, task, request, data, **guards):
    """Judge the launch a worker's request names (launches.named). A refusal carries the claim's current steps."""
    try:
        return launches.named(plan, task, request, data, **guards)
    except PlanError as exc:
        if task["status"] == "in_progress" and delegated_claim(task):
            exc.details["commands"], hint = claim_recovery(plan, task)
            exc.details["hint"] = exc.details.get("hint", "") + hint
        raise
