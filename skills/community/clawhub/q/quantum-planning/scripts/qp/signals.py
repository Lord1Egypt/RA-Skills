from qp import types

HARD = {"public-contract", "migration", "security-or-payments", "irreversible", "requested-spec"}
SOFT = {"three-modules", "multiple-phases", "external-failures", "external-acceptance", "unclear-outcome"}


def signals(data):
    value = types.obj(data, "signals", {"trivial", "hard", "soft"})
    return {"trivial": types.flag(value, "trivial", name="signals.trivial"),
            "hard": types.enum_list(value.get("hard", []), HARD, "signals.hard"),
            "soft": types.enum_list(value.get("soft", []), SOFT, "signals.soft")}


def strategy(data):
    if data["hard"] or len(data["soft"]) >= 3:
        return "SDD"
    return "micro-plan" if data["trivial"] and not data["soft"] else "ODD"
