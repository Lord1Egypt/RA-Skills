"""Exercise the installed selector contract without changing a real queue or GitLab."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("next-item.py")


class SelectorCliTests(unittest.TestCase):
    def run_selector(self, kind, *, paused=False, fail_booking=False):
        mr = kind == "merge_request"
        collection = "merge_requests" if mr else "issues"
        route = collection if mr else "work_items"
        item = {"kind": kind, "project_id": 41, "iid": 7,
                "web_url": f"https://gitlab.example/team/repo/-/{route}/7"}
        later = {**item, "iid": 8, "web_url": item["web_url"][:-1] + "8"}
        live = {**item, "labels": ["workflow::paused"] if paused else [],
                "state": "opened", "assignees": [{"id": 13}],
                "reviewers": [], "head_pipeline": {"id": 123, "status": "failed"}}
        base = f"projects/41/{collection}/7"
        responses = {"user": {"username": "robot", "id": 13},
                     "projects/41": {"id": 41, "archived": False}, base: live}
        if not paused:
            responses.update({
                f"{base}/{'related_issues' if mr else 'links'}?per_page=11": [
                    {"iid": 2, "title": "Original issue"}],
                f"{base}/{'closes_issues' if mr else 'related_merge_requests'}?per_page=11": [],
            })

        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            cache = home / "gitlab-agent" / "queue.json"
            cache.parent.mkdir()
            cache.write_text(json.dumps([item] if paused else [item, later]))
            (home / "responses").write_text(json.dumps(responses))
            config = home / "config.json"
            config.write_text(json.dumps({"skills": {"entries": {"gitlab-agent": {"config": {"owner": "robot"}}}}}))
            glab = home / "glab"
            glab.write_text("#!" + sys.executable + """
import json, os, sys
from pathlib import Path
root = Path(__file__).parent
command, *args = sys.argv[1:]
assert command == 'api'
with (root / 'calls').open('a') as calls:
    print(json.dumps(args), file=calls)
if args[:2] == ['-X', 'POST']:
    print('{"total_time_spent": 60}')
    sys.exit(int(os.environ["FAIL_BOOKING"]))
path, = args
print(json.dumps(json.loads((root / 'responses').read_text())[path]))
""")
            glab.chmod(0o755)
            env = {**os.environ, "PATH": str(home) + os.pathsep + os.environ["PATH"],
                   "XDG_STATE_HOME": temp, "OPENCLAW_CONFIG_PATH": str(config),
                   "FAIL_BOOKING": str(int(fail_booking))}
            result = subprocess.run([sys.executable, SCRIPT], capture_output=True,
                                    text=True, env=env, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            selected = json.loads(result.stdout)
            calls = [json.loads(line) for line in (home / "calls").read_text().splitlines()]
            expected = [[path] for path in responses]
            if not paused:
                booking = ["-X", "POST", "-f", "duration=1m",
                           "-f", "summary=Processed in queue", f"{base}/add_spent_time"]
                self.assertEqual(calls[-1], booking)
                expected.append(booking)
                self.assertEqual(selected["iid"], 7)
            else:
                self.assertIsNone(selected)
            self.assertCountEqual(calls, expected)
            if paused:
                self.assertFalse(cache.exists())
            else:
                self.assertEqual(json.loads(cache.read_text()), [later])
            if fail_booking:
                self.assertIn("could not confirm queue time", result.stderr)
            else:
                self.assertEqual(result.stderr, "")
            return selected

    def test_selects_one_mr_reuses_eligibility_read_and_books_one_minute(self):
        selected = self.run_selector("merge_request")
        self.assertEqual(selected["context"]["head_pipeline"], {"id": 123, "status": "failed"})
        self.assertEqual(selected["context"]["related_issues"][0]["iid"], 2)

    def test_books_one_minute_for_issues_and_incidents(self):
        for kind in ("issue", "incident"):
            with self.subTest(kind=kind):
                selected = self.run_selector(kind)
                self.assertEqual(selected["kind"], kind)
                self.assertEqual(selected["context"]["linked_issues"][0]["iid"], 2)

    def test_does_not_book_for_ineligible_item_when_selector_returns_null(self):
        self.run_selector("issue", paused=True)

    def test_failed_booking_does_not_retry_or_hide_selected_item(self):
        self.run_selector("issue", fail_booking=True)
