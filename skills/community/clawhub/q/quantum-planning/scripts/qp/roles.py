from qp import launches
from qp.store import PlanError, require

from qp import brief
from qp import claim_steps
from qp import claims
from qp import paths
from qp import routing
from qp import types
from qp import views

def role_plan(plan, data, task, role=None):
    """The delegation mode and the roles to resolve. next, delegate and launch-failed all route through it."""
    mode, roles = roles_for(plan, data, task)
    if role is None:
        return mode, roles
    if task and role == "implement" and role not in roles:
        # Delegating an implementer is the coordinator's call; the thresholds only recommend it.
        mode, roles = ("single" if mode == "inline" else mode), {**roles, "implement": False}
    require(role in roles, "Delegation threshold is not met for this role.", "not_eligible")
    return mode, {role: roles[role]}


def roles_for(plan, data, task):
    if task is None:
        scope = types.choice(data.get("scope"), {"orchestrate", "final-validation"}, "scope")
        if scope == "orchestrate":
            parallel = parallel_tasks(plan, data)
            return ("parallel" if len(parallel) >= 2 else "single"), {"orchestrate": len(parallel) >= 3}
        require(plan["strategy"] == "SDD" and plan["signals"]["hard"] and plan["phase"] == "validation",
                "Final SDD validation is available after all tasks finish.", "wrong_phase")
        return "single", {"validate": True}
    policy = task["delegation"]
    parallel = parallel_tasks(plan, data, include=task)
    context_inline = len(task["files"]) <= 3 and policy["context_bound"]
    roles = {}
    mode = "inline"
    if not context_inline:
        if len(parallel) >= 2:
            mode = "parallel"
            roles["implement"] = False
        elif policy["context_percent"] > 40:
            mode = "single"
            roles["implement"] = False
    intense = len(policy["hard"]) >= 2 or policy["modules"] >= 3
    if intense and not context_inline:
        roles.update(microplan=True, implement=True)
    if task["discipline"] == "EDD" or policy["hard"]:
        roles["validate"] = False
    if len(task["checklist"]) > 8 or policy["unknown_steps"]:
        roles.setdefault("microplan", False)
    if task["discipline"] == "EDD" and policy["new_agentic_edd"] and not intense:
        roles["microplan"] = True
    if mode == "inline" and roles:
        mode = "single"
    return mode, roles


def parallel_tasks(plan, data, include=None):
    if plan["phase"] != "ready":
        return []
    pending = [task for task in plan["tasks"].values() if task["status"] == "pending" and not views.unmet(plan, task)]
    active = [task for task in plan["tasks"].values() if task["status"] == "in_progress" and task is not include]
    if "parallel_candidates" in data:
        ids = types.items(data["parallel_candidates"], "parallel_candidates")
        for index, tid in enumerate(ids):
            types.string(tid, f"parallel_candidates[{index}]")
        pending = [task for task in pending if task["id"] in ids]
    selected = [include] if include else []
    for task in pending:
        policy = task["delegation"]
        if task is not include and task["files"] and not (len(task["files"]) <= 3 and policy["context_bound"]) and all(
            paths.disjoint(task, existing) for existing in [*selected, *active]
        ):
            selected.append(task)
    return selected


def implementer_models(plan, scope):
    """The models that implement a scope: a task's explicit record from its current attempt plus its launched routes.

    Both count, so a record naming another route cannot free the launched one for the validator. final-validation
    covers every task, so its validator stays independent of every implementer.
    """
    tasks = list(plan["tasks"].values()) if scope == "final-validation" else [
        plan["tasks"][scope]] if scope in plan["tasks"] else []
    models = set()
    for task in tasks:
        record = plan["delegation_records"].get(f"{task['id']}/implement")
        if record and claim_steps.explicit_record(record, task) and (actual := record.get("actual")):
            models.add((actual["provider"], actual["model"]))
        models |= launches.launched_routes(task)
    return models


def validator_models(plan, scope):
    actual = plan["delegation_records"].get(f"{scope}/validate", {}).get("actual")
    return {(actual["provider"], actual["model"])} if actual else set()


