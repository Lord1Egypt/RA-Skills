import re
from datetime import datetime, timedelta

from qp.store import PlanError, now, require

from qp import boundary
from qp import delegate_actions
from qp import drift
from qp import drift_state
from qp import execution
from qp import findings
from qp import gates
from qp import orchestrate
from qp import orchestrate_next
from qp import revise
from qp import roles
from qp import signals as signals_mod
from qp import types
from qp import waves

# Fields every request of the command needs. Conditional fields are checked by the operation itself.
REQUIRED = {
    "protocol": {"discipline"}, "init": {"key", "title", "spec"}, "spec": {"section"},
    "check": {"task_id", "item_id", "worker"}, "complete": {"task_id", "worker", "evidence"},
    "prepare-edd": {"task_id", "worker", "baseline"}, "finalize": {"evidence"},
    "task-status": {"task_id", "worker", "status"}, "note": {"task_id", "kind", "paths", "text"},
    "drift": {"task_id", "reason"}, "approve": {"phase"}, "wave-open": {"hypothesis", "criterion"},
    "wave-close": {"decision", "evidence"}, "converge": {"evidence", "tasks"},
}
# Fields one variant of a command needs: command -> (selecting field, its default, {value: fields}). stopped
# stays out: leaving it off fails with worker_not_stopped or coordinator_not_stopped, which callers branch on.
VARIANT_REQUIRED = {
    "orchestrate": ("action", "status", {
        "start": {"coordinator"}, "handoff": {"coordinator", "successor", "reason"},
        "takeover": {"coordinator", "previous", "reason"},
        "track": {"coordinator", "task_id", "run_id", "launch_id"},
        "cancel-requested": {"coordinator", "task_id", "worker", "run_id"},
        "requeue": {"coordinator", "task_id", "worker", "reason"},
    }),
    "delegate": ("action", "resolve", {"launch-failed": {"candidate", "failure"},
                                       "defer": {"role", "candidate", "failure"},
                                       "record": {"role"}, "authorize_ultra": {"slots"}}),
    "approve": ("phase", None, {"drift": {"task_id"}}),
}
PURPOSE = {
    "classify": "Route signals to SDD/ODD and a unit to a discipline",
    "protocol": "Evidence JSON schema for a discipline",
    "init": "Create a plan",
    "resume": "List open plans with state and next_action",
    "progress": "Counts, blockers and next_action",
    "spec": "Read a spec section",
    "next": "Claim and brief a task; delegated plus capabilities also routes",
    "orchestrate": "Coordinator status, start, track, requeue, handoff",
    "check": "Mark one checklist item",
    "complete": "Mark checks and finish a task in one call",
    "prepare-edd": "Fix the EDD baseline before work",
    "finalize": "Close a gated SDD plan after acceptance",
    "task-status": "Set done, blocked or pending",
    "note": "Record a finding for later briefs",
    "drift": "Change a task's spec, requirements or checklist",
    "revise": "Change spec or tasks, patch context or verify",
    "approve": "Record user approval of a phase or drift",
    "wave-open": "Open an ODD wave",
    "wave-probe": "Reserve a probe or record its evidence",
    "wave-close": "Close a wave with a decision",
    "converge": "Turn exploration into tasks",
    "delegate": "Resolve, record, defer or report a failed launch",
    "gc": "Remove expired plans",
    "render": "Refresh generated Markdown",
    "commands": "This catalog",
}
MUTATIONS = {
    "approve": orchestrate.approve, "check": execution.check, "complete": execution.complete, "note": findings.note, "prepare-edd": execution.prepare_edd,
    "finalize": gates.finalize, "task-status": gates.task_status, "drift": drift.drift, "revise": revise.revise,
    "wave-open": waves.open_wave, "wave-probe": waves.probe_wave, "wave-close": waves.close_wave, "converge": waves.converge,
}
# Each request's handler by (command, variant): the variant is its action, or its status for task-status.
# launches.SCOPED and UNSCOPED name rows of this table; test_launch_scope proves they cover every handler that
# moves a launch or a claim's execution.
HANDLERS = {
    **{(command, None): handler for command, handler in MUTATIONS.items() if command != "task-status"},
    **{("task-status", status): gates.task_status for status in ("done", "blocked", "pending")},
    ("next", None): roles.claim_and_route,
    **{("orchestrate", action): handler for action, handler in orchestrate.ACTIONS.items()},
    **{("delegate", action): handler for action, handler in delegate_actions.ACTIONS.items()},
}
# Every key that names a launch, at any depth. Only a top-level launch_id on a SCOPED row can name one.
LAUNCH_FIELD = re.compile(r"(?:.*_)?launch_id\Z")
# An error carries one of these, so its reader knows the next request or that nothing can be sent now.
RECOVERY = ("commands", "next_request", "stop")
OFFERED_ESCALATION = ("A user must approve commands.escalate: send it only when the user approved it or the brief "
                      "explicitly authorizes approvals. next_request, the converge, needs no approval: send it when "
                      "the kept evidence supports tasks.")
STALE_AFTER = timedelta(hours=48)
STATES = {"finalize": "awaiting_finalize", "approve_requirements": "awaiting_approval",
          "approve_design": "awaiting_approval", "approve_drift": "awaiting_approval", "escalate": "awaiting_approval"}
