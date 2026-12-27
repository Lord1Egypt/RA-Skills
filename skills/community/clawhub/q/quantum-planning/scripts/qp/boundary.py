from qp.store import PlanError

COMMANDS = {
    "classify": {"key", "signals", "unit"},
    "protocol": {"key", "discipline"},
    "init": {"key", "title", "signals", "spec", "tasks"},
    "resume": set(),
    "progress": {"key"},
    "spec": {"key", "section"},
    "next": {"key", "worker", "parallel", "task_id", "coordinator", "delegated", "capabilities", "available"},
    "orchestrate": {"key", "action", "coordinator", "mode", "successor", "previous", "stopped", "reason",
                    "task_id", "worker", "run_id", "launch_id", "timeout_seconds"},
    "check": {"key", "task_id", "item_id", "worker", "checked", "launch_id"},
    "complete": {"key", "task_id", "worker", "coordinator", "checked", "evidence", "preserved", "integration", "reason",
                 "launch_id"},
    "prepare-edd": {"key", "task_id", "worker", "baseline", "launch_id"},
    "finalize": {"key", "evidence", "coordinator"},
    "task-status": {"key", "task_id", "worker", "status", "evidence", "reason", "coordinator", "integration", "stopped",
                    "preserved", "launch_id"},
    "note": {"key", "task_id", "worker", "coordinator", "kind", "paths", "text", "launch_id"},
    "drift": {"key", "task_id", "worker", "hard", "reason", "spec", "task", "coordinator", "stopped", "launch_id"},
    "revise": {"key", "task_id", "spec", "tasks", "replace_tasks", "patch_tasks", "hard", "reason",
               "expected_revision", "acknowledge"},
    "approve": {"key", "phase", "task_id"},
    "wave-open": {"key", "hypothesis", "criterion"},
    "wave-probe": {"key", "probe", "probe_id", "evidence"},
    "wave-close": {"key", "decision", "evidence"},
    "converge": {"key", "evidence", "tasks"},
    "delegate": {"key", "task_id", "scope", "action", "role", "slots", "available", "capabilities", "supported",
                 "reason", "actual", "implementer", "parallel_candidates",
                 "candidate", "failure", "retry_after_seconds", "launch_id", "coordinator"},
    "gc": set(),
    "render": {"key"},
    "commands": set(),
}
# Every request about one plan may carry the revision it was based on; a plan that moved since refuses it before any
# change (stale_revision). Reads accept it too, so one rule covers every command.
for _command, _fields in COMMANDS.items():
    if "key" in _fields and _command not in {"init", "classify", "protocol"}:
        _fields.add("expected_revision")
del _command, _fields
# The JSON kinds each request field accepts, checked before anything else reads the request. A field not listed here
# is text; evidence is an object for a task or a plan and text for an exploration. No field accepts null: leave an
# optional field out instead. Values below the top level are checked by the operation that parses them.
OBJECT, ARRAY, BOOLEAN, INTEGER, TEXT = ("object",), ("array",), ("boolean",), ("integer",), ("string",)
FIELD_KINDS = {
    **dict.fromkeys(("signals", "unit", "spec", "task", "baseline", "capabilities", "actual", "implementer",
                     "candidate"), OBJECT),
    **dict.fromkeys(("tasks", "replace_tasks", "patch_tasks", "hard", "paths", "preserved", "available",
                     "parallel_candidates", "acknowledge"), ARRAY),
    **dict.fromkeys(("parallel", "delegated", "stopped", "supported"), BOOLEAN),
    **dict.fromkeys(("timeout_seconds", "expected_revision", "probe_id", "slots", "retry_after_seconds"), INTEGER),
    "checked": ("string", "array"), "integration": ("string", "array"),
}
EVIDENCE_OBJECT = {"complete", "task-status", "finalize"}
# Fields whose kind differs by command: check marks one item true or false; complete takes "all" or item IDs.
COMMAND_KINDS = {("check", "checked"): BOOLEAN}
JSON_KINDS = {"string": str, "boolean": bool, "integer": int, "number": float, "object": dict, "array": list}


def field_kinds(command, field):
    """The JSON kinds a field of command accepts, or None when the command has no such field."""
    if field == "storage" and "key" in COMMANDS[command] and command != "init":
        return TEXT
    if field not in COMMANDS[command]:
        return None
    if field == "evidence":
        return OBJECT if command in EVIDENCE_OBJECT else TEXT
    return COMMAND_KINDS.get((command, field)) or FIELD_KINDS.get(field, TEXT)


def json_kind(value):
    return next((name for name, kind in JSON_KINDS.items() if type(value) is kind), "null")


def check_kinds(command, data):
    """Refuse a top-level field of the wrong JSON kind with its name, before any operation reads it."""
    for field in sorted(data):
        kinds = field_kinds(command, field)
        found = json_kind(data[field])
        if kinds is not None and found not in kinds:
            # A null is usually a template placeholder sent unfilled, so the refusal says to fill it.
            absent = (" A null in a template is a placeholder: fill it with an observed value, as the fill table in "
                      "references/execute.md says, or leave out an optional field you have no value for."
                      if found == "null" else "")
            raise PlanError("invalid_request", f"{field} must be {' or '.join(kinds)}, not {found}.{absent}",
                            field=field, expected=list(kinds), found=found)
