from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import brief
from qp import build
from qp import claims
from qp import drift
from qp import drift_state
from qp import ears
from qp import gates
from qp import paths
from qp import signals
from qp import types
from qp import views

PATCH_ONLY = {"key", "storage", "patch_tasks", "reason", "expected_revision"}
ACKNOWLEDGE_ONLY = {"key", "storage", "acknowledge", "reason", "expected_revision"}
TASKS_ONLY = {"key", "storage", "tasks", "reason", "expected_revision"}


def disjoint_addition(plan, data, values):
    """Whether a revise only adds tasks whose files are disjoint from every running claim, which no claim can see:
    such a revise may run while claims do. Any other change, or a task without files, still waits for them."""
    running = [task for task in plan["tasks"].values() if task["status"] == "in_progress"]
    return bool(values) and data.keys() <= TASKS_ONLY and all(
        paths.disjoint(build.parse_task(entry, f"tasks[{index}]"), task)
        for index, entry in enumerate(values) for task in running)


def acknowledge(plan, data):
    """Clear the dependent checks the caller confirmed. A check is a judgement, so it names its reason; it changes no
    task, claim or phase, so it skips those gates."""
    require(data.keys() <= ACKNOWLEDGE_ONLY, "Send acknowledge alone, with reason.", field="acknowledge",
            fields=sorted(data.keys() - ACKNOWLEDGE_ONLY))
    reason = types.string(data.get("reason"), "reason")
    require(not (plan["signals"]["hard"] and (plan["phase"] == "requirements"
                                              or drift_state.requirements_changed_since_approval(plan))),
            "Acknowledge a check once the user approves the changed requirements: a check confirms done work against "
            "approved requirements.", "wrong_phase", field="acknowledge",
            hint="Ask the user to approve the requirements (approve with phase requirements), then send this "
                 "acknowledge again. A further revise before approval keeps every open check.")
    open_checks = plan.get("dependent_checks", {})
    ids = [types.string(item, f"acknowledge[{index}]", pattern=build.TASK_ID)
           for index, item in enumerate(types.items(data["acknowledge"], "acknowledge"))]
    require(ids, "List at least one task ID from dependent_checks.", field="acknowledge", open=sorted(open_checks))
    unknown = sorted(set(ids) - open_checks.keys())
    require(not unknown, "Acknowledge only tasks listed in dependent_checks.", "not_found", field="acknowledge",
            unknown=unknown, open=sorted(open_checks))
    running = sorted({source for task_id in ids for source in open_checks[task_id]
                      if source in plan["tasks"] and plan["tasks"][source]["status"] == "in_progress"})
    require(not running, f"{', '.join(running)} is being redone: acknowledge the check once the new revision is done, "
                         "since it confirms a change that does not exist yet.", "busy", field="acknowledge",
            tasks=running, hint=f"Wait for {', '.join(running)} to complete, then send this acknowledge again.")
    for task_id in ids:
        open_checks.pop(task_id, None)
    if not open_checks:
        plan.pop("dependent_checks", None)
    build.audit(plan, "revise", f"Acknowledged {', '.join(sorted(set(ids)))}: {reason}")
    return views.progress_result(plan), True


def task_patches(plan, value):
    patches = {}
    for index, entry in enumerate(types.items(value, "patch_tasks")):
        at = f"patch_tasks[{index}]"
        extra = sorted(entry.keys() - {"id", "context", "verify"}) if isinstance(entry, dict) else []
        if extra:
            raise drift.to_drift(plan, {"task_id": entry.get("id")}, "patch_tasks changes only context and verify.",
                           fields=extra)
        patch = types.obj(entry, at, {"id", "context", "verify"})
        task_id = types.string(patch.get("id"), f"{at}.id", pattern=build.TASK_ID)
        require(task_id in plan["tasks"] and plan["tasks"][task_id]["status"] != "done",
                "Patch only existing unfinished tasks.", task_id=task_id)
        require(task_id not in patches, "Patch each task once per revision.", task_id=task_id)
        require(patch.keys() & {"context", "verify"}, "Send context or verify in each task patch.", task_id=task_id)
        patches[task_id] = {**({"context": build.task_context(patch["context"], f"{at}.context")} if "context" in patch else {}),
                            **({"verify": build.task_verify(patch["verify"], f"{at}.verify")} if "verify" in patch else {})}
    return patches


def apply_patches(plan, value):
    for task_id, fields in task_patches(plan, value).items():
        plan["tasks"][task_id].update(fields)


