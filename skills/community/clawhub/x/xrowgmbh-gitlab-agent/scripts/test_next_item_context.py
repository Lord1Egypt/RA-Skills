"""Exercise the selected-item handoff without a GitLab account."""
import subprocess
import unittest
from unittest.mock import Mock

from gitlab_queue.next_item_context import MAX_DESCRIPTION, MAX_RELATED, enrich


def row(kind):
    return {"project_id": 41, "iid": 7, "kind": kind, "web_url": "https://gitlab.example/item/7"}


def lookup(responses):
    # Exact paths only: unexpected/global reads fail the test.
    return Mock(side_effect=responses.__getitem__)


class ContextTests(unittest.TestCase):
    def test_merge_request_reuses_verified_details_and_includes_ci_and_ticket_links(self):
        item = row("merge_request")
        pipeline = {"id": 19, "sha": "abc", "status": "failed", "web_url": "https://gitlab.example/p/19"}
        live = {**item, "head_pipeline": pipeline, "reviewers": [{"username": "reviewer", "id": 2}],
                "source_branch": "feature", "target_branch": "main", "sha": "abc",
                "draft": False, "detailed_merge_status": "ci_must_pass",
                "blocking_discussions_resolved": False}
        base = "projects/41/merge_requests/7"
        ticket = {"id": 98, "iid": 3, "project_id": 8, "title": "Fix link",
                  "state": "opened", "web_url": "https://gitlab.example/other/-/issues/3"}
        read = lookup({f"{base}/related_issues?per_page=11": [{**ticket, "description": "omitted"}],
                       f"{base}/closes_issues?per_page=11": [ticket]})
        result = enrich(item, live, read=read)
        self.assertEqual(result["context"], {
            "head_pipeline": pipeline, "reviewers": ["reviewer"], "related_issues": [ticket],
            "closing_issues": [ticket], "source_branch": "feature", "target_branch": "main",
            "sha": "abc", "draft": False, "detailed_merge_status": "ci_must_pass",
            "blocking_discussions_resolved": False,
        })
        self.assertEqual(read.call_count, 2)
        self.assertNotIn("context", item)

    def test_incident_handoff_bounds_lists_and_description_and_preserves_dependency_direction(self):
        item = row("incident")
        linked = {"iid": 9, "project_id": 41, "title": "Waiting for storage", "link_type": "is_blocked_by"}
        mr = {"iid": 12, "project_id": 51, "title": "Repair", "state": "opened", "draft": True}
        base = "projects/41/issues/7"
        read = lookup({base: {**item, "issue_type": "incident", "severity": "high",
                              "description": "x" * (MAX_DESCRIPTION + 10)},
                       f"{base}/links?per_page=11": [linked],
                       f"{base}/related_merge_requests?per_page=11": [mr] * 30})
        context = enrich(item, read=read)["context"]
        self.assertEqual(context["linked_issues"], [linked])
        self.assertEqual(context["related_merge_requests"], [{**mr, "head_pipeline_omitted": "outside_project"}] * MAX_RELATED)
        self.assertEqual(context["description"], "x" * MAX_DESCRIPTION)
        self.assertEqual(context["truncated"], ["description", "related_merge_requests"])
        self.assertEqual(context["severity"], "high")

    def test_pipelines_only_for_first_two_open_same_project_mrs_using_numeric_routes(self):
        item = row("issue")
        base = "projects/41/issues/7"
        mr = {"project_id": 41, "iid": 11, "title": "Deliver", "state": "opened", "web_url": "https://not-called"}
        pipeline = {"status": "success", "sha": "abc", "web_url": "https://gitlab.example/pipelines/1"}
        rows = [dict(mr, project_id=55), dict(mr, iid=9, state="merged"),
                dict(mr, iid=10, head_pipeline=dict(pipeline, private_field="omitted")), mr, dict(mr, iid=12)]
        read = lookup({f"{base}/links?per_page=11": [],
                       f"{base}/related_merge_requests?per_page=11": rows,
                       "projects/41/merge_requests/11": dict(mr, head_pipeline=None)})
        actual = enrich(item, item, read=read)["context"]["related_merge_requests"]
        self.assertEqual(len(actual), 5)
        self.assertEqual(actual[0]["head_pipeline_omitted"], "outside_project")
        self.assertEqual(actual[1]["head_pipeline_omitted"], "not_open")
        self.assertEqual(actual[2]["head_pipeline"], pipeline)
        self.assertIsNone(actual[3]["head_pipeline"])
        self.assertEqual(actual[4]["head_pipeline_omitted"], "limit")
        self.assertEqual(read.call_count, 3)

    def test_pipeline_failure_preserves_related_mr_and_sibling_pipeline(self):
        item = row("incident")
        mr = {"project_id": 41, "iid": 1, "title": "First", "state": "opened"}
        def read(endpoint):
            if "/related_merge_requests?" in endpoint:
                return [mr, dict(mr, iid=2)]
            if "/links?" in endpoint:
                return []
            if endpoint == "projects/41/merge_requests/1":
                raise subprocess.CalledProcessError(1, ["glab", "api"], stderr="secret")
            if endpoint == "projects/41/merge_requests/2":
                return dict(mr, iid=2, head_pipeline={"status": "running", "sha": "abc"})
            self.fail(endpoint)
        result = enrich(item, item, read=read)["context"]["related_merge_requests"]
        self.assertEqual(result[0], {**mr, "head_pipeline_unavailable": True})
        self.assertEqual(result[1]["head_pipeline"], {"status": "running", "sha": "abc"})

    def test_fresh_metadata_replaces_stale_cache_without_mixing_activity_cursors(self):
        item = dict(row("issue"), title="Old", labels=["workflow::backlog"], assignees=["old"],
                    updated_at="before", activity_cursor={"updated_at": "before", "user_notes_count": 1})
        live = dict(item, title="New", labels=["workflow::review"], assignees=[{"username": "bot"}],
                    updated_at="after")
        result = enrich(item, live, read=lambda _: [])
        self.assertEqual((result["title"], result["labels"], result["assignees"]),
                         ("New", ["workflow::review"], ["bot"]))
        self.assertEqual(result["updated_at"], "before")
        self.assertEqual(result["activity_cursor"], item["activity_cursor"])
        self.assertEqual(item["title"], "Old")
        result = enrich(item, dict(live, user_notes_count=0), read=lambda _: [])
        self.assertEqual(result["updated_at"], "after")
        self.assertEqual(result["activity_cursor"], {"updated_at": "after", "user_notes_count": 0})

    def test_unavailable_is_distinct_from_empty_and_no_pipeline(self):
        item = row("merge_request")
        live = {**item, "head_pipeline": None, "reviewers": []}

        def read(endpoint):
            if "/related_issues?" in endpoint:
                raise subprocess.TimeoutExpired(cmd=["glab", "api"], timeout=25)
            return []

        context = enrich(item, live, read=read)["context"]
        self.assertIsNone(context["head_pipeline"])
        self.assertEqual(context["reviewers"], [])
        self.assertEqual(context["closing_issues"], [])
        self.assertNotIn("related_issues", context)
        self.assertEqual(context["unavailable"], ["related_issues"])
        del live["head_pipeline"]
        context = enrich(item, live, read=read)["context"]
        self.assertNotIn("head_pipeline", context)
        self.assertIn("head_pipeline", context["unavailable"])

    def test_malformed_links_do_not_drop_selected_item_or_fabricate_empty_collections(self):
        item = row("issue")
        result = enrich(item, item, read=lambda _: [{}])
        self.assertEqual(result, {**item, "context": {"unavailable": ["linked_issues", "related_merge_requests"]}})

    def test_no_item_needs_no_context_reads(self):
        read = Mock()
        self.assertIsNone(enrich(None, read=read))
        read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
