"""Exercise the stateful work queue without a GitLab account or network."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import json
import os
import subprocess
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

from gitlab_queue import next_item_eligibility as eligibility

spec = importlib.util.spec_from_file_location("next_item", Path(__file__).with_name("next-item.py"))
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)


def row(iid, kind="issue"):
    collection = "merge_requests" if kind == "merge_request" else "issues"
    return {"project_id": 41, "iid": iid, "kind": kind, "assignees": ["robot"],
            "labels": [], "web_url": f"https://gitlab.com/group/project/-/{collection}/{iid}"}


class SelectorExitTests(unittest.TestCase):
    def test_deadline_interrupts_enrichment_without_consuming_item(self):
        item = row(9)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "gitlab-agent" / "queue.json"

            def select(*, prepare):
                return original(Path(temp), lambda: [item], lambda: lambda _: True, prepare)

            original = queue.next_item
            stdout, stderr = StringIO(), StringIO()
            with (patch.object(queue, "SELECTOR_TIMEOUT_SECONDS", 0.1),
                  patch.object(queue, "next_item", side_effect=select),
                  patch.object(queue, "enrich", side_effect=lambda *_: time.sleep(2)),
                  redirect_stdout(stdout), redirect_stderr(stderr)):
                self.assertEqual(queue.main(), 10)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("queue exhaustion unverified", stderr.getvalue())
            self.assertEqual(json.loads(path.read_text()), [item])

    def test_distinct_failure_codes_never_return_null(self):
        cases = [
            (subprocess.TimeoutExpired("glab", 25), 11),
            (subprocess.CalledProcessError(1, "glab"), 12),
            (PermissionError("blocked"), 13),
            (ValueError("invalid state"), 14),
            (KeyError("missing field"), 14),
            (TypeError("unexpected field type"), 14),
            (RuntimeError("discovery failed"), 15),
        ]
        for error, code in cases:
            with self.subTest(code=code):
                stdout, stderr = StringIO(), StringIO()
                with (patch.object(queue, "next_item", side_effect=error),
                      redirect_stdout(stdout), redirect_stderr(stderr)):
                    self.assertEqual(queue.main(), code)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("next-item:", stderr.getvalue())


class QueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.file = self.home / "gitlab-agent" / "queue.json"

    def test_persists_order_across_calls_discards_skips_and_only_then_refills(self):
        first, skip, last, new = map(row, range(1, 5))
        discover = Mock(side_effect=[[first, skip, last], [new]])
        check = Mock(side_effect=lambda item: item != skip)
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.home)):
            def take():
                return queue.next_item(discover=discover, make_check=lambda: check)

            self.assertEqual(take(), first)
            self.assertEqual(json.loads(self.file.read_text()), [skip, last])
            self.assertEqual(take(), last)
            discover.assert_called_once()
            self.assertEqual(json.loads(self.file.read_text()), [])
            self.assertIsNone(take())
            discover.assert_called_once()
            self.assertEqual(take(), new)
            self.assertEqual(discover.call_count, 2)
        self.assertEqual([call.args[0] for call in check.call_args_list], [first, skip, last, new])

    def test_empty_and_all_skipped_passes_do_not_loop_over_discovery(self):
        for rows in ([], [row(1), row(2)]):
            with self.subTest(rows=rows):
                discover = Mock(side_effect=[rows])
                result = queue.next_item(self.home, discover, lambda: lambda _: False)
                self.assertIsNone(result)
                discover.assert_called_once()
                self.assertFalse(self.file.exists())

    def test_drained_handoff_emits_null_without_rediscovery_or_second_timelog(self):
        import io
        from contextlib import redirect_stdout

        item = row(9)
        discover = Mock(return_value=[item])
        select = queue.next_item

        def take(*, prepare):
            return select(self.home, discover, lambda: lambda _: True, prepare)

        def invoke():
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(queue.main(), 0)
            return json.loads(output.getvalue())

        with (patch.object(queue, "next_item", side_effect=take),
              patch.object(queue, "enrich", side_effect=lambda chosen, _: chosen),
              patch.object(queue.subprocess, "run") as booking):
            self.assertEqual(invoke(), item)
            self.assertIsNone(invoke())
            discover.assert_called_once()
            booking.assert_called_once()
            self.assertEqual(invoke(), item)
            self.assertEqual(discover.call_count, 2)
            self.assertEqual(booking.call_count, 2)

    def test_live_api_error_is_not_a_skip_or_loss_of_remaining_queue(self):
        first, second = row(9), row(10)
        discover = Mock(side_effect=[[first, second]])
        with self.assertRaises(RuntimeError):
            queue.next_item(self.home, discover, lambda: Mock(side_effect=RuntimeError("unavailable")))
        self.assertEqual(queue.next_item(self.home, discover, lambda: lambda _: True), first)
        self.assertEqual(json.loads(self.file.read_text()), [second])
        discover.assert_called_once()

    def test_unavailable_candidate_does_not_block_independent_work(self):
        first, skip, eligible, later = map(row, range(1, 5))
        discover = Mock(return_value=[first, skip, eligible, later])
        check = Mock(side_effect=[RuntimeError("unavailable"), False, True])
        self.assertEqual(queue.next_item(self.home, discover, lambda: check), eligible)
        self.assertEqual(json.loads(self.file.read_text()), [first, later])
        self.assertEqual(queue.next_item(self.home, discover, lambda: lambda _: True), first)
        discover.assert_called_once()

    def test_unavailable_tail_does_not_redispatch_a_consumed_item(self):
        consumed, unavailable, new = map(row, range(1, 4))
        discover = Mock(side_effect=[[consumed, unavailable], [consumed, unavailable, new]])
        check = Mock(side_effect=[True, RuntimeError("unavailable"), True])
        self.assertEqual(queue.next_item(self.home, discover, lambda: check), consumed)
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            queue.next_item(self.home, discover, lambda: check)
        self.assertEqual(json.loads(self.file.read_text()), [unavailable])
        discover.assert_called_once()
        self.assertEqual(queue.next_item(self.home, discover, lambda: check), unavailable)
        self.assertEqual(json.loads(self.file.read_text()), [])
        discover.assert_called_once()
        self.assertIsNone(queue.next_item(self.home, discover, lambda: lambda _: True))
        discover.assert_called_once()
        self.assertEqual(queue.next_item(self.home, discover, lambda: lambda _: True), consumed)
        self.assertEqual(discover.call_count, 2)

    def test_failed_discovery_cannot_be_mistaken_for_an_empty_queue(self):
        with patch.object(queue.active_items.shutil, "which", return_value=None), self.assertRaisesRegex(RuntimeError, "glab"):
            queue.next_item(self.home)
        self.assertFalse(self.file.exists())

    def test_two_consumers_get_different_items_from_one_discovery(self):
        rows = [row(1), row(2)]
        discover = Mock(side_effect=[rows])
        def take(_):
            return queue.next_item(self.home, discover, lambda: lambda _: True)
        with ThreadPoolExecutor(2) as pool:
            result = list(pool.map(take, [0, 1]))
        self.assertCountEqual(result, rows)
        self.assertIsNone(take(None))
        discover.assert_called_once()


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.live = {"project_id": 41, "iid": 7, "state": "opened", "assignees": [{"id": 13}],
                     "labels": [], "sha": "a" * 40, "head_pipeline": None}
        self.pipeline = {"id": 311, "project_id": 62, "status": "running", "sha": self.live["sha"]}
        self.jobs = []
        self.bridges = []
        self.running_bridges = []
        self.child_jobs = []
        self.merge_commit = {}

    def eligible(self, kind, **overrides):
        payload = row(7, kind)
        live = {**self.live, "web_url": payload["web_url"], **overrides}
        def read(endpoint):
            if endpoint == "projects/41/" + ("merge_requests" if kind == "merge_request" else "issues") + "/7":
                return live
            if endpoint == "projects/41/repository/commits/" + "b" * 40:
                return self.merge_commit
            pipeline_project = (live["head_pipeline"] or {}).get("project_id")
            pipeline_path = f"projects/{pipeline_project}/pipelines/311/"
            if endpoint.partition("?")[0] == pipeline_path + "jobs":
                self.assertIn("failed", endpoint)
                return self.jobs
            if endpoint.partition("?")[0] == pipeline_path + "bridges":
                return self.running_bridges if "running" in endpoint else self.bridges
            if endpoint.startswith(f"projects/{pipeline_project}/pipelines/312/jobs?"):
                self.assertIn("failed", endpoint)
                return self.child_jobs
            if endpoint.startswith(f"projects/{pipeline_project}/pipelines/312/bridges?"):
                return []
            self.fail(f"unexpected GitLab endpoint: {endpoint}")
        return eligibility.check_eligible(payload, 13, read)

    def test_uses_live_assignment_and_open_state_for_all_item_kinds(self):
        for kind in ("issue", "incident", "merge_request"):
            with self.subTest(kind=kind):
                self.assertTrue(self.eligible(kind))
                self.assertFalse(self.eligible(kind, assignees=[{"id": 14}]))
                self.assertFalse(self.eligible(kind, state="closed"))
                for hold in ("workflow::paused", "workflow::forbidden"):
                    self.assertFalse(self.eligible(kind, labels=[hold]))

    def test_running_head_with_no_failed_jobs_skipped_but_failed_job_makes_it_actionable(self):
        self.assertFalse(self.eligible("merge_request", head_pipeline=self.pipeline))
        self.jobs = [{"id": 875, "status": "failed"}]
        self.assertTrue(self.eligible("merge_request", head_pipeline=self.pipeline))

    def test_failure_in_trigger_job_also_makes_running_head_actionable(self):
        self.bridges = [{"id": 876, "status": "failed"}]
        self.assertTrue(self.eligible("merge_request", head_pipeline=self.pipeline))

    def test_running_child_failure_is_actionable_before_trigger_finishes(self):
        self.running_bridges = [{"status": "running", "downstream_pipeline":
                                 {**self.pipeline, "id": 312, "source": "parent_pipeline"}}]
        self.assertFalse(self.eligible("merge_request", head_pipeline=self.pipeline))
        self.child_jobs = [{"id": 877, "status": "failed"}]
        self.assertTrue(self.eligible("merge_request", head_pipeline=self.pipeline))

    def test_wide_ci_catalog_passes_and_a_late_child_failure_is_visible(self):
        # The catalog runs more than 16 concurrent component children.
        children = range(500, 546)
        late_child = children[-1]
        failed = None

        def read(endpoint):
            path, _, query = endpoint.partition("?")
            pipeline = int(path.split("/")[-2])
            if pipeline == 311 and "running" in query:
                return [{"status": "running", "downstream_pipeline":
                         {"id": child, "project_id": 62,
                          "status": "running", "source": "parent_pipeline"}}
                        for child in children]
            if path.endswith("/jobs") and pipeline == failed:
                return [{"id": 877, "status": "failed"}]
            return []

        self.assertFalse(eligibility.has_failures(self.pipeline, read))
        failed = late_child
        self.assertTrue(eligibility.has_failures(self.pipeline, read))
        failed = None
        with patch.object(eligibility, "MAX_PIPELINES", 8):
            with self.assertRaisesRegex(ValueError, "Too many active GitLab child pipelines"):
                eligibility.has_failures(self.pipeline, read)

    def test_unreadable_child_does_not_hide_a_checked_sibling_failure(self):
        def read(endpoint):
            path, _, query = endpoint.partition("?")
            pipeline = int(path.split("/")[-2])
            if pipeline == 311 and "running" in query:
                return [{"status": "running", "downstream_pipeline":
                         {"id": child, "project_id": 62,
                          "status": "running", "source": "parent_pipeline"}}
                        for child in (313, 312)]
            if pipeline == 312:
                raise RuntimeError("child unavailable")
            if path.endswith("/jobs") and pipeline == 313:
                return [{"id": 878, "status": "failed"}]
            return []

        self.assertTrue(eligibility.has_failures(self.pipeline, read))

    def test_merged_result_must_include_current_source_head_before_skipping(self):
        merge = {**self.pipeline, "sha": "b" * 40, "project_id": 41,
                 "source": "merge_request_event", "ref": "refs/merge-requests/7/merge"}
        self.merge_commit = {"id": merge["sha"], "parent_ids": ["c" * 40, self.live["sha"]]}
        self.assertFalse(self.eligible("merge_request", head_pipeline=merge))
        self.merge_commit["parent_ids"][1] = "d" * 40
        self.assertTrue(self.eligible("merge_request", head_pipeline=merge))

    def test_only_confirmed_missing_project_or_item_is_discarded(self):
        for where in ("project", "item"):
            for status in (404, 410, 429, 503):
                with self.subTest(where=where, status=status):
                    active = Mock()
                    active.configured_owner.return_value = "robot"
                    error = subprocess.CalledProcessError(1, ["glab", "api"], stderr=f"glab: error (HTTP {status})\n")
                    active.api_json.side_effect = [{"id": 13, "username": "robot"}, error]
                    if where == "project":
                        active.project_is_active.side_effect = error
                    else:
                        active.project_is_active.return_value = True
                    check = eligibility.build_check(active)
                    if status in (404, 410):
                        self.assertFalse(check(row(7)))
                    else:
                        with self.assertRaises(subprocess.CalledProcessError):
                            check(row(7))

    def test_missing_jobs_endpoint_is_not_a_deleted_work_item(self):
        item = row(7, "merge_request")
        live = {**self.live, "web_url": item["web_url"], "head_pipeline": self.pipeline}
        missing = subprocess.CalledProcessError(1, ["glab", "api"], stderr="glab: Not Found (HTTP 404)\n")
        with self.assertRaises(subprocess.CalledProcessError):
            eligibility.check_eligible(item, 13, Mock(side_effect=[live, missing]))

    def test_cached_items_cannot_bypass_revoked_project_access(self):
        active = Mock()
        active.configured_owner.return_value = "owner"
        active.api_json.side_effect = lambda endpoint: ({"id": 13, "username": "robot"}
                                                       if endpoint == "user" else self.fail(endpoint))
        active.project_is_active.return_value = True
        active.owner_created_membership.return_value = False
        self.assertFalse(eligibility.build_check(active)(row(7)))
        active.owner_created_membership.assert_called_once()

    def test_obsolete_terminal_and_absent_pipelines_do_not_hide_work(self):
        for pipeline in (None, {**self.pipeline, "sha": "b" * 40},
                         {**self.pipeline, "status": "failed"}, {**self.pipeline, "status": "success"}):
            with self.subTest(pipeline=pipeline):
                self.assertTrue(self.eligible("merge_request", head_pipeline=pipeline))


if __name__ == "__main__":
    unittest.main()
