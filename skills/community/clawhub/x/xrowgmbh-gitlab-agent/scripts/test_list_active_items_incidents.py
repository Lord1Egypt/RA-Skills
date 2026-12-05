"""Regression tests for incident adoption during active-work discovery."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("list-active-items.py")
SPEC = importlib.util.spec_from_file_location("list_active_items", MODULE_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class IncidentDiscoveryTests(unittest.TestCase):
    def test_lists_unassigned_incidents_across_member_projects(self):
        incident = {"iid": 2, "issue_type": "incident", "assignees": []}

        def pages(endpoint):
            if endpoint == "projects?membership=true&simple=true":
                return [{"id": 7}, {"id": 8}]
            if endpoint.startswith("projects/7/"):
                return [incident]
            return []
        def project(endpoint):
            project_id = int(endpoint.split("/")[1])
            return {"id": project_id, "archived": False}
        with patch.object(module, "paginated", side_effect=pages) as paginated, patch.object(
            module, "api_json", side_effect=project
        ):
            self.assertEqual(module.unassigned_incidents({}), [incident])
        self.assertEqual(paginated.call_count, 3)

    def test_skips_inactive_projects_before_reading_incidents(self):
        projects = [
            {"id": 7, "archived": True},
            {"id": 8, "archived": False, "marked_for_deletion_at": "2026-10-01"},
            {"id": 9, "archived": False, "forked_from_project": {"id": 1}},
            {"id": 10, "archived": False},
        ]
        def pages(endpoint):
            if endpoint == "projects?membership=true&simple=true":
                return [{"id": project["id"]} for project in projects]
            self.assertEqual(endpoint, "projects/10/issues?state=opened&issue_type=incident&assignee_id=None")
            return []
        with patch.object(module, "paginated", side_effect=pages) as paginated, patch.object(
            module, "api_json", side_effect=lambda endpoint: projects[int(endpoint.split("/")[1]) - 7]
        ) as api:
            self.assertEqual(module.unassigned_incidents({}), [])
        self.assertEqual(paginated.call_count, 2)
        self.assertEqual(api.call_count, 4)

    def test_project_metadata_is_cached_and_incomplete_metadata_fails_closed(self):
        cache = {}
        with patch.object(module, "api_json", return_value={"id": 7, "archived": False}) as api:
            self.assertTrue(module.project_is_active(7, cache))
            self.assertTrue(module.project_is_active(7, cache))
        api.assert_called_once_with("projects/7")
        with patch.object(module, "api_json", return_value={"id": 8}):
            with self.assertRaises(ValueError):
                module.project_is_active(8, cache)

    def refresh_with_stale_project(self, message):
        healthy = {"iid": 2, "project_id": 8, "issue_type": "issue",
                   "assignees": [{"username": "agent"}]}
        stale = {**healthy, "project_id": 7}
        metadata_reads = []

        def api(endpoint):
            if endpoint == "user":
                return {"id": 12, "username": "agent"}
            metadata_reads.append(endpoint)
            if endpoint == "projects/7":
                raise subprocess.CalledProcessError(
                    1, ["glab", "api", endpoint], stderr=message,
                )
            self.assertEqual(endpoint, "projects/8")
            return {"id": 8, "archived": False}

        def pages(endpoint):
            if endpoint == "projects?membership=true&simple=true":
                return [{"id": 7}, {"id": 8}]
            if endpoint == "issues?state=opened&scope=assigned_to_me":
                return [stale, healthy]
            if endpoint == "merge_requests?state=opened&scope=assigned_to_me":
                return []
            self.assertEqual(endpoint, "projects/8/issues?state=opened&issue_type=incident&assignee_id=None")
            return []

        def verify(candidates, user_id, username, owner):
            self.assertEqual((user_id, username, owner), (12, "agent", "owner"))
            self.assertEqual(candidates, [(healthy, "issue")])
            return [{"project_id": 8, "iid": 2}]

        output = io.StringIO()
        with (patch.object(module, "PROBLEMS", []),
              patch.object(module, "configured_owner", return_value="owner"),
              patch.object(module, "api_json", side_effect=api),
              patch.object(module, "paginated", side_effect=pages),
              patch.object(module, "assign_unassigned_items", return_value=[]),
              patch.object(module, "permitted_items", side_effect=verify) as gate,
              patch.object(module, "order_items", side_effect=lambda rows: rows),
              redirect_stdout(output)):
            code = module.main()
            return code, json.loads(output.getvalue()), module.PROBLEMS, metadata_reads, gate.call_count

    def test_stale_member_projects_do_not_hide_verified_assignments(self):
        code, rows, problems, reads, gate_calls = self.refresh_with_stale_project(
            "glab: 404 Project Not Found (HTTP 404)\n"
        )
        self.assertEqual((code, rows, gate_calls), (0, [{"project_id": 8, "iid": 2}], 1))
        self.assertCountEqual(reads, ["projects/7", "projects/8"])
        self.assertEqual(
            [(problem["code"], problem["project_id"]) for problem in problems],
            [("project-not-found", 7)],
        )

    def test_other_project_errors_do_not_become_successful_refreshes(self):
        for message in (
            "glab: 500 Internal Server Error (HTTP 500)\n",
            "glab: Not Found (HTTP 404)\n",
            "glab: 404 Project Not Found (HTTP 404)\nglab: Unauthorized (HTTP 401)\n",
        ):
            with self.subTest(message=message):
                code, rows, problems, _, gate_calls = self.refresh_with_stale_project(message)
                self.assertEqual((code, rows, gate_calls), (69, [], 0))
                self.assertEqual([problem["code"] for problem in problems], ["discovery-failed"])

    def test_maintainer_hold_prevents_even_critical_incident_adoption(self):
        item = {"iid": 2, "web_url": "https://gitlab.com/team/project/-/issues/2"}
        current = {"issue_type": "incident", "state": "opened", "assignees": [],
                   "labels": ["workflow::paused"], "severity": "CRITICAL"}
        with patch.object(module, "owner_created_membership", return_value=True), patch.object(
            module, "api_json", return_value=current
        ), patch.object(module.subprocess, "run") as write:
            self.assertIsNone(module.adopt_incident(item, "agent", 12, "owner"))
            write.assert_not_called()

    def test_adopts_critical_incident_after_membership_gate(self):
        item = {"project_id": 7, "iid": 2, "web_url": "https://gitlab.com/team/project/-/issues/2"}
        current = {
            "issue_type": "incident", "state": "opened", "assignees": [],
            "labels": ["priority::low", "workflow::backlog", "keep"], "severity": "CRITICAL",
        }
        adopted = {**current, "assignees": [{"username": "agent"}]}
        with patch.object(module, "owner_created_membership", return_value=True) as member, patch.object(
            module, "api_json", side_effect=[current, current]
        ) as api, patch.object(
            module.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(adopted))
        ) as run:
            self.assertEqual(module.adopt_incident(item, "agent", 12, "owner"), adopted)
        member.assert_called_once_with("team/project", 12, "agent", "owner")
        self.assertEqual(api.call_count, 2)
        command = run.call_args.args[0]
        self.assertIn("assignee_ids=12", command)
        self.assertIn("add_labels=priority::blocker,type::support,workflow::in-progress", command)
        self.assertIn("remove_labels=priority::low,workflow::backlog", command)

    def test_unavailable_membership_does_not_relabel_or_adopt_incident(self):
        item = {"project_id": 7, "iid": 2, "web_url": "https://gitlab.com/team/project/-/issues/2"}
        with (patch.object(module, "owner_created_membership", return_value=None),
              patch.object(module, "api_json", return_value={"labels": ["workflow::backlog"]}),
              patch.object(module.subprocess, "run") as write):
            self.assertIsNone(module.adopt_incident(item, "agent", 12, "owner"))
            write.assert_not_called()

    def test_denied_gate_only_replaces_workflow_label(self):
        item = {"project_id": 7, "iid": 2, "web_url": "https://gitlab.com/team/project/-/issues/2"}
        with patch.object(module, "owner_created_membership", return_value=False), patch.object(
            module, "api_json", return_value={"labels": ["workflow::backlog", "keep"]}
        ) as api, patch.object(module.subprocess, "run") as run:
            self.assertIsNone(module.adopt_incident(item, "agent", 12, "owner"))
        api.assert_called_once_with("projects/team%2Fproject/issues/2")
        command = run.call_args.args[0]
        self.assertIn("add_labels=workflow::forbidden", command)
        self.assertIn("remove_labels=workflow::backlog", command)
        self.assertFalse(any(arg.startswith("assignee_ids=") for arg in command))

    def test_assigned_incident_is_not_overwritten(self):
        item = {"project_id": 7, "iid": 2, "web_url": "https://gitlab.com/team/project/-/issues/2"}
        current = {
            "issue_type": "incident", "state": "opened",
            "assignees": [{"username": "human"}], "labels": [],
        }
        with patch.object(module, "owner_created_membership", return_value=True), patch.object(
            module, "api_json", return_value=current
        ), patch.object(module.subprocess, "run") as run:
            self.assertIsNone(module.adopt_incident(item, "agent", 12, "owner"))
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