# Actions that only a plan owner can take, so a plan with nothing running is blocked on them.
OWNER_REPAIRS = {"revise_blocked", "revise_spec"}


def describe(path, plan, storage):
    return {"key": plan["key"], "title": plan["title"], "storage": storage, "path": str(path),
            "strategy": plan["strategy"], "phase": plan["phase"], "revision": plan["revision"],
            **({"coordinator": plan["orchestration"]} if "orchestration" in plan else {})}


def command_catalog():
    commands = {name: {"required": sorted(REQUIRED.get(name, set())),
                       "optional": sorted(fields - REQUIRED.get(name, set()) - {"key", "expected_revision"}),
                       "purpose": PURPOSE[name]}
                for name, fields in boundary.COMMANDS.items()}
    return {"usage": "plan.py COMMAND --json OBJECT, or OBJECT on stdin. Plan commands take key; all but init take "
                     "storage and expected_revision.", "commands": commands}


def user_gate(action):
    return {"user_gate": {"action": action, "rule": waves.USER_GATE}} if action in STATES and action != "finalize" else {}


def plan_state(plan, storage):
    status = orchestrate.execution_status(plan)
    action = status["next_action"]
    if now() - datetime.fromisoformat(plan["updated_at"]) > STALE_AFTER:
        state = "stale"
    elif action in OWNER_REPAIRS and not any(task["status"] == "in_progress" for task in plan["tasks"].values()):
        state = "blocked"
    else:
        state = STATES.get(action, "active")
    lists = {field: status[field] for field in (*orchestrate.ACTION_LISTS, "await", "dependent_checks") if status.get(field)}
    return bind_storage(with_budget({"state": state, "next_action": action, **lists,
                                     "next_request": orchestrate_next.next_request(plan, action), **user_gate(action)}, plan), storage)


def required_fields(command, data):
    fields = REQUIRED.get(command, set())
    if command in VARIANT_REQUIRED:
        field, default, variants = VARIANT_REQUIRED[command]
        variant = data.get(field, default)
        fields = fields | (variants.get(variant, set()) if isinstance(variant, str) else set())
    if command == "wave-probe":
        # A probe is reserved by its description and recorded by its ID with evidence.
        fields = fields | ({"evidence"} if "probe_id" in data else {"probe"})
    return fields


def bind_storage(result, storage):
    """Name the selected backend in every request template, so a key present in both stores stays unambiguous."""
    templates = [*result.get("brief", {}).get("commands", {}).values(), *(result.get("commands") or {}).values()]
    if isinstance(result.get("request"), dict):
        templates.append(result["request"])
    if result.get("next_request"):
        templates.append(result["next_request"])
    for template in templates:
        # A template is a request, or a {command, request} step whose request takes the storage.
        if set(template) == {"command", "request"} and isinstance(template["request"], dict):
            template = template["request"]
        template["storage"] = storage
    return result


def guided(command, result, plan):
    """Name the next step and the request that takes it. Runs before the transition is saved.

    Every plan result takes its step from execution_status, the precedence orchestrate reports, so a mutation never
    names a step that status would not.
    """
    if "next_action" not in result:
        status = orchestrate.execution_status(plan)
        result = {**result, "next_action": status["next_action"],
                  **{field: status[field] for field in ("blocked_ids", "await") if field in status}}
    if checks := drift_state.dependent_checks(plan):
        result = {**result, "dependent_checks": checks}
    if "next_request" not in result:
        result["next_request"] = orchestrate_next.next_request(plan, result["next_action"])
    return with_budget({**result, **user_gate(result["next_action"])}, plan)


def with_budget(result, plan):
    """Add the exploration wave budget, merging its commands and hint with any the result already offers. An
    offered escalation is a user gate even while next_action is converge."""
    budget = waves.wave_budget(plan)
    commands = {**budget.pop("commands", {}), **(result.get("commands") or {})}
    hint = budget.pop("hint", None)
    merged = {**result, **budget, **({"commands": commands} if commands else {})}
    if hint and hint not in merged.get("hint", ""):
        merged["hint"] = f"{merged['hint']} {hint}" if merged.get("hint") else hint
    if "escalate" in commands and "user_gate" not in merged:
        # Only the offered escalation needs the user; next_request, a converge, does not wait for them.
        merged["user_gate"] = {"action": "escalate", "rule": OFFERED_ESCALATION}
    return merged


def classify(data):
    output = {}
    if "signals" in data:
        output["strategy"] = signals_mod.strategy(signals_mod.signals(data["signals"]))
    if "unit" in data:
        unit = types.obj(data["unit"], "unit", {"disposable_spike", "model_output", "deterministic_change"})
        model, deterministic = types.flag(unit, "model_output"), types.flag(unit, "deterministic_change")
        if types.flag(unit, "disposable_spike"):
            output["discipline"] = "verify-only"
        elif model and deterministic:
            output["split"] = ["TDD", "EDD"]
        else:
            output["discipline"] = "EDD" if model else ("TDD" if deterministic else "verify-only")
    if not output:
        raise PlanError("invalid_request", "Provide planning signals or unit facts.")
    return output


def collect(store):
    """Remove expired plans after a request succeeded, so a refused request never deletes anything."""
    expired, skipped = store.gc()
    return {"gc": {"removed": expired, "skipped": skipped}} if expired or skipped else {}

