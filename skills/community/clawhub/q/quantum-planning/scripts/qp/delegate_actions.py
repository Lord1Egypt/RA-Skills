from qp import launches
from qp.store import PlanError, require

from qp import build
from qp import claims
from qp import roles as roles_mod
from qp import routing
from qp import types

def tracked_recovery(plan, task, launch, failure, seconds):
    """The requests that recover a tracked run that failed: defer its model on quota or rate_limit, then requeue.

    judge compared the report's candidate with the launch first, so the model deferred is the one the run used.
    """
    owner = plan.get("orchestration") or {}
    commands = {"orchestrate": {"key": plan["key"], "action": "requeue", "coordinator": owner.get("id"),
                                "task_id": task["id"], "worker": task["worker"], "run_id": launches.run_of(task),
                                "stopped": None, "reason": None}}
    hint = "Once the run stopped, send commands.orchestrate with stopped: true and the observed reason."
    if failure in {"quota", "rate_limit"} and (route := launch["candidate"]):
        commands["delegate"] = {"key": plan["key"], "action": "defer", "task_id": task["id"], "role": "implement",
                                "candidate": {"provider": route["provider"], "model": route["model"]},
                                "failure": failure, "retry_after_seconds": seconds}
        hint = "Send commands.delegate to defer the run's model, then commands.orchestrate with stopped: true " \
               "and the observed reason once the run stopped."
    return {"commands": commands, "hint": hint}


def replay(plan, task):
    """The next request that moves a held delegated claim off a route blocked since its launch was issued."""
    owner = plan.get("orchestration") or {}
    return {"command": "next", "request": {"key": plan["key"], "task_id": task["id"], "delegated": True,
                                           "coordinator": owner.get("id"), "parallel": True}}


def launch_failed(plan, task, data, reported, failure, seconds, store):
    """Report a claim's failed launch. The ledger judges it before the deferral or any other write."""
    try:
        launch, target = launches.named(plan, task, ("delegate", "launch-failed"), data, candidate=reported,
                                        failure=failure)
    except PlanError as exc:
        if exc.code == "launch_tracked":
            exc.details.update(tracked_recovery(plan, task, launches.find(task, data["launch_id"]), failure, seconds))
        raise
    result = {"candidate": reported, "failure": failure}
    if target is None:
        # A resent report changes nothing: the deferral it caused and the claim's current launch stand. A deferral
        # since then may block that launch's route, so it is offered only if still usable; otherwise replay next.
        result.update(deferred_until_unix=launches.deferral(launch), **roles_mod.claim_dispatch(plan, task, store))
        if launches.stranded(task, roles_mod.blocked_now(plan, task, store)):
            result.update(next_action="reconcile_launch", next_request=replay(plan, task))
        return result, False
    execution = task["execution"]
    # The deferral store is written outside the plan and never rolled back, so the sent catalog is parsed first:
    # a malformed one rejects the report with nothing written.
    sent = "capabilities" in data or "available" in data
    unusable = roles_mod.unusable_routes(execution.get("candidates", []), data) if sent else None
    until = store.defer_model(launches.route_key(reported), seconds)
    launches.record_failure(launch, target, kind=failure, candidate=reported, retry_after_seconds=seconds,
                            deferred_until_unix=until)
    if unusable is not None:
        execution["unusable"] = unusable
    if execution.get("candidates") is not None:
        launches.advance(plan, task, store.key, roles_mod.blocked_now(plan, task, store))
    return {**result, "deferred_until_unix": until, **roles_mod.claim_dispatch(plan, task, store)}, True


def delegate(plan, data, *, store):
    action = types.choice(data.get("action", "resolve"), ACTIONS, "action")
    if "coordinator" in data:
        # Optional here: a coordinator that sends its ID anyway must be the registered one.
        claims.require_coordinator(plan, data["coordinator"])
    if action == "launch-failed":
        data = {"role": "implement", **data}
    return ACTIONS[action](plan, data, store)


def authorize_ultra(plan, data, store):
    count = data.get("slots")
    require(type(count) is int and count > 2, "Provide the user-authorized total number of ultra roles.")
    require(count >= len(plan["ultra_slots"]), "The limit cannot drop below roles already assigned.")
    plan["ultra_limit"] = count
    return {"ultra_limit": count}, True


def subject(plan, data):
    """The task or scope a request is about, its role, and the candidate pool of the task's current delegated claim."""
    task = claims.get_task(plan, data) if "task_id" in data else None
    scope = task["id"] if task else types.choice(data.get("scope"), {"orchestrate", "final-validation"}, "scope")
    role = types.choice(data.get("role"), routing.ROLE_DEFAULTS, "role") if "role" in data else None
    pool = task.get("execution", {}).get("candidates", []) if task and role == "implement" and task["status"] == "in_progress" else []
    return task, scope, role, pool