def revise(plan, data):
    require(plan["phase"] != "complete", "A completed plan is read-only.", "wrong_phase")
    if "acknowledge" in data:
        return acknowledge(plan, data)
    reason = types.string(data.get("reason", "Updated plan"), "reason")
    if "patch_tasks" in data and data.keys() <= PATCH_ONLY:
        # Context and verify hints never change claims, phases, or dependencies, so they skip those gates.
        require(data["patch_tasks"], "Provide at least one task patch.")
        apply_patches(plan, data["patch_tasks"])
        build.audit(plan, "revise", reason)
        return {**views.progress_result(plan), **views.pending_warnings(plan)}, True
    patch = ears.spec_fields(data.get("spec", {}))
    promote_for = types.enum_list(data.get("hard", []), signals.HARD, "hard")
    values = types.items(data.get("tasks", []), "tasks")
    updates = types.items(data.get("replace_tasks", []), "replace_tasks")
    # Judge every task object's shape first, so a malformed field is named before a state check such as busy.
    for field, entries in (("tasks", values), ("replace_tasks", updates)):
        for index, entry in enumerate(entries):
            build.parse_task(entry, f"{field}[{index}]")
    if "patch_tasks" in data:
        task_patches(plan, data["patch_tasks"])
    tid = data.get("task_id")
    if plan["phase"] == "validation":
        if not (values and data.get("reason")):
            raise validation_refusal(plan, data)
        plan["phase"] = "ready"
    require(patch or values or updates or tid or promote_for or data.get("patch_tasks"),
            "Provide a spec or task revision.")
    scoped_repair = (tid and not (patch or values or promote_for)
                     and claims.get_task(plan, data)["status"] == "blocked" and tid not in plan["drifts"]
                     and all(types.obj(entry, "replacement task").get("id") == tid for entry in updates))
    if not (scoped_repair or disjoint_addition(plan, data, values)) \
            and any(t["status"] == "in_progress" for t in plan["tasks"].values()):
        raise drift.to_drift(plan, data, "Release or finish claimed work before revising the whole plan. Only new "
                                         "tasks whose files are disjoint from every running claim may be added "
                                         "while one runs: send tasks alone with reason.", "busy")
    if promote_for:
        if plan["strategy"] != "ODD":
            raise drift.to_drift(plan, data, "Explicit promotion applies to ODD plans. A hard change of a task goes "
                                       "through drift with hard.", "wrong_phase")
        if plan["waves"]:
            require("decision" in plan["waves"][-1], "Close the wave with evidence before promoting the plan.", "wrong_phase")
        gates.promote(plan, promote_for)
    unchanged_requirements(plan, patch)
    changed = {field for field, value in patch.items() if plan["spec"].get(field) != value}
    if plan["signals"]["hard"]:
        # Each approval covers its section of the spec: changing an approved field reopens that gate.
        if changed & set(drift.REQUIREMENTS_VIEW) and plan["phase"] != "requirements":
            plan["spec"].pop("design", None)
            plan["phase"] = "requirements"
        if "design" in patch:
            require(plan["phase"] in {"design", "tasks", "ready"},
                    "Approve requirements before proposing a design.", "wrong_phase")
            plan["phase"] = "design"
        elif changed & set(drift.DESIGN_VIEW) and plan["phase"] in {"tasks", "ready"}:
            plan["phase"] = "design"
        if values or updates:
            require(plan["phase"] in {"tasks", "ready"}, "Approve the design before writing tasks.", "wrong_phase")
    require(not (plan["phase"] == "exploration" and (values or updates)),
            "Use converge to turn exploration into tasks.", "wrong_phase")
    task = claims.get_task(plan, data) if tid else None
    if task and task["id"] in plan["drifts"]:
        if not patch:
            raise drift.to_drift(plan, data, "A drifted task resumes once its change is recorded. Send the change with drift.")
    elif task and task["status"] != "blocked":
        raise drift.to_drift(plan, data, "Only a blocked task can be reopened. Change a pending, claimed or done task with "
                                   "drift.", "wrong_phase")
    elif task:
        task["status"] = "pending"
        task.pop("reason", None)
        brief.reset_checklist(task)
    plan["spec"].update(patch)
    if plan["signals"]["hard"]:
        # Done work verified the approved requirements, so while the spec differs from them, in any phase, each done
        # task waits for a check.
        drift_state.record_requirement_checks(plan)
    if patch:
        # A spec revision is the change every open drift that owes one was waiting for.
        for task_id, change in list(plan["drifts"].items()):
            change["unrevised"] = [section for section in change["unrevised"] if section != "change"]
            if not change["gated"] and not drift_state.owed(plan, change):
                drift_state.resume_drift(plan, plan["tasks"][task_id])
    if updates:
        existing = dict(plan["tasks"])
        for index, entry in enumerate(updates):
            task_id = types.string(types.obj(entry, f"replace_tasks[{index}]").get("id"), f"replace_tasks[{index}].id",
                             pattern=build.TASK_ID)
            require(task_id in existing and existing[task_id]["status"] != "done",
                    "Replace only existing unfinished tasks.", field=f"replace_tasks[{index}].id", task_id=task_id)
            guard_replacement(plan, existing[task_id], entry, f"replace_tasks[{index}]")
            del existing[task_id]
        labels = [f"replace_tasks[{index}]" for index in range(len(updates))] + \
                 [f"tasks[{index}]" for index in range(len(values))]
        updated = build.build_tasks([*updates, *values], existing, labels)
        for entry in updates:
            task_id = entry["id"]
            old = plan["tasks"][task_id]
            # A drift's marker is the task's history: dropping it would let the upgrade read a drift of a claimed,
            # never-done task as reopened, which accepts already_met.
            for field in (*launches.HISTORY, "reopened", "revised"):
                if field in old:
                    updated[task_id][field] = old[field]
            if "eval_baseline" in old:
                require(updated[task_id]["discipline"] == "EDD",
                        "Keep the fixed EDD baseline and discipline. Define a separate task for a different evaluation.")
                updated[task_id]["eval_baseline"] = old["eval_baseline"]
        for task_id in plan["drifts"].keys() & updated.keys():
            updated[task_id].update(status="blocked", reason=plan["drifts"][task_id]["reason"])
        original_order = dict.fromkeys([*plan["tasks"], *updated])
        plan["tasks"] = {task_id: updated[task_id] for task_id in original_order}
    elif values:
        plan["tasks"] = build.build_tasks(values, plan["tasks"])
    if (values or updates) and plan["phase"] == "tasks":
        plan["phase"] = "ready"
    apply_patches(plan, data.get("patch_tasks", []))
    build.audit(plan, "revise", reason)
    return {**views.progress_result(plan), **views.pending_warnings(plan)}, True


