import copy
import json
import re
from pathlib import Path

from qp import launches
from qp.store import KEY, PlanError, Store, canonical, now, render, require

from qp import boundary
from qp import build
from qp import claim_steps
from qp import cli
from qp import delegate_actions
from qp import drift
from qp import orchestrate
from qp import orchestrate_next
from qp import roles
from qp import signals as signals_mod
from qp import types
from qp import views

def launch_fields(value, path=()):
    """The dotted path of every key in a request that names a launch, at any depth."""
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str) and cli.LAUNCH_FIELD.fullmatch(key):
                yield ".".join((*path, key))
            yield from launch_fields(item, (*path, str(key)))
    elif isinstance(value, list):
        for item in value:
            yield from launch_fields(item, path)


def scope_launch(command, data):
    """Refuse a launch ID that no launch can answer before anything is read, written, collected or deferred.

    Only a top-level launch_id on a launches.SCOPED row names a launch; its handler judges it through
    launches.named before any write. A launch-failed report for another role than implement names none.
    """
    fields = sorted(launch_fields(data))
    if not fields:
        return
    variant = {"task-status": data.get("status"), "orchestrate": data.get("action", "status"),
               "delegate": data.get("action", "resolve")}.get(command)
    applies = (fields == ["launch_id"] and (command, variant) in launches.SCOPED
               and not (command == "delegate" and "task_id" not in data)
               and not (variant == "launch-failed" and data.get("role", "implement") != "implement"))
    require(applies, "launch_id does not apply to this request.", fields=fields,
            hint="Send launch_id only at the top level of a request its brief or claim names it for: complete, "
                 "task-status, prepare-edd, check, note, drift, orchestrate track/requeue/cancel-requested, delegate "
                 "record and implement launch-failed. Drop it here.")




FIELD_STEP = re.compile(r"([^.\[\]]+)|\[([0-9]+)\]")


def nulled(data, field):
    """A copy of the request with the value at the dotted field path, such as tasks[0].context.route[0].path, set to
    null for the caller to fill; None when the path does not name a sent value."""
    if not isinstance(field, str) or not field:
        return None
    steps = [int(index) if index else name for name, index in FIELD_STEP.findall(field)]
    corrected = copy.deepcopy(data)
    holder = corrected
    for step in steps[:-1]:
        try:
            holder = holder[step]
        except (KeyError, IndexError, TypeError):
            return None
    try:
        holder[steps[-1]]
    except (KeyError, IndexError, TypeError):
        return None
    holder[steps[-1]] = None
    return corrected


def recovery(command, data, store, exc):
    """What an error names when its operation named nothing: the plan's next step, or stop when nothing can be sent.

    A request whose plan cannot be read falls back to resume, which lists every plan with its next_request. A revise
    with an unknown field, such as drift, also names the drift request that changes a task.
    """
    key = data.get("key") if isinstance(data, dict) else None
    if command in {"init", "resume", "commands", "classify", "protocol", "gc"} or not isinstance(key, str) \
            or not KEY.fullmatch(key):
        return {"next_request": {"command": "resume", "request": {}}}
    backend = data["storage"] if isinstance(data.get("storage"), str) and data["storage"] in store.roots else None
    try:
        with store.selected(key, backend=backend) as (_, plan, storage):
            if command == "revise" and exc.code == "invalid_request" \
                    and (corrected := nulled(data, exc.details.get("field"))) is not None:
                # A malformed revise recovers through itself, never through another claim's step.
                return cli.bind_storage({"next_request": {"command": "revise", "request": corrected},
                                         "hint": "next_request is this revise with the refused value set to null: "
                                                 "fill it as the error says and send it."}, storage)
            if (steps := worker_steps(command, data, plan)) is not None:
                return cli.bind_storage({"commands": steps}, storage)
            status = orchestrate.execution_status(plan)
            action = status["next_action"]
            step = orchestrate_next.next_request(plan, action)
            found = {"next_action": action, **cli.user_gate(action)}
            if step:
                found["next_request"] = step
            elif action == "await_event":
                found["stop"] = {"reason": "Workers are running and nothing else can start. " + status["await"]["hint"]}
            elif action == "complete":
                found["stop"] = {"reason": "The plan is complete and read-only. Start a new plan with init for new work."}
            else:
                found["stop"] = {"reason": f"next_action is {action}: wait for the running claim to finish."}
            if command == "revise" and exc.details.get("fields") and (offered := drift.drift_commands(plan, data)):
                found["commands"] = offered
            return cli.bind_storage(cli.with_budget(found, plan), storage)
    except (PlanError, OSError):
        return {"next_request": {"command": "resume", "request": {}}}


# Requests a claim's worker sends from its brief. Their errors recover with the claim's own steps.
WORKER_COMMANDS = {"complete", "prepare-edd", "check", "note"}


def worker_steps(command, data, plan):
    """The held claim's own steps when its worker's request failed, or None when the request is no worker's."""
    task = plan["tasks"].get(data.get("task_id")) if isinstance(data.get("task_id"), str) else None
    if command not in WORKER_COMMANDS or not task or task["status"] != "in_progress" \
            or data.get("worker") != task.get("worker"):
        return None
    return claim_steps.claim_recovery(plan, task)[0] if claim_steps.delegated_claim(task) else claim_steps.claim_commands(plan, task)


