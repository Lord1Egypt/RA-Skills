#!/usr/bin/env python3
"""Exercise inbox triage without live credentials or GitLab writes."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit


spec = importlib.util.spec_from_file_location("triage_todos", Path(__file__).with_name("triage-pending-todos.py"))
triage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(triage)

AGENT, MEMBER, OUTSIDER = 81, 19, 42


def todo(item_id, author=MEMBER, project=7, action="review_submitted"):
    return {"id": item_id, "project": {"id": project}, "author": {"id": author},
            "target": {"author": {"id": AGENT}}, "action_name": action, "state": "pending"}


def member(user):
    return {"id": user, "state": "active", "access_level": 10}


class Inbox:
    """GitLab fake exposing only read operations."""
    def __init__(self, rows):
        self.rows = rows
        self.members = {7: [member(AGENT), member(MEMBER)]}
        self.fail_page = None

    def request(self, endpoint):
        path, query = urlsplit(endpoint).path, parse_qs(urlsplit(endpoint).query)
        if path == "user":
            return {"id": AGENT}
        if path == "todos":
            assert query["state"] == ["pending"] and "author_id" not in query and "action" not in query
            page, size = int(query["page"][0]), int(query["per_page"][0])
            if self.fail_page == page:
                raise OSError("connection interrupted")
            return self.rows[(page - 1) * size : page * size]
        if path.startswith("projects/") and path.endswith("/members/all"):
            rows = self.members[int(path.split("/")[1])]
            if isinstance(rows, BaseException):
                raise rows
            if rows is None:
                return None
            ids = {int(value) for value in query["user_ids[]"]}
            return [row for row in rows if row["id"] in ids]
        raise AssertionError(f"Unexpected API operation: {endpoint}")


class TriageTests(unittest.TestCase):
    def test_includes_all_member_actions(self):
        actions = ["mentioned", "directly_addressed", "unmergeable", "assigned", "new_gitlab_action"]
        rows = [todo(i, action=action) for i, action in enumerate(actions, 1)]
        inbox = Inbox([*rows, todo(8, OUTSIDER)])
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual(report["total"], 6)
        self.assertEqual(report["process"], rows)
        self.assertEqual(report["confirmed_non_members"], [8])

    def test_cli_rejects_removed_apply_flag_before_any_api_call(self):
        with patch.object(triage, "api_json") as api, patch.object(
            sys, "argv", ["triage-pending-todos.py", "--apply"]
        ), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as failure:
            triage.main()
        self.assertEqual(failure.exception.code, 2)
        api.assert_not_called()

    def test_cli_reads_all_pages_and_classifies_non_members(self):
        rows = [todo(i, OUTSIDER if i == 1 else MEMBER) for i in range(1, 102)]
        inbox = Inbox(rows)
        with patch.object(triage.subprocess, "run") as run, patch.object(
            sys, "argv", ["triage-pending-todos.py"]
        ), redirect_stdout(io.StringIO()) as output:
            def read(cmd, **kwargs):
                self.assertEqual(cmd[:-1], ["glab", "api", "-X", "GET"])
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(inbox.request(cmd[-1])))
            run.side_effect = read
            self.assertEqual(triage.main(), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["total"], 101)
        self.assertEqual(report["process"], rows[1:])
        self.assertEqual(report["confirmed_non_members"], [1])
        self.assertEqual(inbox.rows, rows)

    def test_failed_snapshot_never_writes(self):
        inbox = Inbox([todo(i, OUTSIDER) for i in range(1, 101)])
        inbox.fail_page = 2
        with patch.object(triage, "api_json", side_effect=inbox.request), self.assertRaises(OSError):
            triage.triage()

    def test_same_author_is_checked_for_each_project(self):
        inbox = Inbox([todo(1), todo(2, project=8)])
        inbox.members[8] = [member(AGENT)]
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual(report["process"], [todo(1)])
        self.assertEqual(report["confirmed_non_members"], [2])

    def test_duplicate_active_author_rows_confirm_membership_without_agent_row(self):
        inbox = Inbox([todo(1)])
        inbox.members[7] = [member(MEMBER), member(MEMBER)]
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual(report["process"], [todo(1)])

    def test_duplicate_control_does_not_confirm_author_absence(self):
        inbox = Inbox([todo(1, OUTSIDER)])
        inbox.members[7] = [member(AGENT), member(AGENT)]
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual([row["id"] for row in report["deferred"]], [1])

    def test_conflicting_author_rows_leave_todo_pending(self):
        inbox = Inbox([todo(1)])
        inbox.members[7] = [member(AGENT), member(MEMBER), dict(member(MEMBER), state="blocked")]
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual([row["id"] for row in report["deferred"]], [1])
        self.assertEqual(report["process"], [])

    def test_missing_context_or_inconclusive_membership_defers_only_that_item(self):
        rows = [dict(todo(1), project=None), dict(todo(2), author=None),
                todo(3, project=8), todo(4, project=9), todo(5, project=10),
                todo(6, project=11), todo(7)]
        inbox = Inbox(rows)
        inbox.members.update({8: [], 9: subprocess.CalledProcessError(1, "glab"),
                              10: None, 11: [member(AGENT), {"id": MEMBER}]})
        with patch.object(triage, "api_json", side_effect=inbox.request):
            report = triage.triage()
        self.assertEqual(report["process"], [todo(7)])
        self.assertEqual({row["id"] for row in report["deferred"]}, set(range(1, 7)))
        self.assertTrue(all(row["reason"] for row in report["deferred"]))

if __name__ == "__main__":
    unittest.main()
