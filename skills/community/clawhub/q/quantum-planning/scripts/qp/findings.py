import re

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import claim_steps
from qp import claims
from qp import paths as paths_mod
from qp import types
from qp import views

FINDING_ID = re.compile(r"F-[0-9]{3,}\Z")
MAX_FINDING_PATHS = 8
MAX_FINDING_TEXT = 300


def invariants_to_preserve(plan, task):
    # An undeclared write set can touch any path, matching how disjoint() treats it.
    scope = task["files"] or ["."]
    return [finding for finding in plan.get("findings", [])
            if finding["kind"] == "invariant" and paths_mod.overlaps(finding["paths"], scope)]


def add_finding(plan, task_id, worker, kind, paths, text):
    findings = plan.setdefault("findings", [])
    for finding in findings:
        if (finding["task_id"], finding["kind"], finding["paths"], finding["text"]) == (task_id, kind, paths, text):
            return finding, False
    finding = {"id": f"F-{len(findings) + 1:03d}", "task_id": task_id, "worker": worker, "kind": kind,
               "paths": paths, "text": text, "at": now().isoformat()}
    findings.append(finding)
    return finding, True


def record_reason(plan, task, worker, label, reason):
    """Keep a retry or block reason as a gotcha so the next brief for the task carries it."""
    text = " ".join(f"{label}: {reason}".split())
    if len(text) > MAX_FINDING_TEXT:
        text = text[:MAX_FINDING_TEXT - 3].rstrip() + "..."
    add_finding(plan, task["id"], worker, "gotcha", task["files"][:MAX_FINDING_PATHS] or ["."], text)


def note(plan, data):
    require(plan["phase"] != "complete", "A completed plan is read-only: it records no new finding.", "wrong_phase",
            hint="Start a new plan with init and record the finding there.")
    if "coordinator" in data:
        actor = claims.require_coordinator(plan, data["coordinator"])
        task = claims.get_task(plan, data)
        worker = types.string(data["worker"], "worker", single_line=True) if "worker" in data else actor
    elif claims.get_task(plan, data)["status"] == "done":
        # A finding about finished work still informs later briefs while the plan is open.
        task = claims.get_task(plan, data)
        worker = types.string(data.get("worker"), "worker", single_line=True)
        # Only the worker that finished the task speaks for it as a worker; the coordinator sends coordinator.
        if worker != task.get("worker"):
            owner = plan.get("orchestration", {}).get("id")
            senders = ([f'worker "{task["worker"]}" if you finished {task["id"]}'] if task.get("worker") else []) + \
                      ([f'coordinator "{owner}" in place of worker'] if owner else [])
            raise PlanError("not_claimed", f"{task['id']} is done: only its last worker records a finding on it as a "
                            "worker.", status="done", worker=worker,
                            hint=(f"Send {', or '.join(senders)}. " if senders else "")
                                 + "Another worker records its finding on the task it claimed.")
    else:
        task = claims.running_task(plan, data)
        worker = task["worker"]
    claim_steps.claim_launch(plan, task, ("note", None), data)
    kind = types.choice(data.get("kind"), FINDING_KINDS, "kind")
    paths = sorted({paths_mod.project_path(item, "finding path") for item in types.items(data.get("paths"), "paths")})
    require(1 <= len(paths) <= MAX_FINDING_PATHS, f"A finding needs 1 to {MAX_FINDING_PATHS} paths.")
    text = types.string(data.get("text"), "finding text", single_line=True)
    require(len(text) <= MAX_FINDING_TEXT, f"Finding text allows at most {MAX_FINDING_TEXT} characters.")
    finding, created = add_finding(plan, task["id"], worker, kind, paths, text)
    result = views.task_result(plan, task, finding=finding, created=created)
    preserve = invariants_to_preserve(plan, task) if task["status"] == "in_progress" else []
    if finding in preserve:
        step = claim_steps.claim_step(plan, task)
        if step["command"] == "prepare-edd":
            result["commands"] = {"prepare_edd": step["request"]}
            result["hint"] = (f"Save the EDD baseline with commands.prepare_edd first. Its result returns "
                              f"commands.complete with {finding['id']} in preserved.")
        else:
            result["commands"] = {"complete": step["request"]}
            result["hint"] = (f"complete now needs {finding['id']} in preserved, and so does any edit after this note. "
                              "commands.complete lists it; send it once the invariant still holds.")
    return result, created


def finding_ids(plan, value):
    ids = sorted({types.string(item, "finding ID", pattern=FINDING_ID) for item in types.items(value, "preserved")})
    known = {finding["id"] for finding in plan.get("findings", [])}
    unknown = [finding_id for finding_id in ids if finding_id not in known]
    require(not unknown, "preserved lists unknown finding IDs.", unknown=unknown)
    return ids