def dispatch(command, data):
    """Run one request. An error that names no recovery gets the plan's next step from recovery."""
    store = None
    try:
        store = Store() if command not in {"commands", "classify", "protocol"} else None
        return execute(command, data, store)
    except PlanError as exc:
        if not any(exc.details.get(field) for field in cli.RECOVERY):
            # A request about no plan recovers through the catalog, which lists every command's fields.
            found = (recovery(command, data, store, exc) if store is not None
                     else {"next_request": {"command": "commands", "request": {}}})
            if exc.details.get("hint") and found.get("hint"):
                # The error's own hint says how to fix this request; the plan's hint, such as escalation, follows.
                found["hint"] = f"{exc.details['hint']} {found['hint']}"
            exc.details.update(found)
        raise


def execute(command, data, store):
    selected_command = "key" in boundary.COMMANDS[command] and command != "init"
    allowed = boundary.COMMANDS[command] | ({"storage"} if selected_command else set())
    types.obj(data, "request")
    boundary.check_kinds(command, data)
    scope_launch(command, data)
    require(data.keys() <= allowed, "Unknown field(s) in request.", fields=sorted(data.keys() - allowed),
            allowed=sorted(allowed))
    if command == "commands":
        return cli.command_catalog()
    if command == "init":
        classification = signals_mod.signals(data.get("signals", {}))
        if signals_mod.strategy(classification) == "micro-plan":
            return {"strategy": "micro-plan", "storage": None}
    missing = sorted(cli.required_fields(command, data) - data.keys())
    require(not missing, f"Missing required field(s): {', '.join(missing)}.", missing=missing)
    if command == "classify":
        return cli.classify(data)
    if command == "protocol":
        name = types.discipline(data.get("discipline"))
        definitions = json.loads((Path(__file__).resolve().parents[2] / "schema/plan.schema.json").read_text(encoding="utf-8"))["$defs"]
        fields = {"TDD": "tdd", "EDD": "edd", "verify-only": "verify"}
        protocol = {"discipline": name, "evidence": definitions[fields[name]]}
        if name == "EDD":
            protocol["baseline"] = definitions["baseline"]
        return protocol
    if command == "gc":
        expired, skipped = store.gc(wait=True)
        return {"removed": expired, "skipped": skipped}
    if command == "init":
        plan = build.init(data, classification)
        result = cli.guided(command, {"project_key": store.key, **views.pending_warnings(plan)}, plan)
        path, storage = store.init(plan)
        return {**cli.bind_storage({**cli.describe(path, plan, storage), **result}, storage), **cli.collect(store)}
    if command == "resume":
        entries, issues = store.entries()
        entries.sort(key=lambda entry: entry[1]["updated_at"], reverse=True)
        plans = [{**cli.describe(*entry), **cli.plan_state(entry[1], entry[2])} for entry in entries
                 if entry[1]["phase"] != "complete"]
        active = [plan for plan in plans if plan["state"] == "active"]
        return {"project_key": store.key, "plans": plans, "selected": active[0] if len(active) == 1 else None,
                "issues": issues, **cli.collect(store)}

    key = types.string(data.get("key"), "key", pattern=KEY) if "key" in data else None
    write = (
        command in cli.MUTATIONS or command in {"delegate", "render"}
        or (command == "orchestrate" and data.get("action", "status") != "status")
        or (command == "next" and ("worker" in data or data.get("delegated") is True))
    )
    storage_request = types.choice(data["storage"], set(store.roots), "storage") if "storage" in data else None
    with store.selected(key, write=write, backend=storage_request) as (path, plan, storage):
        if "expected_revision" in data:
            require(data["expected_revision"] == plan["revision"],
                    f"The plan is at revision {plan['revision']}, not {data['expected_revision']}: it changed since "
                    "the result you read.", "stale_revision", revision=plan["revision"],
                    hint="Read the current state with progress or orchestrate, then resend with its revision as "
                         "expected_revision, or leave expected_revision out.")
        changed = False
        if command == "progress":
            result = views.progress_result(plan)
        elif command == "spec":
            sections = {
                "requirements": ("outcome", "current_behavior", "scope", "non_goals", "requirements", "acceptance"),
                "design": ("design", "components", "assumptions", "risks", "verification", "rollback"),
                "acceptance": ("outcome", "acceptance", "verification", "rollback"),
            }
            section = types.choice(data.get("section"), sections, "section")
            result = {"section": section, "spec": {k: plan["spec"][k] for k in sections[section] if k in plan["spec"]},
                      "phase": plan["phase"], "revision": plan["revision"]}
        elif command == "render":
            render(path, plan)
            result = {"path": str(path / "spec.md"), "revision": plan["revision"]}
        else:
            try:
                if command == "delegate":
                    result, changed = delegate_actions.delegate(plan, data, store=store)
                elif command == "next":
                    result, changed = roles.claim_and_route(plan, data, store=store)
                else:
                    operation = {"orchestrate": orchestrate.orchestrate, **cli.MUTATIONS}[command]
                    result, changed = operation(plan, data)
            except PlanError as exc:
                cli.bind_storage(exc.details, storage)
                raise
        # Stamp guidance before saving, so a fault in it cannot follow a committed transition.
        result = cli.bind_storage(cli.guided(command, result, plan), storage)
        if changed:
                plan["updated_at"] = now().isoformat()
                try:
                    store.save(path, plan)
                except OSError as exc:
                    # Report whether the canonical transition reached disk before a view failed.
                    if canonical(path, plan["key"]) == plan:
                        raise PlanError("views_pending", "State committed. Run render to refresh the views.",
                                        key=plan["key"], storage=storage) from exc
                    raise
    # A request that changed nothing, such as a resent report, collects nothing either: only reads and transitions do.
    return {**result, "storage": storage, **(cli.collect(store) if changed or not write else {})}
