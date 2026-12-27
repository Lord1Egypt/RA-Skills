from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import brief
from qp import build
from qp import claim_steps
from qp import claims
from qp import drift_state
from qp import ears
from qp import gates
from qp import paths
from qp import signals
from qp import types
from qp import views

# The spec fields each approval covers, as the spec command's requirements and design sections show them. Changing an
# approved field reopens its gate.
REQUIREMENTS_VIEW = drift_state.REQUIREMENTS_VIEW
DESIGN_VIEW = ("design", "components", "assumptions", "risks", "verification", "rollback")


# Fields a drift may change on its task. Its discipline, dependencies and delegation stay: a different kind of work
# is a separate task, added with revise.
DRIFT_TASK = {"title", "requirements", "checklist", "files", "context", "verify"}


def drift_task(value):
    patch = types.obj(value, "task", DRIFT_TASK)
    require(patch, "Send the task fields the drift changes, or leave task out.", field="task", allowed=sorted(DRIFT_TASK))
    parse = {"title": lambda item, name: types.string(item, name, single_line=True), "requirements": ears.requirements,
             "checklist": build.checklist_items, "context": build.task_context, "verify": build.task_verify,
             "files": lambda item, name: sorted({paths.project_path(path, f"{name}[{index}]")
                                                 for index, path in enumerate(types.items(item, name))})}
    return {field: parse[field](content, f"task.{field}") for field, content in patch.items()}


def drift_request(plan, task, data):
    """The drift request a refusal names: the caller's fields plus the actor fields this task's state needs."""
    request = {"key": plan["key"], "task_id": task["id"], "reason": data.get("reason")}
    request.update({field: data[field] for field in ("hard", "spec", "task") if field in data})
    if task["status"] == "in_progress":
        if claim_steps.delegated_claim(task):
            request.update(coordinator=plan["orchestration"]["id"], stopped=None)
            if launch_id := launches.current_id(task):
                request["launch_id"] = launch_id
        else:
            request["worker"] = task["worker"]
    return {"command": "drift", "request": request}


def drift_template(plan, task):
    """A drift request with every change field a caller fills, for errors that point a spec change at drift."""
    step = drift_request(plan, task, {"spec": {"requirements": None, "acceptance": None},
                                      "task": {"requirements": None, "checklist": None}})
    return step["request"]


def drift_actor(plan, task, data):
    """Only the holder of a claim, or its coordinator once a delegated worker stopped, may change its task. A sent
    launch_id is judged first in every task state: only a running claim's live launch can name one."""
    try:
        launches.named(plan, task, ("drift", None), data)
        if task["status"] != "in_progress":
            return
        if claim_steps.delegated_claim(task):
            require(types.flag(data, "stopped"), "Confirm that the worker has stopped.", "worker_not_stopped",
                    hint="Stop the delegated worker, then resend next_request with stopped: true.")
            claims.require_coordinator(plan, data.get("coordinator"))
        elif "coordinator" in data:
            claims.require_coordinator(plan, data["coordinator"])
        else:
            claims.running_task(plan, data)
    except PlanError as exc:
        exc.details.setdefault("next_request", drift_request(plan, task, data))
        raise