def validation_refusal(plan, data):
    """A revise in validation without corrective tasks. Failed acceptance is fixed by a drift of the task whose
    requirement changed, or by corrective tasks: never by finalize, which would close the plan on the failure."""
    named = data.get("task_id")
    task = plan["tasks"].get(named) if isinstance(named, str) else None
    if task:
        drift_request = drift.drift_template(plan, task)
    else:
        drift_request = {"key": plan["key"], "task_id": None, "reason": data.get("reason"),
                         "spec": data.get("spec") or {"requirements": None, "acceptance": None}}
    sent = {field: data[field] for field in ("spec", "replace_tasks", "patch_tasks", "hard") if field in data}
    return PlanError("wrong_phase", "Add corrective tasks and the observed validation failure.", commands={
        "drift": drift_request,
        "revise": {"key": plan["key"], **sent, "tasks": data.get("tasks") or None, "reason": data.get("reason")}},
        hint="Acceptance failed: send commands.drift for the task whose requirement changed, filling task_id, or "
             "commands.revise with corrective tasks. Do not finalize a plan whose acceptance failed.")


def unchanged_requirements(plan, patch):
    """Refuse requirements that leave a drift owing them: the drift waits for requirements that differ from the ones
    it reopened, so resending those would only repeat the same proposal."""
    if not patch.keys() & {"requirements", "acceptance"}:
        return
    after = {field: patch.get(field, plan["spec"].get(field)) for field in ("requirements", "acceptance")}
    owing = sorted(task_id for task_id, change in plan["drifts"].items() if "requirements" in drift_state.owed(plan, change)
                   and drift_state.same_requirements(after, change.get("requirements_at")))
    if owing:
        found = plan["drifts"][owing[0]].get("requirements_at") or {}
        raise PlanError("requirements_unchanged",
                        f"The requirements must differ from the ones the drift of {', '.join(owing)} reopened; these "
                        "say the same, repeats and order aside.", tasks=owing, reopened_requirements=found,
                        next_request={"command": "revise", "request": {"key": plan["key"], "spec": {
                            "requirements": None, "acceptance": None}, "reason": None}},
                        hint="Write requirements and acceptance that cover the change the drift reported: add or "
                             "reword at least one requirement or scenario. reopened_requirements shows the old ones.")


def guard_replacement(plan, task, entry, at):
    """replace_tasks may reword an unapproved, undrifted task. On a gated plan, or for a task a drift changed or is
    changing, its requirements and checklist change only through drift, which re-gates them, and its discipline stays:
    a different kind of work is a separate task."""
    if not (plan["signals"]["hard"] or task["id"] in plan["drifts"] or drift_state.drifted(task)):
        return
    changed = []
    if "requirements" in entry and ears.requirements(entry["requirements"], f"{at}.requirements") != task["requirements"]:
        changed.append("requirements")
    if "checklist" in entry and [(item["id"], item["text"]) for item in build.checklist_items(entry["checklist"], f"{at}.checklist")] \
            != [(item["id"], item["text"]) for item in task["checklist"]]:
        changed.append("checklist")
    if "discipline" in entry and types.discipline(entry["discipline"], f"{at}.discipline") != task["discipline"]:
        changed.append("discipline")
    if changed:
        raise drift.to_drift(plan, {"task_id": task["id"]},
                       f"{task['id']} is approved or drifted: change its requirements or checklist with drift, which "
                       "re-gates them; its discipline stays, so add a separate task for another kind of work.",
                       fields=sorted(changed))
