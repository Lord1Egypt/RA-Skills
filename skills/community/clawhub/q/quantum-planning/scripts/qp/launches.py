"""The delegated launch lifecycle: one ledger of launch records per task, one transition table, one validator.

A launch is one native launch request of one claim attempt. Its ID is the runtime's client request ID, so it must
never repeat across projects, plans, tasks, attempts or launches. Every request that can name a launch is a row of
SCOPED and reaches judge() through named(); the ledger's own moves (next, reroute, release of a claim) call judge()
directly. Writes go only through apply(), so a rejected report changes nothing. Records stay on the task after their
attempt ends, so a late report for a retired launch is recognized and refused instead of reaching the next attempt.
"""
import secrets

from qp.store import PlanError, now, require

STATUSES = ("pending", "tracked", "failed", "done", "retired")
EVENTS = ("track", "fail", "complete", "supersede", "retire", "record", "work")
LIVE = {"pending", "tracked"}
# status -> event -> the status the launch moves to, or the error code that refuses the event before any write.
# A report that repeats what the launch already recorded is a no-op and never reaches this table (see repeats).
# supersede is a replay moving off an unlaunched route; retire is the end of the attempt (requeue, block, drift).
# record is a coordinator report naming the launch that ran (an implementer record, a cancellation): it never moves the
# status, and only a launch that can still run or has completed accepts it. work is the same for a worker's report
# from its brief (prepare-edd, check, note), refused as stale_brief so the refusal carries the claim's current step.
# A done launch without a run records its first late track (see judge).
TRANSITIONS = {
    "pending": {"track": "tracked", "fail": "failed", "complete": "done", "supersede": "retired", "retire": "retired",
                "record": "pending", "work": "pending"},
    "tracked": {"track": "run_mismatch", "fail": "launch_tracked", "complete": "done", "supersede": "tracked",
                "retire": "retired", "record": "tracked", "work": "tracked"},
    "failed": {"track": "stale_launch", "fail": "stale_launch", "complete": "stale_brief", "supersede": "failed",
               "retire": "failed", "record": "stale_launch", "work": "stale_brief"},
    "done": {"track": "run_mismatch", "fail": "stale_launch", "complete": "done", "supersede": "done",
             "retire": "done", "record": "done", "work": "done"},
    "retired": {"track": "stale_launch", "fail": "stale_launch", "complete": "stale_brief", "supersede": "retired",
                "retire": "retired", "record": "stale_launch", "work": "stale_brief"},
}
# A task's attempt history: it survives a revise that replaces the task's definition.
HISTORY = ("retired_workers", "launches")
# The refusal of a launch outside the claim's current attempt, or of an ID the task never issued.
FOREIGN = {"track": "stale_launch", "fail": "stale_launch", "complete": "stale_brief", "supersede": "stale_launch",
           "retire": "stale_launch", "record": "stale_launch", "work": "stale_brief"}
# Every request that can name a claim's launch, keyed by (command, variant), with the event that judges it and when
# it must send launch_id: "always", "delegated" (whenever the task holds a delegated claim), or "optional" (judged only when sent). The variant is the request's action, or status for task-status.
# Each row's handler calls named(); test_launch_scope proves every row refuses a stale launch before any write and
# that every handler which moves a launch or a claim's execution is a row here or in UNSCOPED.
SCOPED = {
    ("complete", None): ("complete", "delegated"),
    ("task-status", "done"): ("complete", "delegated"),
    ("task-status", "blocked"): ("retire", "optional"),
    ("task-status", "pending"): ("retire", "optional"),
    ("prepare-edd", None): ("work", "delegated"),
    ("check", None): ("work", "optional"),
    ("note", None): ("work", "optional"),
    ("drift", None): ("retire", "optional"),
    ("delegate", "record"): ("record", "delegated"),
    ("delegate", "launch-failed"): ("fail", "always"),
    ("orchestrate", "track"): ("track", "always"),
    ("orchestrate", "requeue"): ("retire", "optional"),
    ("orchestrate", "cancel-requested"): ("record", "optional"),
}
# Handlers that move launches or execution without naming a launch, and why none is needed.
UNSCOPED = {
    ("next", None): "Issues and replays the claim's launches for its coordinator; no launch exists to name before it.",
    ("revise", None): "Carries a replaced task's attempt history; refused while any claim runs.",
}


def route_key(candidate):
    return candidate["provider"], candidate["model"]


def attempt(task):
    """The launches of the task's current attempt, oldest first. A task without a claim has none."""
    worker = task.get("worker")
    return [launch for launch in task.get("launches", []) if worker and launch["worker"] == worker]


