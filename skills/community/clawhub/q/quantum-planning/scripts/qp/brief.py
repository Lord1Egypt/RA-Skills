from qp import claim_steps
from qp import drift_state
from qp import findings
from qp import paths
from qp import views

MAX_BRIEF_FINDINGS = 15


def task_brief(plan, task, *, commands=False):
    context = task.get("context", {"route": [], "skip": []})
    preserve = findings.invariants_to_preserve(plan, task)
    preserved = {finding["id"] for finding in preserve}
    scope = [*task["files"], *(step["path"] for step in context["route"])]
    sources = {task["id"], *task["depends"]}
    relevant = [finding for finding in reversed(plan.get("findings", []))
                if finding["id"] not in preserved and (finding["task_id"] in sources or paths.overlaps(finding["paths"], scope))]
    brief = {"route": context["route"], "skip": context["skip"],
             "findings": [views.finding_view(finding) for finding in relevant[:MAX_BRIEF_FINDINGS]],
             "preserve": [views.finding_view(finding) for finding in preserve],
             "evidence_schema_hint": task["discipline"]}
    if "verify" in task:
        brief["verify"] = task["verify"]
    if drift_state.drifted(task):
        marker, view = views.drift_view(task)
        brief[marker] = view
    if commands:
        brief["commands"] = claim_steps.worker_commands(plan, task, preserve)
    return brief


def reset_checklist(task):
    for item in task["checklist"]:
        item["checked"] = False
