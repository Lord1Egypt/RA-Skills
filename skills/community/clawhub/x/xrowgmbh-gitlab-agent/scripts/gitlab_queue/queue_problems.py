"""Read-only discovery diagnostics. Output one JSON document on every outcome."""

import json
import subprocess

from . import queue_report as queue


active = queue.active


def report():
    from datetime import datetime, timezone

    active.PROBLEMS.clear()
    owner = active.configured_owner()
    user = active.api_json("user")
    if type(user.get("id")) is not int or not isinstance(user.get("username"), str):
        raise ValueError("Incomplete GitLab identity")
    result = {"generated_at": datetime.now(timezone.utc).isoformat()}
    for code, probe in (
        ("queue-scan-failed", queue.report),
        ("collaborator-scan-failed", lambda: active.assign_unassigned_items(
            user["id"], user["username"], owner, {}, dry_run=True)),
    ):
        try:
            probe()
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
            active.record_problem(code)
            result["error_code"] = queue.failure_code(error)
    return {**result, "problems": list(active.PROBLEMS)}


def write_report():
    try:
        value = report()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        # No exception/response/configuration text enters the output.
        active.record_problem("discovery-failed")
        value = {"problems": list(active.PROBLEMS), "error_code": queue.failure_code(error)}
    print(json.dumps(value))
    return 0