def current(task):
    """The attempt's live launch, pending or tracked, or None once no route remains."""
    return next((launch for launch in reversed(attempt(task)) if launch["status"] in LIVE), None)


def ended_with_route(task):
    """Whether a released task's last attempt was delegated and still had a route when it ended (requeued,
    cancelled, or done and reopened by a drift), so its next claim is offered to a worker again. An attempt whose
    every launch failed, or that ran inline, has none."""
    last = (task.get("retired_workers") or [None])[-1]
    records = [launch for launch in task.get("launches", []) if last and launch["worker"] == last]
    return bool(records) and records[-1]["status"] != "failed"


def current_id(task):
    live = current(task)
    return live and live["id"]


def find(task, launch_id):
    return next((launch for launch in task.get("launches", []) if launch["id"] == launch_id), None)


def run_owner(plan, run_id):
    """The launch a native run is attached to, in any task and attempt of the plan."""
    return next((launch for task in plan["tasks"].values() for launch in task.get("launches", [])
                 if launch.get("run_id") == run_id), None)


def repeats(launch, event, *, run_id=None, candidate=None, failure=None):
    """Whether the report repeats what the launch already recorded, which makes it a no-op.

    A late track of a done launch without a run is not a repeat: it records the run (see judge).
    """
    status = launch["status"]
    if event == "track":
        return status in {"tracked", "done"} and launch.get("run_id") == run_id
    if event == "fail":
        recorded = launch.get("failure", {})
        return status == "failed" and (recorded.get("candidate"), recorded.get("kind")) == (candidate, failure)
    if event == "complete":
        return status == "done"
    return TRANSITIONS[status][event] == status


def judge(plan, task, event, launch_id, *, worker=None, run_id=None, candidate=None, failure=None):
    """Validate one report against the ledger. Return (launch, target status), or (launch, None) for a repeat.

    Order: locate the ID in the current attempt, require the attempt's head launch (a resent failure aside), accept a
    repeat, compare a live launch's candidate, then the transition table and the event's own guards. Nothing is written here, so a caller
    runs side effects such as a deferral only after this returns. Only track reads plan, to keep each native run
    attached to one launch across the whole plan.
    """
    launch = find(task, launch_id) if isinstance(launch_id, str) else None
    # A report from outside counts only while the claim runs or just completed. Releasing a claim retires its live
    # launch after the task status has already moved, so the ledger's own events skip that check.
    claimed = task["status"] in {"in_progress", "done"} or event in {"supersede", "retire"}
    if launch is None or launch["worker"] != task.get("worker") or not claimed:
        raise refusal(task, event, FOREIGN[event], launch_id, launch, run_id)
    if worker is not None and worker != launch["worker"]:
        raise PlanError("not_claimed", "The worker does not hold this launch's claim.", claimed_by=launch["worker"],
                        hint=f"Send worker {launch['worker']}, which holds launch {launch['id']}.")
    repeat = repeats(launch, event, run_id=run_id, candidate=candidate, failure=failure)
    if launch is not head(task) and not (repeat and event == "fail"):
        # A later launch of this attempt replaced it: only a resent failure report, a no-op, still names it.
        raise refusal(task, event, FOREIGN[event], launch_id, launch, run_id)
    if repeat:
        return launch, None
    if event == "fail" and launch["status"] in LIVE and launch["candidate"] is not None:
        # Before launch_tracked, so a tracked run's recovery never names another route to defer.
        expected = {"provider": launch["candidate"]["provider"], "model": launch["candidate"]["model"]}
        require(candidate == expected, "The reported candidate is not the route this launch used.",
                "candidate_mismatch", launch_id=launch["id"], candidate=expected,
                hint=f"Report launch {launch['id']} with candidate {expected['provider']}/{expected['model']}.")
    target = TRANSITIONS[launch["status"]][event]
    if event == "track" and launch["status"] == "done" and "run_id" not in launch:
        # The worker finished before its track arrived: the first late track records the run, a later one is refused.
        target = "done"
    if target not in STATUSES:
        raise refusal(task, event, target, launch_id, launch, run_id)
    if event == "track":
        owner = run_owner(plan, run_id)
        require(owner is None, "This native run is attached to another launch.", "run_mismatch",
                launch_id=owner and owner["id"],
                hint=f"Run {run_id} belongs to launch {owner and owner['id']}. Track the run launched with "
                     f"clientRequestId {launch['id']}.")
    return launch, target


