from qp import brief
from qp import evidence

def requirements_at(plan):
    return {field: plan["spec"].get(field) for field in ("requirements", "acceptance")}


def same_requirements(left, right):
    """Whether two requirement snapshots say the same: order and repeats change nothing."""
    right = right or {}
    return all(set(left.get(field) or []) == set(right.get(field) or []) for field in ("requirements", "acceptance"))


def owed(plan, change):
    """What a drift still owes before its task can resume: "change" until a spec or task change is recorded, and
    "requirements" while the spec's requirements and acceptance still equal the ones the hard drift reopened."""
    return [section for section in change["unrevised"]
            if section != "requirements" or same_requirements(requirements_at(plan), change.get("requirements_at"))]


def approvable_drift(plan, task_id):
    """A gated drift that owes nothing waits only for the user's approval."""
    change = plan["drifts"].get(task_id)
    return bool(change and change["gated"] and not owed(plan, change))


def unrevised(plan, section):
    """The open drifts that still owe section."""
    return [task_id for task_id, change in plan["drifts"].items() if section in owed(plan, change)]


def drifted(task):
    """A drift changed the task: reopened once it was done before, revised otherwise."""
    return "reopened" in task or "revised" in task


def mark_drift(task, reason, was_done, discarded, baseline=None):
    """Raise the task's revision. A task done before, or already reopened, reads as reopened and keeps a digest of
    each evidence body and EDD baseline a drift discarded; any other reads as revised, keeps a digest of each EDD
    baseline a drift discarded, and must record a red run."""
    revision = evidence.task_revision(task) + 1
    if was_done or "reopened" in task:
        digests = list(task.get("reopened", task.get("revised", {})).get("discarded", []))
        for body in (discarded, baseline):
            if body is not None:
                digests.append(evidence.evidence_digest(body))
        task.pop("revised", None)
        task["reopened"] = {"revision": revision, "reason": reason, **({"discarded": digests} if digests else {})}
    else:
        # A claimed task that was never done has no evidence to discard, but an EDD baseline measured before the drift
        # is refused the same way.
        digests = list(task.get("revised", {}).get("discarded", []))
        if baseline is not None:
            digests.append(evidence.evidence_digest(baseline))
        task["revised"] = {"revision": revision, "reason": reason, **({"discarded": digests} if digests else {})}


def record_dependent_checks(plan, task, dependents):
    """Keep the done and running dependents of a drifted task until each is drifted or acknowledged; return those of
    this drift. A drifted task is redone, so it no longer needs a check of its own."""
    checks = plan.setdefault("dependent_checks", {})
    checks.pop(task["id"], None)
    started = [tid for tid in dependents if plan["tasks"][tid]["status"] in {"done", "in_progress"}]
    for tid in started:
        checks[tid] = sorted(set(checks.get(tid, [])) | {task["id"]})
    if not checks:
        plan.pop("dependent_checks")
    return started


# The source a dependent check names when a revise of approved requirements, not a task's drift, listed it.
REVISE_ORIGIN = "revise"


# The spec fields the requirements gate approves; changing any of them reopens it.
REQUIREMENTS_VIEW = ("outcome", "current_behavior", "scope", "non_goals", "requirements", "acceptance")


def requirements_view(plan):
    """The spec as the requirements gate approves it: the snapshot kept at each approval of requirements."""
    return {field: plan["spec"][field] for field in REQUIREMENTS_VIEW if plan["spec"].get(field) is not None}


def requirements_changed_since_approval(plan):
    """Whether the spec differs from the requirements the user last approved. A plan never approved has none."""
    approved = plan.get("approved_requirements")
    return approved is not None and requirements_view(plan) != approved


def record_requirement_checks(plan):
    """List every done task for a check while the requirements differ from the last approved ones, in any phase: its
    evidence verified requirements the change replaced."""
    if requirements_changed_since_approval(plan):
        record_revised_checks(plan)


def record_revised_checks(plan):
    """List every done task for a check after a revise changed approved requirements. The check names the revise as
    its origin: the change came from the spec, not from another task's drift."""
    checks = plan.setdefault("dependent_checks", {})
    for task in plan["tasks"].values():
        if task["status"] == "done":
            checks[task["id"]] = sorted(set(checks.get(task["id"], [])) | {REVISE_ORIGIN})
    if not checks:
        plan.pop("dependent_checks")


def dependent_checks(plan):
    """The tasks still to check against a change, for every plan result while any remain."""
    checks = []
    for tid, sources in sorted(plan.get("dependent_checks", {}).items()):
        status = plan["tasks"][tid]["status"]
        state = "done" if status == "done" else "started"
        drifts = [source for source in sources if source != REVISE_ORIGIN]
        causes = ([f"{', '.join(drifts)} drifted"] if drifts else []) + \
                 (["revise changed the approved requirements"] if REVISE_ORIGIN in sources else [])
        checks.append({"id": tid, "status": status, "drifted": drifts,
                       "check": f"{tid} was {state} before {' and '.join(causes)}. Check it against that change: "
                                f"drift {tid} if the change breaks it, or send revise with acknowledge [{tid}] and "
                                "reason once it holds."})
    return checks


def resume_drift(plan, task):
    del plan["drifts"][task["id"]]
    task["status"] = "pending"
    task.pop("reason", None)
    brief.reset_checklist(task)
