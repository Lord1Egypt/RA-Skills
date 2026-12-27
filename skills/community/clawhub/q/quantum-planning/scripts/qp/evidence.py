import hashlib
import json
import re

from qp import launches
from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import claim_steps
from qp import drift_state
from qp import types
from qp import views

# A red run that failed on one of these never reached an assertion, so it proves nothing about the behavior.
SETUP_FAILURE = re.compile(r"\b(?:ImportError|ModuleNotFoundError|NotImplementedError|SyntaxError|NameError|AttributeError)\b")


def task_revision(task):
    """The task's requirement revision: 1, plus one for each drift of it."""
    return (task.get("reopened") or task.get("revised") or {}).get("revision", 1)


def evidence_digest(evidence, *, canonical=True):
    """The SHA-256 of an evidence body without its revision, to recognise evidence a drift discarded. The canonical
    digest reads the commands list in a fixed order, so reordering the same results does not make them new."""
    body = {field: value for field, value in evidence.items() if field != "revision"} \
        if isinstance(evidence, dict) else evidence
    if canonical and isinstance(body, dict) and isinstance(body.get("commands"), list):
        body = {**body, "commands": sorted(body["commands"], key=lambda item: json.dumps(item, sort_keys=True))}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def discarded_evidence(task, evidence):
    """Whether evidence repeats a body a drift discarded. Digests stored before the canonical one still match raw."""
    digests = task.get("reopened", task.get("revised", {})).get("discarded", [])
    return evidence_digest(evidence) in digests or evidence_digest(evidence, canonical=False) in digests


def evidence_template(task):
    # Null marks every value the worker must observe; an unfilled template fails evidence validation. Once a drift
    # reopened the task, the template also names the revision its evidence verifies (current_evidence).
    command = task.get("verify", {}).get("command")
    marker = {"revision": task_revision(task)} if drift_state.drifted(task) else {}
    if task["discipline"] == "TDD":
        return {"test": None, "command": command, "red": {"exit_code": None, "result": None},
                "green": {"exit_code": None, "result": None}, **marker}
    if task["discipline"] == "EDD":
        fields = dict.fromkeys(("dataset", "graders", "baseline", "threshold", "runs"))
        return {**fields, **task.get("eval_baseline", {}), "pass_rate": None, **marker}
    return {"commands": [{"command": command, "result": None, "exit_code": None}], **marker}


def rate(value, name):
    if type(value) not in (int, float):
        types.kind_error(value, name, ["number"])
    require(0 <= value <= 1, f"{name} must be in [0, 1].", field=name)
    return value


def count(value, name, message):
    if type(value) is not int:
        types.kind_error(value, name, ["integer"])
    require(value >= 2, message, field=name)
    return value


def evidence_for(discipline, data, *, reopened=False):
    """Validate a task's evidence. A task that was done before a drift reopened it may record already_met in place
    of a TDD red run."""
    def exit_result(result, passed, name):
        result = types.obj(result, name, {"command", "exit_code", "result"})
        exit_code = result.get("exit_code")
        if type(exit_code) is not int:
            types.kind_error(exit_code, f"{name}.exit_code", ["integer"])
        require(exit_code == 0 if passed else exit_code != 0,
                f"{name}.exit_code must be {'0: this run reports a pass' if passed else 'nonzero: this run reports a failure'}.",
                field=f"{name}.exit_code",
                hint="An exit code must match its reported outcome: 0 for a passing check, nonzero for a failing red. "
                     "Send the exit code the run actually returned.")
        types.string(result.get("result"), f"{name}.result")

    try:
        if discipline == "TDD":
            value = types.obj(data, "evidence", {"test", "command", "red", "green", "already_met", "revision"})
            types.string(value.get("test"), "evidence.test")
            types.string(value.get("command"), "evidence.command")
            if "already_met" in value:
                require(reopened, "already_met applies only to a task that was done before a drift reopened it, "
                                  "whose brief carries reopened. Record the red run: the new test failing an "
                                  "assertion against the code before your change.", field="evidence.already_met")
                require("red" not in value, "Send red or already_met, not both.", field="evidence.red")
                met = types.obj(value["already_met"], "evidence.already_met", {"command", "exit_code", "result", "reason"})
                if type(met.get("exit_code")) is not int:
                    types.kind_error(met.get("exit_code"), "evidence.already_met.exit_code", ["integer"])
                require(met["exit_code"] == 0,
                        "already_met records the new test passing on the unchanged code: exit_code 0.",
                        field="evidence.already_met.exit_code")
                types.string(met.get("result"), "evidence.already_met.result")
                types.string(met.get("reason"), "evidence.already_met.reason")
            else:
                red = value.get("red")
                if isinstance(red, dict) and red.get("exit_code") == 0 and type(red["exit_code"]) is int:
                    raise PlanError("invalid_evidence", "A red run needs a nonzero exit code from a failing "
                                    "assertion; exit_code 0 means the test passed.", field="evidence.red.exit_code",
                                    hint="An exit code must match its reported outcome: 0 for a passing check, "
                                         "nonzero for a failing red. " + (
                                             "If the new test already passes on the unchanged code because it meets "
                                             "the reopened requirement, send already_met {exit_code: 0, result, "
                                             "reason} in place of red." if reopened else
                                             "Run the new test against the original implementation first and record "
                                             "the run in which it fails an assertion."))
                exit_result(red, False, "evidence.red")
            exit_result(value.get("green"), True, "evidence.green")
            if "red" in value and (setup := SETUP_FAILURE.search(value["red"]["result"])):
                raise PlanError("invalid_evidence", f"The red run failed on {setup.group(0)}, before any assertion ran.",
                                hint="Red must fail an assertion: first add a stub that imports and runs but returns "
                                     "a wrong value (for example return 0), run the test, and record that failure.")
        elif discipline == "EDD":
            value = types.obj(data, "evidence", {"dataset", "graders", "pass_rate", "baseline", "threshold", "runs",
                                           "revision"})
            for field in ("dataset", "graders"):
                types.string(value.get(field), f"evidence.{field}")
            for field in ("pass_rate", "baseline", "threshold"):
                rate(value.get(field), f"evidence.{field}")
            require(value["pass_rate"] >= value["threshold"] and value["pass_rate"] >= value["baseline"],
                    "Pass rate must meet the threshold and baseline.", field="evidence.pass_rate")
            count(value.get("runs"), "evidence.runs", "Record at least two runs for variance.")
        else:
            value = types.obj(data, "evidence", {"commands", "revision"})
            commands = types.items(value.get("commands"), "evidence.commands")
            require(commands, "Provide at least one verification result.", field="evidence.commands")
            for index, command in enumerate(commands):
                exit_result(command, True, f"evidence.commands[{index}]")
                types.string(command.get("command"), f"evidence.commands[{index}].command")
    except PlanError as exc:
        raise PlanError("invalid_evidence", str(exc), **exc.details) from exc
    return value


