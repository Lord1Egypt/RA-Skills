import re
from graphlib import CycleError, TopologicalSorter

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import ears
from qp import execution
from qp import paths
from qp import signals
from qp import types

NORMAL_TIERS = {"fast", "standard", "deep"}
EFFORTS = ("low", "medium", "high", "xhigh")
TASK_ROLES = {"implement", "validate", "microplan"}
TASK_ID = re.compile(r"T-[0-9]{3,}\Z")
MAX_ROUTE = 8
MAX_SKIP = 16
MAX_VERIFY_SECONDS = 3600


def task_context(value, name="context"):
    context = types.obj(value, name, {"route", "skip"})
    route = []
    for index, entry in enumerate(types.items(context.get("route"), f"{name}.route")):
        where = f"{name}.route[{index}]"
        step = types.obj(entry, where, {"path", "symbols", "why"})
        parsed = {"path": paths.project_path(step.get("path"), f"{where}.path")}
        if "symbols" in step:
            parsed["symbols"] = [types.string(item, f"{where}.symbols[{position}]", single_line=True)
                                 for position, item in enumerate(types.items(step["symbols"], f"{where}.symbols"))]
        parsed["why"] = types.string(step.get("why"), f"{where}.why", single_line=True)
        route.append(parsed)
    require(1 <= len(route) <= MAX_ROUTE, f"context.route needs 1 to {MAX_ROUTE} steps.", field=f"{name}.route")
    skip = sorted({paths.project_path(item, f"{name}.skip[{index}]")
                   for index, item in enumerate(types.items(context.get("skip", []), f"{name}.skip"))})
    require(len(skip) <= MAX_SKIP, f"context.skip allows at most {MAX_SKIP} paths.", field=f"{name}.skip")
    require(not any(paths.within(step["path"], path) for step in route for path in skip),
            "A route step cannot read inside a skipped path.")
    return {"route": route, "skip": skip}


def task_verify(value, name="verify"):
    verify = types.obj(value, name, {"command", "timeout_seconds"})
    command = types.string(verify.get("command"), f"{name}.command")
    timeout = verify.get("timeout_seconds")
    if type(timeout) is not int:
        types.kind_error(timeout, f"{name}.timeout_seconds", ["integer"])
    require(1 <= timeout <= MAX_VERIFY_SECONDS,
            f"verify.timeout_seconds must be an integer from 1 to {MAX_VERIFY_SECONDS}.", field=f"{name}.timeout_seconds")
    return {"command": command, "timeout_seconds": timeout}


def checklist_items(value, name="checklist"):
    checklist = {}
    for position, entry in enumerate(types.items(value, name), 1):
        where = f"{name}[{position - 1}]"
        # A plain string is shorthand for an item whose ID follows its position.
        item = {"id": f"C-{position}", "text": entry} if isinstance(entry, str) else types.obj(entry, where, {"id", "text"})
        item_id = types.string(item.get("id"), f"{where}.id", pattern=execution.ITEM_ID)
        require(item_id not in checklist, "Checklist IDs must be unique within a task.", field=f"{where}.id")
        checklist[item_id] = {"id": item_id, "text": types.string(item.get("text"), f"{where}.text", single_line=True),
                              "checked": False}
    require(checklist, "Every task needs a nonempty checklist.", field=name)
    return list(checklist.values())


def build_tasks(values, current, labels=None):
    """Parse task objects onto current. labels name each value's dotted path in errors, tasks[i] by default."""
    tasks = dict(current)
    new = {}
    for index, data in enumerate(types.items(values, "tasks")):
        at = labels[index] if labels else f"tasks[{index}]"
        parsed = parse_task(data, at)
        require(parsed["id"] not in tasks and parsed["id"] not in new, "Task IDs must be unique.", field=f"{at}.id",
                task_id=parsed["id"])
        new[parsed["id"]] = parsed
    tasks.update(new)
    dependencies = {tid: set(task["depends"]) for tid, task in tasks.items()}
    for tid, deps in dependencies.items():
        require(deps <= tasks.keys(), f"{tid} references an unknown dependency.")
    try:
        tuple(TopologicalSorter(dependencies).static_order())
    except CycleError as exc:
        raise PlanError("invalid_request", f"Tasks have a dependency cycle: {exc.args[1]}") from exc
    return tasks


