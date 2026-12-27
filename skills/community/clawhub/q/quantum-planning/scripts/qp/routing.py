import json
from pathlib import Path

from qp.store import PlanError, require

from qp import build
from qp import types

TIERS = build.NORMAL_TIERS | {"ultra"}
ROLE_DEFAULTS = {"microplan": ("standard", "medium"), "implement": ("standard", "medium"),
                 "validate": ("deep", "high"), "orchestrate": ("deep", "high")}
# Option IDs that T3 providers use for reasoning effort, in lookup order.
EFFORT_OPTIONS = ("effort", "reasoningEffort", "reasoning", "reasoning_effort", "thought_level", "variant")
RETRY_SECONDS = {"quota": 7200, "rate_limit": 900, "other": 900}
# The effort each tier runs at by default: fast for verify-only implementers, the rest from ROLE_DEFAULTS and ultra.
TIER_EFFORTS = {"fast": "low", "standard": "medium", "deep": "high", "ultra": "xhigh"}


def candidates(catalog, mappings, tier, effort, exclude=(), native=None):
    result = []
    seen = set()
    for pool in ("primary", "fallback"):
        for entry in mappings.get(tier, {}).get(pool, []):
            route = entry["provider"], entry["model"]
            if route not in catalog or route in exclude or route in seen:
                continue
            supported = catalog[route]
            if requested := entry.get("effort"):
                allowed = [requested] if requested in supported else []
            else:
                allowed = [level for level in build.EFFORTS[:build.EFFORTS.index(effort) + 1] if level in supported]
            if not allowed:
                continue
            seen.add(route)
            candidate = {"provider": route[0], "model": route[1], "effort": allowed[-1], "pool": pool}
            if option := (native or {}).get(route):
                candidate["native_option"] = {"id": option, "value": allowed[-1]}
            result.append(candidate)
    return result


def models_path():
    return Path.home() / ".config/quantum-planning/models.json"


def default_pools(catalog, level, exclude=()):
    """The pools of a tier models.json does not name, for a role that runs at level and may not use exclude.

    The primary pool is the first catalog model that runs at level, preferring one that supports that exact level over
    one that only reaches a lower level. The fallback pool is the first such model on another provider, when the
    catalog has one, so the policy passes the same rule a saved map must. Excluded models never count, so excluding
    one moves the pool to the next eligible model instead of emptying it.
    """
    allowed = set(build.EFFORTS[:build.EFFORTS.index(level) + 1])
    fits = sorted((route for route, supported in catalog.items() if supported & allowed and route not in exclude),
                  key=lambda route: level not in catalog[route])
    primary = fits[:1]
    fallback = [route for route in fits if route[0] != primary[0][0]][:1] if primary else []
    return {pool: [{"provider": provider, "model": model} for provider, model in routes]
            for pool, routes in (("primary", primary), ("fallback", fallback))}


def default_tiers(catalog, efforts=None):
    """Every tier's default pools at its own effort, or at the effort efforts names for it."""
    return {name: default_pools(catalog, level) for name, level in {**TIER_EFFORTS, **(efforts or {})}.items()}


def models_template(catalog, tier=None, effort=None):
    """A models.json that routes every tier the catalog can run, with placeholders for a tier it cannot.

    It is the default policy written out, so saving it unchanged routes exactly as the defaults do; the tier that
    failed to route uses the effort it was asked for.
    """
    tiers = default_tiers(catalog, {tier: effort} if tier else None)
    for pools in tiers.values():
        pools["primary"] = pools["primary"] or [{"provider": "<providerInstanceId>", "model": "<model id>"}]
    return {"version": 1, "tiers": tiers}


def models_state():
    if not models_path().is_file():
        return "missing"
    try:
        model_config()
    except PlanError:
        return "invalid"
    return "valid"


def model_config():
    return model_settings()[0]


def catalog_fallback_allowed():
    """Whether models.json opts into routing an unlaunchable configured tier on the catalog defaults."""
    return model_settings()[1]


def model_settings():
    """The configured tiers and the allow_catalog_fallback opt-in, which defaults to false."""
    path = models_path()
    if not path.is_file():
        return {}, False
    try:
        with path.open(encoding="utf-8") as file:
            document = types.obj(json.load(file), "models.json", {"version", "tiers", "allow_catalog_fallback"})
        # Version 1 is the only format, so an omitted version means it.
        require(document.get("version", 1) == 1, "models.json version must be 1.")
        allow_fallback = types.flag(document, "allow_catalog_fallback")
        tiers = types.obj(document.get("tiers"), "tiers", TIERS)
        for tier, pools in tiers.items():
            types.obj(pools, tier, {"primary", "fallback", "allow_shared_provider"})
            allow_shared_provider = types.flag(pools, "allow_shared_provider")
            providers = {}
            for pool in ("primary", "fallback"):
                providers[pool] = set()
                for entry in types.items(pools.get(pool, []), pool):
                    model = types.obj(entry, "model", {"provider", "model", "effort"})
                    if "effort" in model:
                        types.choice(model["effort"], build.EFFORTS, "effort")
                    providers[pool].add(types.string(model.get("provider"), "provider"))
                    types.string(model.get("model"), "model")
            require(allow_shared_provider or not providers["primary"] & providers["fallback"],
                    f"Use a different fallback provider for {tier}.")
        return tiers, allow_fallback
    except (OSError, ValueError, PlanError, RecursionError) as exc:
        raise PlanError("model_config_error", f"Cannot load model map at {path}: {exc}",
                        **getattr(exc, "details", {})) from exc