def head(task):
    """The launch that speaks for the attempt: its live launch, or its latest once no route remains."""
    return current(task) or (attempt(task) or [None])[-1]


def named(plan, task, request, data, **guards):
    """The one validator for a request that can name a launch (a SCOPED row). Return judge's (launch, target).

    A launch_id that is sent is always judged. One that is omitted is required where the row says so, and otherwise leaves the request unscoped: (None, None).
    """
    event, need = SCOPED[request]
    delegated = task.get("execution", {}).get("mode") == "delegated"
    launch_id = data.get("launch_id")
    if launch_id is None:
        require(need == "optional" or need == "delegated" and not delegated, "Missing required field(s): launch_id.",
                missing=["launch_id"], hint="Send the launch_id the brief or the claim was issued with.")
        return None, None
    # An inline claim, running or done, never issued a launch, so no launch_id can name one of its runs.
    require(not (task["status"] in {"in_progress", "done"} and task.get("execution") and not delegated),
            "An inline claim has no launch. Drop launch_id.")
    launch, target = judge(plan, task, event, launch_id, **guards)
    if event == "retire" and launch["status"] not in LIVE:
        # Releasing a claim ends its live launch; an ID of a launch that already ended speaks for no running worker.
        raise refusal(task, event, "stale_launch", launch_id, launch, None)
    return launch, target


def apply(launch, target, **fields):
    """Move a judged launch to its target status and record the event's fields. A repeat (target None) is a no-op."""
    if target is None:
        return False
    launch["status"] = target
    launch.update(fields)
    return True


def refusal(task, event, code, launch_id, launch, run_id):
    live = current(task)
    reported = launch["status"] if launch else "unknown"
    if code == "launch_tracked":
        return PlanError(code, "A tracked launch is running; it cannot fail over to another route.",
                         launch_id=launch["id"], run_id=launch["run_id"],
                         hint=f"Launch {launch['id']} runs as {launch['run_id']}. If that run failed, defer its model "
                              "with delegate action defer, then requeue the claim with stopped: true and its run_id.")
    if code == "run_mismatch":
        return PlanError(code, "The launch already tracks a different worker run.", launch_id=launch["id"],
                         run_id=launch.get("run_id"),
                         hint=f"Launch {launch['id']} is attached to run {launch.get('run_id')}. Stop run {run_id}.")
    if live:
        hint = f"Launch {live['id']} replaced {launch_id}. Launch {live['id']} and report events for it alone."
    elif task["status"] == "in_progress" and task.get("execution", {}).get("mode") == "delegated":
        hint = "No route remains for this attempt. Requeue the claim with stopped: true and run it inline."
    else:
        hint = "The attempt that issued this launch has ended. Follow next_action from orchestrate."
    if code == "stale_brief":
        return PlanError(code, "This brief was issued for a launch that is no longer current.",
                         launch_id=live and live["id"], reported_status=reported,
                         hint="Stop the run that sent it. " + hint)
    if run_id:
        hint = f"Stop run {run_id} if it started. " + hint
    return PlanError(code, "This launch is not the claim's current launch.", launch_id=live and live["id"],
                     reported_status=reported, hint=hint)


def attempt_number(task):
    """The claim attempt a report or record belongs to: the current claim's, or the next claim's while none runs."""
    return len(task.get("retired_workers", [])) + 1


def mint(plan, task, project, candidate):
    """Issue the attempt's next launch. The ID names the project, plan, task, attempt and launch, plus 64 random bits."""
    number = attempt_number(task)
    ordinal = len(attempt(task)) + 1
    launch = {"id": f"{project}-{plan['key']}-{task['id']}-a{number}-l{ordinal}-{secrets.token_hex(8)}",
              "worker": task["worker"], "candidate": candidate, "status": "pending", "at": now().isoformat()}
    task.setdefault("launches", []).append(launch)
    return launch


def remaining(task, blocked):
    """Pool candidates this attempt has not launched and that nothing blocks now, in pool order."""
    used = {route_key(launch["candidate"]) for launch in attempt(task) if launch["candidate"]}
    return [candidate for candidate in task["execution"].get("candidates", [])
            if route_key(candidate) not in used and route_key(candidate) not in blocked]


def blocked_routes(task, deferred, excluded=()):
    """Routes no launch may use now: the latest explicit catalog's verdict, deferrals, and excluded models."""
    return {tuple(route) for route in task["execution"].get("unusable", [])} | set(deferred) | set(excluded)


