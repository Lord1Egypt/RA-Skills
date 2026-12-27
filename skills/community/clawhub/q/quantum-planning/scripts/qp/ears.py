import functools
import re

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import types

EARS_KEYWORD = "(?:" + "|".join(map(types.any_case, ("when", "while", "where", "if"))) + ")"
EARS_MARKER = "(?:" + "|".join(map(types.any_case, ("todo", "tbd", "fixme"))) + ")"
EARS_LETTER = r"[^\W\d_]"
EARS_SHALL = rf"\s+{types.any_case('shall')}\s+"
# One character that does not open a shall separator, so a response segment stops at the next shall.
EARS_INSIDE = rf"(?:(?!\s{types.any_case('shall')}\s).)"
EARS_WORD = rf"(?:\b(?!{EARS_MARKER}\b){EARS_LETTER}{{2,}}|\"{EARS_MARKER}\"|'{EARS_MARKER}'|`{EARS_MARKER}`)"
EARS_RESPONSE = rf"(?={EARS_INSIDE}*?{EARS_WORD}{EARS_INSIDE}*?{EARS_WORD}){EARS_INSIDE}+"
EARS_PATTERN = (
    r"(?!.*<(?:subject|response|trigger|state|feature|condition|unwanted condition)>)"
    r"(?!.*(?<![^\W_])_{2,}(?![^\W_]))"
    rf"(?:{EARS_KEYWORD}\s+(?=[^,]*{EARS_LETTER}).*,\s+(?:{types.any_case('then')}\s+)?)?"
    rf"(?!{EARS_KEYWORD}\s)(?={EARS_INSIDE}*?\b(?!{EARS_MARKER}\b){EARS_LETTER})\S{EARS_INSIDE}*?"
    rf"{EARS_SHALL}{EARS_RESPONSE}(?:{EARS_SHALL}{EARS_RESPONSE})*"
)


@functools.cache
def ears_regex():
    """The compiled EARS pattern. Compiling it takes about 20 ms, so only a command that judges a requirement pays."""
    return re.compile(EARS_PATTERN)


EARS_HINT = ("Use one pattern: a subject with a letter, then shall and a concrete response of at least two words. "
             "A placeholder such as TODO, TBD, FIXME, ___ or <response> counts as no word; quote a marker the "
             'requirement is about, such as "TODO".')
EARS_PATTERNS = [
    {"pattern": "<subject> shall <response>.", "example": "The parser shall reject empty input."},
    {"pattern": "When <trigger>, <subject> shall <response>.", "example": "When b is 0, div(a, b) shall raise ZeroDivisionError."},
    {"pattern": "While <state>, <subject> shall <response>.", "example": "While offline, the client shall queue writes."},
    {"pattern": "Where <feature>, <subject> shall <response>.",
     "example": "Where audit logging is enabled, the service shall record each change."},
    {"pattern": "If <unwanted condition>, then <subject> shall <response>.",
     "example": "If the file is missing, then the loader shall return an empty plan."},
]
SPEC_TEXT = {"current_behavior", "outcome", "design", "verification", "rollback"}
SPEC_LIST = {"scope", "non_goals", "components", "assumptions", "risks", "requirements", "acceptance"}


def ears(value, name="requirements[]"):
    text = types.string(value, name, single_line=True)
    require(ears_regex().fullmatch(text), "EARS requirement does not match an accepted pattern.", field=name, value=text,
            patterns=EARS_PATTERNS, hint=EARS_HINT)
    return text


def requirements(value, name="requirements"):
    result = [ears(item, f"{name}[{index}]") for index, item in enumerate(types.items(value, name))]
    require(result, "Provide at least one EARS requirement.", field=name)
    return result


def distinct(values):
    """The values in order without repeats: a requirement or scenario listed twice says nothing new."""
    return list(dict.fromkeys(values))


def spec_fields(value, name="spec"):
    value = types.obj(value, name, SPEC_TEXT | SPEC_LIST)
    result = {}
    for field, content in value.items():
        where = f"{name}.{field}"
        if field == "requirements":
            result[field] = distinct(requirements(content, where))
        elif field in SPEC_TEXT:
            result[field] = types.string(content, where)
        else:
            result[field] = [types.string(item, f"{where}[{index}]") for index, item in enumerate(types.items(content, where))]
    if "acceptance" in result:
        result["acceptance"] = distinct(result["acceptance"])
        for scenario in result["acceptance"]:
            require(re.fullmatch(r"Given\s+.+?\s+When\s+.+?\s+Then\s+.+", scenario, re.S | re.I),
                    "Acceptance scenarios must use Given, When, Then.", field=f"{name}.acceptance", value=scenario)
    return result
