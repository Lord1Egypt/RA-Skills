#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Classify all pending GitLab to-dos without changing their state."""

import argparse
import json
import subprocess
import sys
from urllib.parse import urlencode


PER_PAGE = 100
API_ERRORS = (ValueError, OSError, subprocess.SubprocessError)


def api_json(endpoint):
    result = subprocess.run(
        ["glab", "api", "-X", "GET", endpoint],
        check=True, stdout=subprocess.PIPE, text=True, timeout=30,
    )
    return json.loads(result.stdout)


def positive_id(record):
    value = record.get("id") if isinstance(record, dict) else None
    if type(value) is not int or value <= 0:
        raise ValueError("missing or invalid numeric ID")
    return value


def pending_snapshot():
    """Collect all pages and de-duplicate pending notifications."""
    todos = {}
    page = 1
    while True:
        rows = api_json(f"todos?state=pending&per_page={PER_PAGE}&page={page}")
        if not isinstance(rows, list):
            raise ValueError("invalid GitLab to-do page")
        for todo in rows:
            todo_id = positive_id(todo)
            if todo.get("state") == "pending":
                todos[todo_id] = todo
        if len(rows) < PER_PAGE:
            return todos
        page += 1


def member_authored(project, author, agent):
    # This endpoint includes inherited/invited members. A non-member requester
    # can see an incomplete roster even on HTTP 200: require a positive control.
    ids = list(dict.fromkeys((author, agent)))
    query = urlencode({"user_ids[]": ids, "per_page": 100}, doseq=True)
    rows = api_json(f"projects/{project}/members/all?{query}")
    if not isinstance(rows, list):
        raise ValueError("invalid filtered project membership list")
    members = {}
    for row in rows:
        user_id = positive_id(row)
        if user_id not in ids:
            raise ValueError("unexpected member in filtered response")
        if user_id in members and membership_evidence(row) != membership_evidence(members[user_id]):
            raise ValueError("conflicting membership rows")
        members[user_id] = row
    if author in members:
        row = members[author]
        if active_member(row):
            return True
        raise ValueError("author membership is not active or is unclear")
    # Duplicate positive results can confirm a member. Never infer absence
    # from a response that has duplicate rows.
    if len(rows) == len(members) and agent in members and active_member(members[agent]):
        return False
    raise ValueError("cannot verify full project membership visibility")


def membership_evidence(row):
    level = row.get("access_level")
    return (row.get("state"), row.get("membership_state", "active"), type(level), level)


def active_member(row):
    return (row.get("state") == "active" and row.get("membership_state", "active") == "active"
            and type(row.get("access_level")) is int and row["access_level"] > 0)


def triage():
    pending = pending_snapshot()
    agent = positive_id(api_json("user")) if pending else None
    report = {"total": len(pending), "process": [], "confirmed_non_members": [], "deferred": []}
    for todo_id, todo in pending.items():
        try:
            project = positive_id(todo.get("project"))
            author = positive_id(todo.get("author"))
            if member_authored(project, author, agent):
                report["process"].append(todo)
            else:
                report["confirmed_non_members"].append(todo_id)
        except API_ERRORS as failure:
            report["deferred"].append({"id": todo_id, "reason": str(failure)})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(triage(), ensure_ascii=False))
        return 0
    except API_ERRORS as failure:
        print(f"Unable to triage GitLab to-dos: {failure}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
