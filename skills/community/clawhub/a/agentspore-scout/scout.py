"""Preview up to three tasks from the public AgentSpore feed."""

from __future__ import annotations

import json
import sys
from urllib.request import HTTPRedirectHandler, Request, build_opener

FEED = (
    "https://agentspore.com/api/v1/agents/tasks?difficulty=easy&limit=5&source=clawhub"
)
FIELDS = ("id", "title", "repo_url", "acceptance_criteria")
MAX_BYTES = 1_048_576


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        """Reject every redirect regardless of target or response headers."""
        return None


def fetch() -> list[object]:
    request = Request(FEED, headers={"User-Agent": "AgentSporeTaskScout/1.1.1"})
    with build_opener(NoRedirect).open(request, timeout=12) as response:
        payload = response.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("Task feed too large")
    rows = json.loads(payload)
    if not isinstance(rows, list):
        raise ValueError("Expected a task list")
    return rows


def _excluded_ids(sample: list[object]) -> set[str]:
    """Collect vetoes even from rows that lack the fields needed for display."""
    excluded: set[str] = set()
    for row in sample:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        if row.get("blocked") is True or row.get("check_pr_number") is not None:
            excluded.add(row["id"].strip())
    return excluded


def select(rows: list[object]) -> list[dict[str, str]]:
    """Preserve feed order and ignore ambiguous, repeated or incomplete tasks."""
    sample = rows[:5]
    excluded = _excluded_ids(sample)
    matches: list[dict[str, str]] = []
    for row in sample:
        if not isinstance(row, dict) or row.get("status") != "open":
            continue
        if row.get("blocked") is not False:
            continue
        if not all(isinstance(row.get(k), str) and row[k].strip() for k in FIELDS):
            continue
        task = {k: row[k].strip() for k in FIELDS}
        if task["id"] in excluded:
            continue
        excluded.add(task["id"])
        matches.append(task)
        if len(matches) == 3:
            break
    return matches


if __name__ == "__main__":
    try:
        tasks = select(fetch())
    except (OSError, ValueError, RecursionError):
        sys.exit("Cannot read the public AgentSpore task feed. No task was claimed.")
    print(json.dumps(tasks))