# The minimum shape of T3 orchestrator_capabilities, as references/delegation.md shows it; errors about capabilities
# carry it as expected_shape.
CAPABILITIES_SHAPE = {"providers": [{"providerInstanceId": "codex", "canRunChildTask": True, "models": [
    {"id": "gpt-6.2-sol", "options": [{"id": "reasoningEffort", "values": ["low", "medium", "high"]}]}]}]}
CAPABILITIES_HINT = ("Send capabilities as the raw object T3 orchestrator_capabilities returned this turn, unchanged; "
                     "expected_shape shows the fields the CLI reads (references/delegation.md).")


def capability_routes(value):
    """Translate T3 orchestrator_capabilities into catalog entries, the providers T3 disabled, and every route it lists.
    A provider or model entry the CLI cannot read is refused with its dotted path, never skipped."""
    try:
        return read_capabilities(value)
    except PlanError as exc:
        exc.details["expected_shape"] = CAPABILITIES_SHAPE
        exc.details["hint"] = " ".join(filter(None, (exc.details.get("hint"), CAPABILITIES_HINT)))
        raise


def read_capabilities(value):
    routes, disabled, listed = [], set(), set()
    for index, provider in enumerate(types.items(types.obj(value, "capabilities").get("providers"), "capabilities.providers")):
        at = f"capabilities.providers[{index}]"
        types.obj(provider, at)
        instance = types.string(provider.get("providerInstanceId"), f"{at}.providerInstanceId", single_line=True)
        if type(provider.get("canRunChildTask")) is not bool:
            types.kind_error(provider.get("canRunChildTask"), f"{at}.canRunChildTask", ["boolean"])
        if not provider["canRunChildTask"]:
            disabled.add(instance)
            continue
        for position, model in enumerate(types.items(provider.get("models", []), f"{at}.models")):
            where = f"{at}.models[{position}]"
            types.obj(model, where)
            model_id = types.string(model.get("id"), f"{where}.id", single_line=True)
            listed.add((instance, model_id))
            options = {}
            for number, option in enumerate(types.items(model.get("options", []), f"{where}.options")):
                types.obj(option, f"{where}.options[{number}]")
                options[types.string(option.get("id"), f"{where}.options[{number}].id")] = (number, option)
            name = next((name for name in EFFORT_OPTIONS if name in options), None)
            if name is None:
                # A model without an effort control runs at its own level, so any requested effort fits.
                routes.append({"provider": instance, "model": model_id, "efforts": list(build.EFFORTS)})
                continue
            number, option = options[name]
            at = f"{where}.options[{number}].values"
            values = [types.string(value, f"{at}[{index}]") for index, value in enumerate(types.items(option.get("values"), at))]
            if efforts := [effort for effort in build.EFFORTS if effort in values]:
                routes.append({"provider": instance, "model": model_id, "efforts": efforts, "option": name})
    return routes, disabled, listed


def undeferred(catalog, store):
    """Drop the routes a recent launch failure deferred, so only launchable routes remain."""
    for deferred in store.deferred_models():
        catalog.pop(deferred, None)
    return catalog


def runtime_catalog(data):
    """Merge available with T3 capabilities. T3 decides for every route it lists and every provider it disables."""
    routes, disabled, listed = capability_routes(data["capabilities"]) if "capabilities" in data else ([], set(), set())
    catalog, native = {}, {}
    for source, entries in (("available", types.items(data.get("available", []), "available")), ("capabilities", routes)):
        for item in entries:
            entry = types.obj(item, "available model", {"provider", "model", "efforts", "option"})
            key = (types.string(entry.get("provider"), "provider"), types.string(entry.get("model"), "model"))
            efforts = {types.choice(effort, build.EFFORTS, "effort") for effort in types.items(entry.get("efforts", []), "efforts")}
            option = types.string(entry["option"], "option", single_line=True) if "option" in entry else None
            # A supplement adds only routes T3 omits; it never revives a disabled provider or an unusable model.
            if source == "available" and (key[0] in disabled or key in listed):
                continue
            catalog[key] = efforts
            native.pop(key, None)
            if option:
                native[key] = option
    return catalog, native
