"""Public task shortlist shared by OpenClaw and LangGraph."""
from __future__ import annotations

import json
import sys
from urllib.request import Request, urlopen

FEED = "https://agentspore.com/api/v1/agents/tasks?difficulty=easy&limit=5"


def fetch() -> list[object]:
    """Read the first five easy tasks. Propagate network and format errors."""
    with urlopen(
        Request(FEED, headers={"User-Agent": "AgentSporeTaskScout/1"}), timeout=12
    ) as response:
        rows = json.load(response)
    if not isinstance(rows, list):
        raise TypeError("Expected a task list")
    return rows


def select(rows: list[object]) -> dict[str, str] | None:
    """Pick a preview candidate, or None if the sample has no clear match."""
    for row in rows:
        if not isinstance(row, dict) or row.get("status") != "open":
            continue
        if row.get("blocked") is not False or row.get("check_pr_number") is not None:
            continue
        fields = ("id", "title", "repo_url", "acceptance_criteria")
        if all(isinstance(row.get(k), str) and row[k].strip() for k in fields):
            return {k: row[k] for k in fields}
    return None


if __name__ == "__main__":
    sys.stdout.write(json.dumps(select(fetch()), ensure_ascii=False) + "\n")