def drift(plan, data):
    """Change a task's spec or definition in one step, whatever its state, and gate the change as its plan requires.

    A claimed task loses its claim and a done task its evidence, so no earlier work speaks for the changed task. An
    ungated plan resumes the task at once. A gated plan re-approves what changed: requirements, then design, then the
    drift itself. A hard drift of an approved spec owes new requirements before their approval (owed).
    """
    require(plan["phase"] != "complete", "A completed plan is read-only.", "wrong_phase")
    task = claims.get_task(plan, data)
    reason = types.string(data.get("reason"), "drift reason")
    hard = types.enum_list(data.get("hard", []), signals.HARD, "hard")
    spec = ears.spec_fields(data.get("spec", {}))
    patch = drift_task(data["task"]) if "task" in data else {}
    drift_actor(plan, task, data)
    before = dict(plan["spec"])
    previous = plan["drifts"].get(task["id"])
    reopened = drift_state.requirements_at(plan)
    task_requirements_changed = "requirements" in patch and patch["requirements"] != task["requirements"]
    was_done = task["status"] == "done"
    discarded = task.get("evidence")
    if task["status"] in {"in_progress", "done"}:
        claims.retire_claim(task)
        for field in ("evidence", "preserved"):
            task.pop(field, None)
    # A baseline measured before the change cannot speak for the changed requirement: the next attempt measures anew.
    baseline = task.pop("eval_baseline", None)
    task.update(patch)
    brief.reset_checklist(task)
    drift_state.mark_drift(task, reason, was_done, discarded, baseline)
    task.update(status="blocked", reason=reason)
    if plan["phase"] == "validation":
        plan["phase"] = "ready"
    plan["spec"].update(spec)
    orphaned = orphaned_requirements(plan, task, before)
    was_gated = bool(plan["signals"]["hard"])
    requirements_changed = views.spec_view(plan["spec"], REQUIREMENTS_VIEW) != views.spec_view(before, REQUIREMENTS_VIEW)
    if hard and not was_gated:
        # Promotion gates the whole spec anew: the user approves requirements and design before the drift.
        gates.promote(plan, hard)
    elif hard:
        plan["signals"]["hard"] = sorted(set(plan["signals"]["hard"]) | set(hard))
    owes = []
    # A gated spec must cover what changed: a hard drift or new task requirements owe changed spec requirements.
    if was_gated and not requirements_changed and (hard or task_requirements_changed
                                                   or previous and "requirements" in drift_state.owed(plan, previous)):
        owes.append("requirements")
    elif plan["spec"] == before and not patch and not (hard and not was_gated):
        owes.append("change")
    if was_gated and (requirements_changed or owes == ["requirements"]):
        plan["phase"] = "requirements"
        if "design" not in spec:
            plan["spec"].pop("design", None)
    elif was_gated and views.spec_view(plan["spec"], DESIGN_VIEW) != views.spec_view(before, DESIGN_VIEW) \
            and plan["phase"] in {"tasks", "ready"}:
        plan["phase"] = "design"
    change = {"reason": reason, "hard": sorted(set(hard) | set(previous["hard"] if previous else [])),
              "gated": bool(plan["signals"]["hard"]), "unrevised": owes}
    if owes == ["requirements"]:
        # The requirements as this drift found them. An earlier drift's older snapshot would let the requirements
        # that drift asked for answer this one too; while it still owes, both snapshots are the same.
        change["requirements_at"] = reopened
    plan["drifts"][task["id"]] = change
    if not change["gated"] and not owes:
        drift_state.resume_drift(plan, task)
    build.audit(plan, "drift", f"{task['id']} {reason}")
    dependents = sorted(other["id"] for other in plan["tasks"].values() if task["id"] in other["depends"])
    result = {**views.progress_result(plan), **({"dependents": dependents} if dependents else {}),
              **({"warnings": orphaned} if orphaned else {})}
    started = drift_state.record_dependent_checks(plan, task, dependents)
    if started:
        # A done dependent stays done: its evidence verified its own requirements, which this drift did not change.
        # A running one keeps its claim. Both stay listed in dependent_checks until each is drifted or acknowledged.
        done = [tid for tid in started if plan["tasks"][tid]["status"] == "done"]
        running = [tid for tid in started if tid not in done]
        parts = []
        if done:
            parts.append(f"{', '.join(done)} {'is' if len(done) == 1 else 'are'} done")
        if running:
            parts.append(f"{', '.join(running)} {'is' if len(running) == 1 else 'are'} in progress on the old "
                         f"{task['id']}")
        result["hint"] = (f"{' and '.join(parts)}: check each against this change, and drift each one it breaks, so "
                          "it is redone at a new revision, or acknowledge each that holds with revise acknowledge and reason. "
                          "dependent_checks in status lists them until then, and finalize waits for them.")
    return result, True


def orphaned_requirements(plan, task, before):
    """Warn about each other task that still lists a requirement this drift removed from the spec: its own
    requirements change only through a drift of it."""
    removed = set(before.get("requirements") or []) - set(plan["spec"].get("requirements") or [])
    warnings = []
    for other in plan["tasks"].values():
        dropped = [text for text in other["requirements"] if text in removed]
        if other["id"] != task["id"] and dropped:
            warnings.append(f"{other['id']} still lists {len(dropped)} requirement(s) this drift removed from the "
                            f"spec: {'; '.join(dropped)} Drift {other['id']} to change them, or restore them in the "
                            "spec.")
    return warnings


def drift_commands(plan, data):
    """The drift request for the task a revise names, so a change of that task's definition goes through drift.
    A request that names no task gets none: guessing one could end an unrelated claim."""
    named = data.get("task_id") if isinstance(data, dict) else None
    task = plan["tasks"].get(named) if isinstance(named, str) else None
    return {"drift": drift_template(plan, task)} if task and plan["phase"] != "complete" else {}


def to_drift(plan, data, message, code="invalid_request", **details):
    offered = drift_commands(plan, data)
    hint = ("Change this task's requirements or checklist, or its spec while it is claimed, with drift: fill "
            "commands.drift and send it." if offered else
            "To change one task's spec, requirements or checklist, send drift with its task_id.")
    return PlanError(code, message, **({"commands": offered} if offered else {}), hint=hint, **details)