def resolve_roles(plan, data, task, scope, roles, role, store):
    """Resolve each role against the runtime catalog. Return (resolved, None) or (None, {"reason", ...}).

    Tiers models.json names come from it; every other tier comes from default_tiers, and each role says which. A
    configured tier with no launchable, undeferred entry in the catalog has no route, unless models.json sets
    allow_catalog_fallback: then it routes on the defaults, as defaults-fallback with a note. A map that names its
    providers so restricts them; the opt-in lets a map written for another runtime yield to the catalog.
    """
    records, slots = plan["delegation_records"], plan["ultra_slots"]
    implemented = implementer_models(plan, scope)
    if "implementer" in data:
        model = types.obj(data["implementer"], "implementer", {"provider", "model"})
        implemented.add((types.string(model.get("provider"), "provider"), types.string(model.get("model"), "model")))
    validated = validator_models(plan, scope)
    catalog, native = routing.runtime_catalog(data)
    if not types.flag(data, "supported", bool(catalog)) or not catalog:
        return None, {"reason": "runtime unavailable"}
    try:
        routing.undeferred(catalog, store)
    except PlanError as exc:
        return None, {"reason": str(exc)}
    try:
        configured, allow_fallback = routing.model_settings()
    except PlanError as exc:
        return None, {"reason": str(exc), **exc.details, "models_path": str(routing.models_path()),
                      "template": routing.models_template(catalog)}

    fallbacks = {}

    def routed(tier, level, exclude):
        if tier in configured:
            if models := routing.candidates(catalog, {tier: configured[tier]}, tier, level, exclude, native):
                return models
            if not allow_fallback:
                return []
        pools = routing.default_pools(catalog, level, exclude)
        models = routing.candidates(catalog, {tier: pools}, tier, level, exclude, native)
        if tier in configured and models:
            fallbacks[tier] = fallback_note(configured[tier], tier, level)
        return models

    resolved = {}
    for name, use_ultra in roles.items():
        tier, effort = routing.ROLE_DEFAULTS[name]
        if name == "implement" and task and task["discipline"] == "verify-only" and task["delegation"]["context_percent"] <= 40:
            tier, effort = "fast", "low"
        if task and (preference := task["delegation"].get("roles", {}).get(name)):
            tier, effort = preference["tier"], preference["effort"]
        fallback = None
        role_key = f"{scope}/{name}"
        # A validator never runs on an implementer's model, and an implementer never on the validator's.
        exclude = implemented if name == "validate" else validated if name == "implement" else ()
        eligible = False
        if use_ultra:
            ultra = routed("ultra", "xhigh", exclude)
            eligible = bool(ultra and (role_key in slots or len(slots) < plan.get("ultra_limit", 2)))
            deep = routed("deep", "high", exclude)
            if eligible and role == name:
                slots[role_key] = {field: ultra[0][field] for field in ("provider", "model", "effort", "pool")}
                # The deep pool backs ultra the way it does when ultra is ineligible, so a failed launch still routes.
                tier, effort = "ultra", "xhigh"
                taken = {(model["provider"], model["model"]) for model in ultra}
                models = [*ultra, *(model for model in deep if (model["provider"], model["model"]) not in taken)]
            else:
                tier, effort = "deep", "high"
                fallback = "deep" if not eligible else None
                models = deep
        else:
            models = routed(tier, effort, exclude)
        resolved[name] = {"tier": tier, "effort": effort, "candidates": models, "ultra_eligible": eligible,
                          "delegation_fallback": ("inline" if not models and not (eligible and not role) else fallback),
                          "policy": ("defaults-fallback" if tier in fallbacks else
                                     "models.json" if tier in configured else "defaults")}
        if tier in fallbacks:
            resolved[name]["policy_note"] = fallbacks[tier]
        if role == name:
            records[f"{role_key}/resolved"] = resolved[name]
        if fallback or not models and not eligible:
            records[f"{role_key}/routing"] = {
                "delegation_fallback": resolved[name]["delegation_fallback"],
                "tier": tier,
            }
    return resolved, None


def fallback_note(pools, tier, effort):
    routes = [f"{entry['provider']}/{entry['model']}" + (f" at {entry['effort']}" if "effort" in entry else "")
              for pool in ("primary", "fallback") for entry in pools.get(pool, [])]
    return (f"models.json sets the {tier} tier, but none of its models ({', '.join(routes) or 'none'}) is launchable "
            f"and undeferred at {effort} effort or below in the supplied capabilities, so the route uses defaults "
            f"derived from capabilities. Point the {tier} tier at a model the catalog lists to use models.json again.")


def unusable_routes(pool, data):
    """The pool routes the request's catalog rules out now, as [provider, model] pairs.

    A provider it disables, a model it lists without a launchable effort, and a model it lists without the
    candidate's effort are out. A model it omits stays usable: T3 lists a short set of models, so absence is no refusal.
    """
    catalog, _ = routing.runtime_catalog(data)
    _, disabled, listed = routing.capability_routes(data["capabilities"]) if "capabilities" in data else ([], set(), set())
    out = []
    for candidate in pool:
        key = launches.route_key(candidate)
        if key[0] in disabled or key in catalog and candidate["effort"] not in catalog[key] or key in listed - catalog.keys():
            out.append(list(key))
    return out


def blocked_now(plan, task, store):
    return launches.blocked_routes(task, store.deferred_models(), validator_models(plan, task["id"]))


def claim_dispatch(plan, task, store):
    """The claim's dispatch view; a launch to start now comes with the brief issued for it."""
    view = launches.dispatch_view(task, blocked_now(plan, task, store) if task["execution"].get("candidates") else set())
    if view["dispatch"]:
        view.update(worker=task["worker"], brief=brief.task_brief(plan, task, commands=True))
        policy = task["execution"].get("model_policy")
        resolved = plan["delegation_records"].get(f"{task['id']}/implement/resolved", {})
        if policy:
            view["model_policy"] = policy
        if policy == "defaults-fallback" and "policy_note" in resolved:
            # The claim's resolution record keeps why no configured route was launchable, until a later delegate
            # preview of the same role replaces it.
            view["model_policy_note"] = resolved["policy_note"]
        if policy == "defaults" and "model_policy_note" not in view:
            view["model_policy_note"] = ("models.json sets no policy for this tier, so the route uses defaults derived "
                                         "from capabilities: the best effort-compatible model first, then a fallback "
                                         "on another provider when one exists. Save a tier in models.json only to "
                                         "override them.")
    return view