def launched_routes(task):
    """Routes the attempt launched and still stands behind: its live launch, or the one that finished the task."""
    return {route_key(launch["candidate"]) for launch in attempt(task)
            if launch["status"] in {"pending", "tracked", "done"} and launch["candidate"]}


def finish(launch, target):
    """Apply a judged completion. Return the route that ran the task, or None when the coordinator chose it."""
    apply(launch, target, done_at=now().isoformat())
    candidate = launch["candidate"]
    return candidate and {field: candidate[field] for field in ("provider", "model", "effort")}


def request_cancel(task, run_id):
    """Mark the live run's native cancellation as requested. Return False when it already was."""
    live = current(task)
    require(live is not None and live.get("run_id") == run_id, "The worker run does not match the active claim.",
            "run_mismatch", run_id=live and live.get("run_id"))
    if "cancel_requested_at" in live:
        return False
    live["cancel_requested_at"] = now().isoformat()
    return True


def run_of(task):
    """The native run of the attempt's live launch, or None before it is tracked or once no route remains."""
    live = current(task)
    return live and live.get("run_id")


def record_failure(launch, target, *, kind, candidate, retry_after_seconds, deferred_until_unix):
    """Apply a judged failure with what a resent report must match and what it returns."""
    return apply(launch, target, failure={"kind": kind, "candidate": candidate,
                                          "retry_after_seconds": retry_after_seconds,
                                          "deferred_until_unix": deferred_until_unix, "at": now().isoformat()})


def deferral(launch):
    return launch.get("failure", {}).get("deferred_until_unix")


def stranded(task, blocked):
    """The attempt's pending launch when its route became blocked after it was issued, else None.

    A tracked launch already started, so it is never stranded.
    """
    live = current(task)
    if live and live["status"] == "pending" and live["candidate"] and route_key(live["candidate"]) in blocked:
        return live
    return None


def reroute(plan, task, project, blocked):
    """Move a stranded launch onto the next remaining candidate. Return whether it moved."""
    live = stranded(task, blocked)
    if not live:
        return False
    launch, target = judge(plan, task, "supersede", live["id"])
    apply(launch, target, retired_at=now().isoformat())
    advance(plan, task, project, blocked)
    return True


def advance(plan, task, project, blocked):
    """Launch the first remaining candidate, or leave the attempt with no live launch once none remains."""
    options = remaining(task, blocked)
    return mint(plan, task, project, options[0]) if options else None


def retire(task):
    """End the attempt's live launch when its claim is released."""
    if live := current(task):
        launch, target = judge(None, task, "retire", live["id"])
        apply(launch, target, retired_at=now().isoformat())


def route_view(models):
    if not models:
        return None
    first = models[0]
    return {"provider": first["provider"], "model": first["model"], "effort": first["effort"],
            "native_option": first.get("native_option"), "candidates": models}


def dispatch_view(task, blocked):
    """Whether the coordinator should launch the claim now, with what, and why not when it should not."""
    if task.get("execution", {}).get("mode") != "delegated":
        return {"route": None, "dispatch": False,
                "dispatch_reason": f"{task['worker']} holds an inline claim. Continue it inline; there is nothing to launch."}
    live = current(task)
    if live is None:
        return {"route": None, "dispatch": False,
                "dispatch_reason": "No candidate can launch this attempt; requeue it with stopped: true and run it inline."}
    if live["status"] == "tracked":
        return {"route": None, "dispatch": False,
                "dispatch_reason": f"{task['worker']} already runs as {live['run_id']}. Wait for its event."}
    if stranded(task, blocked):
        model = route_key(live["candidate"])
        return {"route": None, "dispatch": False,
                "dispatch_reason": f"Launch {live['id']} runs on {model[0]}/{model[1]}, which a later failure "
                                   "deferred or the latest catalog ruled out. If you never started it, send next for "
                                   f"{task['id']}: the replay moves the claim to its next candidate. If you started "
                                   "it, track it."}
    route = route_view([live["candidate"], *remaining(task, blocked)]) if live["candidate"] else None
    return {"route": route, "dispatch": True, "launch_id": live["id"]}


def claim_view(task):
    """A claim as status lists it: the attempt's fields plus its live launch's ID and run."""
    execution = task.get("execution", {})
    entry = {field: value for field, value in execution.items() if field not in {"candidates", "unusable"}}
    if live := current(task):
        entry["launch_id"] = live["id"]
        entry.update({field: live[field] for field in ("run_id", "deadline_at", "cancel_requested_at") if field in live})
    elif execution.get("mode") == "delegated":
        entry["routes_exhausted"] = True
    return entry