def current_evidence(plan, task, data, template):
    """Refuse evidence that does not name the revision it verifies, once a drift reopened the task or the plan.

    Evidence observed before a drift cannot speak for the changed requirement: the refusal carries the template
    with the current revision, which the worker fills from a new run.
    """
    sent = data.get("evidence")
    marked = isinstance(sent, dict) and "revision" in sent
    revision = task_revision(task) if task else plan_requirement_revision(plan)
    expects = bool(task and drift_state.drifted(task)) or (task is None and revision > 1)
    subject = "the task" if task else "the plan"
    # EDD evidence repeats its new baseline's fields and a rate, so an honest rerun can match the old body; its
    # baseline was dropped at the drift, and prepare-edd refuses the discarded one, so the new baseline already ties
    # it to the changed requirement.
    if task and task["discipline"] != "EDD" and discarded_evidence(task, sent):
        raise PlanError("stale_evidence", "This evidence repeats the evidence a drift discarded, so it predates the "
                        "change.", revision=revision, commands=template,
                        hint=f"Verify {subject} again against the changed requirement, then send the template in "
                             f"commands with what you observed; it carries \"revision\": {revision}. A body identical "
                             "to the discarded one is refused again: say in each result what you checked against the "
                             "changed requirement.")
    if not (marked or expects):
        return
    if marked and sent["revision"] == revision and type(sent["revision"]) is int:
        return
    if not expects:
        # Only a drifted task names a revision: the template the refusal carries has none, and 1 is the only value.
        raise PlanError("stale_evidence", f"{task['id']} was never drifted, so its evidence names no revision other "
                        "than 1.", revision=revision, commands=template,
                        hint="Send the template in commands with what you observed; its evidence has no revision "
                             "field, so leave revision out.")
    what = f"revision {revision} of {task['id']}" if task else f"revision {revision} of the plan's requirements"
    raise PlanError("stale_evidence", f"This evidence does not name {what}, so it may predate a drift.",
                    revision=revision, commands=template,
                    hint=f"Verify {subject} again, then send the template in commands with what you observed; it "
                         f"already carries \"revision\": {revision}.")


def plan_requirement_revision(plan):
    """1 plus the plan's drifts: the marker final evidence names, which writes other than a drift never move."""
    return 1 + sum(entry["action"] == "drift" for entry in plan["log"])


def integration_text(value):
    """Integration evidence as text. A list of changed files reads as one comma-separated line."""
    if isinstance(value, list):
        require(value, "integration must be nonempty text or a nonempty list of changed files.")
        return ", ".join(types.string(item, "integration entry", single_line=True) for item in value)
    return types.string(value, "integration evidence")


def repeated_completion(plan, task, data):
    # A launch_id that is sent is judged even for an inline task: only a launch the task issued may repeat it.
    if claim_steps.delegated_claim(task) or "launch_id" in data:
        completing_launch(plan, task, ("task-status", "done"), data)
    require(task.get("evidence") == data.get("evidence"), "Task already completed with different evidence.",
            "already_done")
    return views.task_result(plan, task), False


def completing_launch(plan, task, request, data):
    """Judge the launch a completion names: for a delegated claim, the one its brief was issued for, still current."""
    if claim_steps.delegated_claim(task) and not launches.current(task) and task["status"] != "done":
        raise PlanError("routes_exhausted", "Every route of this attempt failed, so no launch can complete it.",
                        commands=claim_steps.claim_recovery(plan, task)[0],
                        hint="Stop the worker, then send commands.orchestrate to requeue the claim; claim and complete "
                             "it inline.")
    return claim_steps.claim_launch(plan, task, request, data)