def failure_report(data, role, failures):
    """The candidate, failure kind and retry delay of a defer or launch-failed request."""
    require(role is not None, "Defer a candidate for a specific role.")
    # Accept a whole route or candidate entry so callers can pass back what they received.
    candidate = types.obj(data.get("candidate"), "candidate")
    reported = {"provider": types.string(candidate.get("provider"), "provider"),
                "model": types.string(candidate.get("model"), "model")}
    failure = types.choice(data.get("failure"), failures, "failure")
    seconds = data.get("retry_after_seconds", routing.RETRY_SECONDS[failure])
    require(type(seconds) is int and 0 < seconds <= 31 * 24 * 3600,
            "Provide retry_after_seconds between 1 second and 31 days.")
    return reported, failure, seconds


def resolved_candidate(plan, scope, role, pool, reported):
    """The role's candidates last resolved for scope, after checking that the reported one is among them."""
    resolved = plan["delegation_records"].get(f"{scope}/{role}/resolved", {}).get("candidates", [])
    require(any(launches.route_key(item) == launches.route_key(reported) for item in [*pool, *resolved]),
            "Defer only a candidate returned for this role.", "not_resolved")
    return resolved


def defer(plan, data, store):
    _, scope, role, pool = subject(plan, data)
    reported, failure, seconds = failure_report(data, role, {"quota", "rate_limit"})
    resolved_candidate(plan, scope, role, pool, reported)
    until = store.defer_model(launches.route_key(reported), seconds)
    return {"candidate": reported, "failure": failure, "deferred_until_unix": until}, False


def report_failed_launch(plan, data, store):
    task, scope, role, pool = subject(plan, data)
    reported, failure, seconds = failure_report(data, role, routing.RETRY_SECONDS)
    if task and role == "implement":
        return launch_failed(plan, task, data, reported, failure, seconds, store)
    resolved = resolved_candidate(plan, scope, role, pool, reported)
    until = store.defer_model(launches.route_key(reported), seconds)
    deferred = store.deferred_models()
    return {"candidate": reported, "failure": failure, "deferred_until_unix": until,
            "route": launches.route_view([item for item in resolved if launches.route_key(item) not in deferred])}, False


def record(plan, data, store):
    task, scope, role, pool = subject(plan, data)
    require(role is not None, "Record the result for a specific role.")
    records, slots = plan["delegation_records"], plan["ultra_slots"]
    launch = None
    if task and (role == "implement" or "launch_id" in data):
        # A record names the launch that ran, so one from a replaced or requeued launch is refused like any report.
        launch, _ = launches.named(plan, task, ("delegate", "record"), data)
    actual = types.obj(data.get("actual", {}), "actual", {"provider", "model", "effort"})
    reason = data.get("reason")
    if actual:
        types.string(actual.get("provider"), "provider")
        types.string(actual.get("model"), "model")
        types.choice(actual.get("effort"), build.EFFORTS, "effort")
        resolved = records.get(f"{scope}/{role}/resolved", {})
        require(any(all(model.get(field) == actual[field] for field in ("provider", "model", "effort"))
                    for model in [*resolved.get("candidates", []), *pool]),
                "Resolve this role with the actual runtime catalog before recording a candidate.", "not_resolved")
        if resolved.get("tier") == "ultra":
            require(f"{scope}/{role}" in slots, "This role has no ultra reservation.", "not_resolved")
        actual_model = actual["provider"], actual["model"]
        # Independence holds on the effective routes: a record, or else the route the claim launched.
        if role == "validate":
            require(actual_model not in roles_mod.implementer_models(plan, scope),
                    "The validator must use a different model from the implementer.")
        elif role == "implement":
            require(actual_model not in roles_mod.validator_models(plan, scope),
                    "The validator must use a different model from the implementer.")
    else:
        types.string(reason, "inline fallback reason")
    event = {"actual": actual, "delegation_fallback": None if actual else "inline", "reason": reason}
    if task:
        # A record speaks for the attempt that made it, or the next one while none runs; completion of a later
        # attempt, or of another launch of this one, replaces it.
        event["attempt"] = launches.attempt_number(task)
    if launch:
        event["launch_id"] = launch["id"]
    records[f"{scope}/{role}"] = event
    return event, True


def resolve(plan, data, store):
    task, scope, role, _ = subject(plan, data)
    records, slots = plan["delegation_records"], plan["ultra_slots"]
    mode, roles = roles_mod.role_plan(plan, data, task, role)
    resolved, failure = roles_mod.resolve_roles(plan, data, task, scope, roles, role, store)
    if failure:
        records[f"{scope}/routing"] = {"delegation_fallback": "inline", "reason": failure["reason"]}
        return {"mode": "inline", **failure, **records[f"{scope}/routing"]}, True
    inline = not any(entry["candidates"] or entry["ultra_eligible"] for entry in resolved.values())
    return {"mode": "inline" if inline else mode, "roles": resolved,
            "ultra_remaining": max(0, plan.get("ultra_limit", 2) - len(slots))}, bool(resolved)


# Every delegate action and its handler; plan.HANDLERS lists them for the launch-scope tests.
ACTIONS = {"resolve": resolve, "record": record, "defer": defer, "launch-failed": report_failed_launch,
           "authorize_ultra": authorize_ultra}