def parse_task(data, at):
    """One task object in its stored shape. Only its own fields are judged here; build_tasks checks IDs and
    dependencies against the plan, so a request's shape can be judged before any state check."""
    task = types.obj(data, at, {"id", "title", "discipline", "requirements", "checklist",
                          "depends", "files", "delegation", "context", "verify"})
    task_id = types.string(task.get("id"), f"{at}.id", pattern=TASK_ID)
    checklist = checklist_items(task.get("checklist"), f"{at}.checklist")
    policy = types.obj(task.get("delegation", {}), f"{at}.delegation",
                 {"context_percent", "context_bound", "unknown_steps", "hard", "modules", "new_agentic_edd", "roles"})
    percent = policy.get("context_percent", 0)
    if type(percent) not in (int, float):
        types.kind_error(percent, f"{at}.delegation.context_percent", ["integer", "number"])
    require(0 <= percent <= 100, "context_percent must be 0–100.", field=f"{at}.delegation.context_percent")
    modules = policy.get("modules", 0)
    if type(modules) is not int:
        types.kind_error(modules, f"{at}.delegation.modules", ["integer"])
    require(modules >= 0, "modules must be a nonnegative integer.", field=f"{at}.delegation.modules")
    preferences = {}
    for role, preference in types.obj(policy.get("roles", {}), f"{at}.delegation.roles", TASK_ROLES).items():
        entry = types.obj(preference, f"{at}.delegation.roles.{role}", {"tier", "effort"})
        preferences[role] = {"tier": types.choice(entry.get("tier"), NORMAL_TIERS, f"{at}.delegation.roles.{role}.tier"),
                             "effort": types.choice(entry.get("effort"), EFFORTS, f"{at}.delegation.roles.{role}.effort")}
    parsed = {
        "id": task_id, "title": types.string(task.get("title"), f"{at}.title", single_line=True),
        "discipline": types.discipline(task.get("discipline"), f"{at}.discipline"),
        "requirements": ears.requirements(task.get("requirements"), f"{at}.requirements"), "checklist": checklist,
        "depends": sorted({types.string(item, f"{at}.depends[{position}]", pattern=TASK_ID)
                           for position, item in enumerate(types.items(task.get("depends", []), f"{at}.depends"))}),
        "files": sorted({paths.project_path(item, f"{at}.files[{position}]")
                         for position, item in enumerate(types.items(task.get("files", []), f"{at}.files"))}),
        "context": task_context(task["context"], f"{at}.context") if "context" in task else {"route": [], "skip": []},
        "delegation": {"context_percent": percent, "modules": modules, "roles": preferences,
                       "hard": types.enum_list(policy.get("hard", []), signals.HARD, f"{at}.delegation.hard"),
                       **{field: types.flag(policy, field, name=f"{at}.delegation.{field}")
                          for field in ("context_bound", "unknown_steps", "new_agentic_edd")}},
        "status": "pending",
    }
    if "verify" in task:
        parsed["verify"] = task_verify(task["verify"], f"{at}.verify")
    return parsed


def audit(plan, action, reason):
    plan["revision"] += 1
    plan["log"].append({"at": now().isoformat(), "action": action, "reason": reason})


def init(data, classification):
    kind = signals.strategy(classification)
    spec = ears.spec_fields(data.get("spec"))
    require("outcome" in spec, "A substantive plan needs a spec outcome.")
    tasks = types.items(data.get("tasks", []), "tasks")
    phase = "exploration"
    if kind == "SDD":
        require(spec.get("requirements") and spec.get("acceptance"),
                "SDD needs EARS requirements and Given/When/Then acceptance scenarios.")
        if classification["hard"]:
            require(not tasks and "design" not in spec,
                    "For gated SDD, save requirements first and propose design after approval.", "wrong_phase")
            phase = "requirements"
        else:
            require("design" in spec, "SDD needs a design.")
            phase = "ready" if tasks else "tasks"
    elif tasks:
        phase = "ready"
    plan = {
        "version": 1, "key": types.string(data.get("key"), "key", pattern=KEY),
        "title": types.string(data.get("title"), "title", single_line=True), "strategy": kind,
        "phase": phase, "signals": classification, "spec": spec, "tasks": build_tasks(tasks, {}),
        "waves": [], "log": [], "revision": 0, "updated_at": now().isoformat(),
        "drifts": {}, "delegation_records": {}, "ultra_slots": {}, "findings": [],
    }
    audit(plan, "init", f"{kind} plan created")
    return plan
