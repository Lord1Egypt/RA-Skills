from qp import launches

from qp import claims
from qp import drift_state
from qp import evidence
from qp import waves as waves_mod

# Above this many pending tasks, agents spend more calls on coordination than on the work itself.
MAX_PENDING = 20
# Claim state and planner policy that a worker never acts on. The brief carries the context route.
WORKER_HIDDEN = {*launches.HISTORY, "execution", "delegation", "evidence", "preserved", "context"}


def compact(plan):
    tasks = plan["tasks"]
    return {
        "key": plan["key"], "strategy": plan["strategy"], "phase": plan["phase"], "revision": plan["revision"],
        "done": sum(task["status"] == "done" for task in tasks.values()),
        "total": len(tasks),
        "blocked": [{"id": tid, "reason": task["reason"]} for tid, task in tasks.items() if task["status"] == "blocked"],
        "waiting": [{"id": tid, "depends": waiting} for tid, task in tasks.items()
                    if task["status"] == "pending" and (waiting := unmet(plan, task))],
        "in_progress": [tid for tid, task in tasks.items() if task["status"] == "in_progress"],
    }


def progress_view(plan):
    tasks = plan["tasks"].values()
    return {"phase": plan["phase"], "done": sum(task["status"] == "done" for task in tasks), "total": len(tasks)}


def spec_view(spec, fields):
    return {field: spec.get(field) for field in fields}


def plan_action(plan):
    """Name the one step that moves the plan forward, and the blocked tasks that need an owner.

    Every action names a request the CLI accepts in this state; qp.orchestrate_next builds its next_request.
    """
    tasks = plan["tasks"].values()
    blocked = [task["id"] for task in tasks if task["status"] == "blocked"]
    claimed = [task for task in tasks if task["status"] == "in_progress"]
    phase = plan["phase"]
    if phase == "exploration":
        waves = plan["waves"]
        if waves and "decision" not in waves[-1]:
            wave = waves[-1]
            if not waves_mod.wave_exhausted(wave):
                action = "explore"
            else:
                # wave-close refuses a wave with reserved probes that have no recorded result.
                action = "record_probes" if waves_mod.unrecorded_probes(wave) else "close_wave"
        elif waves and waves[-1]["decision"] == "keep":
            action = "converge"
        else:
            action = "escalate" if len(waves) >= waves_mod.MAX_WAVES else "explore"
    elif phase == "ready":
        if claims.runnable_tasks(plan, claimed, parallel=True):
            action = "dispatch"
        elif any(drift_state.approvable_drift(plan, task_id) for task_id in blocked):
            action = "approve_drift"
        elif any(task_id not in plan["drifts"] for task_id in blocked):
            action = "revise_blocked"
        elif drift_state.unrevised(plan, "change"):
            # A drift sent without its change gets one through drift again, which other claims never block.
            action = "revise_spec"
        else:
            action = "wait"
    elif phase == "design":
        action = "approve_design" if plan["spec"].get("design") else ("wait" if claimed else "propose_design")
    elif phase == "requirements":
        # A plan promoted from ODD can reach this phase before it has requirements to approve, and a hard drift of an
        # approved spec reopens requirements that must change before they are approved again.
        ready = plan["spec"].get("requirements") and plan["spec"].get("acceptance") and not drift_state.unrevised(plan, "requirements")
        action = "approve_requirements" if ready else ("wait" if claimed else "propose_requirements")
    else:
        # Final validation waits for every check a change left open: acknowledge or drift each one first.
        action = "check_dependents" if phase == "validation" and plan.get("dependent_checks") else \
            {"tasks": "add_tasks", "validation": "finalize", "complete": "complete"}[phase]
    return action, blocked


def task_result(plan, task, **extra):
    return {"task_id": task["id"], "status": task["status"], **extra, "progress": progress_view(plan)}


def progress_result(plan):
    return compact(plan)


def pending_warnings(plan):
    pending = sum(task["status"] == "pending" for task in plan["tasks"].values())
    if pending <= MAX_PENDING:
        return {}
    return {"warnings": [f"{pending} pending tasks. Group related tasks by module to keep at most {MAX_PENDING}."]}


def unmet(plan, task):
    return [tid for tid in task["depends"] if plan["tasks"][tid]["status"] != "done"]


def finding_view(finding):
    return {field: finding[field] for field in ("id", "kind", "paths", "text")}


def task_view(task):
    return {field: value for field, value in task.items() if field not in WORKER_HIDDEN}


def drift_view(task):
    """What a brief says about the drift that changed its task: reopened for a task that was done before it, with the
    one way to finish without a forced red, or revised for one that was not done, which records a red run."""
    marker = "reopened" if "reopened" in task else "revised"
    revision = evidence.task_revision(task)
    reason = task[marker]["reason"]
    done = "reopened this task, which was done," if marker == "reopened" else "changed this task"
    hint = (f"A drift {done} at revision {revision}: {reason} Evidence recorded before it is refused; complete sends "
            f"evidence with \"revision\": {revision}, as commands.complete has it.")
    if task[marker].get("discarded"):
        hint += (" A copy of the discarded evidence is refused even with the new revision: each result says what you "
                 "observed against the changed requirement.")
    if task["discipline"] == "TDD" and marker == "reopened":
        hint += (" Write a test of the changed behavior and run it on the unchanged code. If it fails an assertion, "
                 "record that run as red. If it already passes because the code meets the reopened requirement, "
                 "record that run as already_met {exit_code: 0, result, reason} in place of red; never break the "
                 "code to force a red.")
    elif task["discipline"] == "TDD":
        hint += (" The task was not done before the drift: write the test of the changed behavior, run it before "
                 "your change, and record that failing run as red.")
    if task["discipline"] == "EDD":
        hint += (" The drift dropped the EDD baseline recorded before it: measure a new baseline for the changed "
                 "requirement and save it with commands.prepare_edd before the change.")
    return marker, {"revision": revision, "reason": reason, "hint": hint}


def phase_state(plan):
    """What next returns outside the ready phase, where nothing can be claimed; None in ready."""
    phase = plan["phase"]
    if phase == "exploration":
        if plan["waves"] and "decision" not in (wave := plan["waves"][-1]):
            state = "budget_exceeded" if waves_mod.wave_exhausted(wave) else "explore"
            return {"state": state, "wave": wave}
        return {"state": "escalate" if len(plan["waves"]) >= waves_mod.MAX_WAVES else "wave_required"}
    if phase in {"requirements", "design"}:
        awaiting = plan_action(plan)[0].startswith("approve_")
        return {"state": "awaiting_approval" if awaiting else "planning_required", "phase": phase}
    if phase in {"tasks", "validation", "complete"}:
        state = {"tasks": "planning_required", "validation": "final_validation", "complete": "complete"}[phase]
        return {"state": state, "phase": phase}
    return None