def route_claim(plan, data, task, result, store):
    """Resolve a new delegated claim's candidate pool, or raise no_route so the claim rolls back."""
    _, roles = role_plan(plan, data, task, "implement")
    resolved, failure = resolve_roles(plan, data, task, task["id"], roles, "implement", store)
    entry = (resolved or {}).get("implement", {})
    if entry.get("candidates"):
        return entry["candidates"], entry["policy"]
    inline = {"key": plan["key"], "task_id": task["id"], "worker": result["worker"],
              "coordinator": data["coordinator"], "parallel": True}
    details = dict(failure or unrouted(entry, data, store))
    cause = details.pop("hint", None)
    hint = (f"{cause} " if cause else "") + "Send next with request to claim the task inline, then follow its brief."
    if "template" in details:
        hint += " To delegate later, save template at models_path."
    raise PlanError("no_route", "No configured model can run this task now. Run it inline instead.",
                    task_id=task["id"], **details, request=inline, next_request={"command": "next", "request": inline},
                    hint=hint)


def claim_and_route(plan, data, *, store):
    """Claim like next; a delegated claim also issues or replays its launch and says whether to launch it now.

    The first delegated response resolves the attempt's candidate pool and issues its first launch, so a repeated
    next returns that launch. A replay records the catalog it carries as the attempt's explicit availability and
    moves an unlaunched route off anything that now blocks it. A new claim that cannot be routed raises no_route,
    so the transaction rolls back.
    """
    sent = "capabilities" in data or "available" in data
    require(not sent or types.flag(data, "delegated"), "A runtime catalog routes only delegated claims.",
            hint="Add delegated: true with task_id and coordinator, or drop capabilities and available.")
    result, changed = claims.next_task(plan, data)
    if not types.flag(data, "delegated") or "worker" not in result:
        return result, changed
    task = plan["tasks"][result["task"]["id"]]
    execution = task.get("execution", {})
    # next reports a change only when it made a new claim; a replay returns the held claim unchanged.
    if execution.get("mode") == "delegated" and changed:
        if sent:
            pool, policy = route_claim(plan, data, task, result, store)
            execution.update(candidates=pool, unusable=[], model_policy=policy)
            launches.mint(plan, task, store.key, pool[0])
        else:
            # A launch without a route names no model to start, so a new delegated claim needs the runtime catalog.
            # Raising rolls the claim back.
            request = {field: value for field, value in data.items() if field != "storage"}
            raise PlanError("invalid_request", "A delegated claim needs capabilities, the runtime catalog it routes on.",
                            field="capabilities", expected=["object"], found="missing",
                            expected_shape=routing.CAPABILITIES_SHAPE,
                            next_request={"command": "next", "request": {**request, "capabilities": None}},
                            hint=routing.CAPABILITIES_HINT + " To run the task inline instead, drop delegated and send worker.")
    elif execution.get("candidates") is not None:
        if sent and (verdict := unusable_routes(execution["candidates"], data)) != execution.get("unusable"):
            execution["unusable"] = verdict
            changed = True
        changed = launches.reroute(plan, task, store.key, blocked_now(plan, task, store)) or changed
    if execution.get("mode") != "delegated":
        return {**result, **launches.dispatch_view(task, set())}, changed
    return {**result, "brief": brief.task_brief(plan, task, commands=True), **claim_dispatch(plan, task, store)}, changed


def unrouted(resolved, data, store):
    """Say why the effective policy yields no candidate, with a template unless models.json already lists the tier."""
    path = routing.models_path()
    tier = resolved["tier"]
    template = routing.models_template(routing.undeferred(routing.runtime_catalog(data)[0], store), tier, resolved["effort"])
    configured = routing.model_config()
    if tier not in configured:
        return {"reason": f"No undeferred model in the runtime catalog runs the {tier} tier at {resolved['effort']} "
                          "effort.", "models_path": str(path), "template": template}
    if not any(configured[tier].get(pool) for pool in ("primary", "fallback")):
        return {"reason": f"{path} has no models in the {tier} tier.", "models_path": str(path), "template": template}
    reason = {"reason": f"No {tier} model in {path} is in the runtime catalog at a supported effort and undeferred.",
              "models_path": str(path)}
    if not routing.catalog_fallback_allowed():
        reason["hint"] = (f'models.json keeps the {tier} tier to its own models. Point the tier at a model the catalog '
                          'lists, or set "allow_catalog_fallback": true at the top level of models.json to route on '
                          "defaults derived from capabilities when no configured model is launchable.")
    return reason
