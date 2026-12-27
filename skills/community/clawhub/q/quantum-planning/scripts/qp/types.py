from qp.store import FINDING_KINDS, KEY, PlanError, now, require

DISCIPLINES = {"TDD", "EDD", "verify-only"}
# EARS names the system as any subject, so "div(a, b) shall ..." is as valid as "the system shall ...".
# A sentence that opens with an EARS keyword must close that clause with a comma before its subject; the clause and
# the subject each need a letter. Each response after a shall needs two words of two or more letters. TODO, TBD and
# FIXME in any case are placeholders that count as no word unless quoted in a matching pair, as in 'shall flag "TODO"
# comments', where the marker is the subject matter. A pattern slot such as <response> or a blank such as ___ fails.
# The pattern spells letter case out instead of using flags, so schema/plan.schema.json $defs.ears carries the same
# string, anchored.


def any_case(word):
    return "".join(f"[{char.upper()}{char.lower()}]" for char in word)


JSON_KINDS = {"string": str, "boolean": bool, "integer": int, "number": float, "object": dict, "array": list}
NULL_HINT = ("A null in a template is a placeholder: fill it with an observed value, as the fill table in "
             "references/execute.md says, or leave out an optional field you have no value for.")


def json_kind(value):
    return next((name for name, kind in JSON_KINDS.items() if type(value) is kind), "null")


def kind_error(value, name, expected):
    """Refuse a value of the wrong JSON kind at any depth, naming its dotted path, the kinds expected and the kind
    found, as the top-level check in plan.py does."""
    found = json_kind(value)
    kinds = " or ".join(expected)
    hint = NULL_HINT if found == "null" else f"Send {name} as {kinds}."
    raise PlanError("invalid_request", f"{name} must be {kinds}, not {found}.", field=name, expected=list(expected),
                    found=found, hint=hint)


def obj(value, name, allowed=None):
    if not isinstance(value, dict):
        kind_error(value, name, ["object"])
    if allowed is not None:
        require(value.keys() <= allowed, f"Unknown field(s) in {name}.", field=name,
                fields=sorted(value.keys() - allowed), allowed=sorted(allowed))
    return value


def items(value, name):
    if not isinstance(value, list):
        kind_error(value, name, ["array"])
    return value


def string(value, name, *, pattern=None, single_line=False):
    if not isinstance(value, str):
        kind_error(value, name, ["string"])
    require(bool(value.strip()), f"{name} must be nonempty text.", field=name)
    value = value.strip()
    if single_line or pattern:
        require(value.splitlines() == [value], f"{name} must be on one line.", field=name)
    if pattern:
        require(pattern.fullmatch(value), f"{name} has an invalid format.", field=name, value=value)
    return value


def choice(value, options, name):
    if not isinstance(value, str):
        kind_error(value, name, ["string"])
    require(value in options, f"{name} is unsupported.", field=name, allowed=sorted(options))
    return value


def discipline(value, name="discipline"):
    """Accept a discipline in any letter case and return its canonical spelling."""
    canonical = {option.lower(): option for option in DISCIPLINES}
    if not isinstance(value, str):
        kind_error(value, name, ["string"])
    require(value.lower() in canonical, f"{name} is unsupported.", field=name, allowed=sorted(DISCIPLINES))
    return canonical[value.lower()]


def flag(data, key, default=False, name=None):
    value = data.get(key, default)
    if type(value) is not bool:
        kind_error(value, name or key, ["boolean"])
    return value


def enum_list(value, options, name):
    return sorted({choice(item, options, name) for item in items(value, name)})
