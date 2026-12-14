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
    def test_selects_one_item_and_reuses_the_eligibility_read_for_context(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            cache = home / "gitlab-agent" / "queue.json"
            cache.parent.mkdir()
            item = {"kind": "merge_request", "project_id": 41, "iid": 7,
                    "web_url": "https://gitlab.example/team/repo/-/merge_requests/7"}
            later = {**item, "iid": 8, "web_url": item["web_url"][:-1] + "8"}
            cache.write_text(json.dumps([item, later]))
            live = {**item, "labels": [], "state": "opened", "assignees": [{"id": 13}],
                    "reviewers": [], "head_pipeline": {"id": 123, "status": "failed"}}
            base = "projects/41/merge_requests/7"
            responses = {"user": {"username": "robot", "id": 13},
                         "projects/41": {"id": 41, "archived": False}, base: live,
                         f"{base}/related_issues?per_page=11": [{"iid": 2, "title": "Original issue"}],
                         f"{base}/closes_issues?per_page=11": []}
            (home / "responses").write_text(json.dumps(responses))
            config = home / "config.json"
            config.write_text(json.dumps({"skills": {"entries": {"gitlab-agent": {"config": {"owner": "robot"}}}}}))
            glab = home / "glab"
            glab.write_text("#!" + sys.executable + """
import json, sys
from pathlib import Path
root = Path(__file__).parent
command, path = sys.argv[1:]
assert command == 'api'
with (root / 'calls').open('a') as calls:
    print(path, file=calls)
print(json.dumps(json.loads((root / 'responses').read_text())[path]))
""")
            glab.chmod(0o755)
            env = {**os.environ, "PATH": str(home) + os.pathsep + os.environ["PATH"],
                   "XDG_STATE_HOME": temp, "OPENCLAW_CONFIG_PATH": str(config)}
            result = subprocess.run([sys.executable, SCRIPT], capture_output=True,
                                    text=True, env=env, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            selected = json.loads(result.stdout)
            self.assertEqual(selected["iid"], 7)
            self.assertEqual(selected["context"]["head_pipeline"], {"id": 123, "status": "failed"})
            self.assertEqual(selected["context"]["related_issues"][0]["iid"], 2)
            self.assertCountEqual((home / "calls").read_text().splitlines(), list(responses))
            self.assertEqual(json.loads(cache.read_text()), [later])
